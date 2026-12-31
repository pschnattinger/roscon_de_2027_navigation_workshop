#!/usr/bin/env python3
"""Compare MPPI path-following variants on fixed driving scenarios.

Run inside the Dev Container while mppi.launch.py runs on Nav2's warehouse map:

    ros2 launch launch/mppi.launch.py use_rviz:=False \
        map:=/root/nav2_ws/install/nav2_bringup/share/nav2_bringup/maps/warehouse.yaml
    python3 scripts/mppi_scenarios.py

With --gazebo it runs the obstacle scenario instead, with navigation.launch.py
in the Gazebo warehouse on the same map: it spawns a box in the aisle that is
not on the map, and drives past it and back.

For every variant (config/mppi_<variant>_path.yaml, loaded at runtime) and every
scenario it places the robot at the start, sends the goal and measures the
time, the distance driven, how far the robot strays from the current global plan and
how close it gets to obstacles (shortest laser range). Prints a table at the end.
With --keep-config it drives the controller as launched, e.g. your own plugin
from controller_plugin.launch.py.
"""

import argparse
import math
import os
import subprocess
import time

import rclpy
import rclpy.time
import yaml
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from nav2_msgs.srv import ClearEntireCostmap
from nav_msgs.msg import Path
from rcl_interfaces.msg import Parameter, ParameterValue
from rcl_interfaces.srv import SetParameters
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# (name, start x, y, yaw, goal x, y, yaw) on Nav2's warehouse map.
SCENARIOS = [
    ("straight aisle", 2.0, -19.65, 1.57, 2.0, -6.0, 1.57),
    ("U-turn around shelf end", 2.0, -6.0, 1.57, -5.5, -12.0, -1.57),
    ("diagonal across open hall", -5.5, -2.0, 0.0, 9.0, 3.0, 0.0),
    ("around the shelf end", 0.0, 7.5, 3.14, 0.0, 14.0, 0.0),
    ("goal 3 m behind the robot", 2.0, -10.0, 1.57, 2.0, -13.0, 1.57),
]
# Gazebo: no teleport, so drive past the box and back to the spawn point.
SPAWN = (2.0, -19.65, 1.57)
OBSTACLE_SCENARIOS = [
    ("box in aisle, northbound", None, None, None, 2.0, -6.0, 1.57),
    ("box in aisle, southbound", None, None, None, 2.0, -19.65, -1.57),
]
# Plan once instead of every second, so the robot has to follow one fixed path.
PLAN_ONCE_BT = (
    "/root/nav2_ws/install/nav2_bt_navigator/share/nav2_bt_navigator/"
    "behavior_trees/navigate_w_replanning_only_if_path_becomes_invalid.xml"
)
BOX_SDF = (
    "<sdf version='1.6'><model name='workshop_box'><static>true</static>"
    "<link name='link'><collision name='c'><geometry><box><size>0.6 0.6 1.0</size>"
    "</box></geometry></collision><visual name='v'><geometry><box>"
    "<size>0.6 0.6 1.0</size></box></geometry></visual></link></model></sdf>"
)


def spawn_box(x, y):
    """Place a box in the Gazebo warehouse that is not on the map."""
    req = f'sdf: "{BOX_SDF}" pose: {{position: {{x: {x}, y: {y}, z: 0.5}}}}'
    subprocess.run(
        [
            "gz",
            "service",
            "-s",
            "/world/warehouse/create",
            "--reqtype",
            "gz.msgs.EntityFactory",
            "--reptype",
            "gz.msgs.Boolean",
            "--timeout",
            "5000",
            "--req",
            req,
        ],
        check=False,
    )


def quaternion(yaw):
    return 0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2)


def flatten(d, prefix=""):
    for key, value in d.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from flatten(value, name)
        else:
            yield name, value


def to_parameter(name, value):
    v = ParameterValue()
    if isinstance(value, bool):
        v.type, v.bool_value = 1, value
    elif isinstance(value, int):
        v.type, v.integer_value = 2, value
    else:
        v.type, v.double_value = 3, float(value)
    return Parameter(name=name, value=v)


def distance_to_path(x, y, path):
    return min(math.hypot(x - px, y - py) for px, py in path) if path else float("nan")


class Runner(Node):
    def __init__(self):
        super().__init__("mppi_scenarios")
        self.nav = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.params = self.create_client(
            SetParameters, "/controller_server/set_parameters"
        )
        self.clear = [
            self.create_client(ClearEntireCostmap, f"/{c}/clear_entirely_{c}")
            for c in ("local_costmap", "global_costmap")
        ]
        self.pose_pub = self.create_publisher(
            PoseWithCovarianceStamped, "initialpose", 1
        )
        self.tf = Buffer()
        TransformListener(self.tf, self)
        self.plan, self.min_range = [], float("inf")
        self.behavior_tree = ""  # empty: the navigator's default (replan at 1 Hz)
        self.create_subscription(Path, "plan", self.on_plan, 1)
        self.create_subscription(
            LaserScan, "scan", self.on_scan, qos_profile_sensor_data
        )

    def on_plan(self, msg):
        # Nav2 replans every second: measure against the plan the robot follows now.
        self.plan = [(p.pose.position.x, p.pose.position.y) for p in msg.poses]

    def on_scan(self, msg):
        valid = [r for r in msg.ranges if msg.range_min < r < msg.range_max]
        if valid:
            self.min_range = min(self.min_range, min(valid))

    def wait(self, future, timeout=10.0):
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout)
        return future.result()

    def load_variant(self, variant):
        path = os.path.join(REPO, "config", f"mppi_{variant}_path.yaml")
        with open(path) as f:
            values = yaml.safe_load(f)["controller_server"]["ros__parameters"]
        self.params.wait_for_service(10.0)
        req = SetParameters.Request(
            parameters=[to_parameter(n, v) for n, v in flatten(values)]
        )
        self.wait(self.params.call_async(req))

    def teleport(self, x, y, yaw):
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = "map"
        msg.pose.pose.position.x, msg.pose.pose.position.y = x, y
        o = msg.pose.pose.orientation
        o.x, o.y, o.z, o.w = quaternion(yaw)
        # Publish only once the simulator (loopback) or AMCL (Gazebo) listens,
        # then check that the robot really is at the new pose.
        deadline = time.time() + 15.0
        while self.pose_pub.get_subscription_count() == 0 and time.time() < deadline:
            rclpy.spin_once(self, timeout_sec=0.2)
        for _ in range(20):
            self.pose_pub.publish(msg)
            end = time.time() + 0.5
            while time.time() < end:
                rclpy.spin_once(self, timeout_sec=0.1)
            xy = self.robot_xy()
            if xy and math.dist(xy, (x, y)) < 0.3:
                break
        else:
            raise RuntimeError(f"robot did not move to the start pose ({x}, {y})")
        for client in self.clear:
            client.wait_for_service(5.0)
            self.wait(client.call_async(ClearEntireCostmap.Request()))
        end = time.time() + 2.0
        while time.time() < end:
            rclpy.spin_once(self, timeout_sec=0.1)

    def robot_xy(self):
        try:
            t = self.tf.lookup_transform("map", "base_link", rclpy.time.Time())
            q = t.transform.rotation
            self.yaw = math.atan2(
                2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2)
            )
            return t.transform.translation.x, t.transform.translation.y
        except Exception:
            return None

    def run(self, start, goal, timeout=120.0):
        if start[0] is not None:
            self.teleport(*start)
        self.plan, self.min_range, track, dev = [], float("inf"), [], []
        backward = 0.0
        target = NavigateToPose.Goal()
        target.behavior_tree = self.behavior_tree
        target.pose = PoseStamped()
        target.pose.header.frame_id = "map"
        target.pose.pose.position.x, target.pose.pose.position.y = goal[0], goal[1]
        o = target.pose.pose.orientation
        o.x, o.y, o.z, o.w = quaternion(goal[2])
        self.nav.wait_for_server(10.0)
        handle = self.wait(self.nav.send_goal_async(target))
        t0, result = time.time(), handle.get_result_async()
        while not result.done() and time.time() - t0 < timeout:
            rclpy.spin_once(self, timeout_sec=0.1)
            xy = self.robot_xy()
            if xy and (not track or math.dist(xy, track[-1]) > 0.02):
                if track:  # moved against the heading: driving backwards
                    dx, dy = xy[0] - track[-1][0], xy[1] - track[-1][1]
                    if dx * math.cos(self.yaw) + dy * math.sin(self.yaw) < 0:
                        backward += math.hypot(dx, dy)
                track.append(xy)
                if self.plan:
                    dev.append(distance_to_path(*xy, self.plan))
        ok = result.done() and result.result().status == 4  # SUCCEEDED
        if not result.done():
            self.wait(handle.cancel_goal_async())
        driven = sum(math.dist(a, b) for a, b in zip(track, track[1:]))
        return {
            "ok": ok,
            "time": time.time() - t0,
            "driven": driven,
            "backward": backward,
            "dev_mean": sum(dev) / len(dev) if dev else float("nan"),
            "dev_max": max(dev) if dev else float("nan"),
            "clearance": self.min_range,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--variants", default="default,strict,loose")
    parser.add_argument(
        "--keep-config",
        action="store_true",
        help="run the controller as launched (e.g. your plugin), load no variant",
    )
    parser.add_argument("--gazebo", action="store_true", help="obstacle scenario")
    parser.add_argument(
        "--plan-once", action="store_true", help="plan once, do not replan at 1 Hz"
    )
    args = parser.parse_args()
    rclpy.init()
    runner, rows = Runner(), []
    if args.plan_once:
        runner.behavior_tree = PLAN_ONCE_BT
    scenarios = SCENARIOS
    if args.gazebo:
        scenarios = OBSTACLE_SCENARIOS
        runner.teleport(*SPAWN)  # in Gazebo this only sets the AMCL pose
        spawn_box(2.0, -13.0)
    variants = ["as launched"] if args.keep_config else args.variants.split(",")
    for variant in variants:
        if not args.keep_config:
            runner.load_variant(variant)
        for name, *pose in scenarios:
            r = runner.run(pose[:3], pose[3:])
            rows.append((variant, name, r))
            print(f"{variant:8} {name:28} {'ok' if r['ok'] else 'FAILED'}", flush=True)
    if not args.keep_config:
        runner.load_variant("default")
    print(
        "\n| variant | scenario | result | time [s] | driven [m] |"
        " backward [m] | mean dev [m] | max dev [m] | min laser [m] |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for variant, name, r in rows:
        print(
            f"| {variant} | {name} | {'ok' if r['ok'] else 'FAILED'} | {r['time']:.1f} |"
            f" {r['driven']:.1f} | {r['backward']:.1f} | {r['dev_mean']:.2f} | {r['dev_max']:.2f} |"
            f" {r['clearance']:.2f} |"
        )
    rclpy.shutdown()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Place the robot at the map origin once the loopback simulator listens.

`ros2 topic pub --wait-matching-subscriptions 1` is not enough: other nodes
(clear_costmap_on_teleport.py, foxglove_bridge) subscribe to /initialpose
first, and the pose would go out before the simulator is there to take it.
"""

import time

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node

SIMULATOR = "loopback_simulator"


def main() -> None:
    rclpy.init()
    node = Node("set_initial_pose")
    pub = node.create_publisher(PoseWithCovarianceStamped, "/initialpose", 10)
    while rclpy.ok() and not any(
        info.node_name == SIMULATOR
        for info in node.get_subscriptions_info_by_topic("/initialpose")
    ):
        time.sleep(0.5)
    msg = PoseWithCovarianceStamped()
    msg.header.frame_id = "map"
    msg.pose.pose.orientation.w = 1.0
    for _ in range(3):  # a few times, in case the first is missed
        pub.publish(msg)
        time.sleep(0.5)
    node.get_logger().info("initial pose sent to the loopback simulator")
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()

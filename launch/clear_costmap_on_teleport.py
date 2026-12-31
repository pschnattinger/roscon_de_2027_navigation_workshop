#!/usr/bin/env python3
"""Clear the local costmap whenever the loopback simulator teleports the robot.

Setting a pose (/initialpose from Lichtblick, RViz or a script) makes the
loopback simulator jump the robot by changing map->odom only; in the odom
frame the robot does not move. The local costmap lives in odom, so obstacles
it marked at the old place stay next to the robot as ghosts at the new place.
On a real robot an initial pose does not move the robot, so this only happens
in the simulator.

This node clears the local costmap shortly after each /initialpose, and once
more a second later, because scans taken before the jump can still arrive.
"""

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav2_msgs.srv import ClearEntireCostmap
from rclpy.node import Node

CLEAR_AFTER_S = (0.5, 1.5)


class ClearOnTeleport(Node):
    def __init__(self) -> None:
        super().__init__("clear_costmap_on_teleport")
        self.client = self.create_client(
            ClearEntireCostmap, "/local_costmap/clear_entirely_local_costmap"
        )
        self.create_subscription(
            PoseWithCovarianceStamped, "/initialpose", self.on_pose, 10
        )
        self.pending = []

    def on_pose(self, _msg: PoseWithCovarianceStamped) -> None:
        for timer in self.pending:  # a newer pose restarts the countdown
            timer.cancel()
        self.pending = [self.schedule(delay) for delay in CLEAR_AFTER_S]

    def schedule(self, delay: float):
        timer = self.create_timer(delay, lambda: self.clear(timer))
        return timer

    def clear(self, timer) -> None:
        timer.cancel()  # one shot
        if self.client.service_is_ready():
            self.client.call_async(ClearEntireCostmap.Request())
            self.get_logger().info("robot teleported: local costmap cleared")


def main() -> None:
    rclpy.init()
    rclpy.spin(ClearOnTeleport())


if __name__ == "__main__":
    main()

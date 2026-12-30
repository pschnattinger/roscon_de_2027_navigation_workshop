#!/usr/bin/env python3
"""Relay Lichtblick's Teleop panel to the robot, with a dead-man stop.

The Teleop panel publishes geometry_msgs/Twist on /lichtblick/cmd_vel only
while a button is held, and never sends a stop. The simulated robot keeps
executing its last command, so it would drive on forever. This node forwards
the commands as TwistStamped on /cmd_vel and sends a single zero command once
the panel has been quiet for TIMEOUT_S, without fighting Nav2 afterwards.
"""

import rclpy
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.node import Node

TIMEOUT_S = 0.5


class TeleopRelay(Node):
    def __init__(self) -> None:
        super().__init__("lichtblick_teleop_relay")
        self.pub = self.create_publisher(TwistStamped, "/cmd_vel", 10)
        self.create_subscription(Twist, "/lichtblick/cmd_vel", self.on_twist, 10)
        self.create_timer(0.1, self.check_timeout)
        self.last_command = None

    def on_twist(self, twist: Twist) -> None:
        self.last_command = self.get_clock().now()
        self.publish(twist)

    def check_timeout(self) -> None:
        if self.last_command is None:
            return
        quiet = (self.get_clock().now() - self.last_command).nanoseconds * 1e-9
        if quiet > TIMEOUT_S:
            self.publish(Twist())
            self.last_command = None

    def publish(self, twist: Twist) -> None:
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "base_link"
        msg.twist = twist
        self.pub.publish(msg)


def main() -> None:
    rclpy.init()
    rclpy.spin(TeleopRelay())


if __name__ == "__main__":
    main()

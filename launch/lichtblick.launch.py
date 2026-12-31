"""Serve Lichtblick from the container and connect it to ROS 2.

Starts foxglove_bridge on ws://localhost:8765 and serves the Lichtblick web
build (installed in the Dev Container image) on http://localhost:8090.
Both listen on localhost only, so nobody else on the network can reach them.

Lichtblick's Teleop panel publishes geometry_msgs/Twist on /lichtblick/cmd_vel;
teleop_relay.py turns that into the TwistStamped the robot expects on /cmd_vel
and stops the robot when the panel goes quiet. bridge_warmup.py makes a first
connection to the bridge so that Lichtblick's own first connection receives the
latched static transforms (see the script for why).

param_whitelist limits the parameters Lichtblick's Parameters panel lists,
e.g. param_whitelist:="['^/controller_server\\.FollowPath\\..*']".

    ros2 launch launch/lichtblick.launch.py
"""

import os

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    LogInfo,
)
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

BRIDGE_PORT = "8765"
WEB_PORT = "8090"
LICHTBLICK_DIR = "/opt/lichtblick"
HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description() -> LaunchDescription:
    bridge = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            PathJoinSubstitution(
                [
                    FindPackageShare("foxglove_bridge"),
                    "launch",
                    "foxglove_bridge_launch.xml",
                ]
            )
        ),
        launch_arguments={
            "address": "127.0.0.1",
            "port": BRIDGE_PORT,
            "param_whitelist": LaunchConfiguration("param_whitelist"),
        }.items(),
    )

    web_server = ExecuteProcess(
        cmd=[
            "python3",
            "-m",
            "http.server",
            WEB_PORT,
            "--bind",
            "127.0.0.1",
            "--directory",
            LICHTBLICK_DIR,
        ],
        output="log",
    )

    teleop_relay = ExecuteProcess(
        cmd=[
            "python3",
            os.path.join(HERE, "teleop_relay.py"),
            "--ros-args",
            "-p",
            "use_sim_time:=true",
        ],
        output="log",
    )

    bridge_warmup = ExecuteProcess(
        cmd=[
            "python3",
            os.path.join(HERE, "bridge_warmup.py"),
            f"ws://127.0.0.1:{BRIDGE_PORT}",
        ],
        output="screen",
    )

    url = (
        f"http://localhost:{WEB_PORT}/?ds=foxglove-websocket"
        f"&ds.url=ws://localhost:{BRIDGE_PORT}"
    )
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "param_whitelist",
                default_value="['.*']",
                description="Regexes of the parameters Lichtblick may see and set",
            ),
            bridge,
            web_server,
            teleop_relay,
            bridge_warmup,
            LogInfo(msg=f"Lichtblick: open {url} in your browser"),
        ]
    )

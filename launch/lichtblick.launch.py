"""Serve Lichtblick from the container and connect it to ROS 2.

Starts foxglove_bridge on ws://localhost:8765 and serves the Lichtblick web
build (installed in the Dev Container image) on http://localhost:8090.
Both listen on localhost only, so nobody else on the network can reach them.

    ros2 launch launch/lichtblick.launch.py
"""

from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

BRIDGE_PORT = "8765"
WEB_PORT = "8090"
LICHTBLICK_DIR = "/opt/lichtblick"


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
        launch_arguments={"address": "127.0.0.1", "port": BRIDGE_PORT}.items(),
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

    url = (
        f"http://localhost:{WEB_PORT}/?ds=foxglove-websocket"
        f"&ds.url=ws://localhost:{BRIDGE_PORT}"
    )
    return LaunchDescription(
        [
            bridge,
            web_server,
            LogInfo(msg=f"Lichtblick: open {url} in your browser"),
        ]
    )

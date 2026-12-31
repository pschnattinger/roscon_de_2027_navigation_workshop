"""MPPI: Nav2 on your own map in the loopback simulator, plus Lichtblick.

The loopback simulator has no physics: it integrates the velocity command into
the robot pose, so it runs on any laptop. Use it to tune the MPPI controller:

    ros2 launch launch/mppi.launch.py map:=maps/my_map.yaml

Arguments: map:= the map YAML (default maps/my_map.yaml, relative to the
repository), mppi_config:= the MPPI parameters (default
config/mppi_diff_drive.yaml), use_rviz:=False skips RViz.

The loopback simulator waits for an initial pose; this launch file sends the
map origin, where the robot started when the map was built.
"""

import os
import sys

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from workshop_common import REPO, workshop_params_file  # noqa: E402

INITIAL_POSE = "{header: {frame_id: map}, pose: {pose: {orientation: {w: 1.0}}}}"


def _repo_path(path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(REPO, path)


def launch_simulation(context):
    map_yaml = _repo_path(LaunchConfiguration("map").perform(context))
    mppi_config = _repo_path(LaunchConfiguration("mppi_config").perform(context))
    for path, hint in (
        (map_yaml, "save a map first (mapping chapter)"),
        (mppi_config, ""),
    ):
        if not os.path.isfile(path):
            raise RuntimeError(f"{path} not found. {hint}".strip())
    bringup = get_package_share_directory("nav2_bringup")
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(bringup, "launch", "tb4_loopback_simulation_launch.py")
            ),
            launch_arguments={
                "map": map_yaml,
                "params_file": workshop_params_file(nav2_overrides=mppi_config),
                "use_rviz": LaunchConfiguration("use_rviz"),
            }.items(),
        ),
        # Teleports leave ghost obstacles in the local costmap; clear it.
        ExecuteProcess(
            cmd=["python3", os.path.join(HERE, "clear_costmap_on_teleport.py")],
            output="log",
        ),
        # Wait for the loopback simulator to subscribe, then place the robot.
        ExecuteProcess(
            cmd=[
                "ros2",
                "topic",
                "pub",
                "--wait-matching-subscriptions",
                "1",
                "--times",
                "3",
                "--rate",
                "2",
                "/initialpose",
                "geometry_msgs/msg/PoseWithCovarianceStamped",
                INITIAL_POSE,
            ],
            output="log",
        ),
    ]


def generate_launch_description() -> LaunchDescription:
    lichtblick = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(HERE, "lichtblick.launch.py")),
        # Only MPPI's parameters, so the Parameters panel stays readable.
        launch_arguments={
            "param_whitelist": "['^/controller_server\\.FollowPath\\..*']"
        }.items(),
    )
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "map", default_value="maps/my_map.yaml", description="Map YAML to use"
            ),
            DeclareLaunchArgument(
                "mppi_config",
                default_value="config/mppi_diff_drive.yaml",
                description="MPPI parameters merged over Nav2's defaults",
            ),
            DeclareLaunchArgument(
                "use_rviz",
                default_value="True",
                description="Start RViz next to Lichtblick",
            ),
            OpaqueFunction(function=launch_simulation),
            lichtblick,
        ]
    )

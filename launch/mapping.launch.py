"""Mapping: TurtleBot 4 in a Gazebo world with slam_toolbox, plus Lichtblick.

Runs the Nav2 minimal TurtleBot 4 simulation with SLAM instead of AMCL, so the
map builds up while you drive. Drive with teleop in a second terminal:

    ros2 launch launch/mapping.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true

Arguments: world:=warehouse|depot picks the Gazebo world (default warehouse),
headless:=True hides the Gazebo window, use_rviz:=False skips RViz.

slam_toolbox gets the workshop settings from config/slam_workshop.yaml, merged
over its own defaults.
"""

import os
import tempfile

import yaml

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE = os.path.dirname(os.path.abspath(__file__))
SLAM_WORKSHOP = os.path.join(HERE, "..", "config", "slam_workshop.yaml")

# Spawn poses that match the worlds of nav2_minimal_tb4_sim.
WORLDS = {
    "warehouse": {"x_pose": "2.0", "y_pose": "-19.65", "yaw": "1.57"},
    "depot": {"x_pose": "-8.0", "y_pose": "0.0", "yaw": "0.0"},
}


def workshop_params_file(bringup: str) -> str:
    """Nav2's default params plus slam_toolbox defaults with workshop overrides.

    nav2_bringup hands its params file to slam_toolbox only if it contains a
    slam_toolbox section, so build one instead of copying all of Nav2's params.
    """
    with open(os.path.join(bringup, "params", "nav2_params.yaml")) as f:
        params = yaml.safe_load(f)
    slam_dir = get_package_share_directory("slam_toolbox")
    with open(os.path.join(slam_dir, "config", "mapper_params_online_sync.yaml")) as f:
        slam = yaml.safe_load(f)["slam_toolbox"]["ros__parameters"]
    with open(SLAM_WORKSHOP) as f:
        slam.update(yaml.safe_load(f)["slam_toolbox"]["ros__parameters"])
    params["slam_toolbox"] = {"ros__parameters": slam}
    out = tempfile.NamedTemporaryFile(
        "w", prefix="workshop_", suffix=".yaml", delete=False
    )
    with out:
        yaml.safe_dump(params, out)
    return out.name


def launch_simulation(context):
    world = LaunchConfiguration("world").perform(context)
    bringup = get_package_share_directory("nav2_bringup")
    worlds_dir = os.path.join(
        get_package_share_directory("nav2_minimal_tb4_sim"), "worlds"
    )
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(bringup, "launch", "tb4_simulation_launch.py")
            ),
            launch_arguments={
                "slam": "True",
                "params_file": workshop_params_file(bringup),
                "world": os.path.join(worlds_dir, f"{world}.sdf"),
                **WORLDS[world],
                # The keepout and speed zone masks belong to the prebuilt maps
                # and only produce errors while a new map is being built.
                "use_keepout_zones": "False",
                "use_speed_zones": "False",
                "headless": LaunchConfiguration("headless"),
                "use_rviz": LaunchConfiguration("use_rviz"),
            }.items(),
        )
    ]


def generate_launch_description() -> LaunchDescription:
    lichtblick = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(HERE, "lichtblick.launch.py"))
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "world",
                default_value="warehouse",
                choices=list(WORLDS),
                description="Gazebo world to map",
            ),
            DeclareLaunchArgument(
                "headless", default_value="False", description="Hide the Gazebo window"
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

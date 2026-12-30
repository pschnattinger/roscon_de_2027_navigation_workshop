"""Mapping: TurtleBot 4 in a Gazebo world with slam_toolbox, plus Lichtblick.

Runs the Nav2 minimal TurtleBot 4 simulation with SLAM instead of AMCL, so the
map builds up while you drive. Drive with teleop in a second terminal:

    ros2 launch launch/mapping.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true

Arguments: world:=warehouse|depot picks the Gazebo world (default warehouse),
headless:=True hides the Gazebo window, use_rviz:=False skips RViz.
"""

import os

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

# Spawn poses that match the worlds of nav2_minimal_tb4_sim.
WORLDS = {
    "warehouse": {"x_pose": "2.0", "y_pose": "-19.65", "yaw": "1.57"},
    "depot": {"x_pose": "-8.0", "y_pose": "0.0", "yaw": "0.0"},
}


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

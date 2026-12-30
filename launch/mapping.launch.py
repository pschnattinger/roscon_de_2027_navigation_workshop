"""Mapping: TurtleBot 4 in the Gazebo depot with slam_toolbox, plus Lichtblick.

Runs the Nav2 minimal TurtleBot 4 simulation with SLAM instead of AMCL, so the
map builds up while you drive. Drive with teleop in a second terminal:

    ros2 launch launch/mapping.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true

Arguments: headless:=True hides the Gazebo window, use_rviz:=False skips RViz.
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description() -> LaunchDescription:
    headless = LaunchConfiguration("headless")
    use_rviz = LaunchConfiguration("use_rviz")

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare("nav2_bringup"), "launch", "tb4_simulation_launch.py"]
            )
        ),
        launch_arguments={
            "slam": "True",
            # The keepout and speed zone masks belong to the prebuilt depot map
            # and only produce errors while a new map is being built.
            "use_keepout_zones": "False",
            "use_speed_zones": "False",
            "headless": headless,
            "use_rviz": use_rviz,
        }.items(),
    )

    lichtblick = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(HERE, "lichtblick.launch.py"))
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "headless", default_value="False", description="Hide the Gazebo window"
            ),
            DeclareLaunchArgument(
                "use_rviz",
                default_value="True",
                description="Start RViz next to Lichtblick",
            ),
            simulation,
            lichtblick,
        ]
    )

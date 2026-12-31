"""Your controller plugin in the loopback simulator, plus Lichtblick.

Build the plugin and source it in the same terminal first:

    colcon build --base-paths controller_plugin
    source install/setup.bash
    ros2 launch launch/controller_plugin.launch.py map:=maps/my_map.yaml

Arguments: map:= and use_rviz:= as in mppi.launch.py, controller_config:= the
controller parameters (default config/carrot_controller.yaml).
"""

import os

from ament_index_python.packages import (
    PackageNotFoundError,
    get_package_share_directory,
)
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description() -> LaunchDescription:
    try:
        get_package_share_directory("workshop_controller")
    except PackageNotFoundError:
        raise RuntimeError(
            "workshop_controller not found. Build and source it first:\n"
            "  colcon build --base-paths controller_plugin\n"
            "  source install/setup.bash"
        ) from None
    return LaunchDescription(
        [
            DeclareLaunchArgument("map", default_value="maps/my_map.yaml"),
            DeclareLaunchArgument(
                "controller_config", default_value="config/carrot_controller.yaml"
            ),
            DeclareLaunchArgument("use_rviz", default_value="True"),
            # Same bringup as the MPPI chapter, with the plugin as FollowPath.
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(os.path.join(HERE, "mppi.launch.py")),
                launch_arguments={
                    "map": LaunchConfiguration("map"),
                    "mppi_config": LaunchConfiguration("controller_config"),
                    "use_rviz": LaunchConfiguration("use_rviz"),
                }.items(),
            ),
        ]
    )

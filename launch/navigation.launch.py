"""Navigation: Nav2 on the map you built, in the same Gazebo world, plus Lichtblick.

Runs the Nav2 minimal TurtleBot 4 simulation with AMCL localising on your own
map from the mapping chapter:

    ros2 launch launch/navigation.launch.py map:=maps/my_map.yaml

Arguments: map:= the map YAML (default maps/my_map.yaml, relative to the
repository), world:=warehouse|depot must match the world you mapped,
headless:=True hides the Gazebo window, use_rviz:=False skips RViz.

AMCL starts at the map origin, where the robot spawns (config/nav2_workshop.yaml).
"""

import os
import sys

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
sys.path.insert(0, HERE)
from workshop_common import REPO, WORLDS, workshop_params_file, world_file  # noqa: E402

NAV2_WORKSHOP = os.path.join(REPO, "config", "nav2_workshop.yaml")


def launch_simulation(context):
    world = LaunchConfiguration("world").perform(context)
    map_yaml = LaunchConfiguration("map").perform(context)
    if not os.path.isabs(map_yaml):
        map_yaml = os.path.join(REPO, map_yaml)
    if not os.path.isfile(map_yaml):
        raise RuntimeError(
            f"Map {map_yaml} not found. Build and save one first (mapping chapter): "
            "ros2 run nav2_map_server map_saver_cli -f maps/my_map "
            "--ros-args -p map_subscribe_transient_local:=true"
        )
    bringup = get_package_share_directory("nav2_bringup")
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(bringup, "launch", "tb4_simulation_launch.py")
            ),
            launch_arguments={
                "slam": "False",
                "map": map_yaml,
                "params_file": workshop_params_file(nav2_overrides=NAV2_WORKSHOP),
                "world": world_file(world),
                **WORLDS[world],
                # The keepout and speed zone masks belong to the prebuilt maps,
                # not to the one you built.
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
                "map", default_value="maps/my_map.yaml", description="Map YAML to use"
            ),
            DeclareLaunchArgument(
                "world",
                default_value="warehouse",
                choices=list(WORLDS),
                description="Gazebo world; must match the mapped world",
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

"""Helpers shared by the workshop launch files."""

import os
import tempfile

import yaml
from ament_index_python.packages import get_package_share_directory

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Spawn poses that match the worlds of nav2_minimal_tb4_sim.
WORLDS = {
    "warehouse": {"x_pose": "2.0", "y_pose": "-19.65", "yaw": "1.57"},
    "depot": {"x_pose": "-8.0", "y_pose": "0.0", "yaw": "0.0"},
}


def world_file(world: str) -> str:
    share = get_package_share_directory("nav2_minimal_tb4_sim")
    return os.path.join(share, "worlds", f"{world}.sdf")


def _load(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


def _merge(base: dict, override: dict) -> dict:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def workshop_params_file(nav2_overrides: str = "", slam_overrides: str = "") -> str:
    """Write Nav2's default params plus workshop overrides to a temporary file.

    nav2_overrides: a YAML file merged over Nav2's nav2_params.yaml.
    slam_overrides: a YAML file merged over slam_toolbox's online sync defaults.
    nav2_bringup only hands its params file to slam_toolbox if it contains a
    slam_toolbox section, so that section is added here when needed.
    """
    bringup = get_package_share_directory("nav2_bringup")
    params = _load(os.path.join(bringup, "params", "nav2_params.yaml"))
    if nav2_overrides:
        _merge(params, _load(nav2_overrides))
    if slam_overrides:
        slam_dir = get_package_share_directory("slam_toolbox")
        slam = _load(os.path.join(slam_dir, "config", "mapper_params_online_sync.yaml"))
        params["slam_toolbox"] = _merge(
            slam["slam_toolbox"], _load(slam_overrides)["slam_toolbox"]
        )
    out = tempfile.NamedTemporaryFile(
        "w", prefix="workshop_", suffix=".yaml", delete=False
    )
    with out:
        yaml.safe_dump(params, out)
    return out.name

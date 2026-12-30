#!/bin/bash
# Download every Gazebo Fuel model the Nav2 minimal simulation worlds need into
# the local Fuel cache, so Gazebo starts without internet access.
# `gz fuel download` exits 0 even when a download fails, so each model is
# retried and verified in the cache, and the build fails if one is missing.
source "/opt/ros/${ROS_DISTRO}/setup.bash"
set -eu
CACHE="${HOME}/.gz/fuel/fuel.gazebosim.org"
# Model names may contain spaces ("Jersey Barrier"), so match up to < or ".
MODEL_URI='https?://fuel\.(gazebosim|ignitionrobotics)\.org/1\.0/[^/]+/models/[^/<"]+'

fetch() {
  local url="${1/fuel.ignitionrobotics.org/fuel.gazebosim.org}"
  local owner name dir
  owner=$(echo "$url" | cut -d/ -f5)
  name=$(echo "$url" | cut -d/ -f7)
  dir="${CACHE}/${owner,,}/models/${name,,}"
  for attempt in 1 2 3 4 5; do
    [ -d "$dir" ] && return 0
    gz fuel download -u "$url" >/dev/null 2>&1 || true
    sleep "$attempt"
  done
  [ -d "$dir" ] || { echo "Could not download ${url}" >&2; exit 1; }
}

# Models included by the worlds, then models that those models load in turn.
for pass in worlds nested; do
  if [ "$pass" = worlds ]; then
    search="/opt/ros/${ROS_DISTRO}/share/nav2_minimal_tb4_sim /opt/ros/${ROS_DISTRO}/share/nav2_minimal_tb3_sim"
  else
    search="${CACHE}"
  fi
  # shellcheck disable=SC2086
  while IFS= read -r url; do
    fetch "$url"
  done < <(grep -rhoiE "$MODEL_URI" $search | sed -E 's/[[:space:]]+$//' | sort -u)
done
echo "Fuel cache: $(find "${CACHE}" -mindepth 3 -maxdepth 3 -type d | wc -l) models"

#!/bin/bash
# Pre-workshop check: run this on your laptop (not inside the container) a few
# days before the workshop. It pulls the image, checks Docker, VS Code, the
# display and the GPU, and drives a robot once in the Nav2 loopback simulator.
#   ./scripts/check_setup.sh
# Override the image for testing: IMAGE=my-image:tag ./scripts/check_setup.sh
set -u
IMAGE="${IMAGE:-ghcr.io/pschnattinger/roscon_de_2027_navigation_workshop:latest}"
FAILS=0; WARNS=0
ok()   { echo "  [ OK ] $*"; }
warn() { echo "  [WARN] $*"; WARNS=$((WARNS + 1)); }
fail() { echo "  [FAIL] $*"; FAILS=$((FAILS + 1)); }

echo "== Host"
grep -q '^ID=ubuntu' /etc/os-release && ok "Ubuntu" || warn "not Ubuntu; only Ubuntu is supported"
if docker info >/dev/null 2>&1; then ok "Docker runs without sudo"
else fail "Docker missing or needs sudo (add yourself to the docker group)"; fi
if command -v code >/dev/null && code --list-extensions 2>/dev/null | grep -qi remote-containers
then ok "VS Code with Dev Containers"; else fail "VS Code or its Dev Containers extension is missing"; fi
[ -n "${DISPLAY:-}" ] && ok "DISPLAY=$DISPLAY" || fail "DISPLAY is not set; run this from your desktop session"
xhost +SI:localuser:"$(id -un)" >/dev/null 2>&1 || warn "xhost failed; GUI windows may not open"
[ "$(id -u)" = 1000 ] || warn "your user ID is $(id -u), not 1000: the display check below may fail (VS Code adapts this)"

echo "== GPU"
GPU_ARGS=()
if ls /dev/dri/renderD* >/dev/null 2>&1; then
  GPU_ARGS=(--device=/dev/dri)
  vendors=$(cat /sys/class/drm/renderD*/device/vendor 2>/dev/null | sort -u | tr '\n' ' ')
  case "$vendors" in
    *0x8086*|*0x1002*) ok "Intel/AMD GPU found: hardware rendering" ;;
    *0x10de*) warn "only an NVIDIA GPU: software rendering, Gazebo may be slow" ;;
    *) warn "unknown GPU ($vendors): software rendering likely" ;;
  esac
else
  warn "no /dev/dri: software rendering; remove --device=/dev/dri from devcontainer.json"
fi

echo "== Image (about 10 GB on first pull)"
if docker pull -q "$IMAGE" >/dev/null 2>&1 || docker image inspect "$IMAGE" >/dev/null 2>&1
then ok "$IMAGE"; else fail "cannot pull $IMAGE"; echo "Result: $FAILS failure(s)"; exit 1; fi

echo "== Inside the container (takes about 2 minutes)"
read -r -d '' INSIDE <<'EOF'
source /opt/ros/$ROS_DISTRO/setup.bash; source /root/nav2_ws/install/setup.bash
sudo chmod a+rw /dev/dri/renderD* 2>/dev/null
for r in /dev/dri/renderD*; do [ -e "$r" ] && { [ -r "$r" ] && [ -w "$r" ] && echo "GPU_ACCESS ok" || echo "GPU_ACCESS denied"; }; done
python3 -c "import ctypes; x=ctypes.CDLL('libX11.so.6'); x.XOpenDisplay.restype=ctypes.c_void_p; print('DISPLAY_OK' if x.XOpenDisplay(None) else 'DISPLAY_FAIL')"
ros2 launch nav2_bringup tb4_loopback_simulation_launch.py use_rviz:=False >/tmp/nav2.log 2>&1 &
sleep 15
ros2 topic pub -t 3 -w 0 /initialpose geometry_msgs/msg/PoseWithCovarianceStamped \
  '{header: {frame_id: map}, pose: {pose: {position: {x: 7.1, y: 7.6}, orientation: {w: 1.0}}}}' >/dev/null
sleep 30
timeout 90 ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 8.6, y: 8.1}, orientation: {w: 1.0}}}}' \
  | grep -q 'status: SUCCEEDED' && echo "NAV2_GOAL ok" || echo "NAV2_GOAL failed"
kill %1 2>/dev/null; sleep 3
EOF
OUT=$(docker run --rm --shm-size=1g "${GPU_ARGS[@]}" -e DISPLAY="${DISPLAY:-}" \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST -v /tmp/.X11-unix:/tmp/.X11-unix \
  --entrypoint bash "$IMAGE" -c "$INSIDE" 2>/dev/null)
grep -q "GPU_ACCESS denied" <<<"$OUT" && fail "GPU device not accessible in the container"
grep -q "GPU_ACCESS ok" <<<"$OUT" && ok "GPU device accessible in the container"
grep -q "DISPLAY_OK" <<<"$OUT" && ok "container can open windows on your display" \
  || fail "container cannot reach your display (xhost / DISPLAY)"
grep -q "NAV2_GOAL ok" <<<"$OUT" && ok "Nav2 drove the robot to a goal (loopback sim)" \
  || fail "Nav2 did not reach the test goal"

echo
if [ "$FAILS" -eq 0 ]; then echo "Result: ready for the workshop ($WARNS warning(s))"
else echo "Result: $FAILS failure(s), $WARNS warning(s). Please send this output to the organisers."; fi
exit $(( FAILS > 0 ))

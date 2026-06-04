#!/usr/bin/env bash
set -euo pipefail

ROS_DISTRO="${ROS_DISTRO:-jazzy}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DEB_DIR="${ROOT_DIR}/.local/debs"
OVERLAY_ROOT="${ROOT_DIR}/.local/ros-overlay"
OVERLAY_PREFIX="${OVERLAY_ROOT}/opt/ros/${ROS_DISTRO}"
SETUP_FILE="${OVERLAY_ROOT}/setup.bash"

if ! command -v apt-get >/dev/null 2>&1; then
  echo "apt-get not found; cannot bootstrap local loopback overlay"
  exit 1
fi

set +u
source "/opt/ros/${ROS_DISTRO}/setup.bash"
set -u
if ros2 pkg prefix nav2_loopback_sim >/dev/null 2>&1; then
  echo "nav2_loopback_sim already available from ROS installation"
  exit 0
fi

mkdir -p "${DEB_DIR}" "${OVERLAY_ROOT}"

download_and_extract() {
  local package_name="$1"

  (
    cd "${DEB_DIR}"
    apt-get download "${package_name}"
  )
  dpkg-deb -x "${DEB_DIR}/${package_name}"_*.deb "${OVERLAY_ROOT}"
}

download_and_extract "ros-${ROS_DISTRO}-nav2-loopback-sim"
download_and_extract "ros-${ROS_DISTRO}-tf-transformations"
download_and_extract "python3-transforms3d"

cat > "${SETUP_FILE}" <<EOF
#!/usr/bin/env bash
_nav2_pg_overlay="${OVERLAY_PREFIX}"
export AMENT_PREFIX_PATH="\${_nav2_pg_overlay}:\${AMENT_PREFIX_PATH:-}"
export CMAKE_PREFIX_PATH="\${_nav2_pg_overlay}:\${CMAKE_PREFIX_PATH:-}"
export PATH="\${_nav2_pg_overlay}/bin:\${PATH:-}"
export LD_LIBRARY_PATH="\${_nav2_pg_overlay}/lib:\${LD_LIBRARY_PATH:-}"
export PYTHONNOUSERSITE=1
export PYTHONPATH="\${_nav2_pg_overlay}/lib/python3.12/site-packages:${OVERLAY_ROOT}/usr/lib/python3/dist-packages:\${PYTHONPATH:-}"
EOF

mkdir -p "${OVERLAY_PREFIX}"
cat > "${OVERLAY_PREFIX}/local_setup.bash" <<EOF
#!/usr/bin/env bash
# Minimal marker for colcon prefix-path checks. Source ${SETUP_FILE} directly.
EOF

chmod +x "${SETUP_FILE}"
chmod +x "${OVERLAY_PREFIX}/local_setup.bash"
echo "Wrote local ROS overlay setup: ${SETUP_FILE}"

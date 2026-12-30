# Workshop Dev Container: Nav2 Lyrical with Gazebo Jetty and the loopback
# simulator (from nav2_docker), plus the Nav2 minimal TurtleBot simulations,
# slam_toolbox, foxglove_bridge for Lichtblick, and build tools.
ARG NAV2_IMAGE=ghcr.io/ros-navigation/nav2_docker:lyrical-1.5.4-standard
FROM ${NAV2_IMAGE}

ARG USERNAME=ubuntu
ENV DEBIAN_FRONTEND=noninteractive

# Workshop packages that the nav2_docker standard image skips or lacks.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-${ROS_DISTRO}-nav2-minimal-tb3-sim \
      ros-${ROS_DISTRO}-nav2-minimal-tb4-sim \
      ros-${ROS_DISTRO}-slam-toolbox \
      ros-${ROS_DISTRO}-foxglove-bridge \
      ros-${ROS_DISTRO}-teleop-twist-keyboard \
      ros-${ROS_DISTRO}-twist-stamper \
      ros-dev-tools \
      sudo bash-completion nano tmux less \
    && rm -rf /var/lib/apt/lists/*

# Lichtblick web build, served from the container by the workshop launch files
# (see launch/). Bump the version here to update Lichtblick for everyone.
ARG LICHTBLICK_VERSION=1.32.1
RUN mkdir -p /opt/lichtblick \
    && curl -fsSL "https://github.com/lichtblick-suite/lichtblick/releases/download/v${LICHTBLICK_VERSION}/lichtblick-web.tar.gz" \
       | tar xz -C /opt/lichtblick \
    && find /opt/lichtblick -name '*.map' -delete

# nav2_docker installs Nav2 into /root/nav2_ws; let the non-root user read it.
RUN chmod 755 /root

# The base image ships user ubuntu (UID 1000); give it passwordless sudo.
RUN (id -u ${USERNAME} >/dev/null 2>&1 || useradd -m -s /bin/bash -u 1000 ${USERNAME}) \
    && echo "${USERNAME} ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME} \
    && chmod 0440 /etc/sudoers.d/${USERNAME}

# Source ROS 2 and the Nav2 install in every interactive shell.
RUN printf 'source /opt/ros/%s/setup.bash\nsource /root/nav2_ws/install/setup.bash\n' \
      "${ROS_DISTRO}" >> /etc/bash.bashrc

USER ${USERNAME}

# Pre-fetch the Gazebo Fuel models the minimal sim worlds load at startup
# (~125 MB), so the simulation works without internet on the day.
RUN bash -c 'source /opt/ros/${ROS_DISTRO}/setup.bash \
    && for m in $(grep -rhoE "https://fuel[^<\" ]+" \
         /opt/ros/${ROS_DISTRO}/share/nav2_minimal_tb*_sim | sort -u); do \
         gz fuel download -u "$m" || exit 1; done'

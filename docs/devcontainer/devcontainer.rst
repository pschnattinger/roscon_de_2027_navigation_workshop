===================
Dev Container Setup
===================

*Programme slot: 00:15 – 00:35*

Everything in this workshop runs in one pre-built Dev Container, so every
participant starts from the same setup and no time is lost to installing
packages on the conference network.

Before the workshop
===================

You need a laptop with Ubuntu, Docker, and VS Code with the *Dev Containers*
extension. Then pull the image at home; it is about 10 GB:

.. code-block:: bash

   docker pull ghcr.io/pschnattinger/roscon_de_2027_navigation_workshop:latest
   git clone https://github.com/pschnattinger/roscon_de_2027_navigation_workshop.git

Then run the setup check from the cloned folder, on your laptop and not
inside the container. It takes about two minutes:

.. code-block:: bash

   cd roscon_de_2027_navigation_workshop
   ./scripts/check_setup.sh

It checks Docker, VS Code, your display and your GPU, and lets Nav2 drive a
robot once in the loopback simulator. It ends with
``Result: ready for the workshop`` or a list of what failed. Warnings, for
example software rendering on an NVIDIA-only laptop, still let you take part.
If something fails, please send the output to the organisers before the
workshop.

Open the cloned folder in VS Code and choose **Reopen in Container**.

What is inside
==============

The image builds on the official Nav2 image
``ghcr.io/ros-navigation/nav2_docker:lyrical-1.5.4-standard`` and adds:

* ROS 2 Lyrical with Nav2 1.5.4, RViz and Gazebo Jetty
* the Nav2 loopback simulator (``nav2_loopback_sim``)
* the Nav2 minimal TurtleBot 3 and 4 simulations
* ``slam_toolbox`` for mapping
* ``foxglove_bridge``, which the Lichtblick Suite connects to
* ``teleop_twist_keyboard`` and the usual build tools (``colcon``, ``rosdep``)

The two simulators
==================

**Gazebo (minimal TurtleBot simulation)** simulates physics and sensors. We use
it for mapping and for navigating on your own map.

**Loopback simulator** has no physics at all: it integrates the velocity
command into the robot pose and publishes TF and odometry. It runs on any
laptop, regardless of graphics performance, so we use it for MPPI tuning and
for testing your own controller plugin.

Check that it works
===================

Inside the container terminal, start Nav2 with the loopback simulator:

.. code-block:: bash

   ros2 launch nav2_bringup tb4_loopback_simulation_launch.py

The loopback simulator waits for an initial pose. Set one in RViz with
**2D Pose Estimate**, then send a goal with **Nav2 Goal**. The robot should
drive to it.

Then check Gazebo. The launch file starts Gazebo without its window by
default, so pass ``headless:=False``:

.. code-block:: bash

   ros2 launch nav2_bringup tb4_simulation_launch.py headless:=False

Set the initial pose where the robot stands in the depot, then send a goal as
before. The depot and its models are already in the image, so Gazebo starts
without internet access.

Container settings explained
============================

``ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST``
   About 20 participants share one Wi-Fi. This keeps your ROS 2 nodes visible
   only on your own laptop.

``xhost`` in ``initializeCommand``
   Lets the container, which runs with your user ID, open RViz and Gazebo
   windows on your desktop.

``--device=/dev/dri`` and ``postStartCommand``
   Give Gazebo and RViz access to your Intel or AMD GPU. Passing the GPU as a
   device, and opening up the container's own copy of the render device, is
   what makes hardware rendering work. A plain bind mount of ``/dev/dri`` is
   blocked by Docker and makes RViz flicker.

Troubleshooting
===============

Gazebo is slow or shows a black window
   Try software rendering with ``export LIBGL_ALWAYS_SOFTWARE=1`` before
   launching. If it is still too slow, use the loopback simulator; every
   exercise after mapping works with it.

The container does not start (``error gathering device information``)
   Your machine has no ``/dev/dri``, for example inside a virtual machine.
   Remove ``--device=/dev/dri`` from ``.devcontainer/devcontainer.json`` and
   use software rendering as described above.

Laptop with an NVIDIA GPU
   With the proprietary NVIDIA driver, the container cannot use the NVIDIA GPU
   and falls back to software rendering. If your laptop also has an Intel or
   AMD GPU, that one is used instead. Either way, use the loopback simulator if
   Gazebo is too slow.

RViz or Gazebo does not open (``could not connect to display``)
   Run ``xhost +SI:localuser:$(id -un)`` on the host and reopen the container.

Red ``Failed to retrieve parameters from node ...`` lines in Lichtblick's log
   foxglove_bridge asks every node for its parameters, and a few internal Nav2
   nodes (``bt_navigator_navigate_to_pose_rclcpp_node`` and similar) do not
   answer. The bridge then skips them. The messages are harmless.

What is new in Nav2 Lyrical
===========================

Most of you know Nav2 from Jazzy. Kilted and Lyrical came after it; these are
the changes you meet in this workshop. The full lists are in the official
migration guides `Jazzy to Kilted`_ and `Kilted to Lyrical`_.

.. _Jazzy to Kilted: https://docs.nav2.org/rolling/configuration_and_development/migration_guides/jazzy/Jazzy/
.. _Kilted to Lyrical: https://docs.nav2.org/rolling/configuration_and_development/migration_guides/kilted/Kilted/

Since Jazzy (new in Kilted):

* **TwistStamped on cmd_vel by default.** Velocity commands carry a header;
  that is why teleop needs ``stamped:=true`` (mapping chapter).
* **Loopback simulator.** Nav2 without physics, used from the MPPI chapter on.
  In Lyrical it was rewritten in C++.
* **MPPI rewritten with Eigen**, about 40 % faster, and it publishes its
  optimal trajectory, the blue line in Lichtblick.
* **Route server** for planning on a route graph, and keepout and speed zones
  in the default bringup.

New in Lyrical:

* **nav2_ros_common.** Nav2's own ``nav2::LifecycleNode``, publishers,
  subscriptions and parameter helpers such as ``declare_or_get_parameter``
  replace the ``rclcpp_lifecycle`` and ``nav2_util`` versions. Every plugin
  uses them (controller plugin chapter).
* **Path handling in the controller server.** A path handler plugin prunes the
  global path and transforms it before the controller sees it; controllers get
  the transformed plan in ``computeVelocityCommands`` and no longer do this
  themselves (controller plugin chapter).
* **MPPI per-critic cost visualisation.** Colour the candidate trajectories by
  one critic's cost with ``critic_index_to_visualize`` (MPPI chapter).
* **MPPI motion models as plugins**, for example
  ``mppi::DiffDriveMotionModel``, and an optimal trajectory validator plugin
  (MPPI chapter).
* **New goal checkers**: an axis goal checker and an adaptive tolerance goal
  checker next to the simple one.

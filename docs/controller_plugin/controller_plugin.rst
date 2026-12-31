==================================
Writing Your Own Controller Plugin
==================================

*Programme slot: 03:05 – 04:00*

MPPI is one controller plugin among several. In this chapter you write your
own: a carrot follower that steers towards a point a fixed distance ahead on
the path. You build it in the Dev Container, load it into the running stack
instead of MPPI and drive the same scenarios as in the MPPI chapter.

How Nav2 loads a controller
===========================

The controller server does not know any controller at compile time. It reads
the type name from its parameters and asks **pluginlib** for a class with that
name:

.. code-block:: yaml

   controller_server:
     ros__parameters:
       FollowPath:
         plugin: "workshop_controller::CarrotController"

Three pieces make a class loadable under that name:

* the class derives from the base class ``nav2_core::Controller``;
* ``PLUGINLIB_EXPORT_CLASS(workshop_controller::CarrotController,
  nav2_core::Controller)`` at the end of the ``.cpp`` registers it in the
  shared library;
* ``workshop_controller.xml`` maps the type name to the library, and
  ``pluginlib_export_plugin_description_file()`` in ``CMakeLists.txt``
  installs it where pluginlib looks.

Once loaded, the controller server calls the plugin 20 times per second with
the robot pose and the path, and publishes the velocity it returns on
``cmd_vel``. The goal checker decides when the goal is reached, the progress
checker aborts if the robot stops moving.

The controller interface in Lyrical
===================================

``nav2_core::Controller`` has these methods:

``configure(parent, name, tf, costmap_ros)``
   Called once. ``parent`` is a ``nav2::LifecycleNode::WeakPtr`` from
   ``nav2_ros_common``: lock it to get the controller server's node. ``name``
   is the plugin name (``FollowPath``); read your parameters below it with
   ``node->declare_or_get_parameter(name + ".lookahead_dist", 0.6)``.
``activate()`` / ``deactivate()`` / ``cleanup()``
   Follow the lifecycle of the controller server. Activate your publishers
   here.
``newPathReceived(raw_global_path)``
   Called when the planner sends a new path, in the map frame.
``computeVelocityCommands(pose, velocity, goal_checker, transformed_global_plan, global_goal)``
   Called every cycle. Returns the velocity command.
``setSpeedLimit(speed_limit, percentage)``
   Called by speed filter zones of the costmap.

What changed against older Nav2 releases:

* Nodes, publishers and parameters come from ``nav2_ros_common``
  (``nav2::LifecycleNode``, ``nav2::Publisher``, ``declare_or_get_parameter``)
  instead of ``rclcpp_lifecycle`` and ``nav2_util``.
* The controller server now prepares the path for you. A **path handler**
  plugin (``FeasiblePathHandler`` by default) cuts the global path to the part
  ahead of the robot (``prune_distance``, 2 m) and transforms it into the
  odometry frame. Your controller gets it as ``transformed_global_plan``,
  together with the robot ``pose`` in the same frame and the final
  ``global_goal``. Before, every controller transformed and pruned the path
  itself; that is why a minimal controller now fits in about 100 lines.

The package
===========

The plugin lives in ``controller_plugin/workshop_controller``:

.. code-block:: text

   controller_plugin/workshop_controller/
   ├── CMakeLists.txt             # builds src/ (or solution/ with -DUSE_SOLUTION=ON)
   ├── package.xml
   ├── workshop_controller.xml    # pluginlib: type name -> library
   ├── include/workshop_controller/carrot_controller.hpp
   ├── src/carrot_controller.cpp       # the exercise, with TODOs
   └── solution/carrot_controller.cpp  # the reference solution

The plugin description file:

.. literalinclude:: ../../controller_plugin/workshop_controller/workshop_controller.xml
   :language: xml

Build and load it
=================

Build the package in the Dev Container terminal, from the repository root, and
source the result in the same terminal:

.. code-block:: bash

   colcon build --base-paths controller_plugin
   source install/setup.bash

Then start the loopback simulator with your plugin as ``FollowPath``:

.. code-block:: bash

   ros2 launch launch/controller_plugin.launch.py map:=maps/my_map.yaml

This is the bringup from the MPPI chapter with ``config/carrot_controller.yaml``
merged over Nav2's defaults. If the launch stops with *workshop_controller not
found*, the terminal has not sourced ``install/setup.bash``.

The log shows the plugin being loaded:

.. code-block:: text

   [controller_server]: Created controller : FollowPath of type workshop_controller::CarrotController
   [controller_server]: Configured FollowPath (lookahead 0.60 m)

Send a goal in Lichtblick. The robot does not drive to it: the skeleton
returns zero velocity, and after 10 s the progress checker aborts with *Failed
to make progress*. The behaviour tree then tries its recoveries, so the robot
spins, waits and backs up, and it retries the goal for a few minutes. That is
Nav2 working as intended. Your plugin is loaded and called; stop the launch
with ``Ctrl+C`` and make it drive.

Make it drive
=============

Open ``controller_plugin/workshop_controller/src/carrot_controller.cpp`` and
fill in the four TODO blocks in ``computeVelocityCommands`` and
``setSpeedLimit``:

1. **Find the carrot.** Walk along ``transformed_global_plan`` and take the
   first pose that is at least ``lookahead_dist_`` from the robot. Near the
   goal no pose is that far: take the last one.
2. **Look at it from the robot.** Rotate the offset carrot − robot by −yaw
   (``tf2::getYaw(pose.pose.orientation)``) to get ``x`` ahead and ``y`` to
   the left. Publish it on ``carrot_pub_``.
3. **Drive the arc.** The circle through the robot and the carrot, tangent to
   the robot's heading, has the curvature κ = 2y / (x² + y²). Drive at
   ``speed_limit_`` with ω = v·κ and clamp ω to ``max_angular_vel_``. A carrot
   behind the robot (``x < 0``) means: turn on the spot first.
4. **Respect speed limits.** ``setSpeedLimit`` gets m/s or a percentage of
   ``max_linear_vel_``; 0 means no limit.

After every change, rebuild and restart the launch file: the controller
server loads the library once at startup.

.. code-block:: bash

   colcon build --base-paths controller_plugin
   ros2 launch launch/controller_plugin.launch.py map:=maps/my_map.yaml

In Lichtblick (layout ``lichtblick/mppi_layout.json``) the ``/carrot`` topic
shows the carrot ahead of the robot. On Nav2's warehouse map, the scenario script
from the MPPI chapter drives your controller as launched:

.. code-block:: bash

   python3 scripts/mppi_scenarios.py --keep-config

.. figure:: ../assets/controller_plugin/carrot_uturn.png
   :width: 80%

   The reference solution on the U-turn scenario. Each blue dot is the robot,
   the orange dot at the end of its dashed line is the carrot it steers to.

The reference solution passes all five scenarios at 0.3 m/s and stays within
0.3 m of the path. To try it, or to compare with yours:

.. code-block:: bash

   colcon build --base-paths controller_plugin --cmake-args -DUSE_SOLUTION=ON

CMake remembers the option: build with ``-DUSE_SOLUTION=OFF`` to go back to
your own code. The solution adds one thing the TODOs leave out: once the robot
is within the goal checker's position tolerance, it turns on the spot to the
goal heading, using ``goal_checker->getTolerances()`` and ``global_goal``.

Going further
=============

* **Live parameters.** The Parameters panel lists
  ``FollowPath.lookahead_dist``, but changing it has no effect: the plugin
  reads it once in ``configure()``. Register a callback with
  ``node->add_on_set_parameters_callback()`` and update the members there.
  How does a short or long look-ahead change the U-turn?
* **Slow down near obstacles.** The carrot is in the costmap's frame, so
  ``costmap_ros_->getCostmap()`` can tell you the cost there
  (``worldToMap()``, then ``getCost()``). Scale the speed down as the cost
  rises.
* **Slow down in curves.** Reduce ``v`` when ``|κ|`` is large, the way the
  Regulated Pure Pursuit controller does, and compare the scenario times.
* **Compare with MPPI.** Run the same scenarios with ``mppi.launch.py``. Where
  is the carrot follower worse, and which critic would fix that?

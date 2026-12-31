==================================
Writing Your Own Controller Plugin
==================================

*Programme slot: 02:55 – 04:00*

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

Send a goal in Lichtblick. The robot does not move: the skeleton returns zero
velocity, and after 10 s the progress checker aborts with *Failed to make
progress*. Your plugin is loaded and called; now make it drive.

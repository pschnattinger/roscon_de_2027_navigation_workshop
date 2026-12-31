==================
Nav2 in a Nutshell
==================

*Programme slot: 00:00 – 00:15*

Nav2 takes a goal pose and turns it into velocity commands that get the robot
there without hitting anything. It is not one program but a set of servers,
each doing one job, held together by a behaviour tree.

From goal to velocity
=====================

.. code-block:: text

   goal ──▶ bt_navigator ──▶ planner_server ──path──▶ controller_server
            (behaviour tree)  (global plan)            (follows the path)
                 │                                          │ cmd_vel_nav
                 └──▶ behavior_server                       ▼
                      (spin, back up, wait)          velocity_smoother
                                                            │ cmd_vel_smoothed
                                                            ▼
                                                     collision_monitor ──▶ cmd_vel

``bt_navigator``
   Receives the ``NavigateToPose`` goal and runs a behaviour tree. The default
   tree replans once per second, follows the path, and on failure clears the
   costmaps and tries recoveries.
``planner_server``
   Computes a path from the robot to the goal on the global costmap. Default:
   NavFn.
``controller_server``
   Follows the path 20 times per second and computes the velocity. Default in
   Lyrical: MPPI. A goal checker decides when the goal is reached, a progress
   checker aborts when the robot is stuck.
``behavior_server``
   Recovery behaviours the tree can call: spin, back up, drive on heading,
   wait.
``velocity_smoother`` and ``collision_monitor``
   Limit acceleration, then stop or slow the robot if something is too close,
   independent of the costmaps.
``map_server`` and ``amcl``
   Load the map and localise the robot on it. During mapping, ``slam_toolbox``
   takes over both jobs.

All servers are lifecycle nodes: ``lifecycle_manager`` configures and
activates them in order, so the stack starts up and shuts down predictably.

Costmaps
========

Planner and controller do not look at the map directly but at **costmaps**:
grids where each cell holds a cost from free to lethal.

* The **global costmap** lives in the ``map`` frame and covers the whole map:
  a static layer from the map, an obstacle layer from the laser and an
  inflation layer around both.
* The **local costmap** lives in the ``odom`` frame, is a few metres wide and
  moves with the robot. It reacts to obstacles the map does not know.

The inflation layer is why the robot keeps a distance from walls: costs fall
off from the obstacle outwards, and the planner and the controller's critics
avoid high costs.

Plugins everywhere
==================

Almost every box above loads its algorithm as a **plugin**, chosen by name in
the parameters. Each plugin implements a base class from ``nav2_core`` or
``nav2_costmap_2d``:

.. list-table::
   :header-rows: 1

   * - Base class
     - Default plugin
     - In this workshop
   * - ``nav2_core::GlobalPlanner``
     - ``nav2_navfn_planner::NavfnPlanner``
     - navigation chapter
   * - ``nav2_core::Controller``
     - ``nav2_mppi_controller::MPPIController``
     - MPPI chapter, your own plugin
   * - ``nav2_core::PathHandler``
     - ``nav2_controller::FeasiblePathHandler``
     - your own plugin
   * - ``nav2_core::GoalChecker``
     - ``nav2_controller::SimpleGoalChecker``
     -
   * - ``nav2_core::ProgressChecker``
     - ``nav2_controller::SimpleProgressChecker``
     -
   * - ``nav2_core::Behavior``
     - ``nav2_behaviors::Spin``, ``BackUp`` …
     -
   * - ``nav2_core::Smoother``
     - ``nav2_smoother::SimpleSmoother``
     -
   * - ``nav2_costmap_2d::Layer``
     - ``StaticLayer``, ``ObstacleLayer``, ``InflationLayer`` …
     -

Behaviour tree nodes are plugins too, and MPPI's critics and motion models are
plugins inside the controller plugin. You meet them in the MPPI chapter; in the
last chapter you write a ``nav2_core::Controller`` yourself.

In this workshop
================

The servers and their parameters are the same in every chapter; only the
simulator and the localisation change:

* **Mapping:** Gazebo, ``slam_toolbox`` instead of ``map_server`` and ``amcl``.
* **Navigation:** Gazebo, your map with ``map_server`` and ``amcl``.
* **MPPI and your own plugin:** the loopback simulator on your map. It has no
  physics and sets the robot's pose itself, so ``amcl`` is not needed.

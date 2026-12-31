====================
Nav2 on Your Own Map
====================

*Programme slot: 01:10 – 01:50*

Now the robot navigates on the map you saved in the mapping chapter. Nav2
localises it with AMCL, plans a path and follows it with the MPPI controller.

Start navigation
================

Stop the mapping launch with ``Ctrl+C``, then start Nav2 with your map:

.. code-block:: bash

   ros2 launch launch/navigation.launch.py map:=maps/my_map.yaml

``map:=`` defaults to ``maps/my_map.yaml``. If you mapped the depot, add
``world:=depot``: the world has to match the map. ``headless:=True`` and
``use_rviz:=False`` work as before.

This starts Gazebo, Nav2 with AMCL on your map, RViz and Lichtblick. Open
Lichtblick as in the mapping chapter once the terminal shows
``foxglove_bridge warmed up``.

Localisation
============

A map from the mapping chapter starts where the robot spawns. The robot spawns
at the same place again, so it stands at the map origin, and AMCL sets that
pose by itself (``config/nav2_workshop.yaml``). You do not need to set an
initial pose.

If the robot is somewhere else, for example after you moved it in Gazebo, set
its pose with **2D Pose Estimate** in RViz, or in the Lichtblick 3D panel with
the publish tool set to **Pose estimate**.

Send goals
==========

* **Lichtblick:** click the publish tool in the 3D panel, choose **Pose**, then
  click and drag on the map. That publishes a goal on ``/goal_pose``.
* **RViz:** use **Nav2 Goal**.

Watch what happens:

* The **global plan** (``/plan``, green) comes from the NavFn planner on the
  global costmap: your map plus obstacles the laser sees, inflated by the
  robot's radius.
* The **local costmap** around the robot shows what the controller avoids right
  now.
* The **MPPI controller** follows the plan at 20 Hz. Its candidate
  trajectories are the topic of the next chapter.

.. figure:: ../assets/navigation/lichtblick_navigation.jpg
   :alt: Navigating on your own warehouse map in Lichtblick
   :width: 800px
   :align: center

   Navigating on the map from the mapping chapter: the laser scan lines up with
   the mapped aisle walls, and the robot follows the global plan (green) to the
   goal.

Exercises
=========

#. Send a goal to the far end of an aisle, then one around a corner. Compare
   the planned path with the path the robot actually drives.
#. Send a goal into a part of the warehouse you did not map. NavFn plans
   through unknown space (``allow_unknown: true``); see what happens when the
   robot gets there. Outside the map AMCL has nothing to match the scan
   against and can lose the robot; see *Goals fail after leaving the map*
   below.
#. In Gazebo, add a box in the robot's path (the shape tools at the top left)
   while it drives. Watch the costmaps pick it up and the plan change.

Troubleshooting
===============

``Map .../maps/my_map.yaml not found``
   Save a map first, as described at the end of the mapping chapter, or pass
   the right file with ``map:=``.

The laser scan does not line up with the map
   The robot is localised in the wrong place. Set its pose as described above.

Goals fail after leaving the map
   Once the robot has driven into unmapped space, AMCL may place it somewhere
   wrong, and every new goal fails to plan. Clearing the costmaps does not
   help. Check where the laser scan lies: if it does not match the map, set
   the robot's real pose with **2D Pose Estimate** or Lichtblick's **Pose
   estimate**. If you cannot tell where it is, restart
   ``navigation.launch.py``: the robot respawns at the map origin.

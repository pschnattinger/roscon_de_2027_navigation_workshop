=================================
Mapping in the Minimal Simulation
=================================

*Programme slot: 00:35 – 01:10*

You drive the simulated TurtleBot 4 through a warehouse while ``slam_toolbox``
builds a map, and watch it grow live in the Lichtblick Suite. The map you save
here is the one you navigate on for the rest of the workshop.

Start mapping
=============

In a terminal inside the Dev Container:

.. code-block:: bash

   ros2 launch launch/mapping.launch.py

This starts Gazebo with the warehouse world, Nav2 with ``slam_toolbox``
instead of AMCL, RViz, and Lichtblick. No initial pose is needed: SLAM starts
the map where the robot stands.

Options:

* ``world:=depot`` maps the smaller depot (30 × 15 m) instead of the warehouse
  (30 × 50 m with long aisles of shelves).
* ``headless:=True`` hides the Gazebo window, ``use_rviz:=False`` skips RViz on
  a slow laptop.

``slam_toolbox`` runs with two workshop settings from
``config/slam_workshop.yaml``: the laser range is limited to 8 m, because the
simulated lidar's rays are too far apart beyond that and leave the map
speckled, and the map is redrawn every second instead of every five, so you see
it grow while you drive. Try changing them and compare the maps.

.. figure:: ../assets/mapping/gazebo_warehouse.jpg
   :alt: The warehouse world in Gazebo
   :width: 800px
   :align: center

   The warehouse world in Gazebo: long aisles of shelves to map.

Open Lichtblick
===============

Lichtblick runs inside the container. Open this link in your browser; it
connects to the robot directly:

http://localhost:8090/?ds=foxglove-websocket&ds.url=ws://localhost:8765

Then load the workshop layout: **Layouts → Import from file** and pick
``lichtblick/workshop_layout.json`` from this repository. It shows the map,
laser scan, costmaps, planned path, robot and the ``slam_toolbox`` pose graph,
plus a Teleop and a log panel. The map is drawn slightly transparent on
purpose: lines that lie on the ground, such as the pose graph edges, would
otherwise be hidden underneath it.

.. note::

   Open Lichtblick once the terminal shows
   ``foxglove_bridge warmed up``, about half a minute after the start. The very
   first connection to a freshly started bridge misses the robot's fixed
   transforms, so the launch file makes that connection for you. If the laser
   scan or the robot is still missing (``Missing transform`` in the 3D panel),
   reload the page.

Drive and build the map
=======================

Drive with the arrow buttons of the **Teleop** panel in Lichtblick, or with the
keyboard in a second terminal:

.. code-block:: bash

   ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true

``stamped:=true`` matters: Nav2 Lyrical expects ``geometry_msgs/TwistStamped``
on ``/cmd_vel``. The Teleop panel can only send plain ``Twist`` and never sends
a stop, so ``launch/teleop_relay.py`` converts its commands and stops the robot
half a second after you let go of a button.

Tips for a good map:

* Drive slowly and turn gently; fast turns smear the scan.
* Return to places you have already mapped. These loop closures let
  ``slam_toolbox`` correct the drift.
* Watch the pose graph in the Lichtblick 3D panel
  (``/slam_toolbox/graph_visualization``): each node is a scan ``slam_toolbox``
  kept, and the edges between them are the constraints it optimises. A new edge
  between distant nodes is a loop closure. The graph updates every few seconds.
* Nav2 is already running, so you can also send a goal into explored space with
  the pose tool in the Lichtblick 3D panel.

.. figure:: ../assets/mapping/lichtblick_mapping.jpg
   :alt: Mapping a warehouse aisle in Lichtblick
   :width: 800px
   :align: center

   Mapping a warehouse aisle in Lichtblick: the map with laser scan and robot,
   the pose graph with its nodes and edges, and the Teleop panel on the right.

Save the map
============

When the warehouse looks complete, save the map from a second terminal:

.. code-block:: bash

   ros2 run nav2_map_server map_saver_cli -f maps/my_map \
     --ros-args -p map_subscribe_transient_local:=true

This writes ``maps/my_map.yaml`` and ``maps/my_map.pgm``. The repository folder
is shared with your laptop, so the map stays there after the container stops.
You use it in the next chapter.

Lichtblick outside the workshop
===============================

The workshop serves the Lichtblick web build from the container, so you do not
need to install anything. To use Lichtblick later with your own robots, install
the desktop app from the `Lichtblick releases
<https://github.com/lichtblick-suite/lichtblick/releases>`_ (``.deb`` for
Ubuntu, also Windows and macOS) and connect with **Open connection → Foxglove
WebSocket** to your robot's ``foxglove_bridge``. The `Lichtblick documentation
<https://lichtblick-suite.github.io/docs/>`_ covers the panels in detail.

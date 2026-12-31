==============
How MPPI Works
==============

*Programme slot: 01:50 – 02:55*

MPPI (Model Predictive Path Integral) is the default controller in Nav2
Lyrical. Instead of computing one optimal command, it tries thousands of
possible futures every cycle, scores them, and blends the good ones. This
chapter first walks through that loop, then lets you tune it while you watch
the candidate trajectories in Lichtblick.

Start the loopback simulator
============================

Gazebo is not needed here. The loopback simulator has no physics: it
integrates the velocity command into the robot pose, so it runs on any laptop
and the robot moves exactly as commanded. Start it on your own map:

.. code-block:: bash

   ros2 launch launch/mppi.launch.py map:=maps/my_map.yaml

The launch file places the robot at the map origin, where it started when you
built the map, and starts Lichtblick and RViz (``use_rviz:=False`` skips RViz).
The MPPI parameters come from ``config/mppi_diff_drive.yaml``. Keep that file
open: its comments follow the same four steps as this section.

One MPPI cycle
==============

The controller runs this loop 20 times per second.

1. Sample
---------

MPPI keeps the best control sequence from the last cycle: a velocity command
for each of the next ``time_steps`` steps. It shifts that sequence by one step
and adds Gaussian noise to it ``batch_size`` times, giving 2000 slightly
different candidate sequences. ``vx_std`` and ``wz_std`` set how much the
candidates spread around the previous plan: more noise explores more, but the
result gets jittery.

2. Roll out
-----------

Each candidate is pushed through the **motion model** for
``time_steps`` × ``model_dt`` = 56 × 0.05 s = 2.8 s. The motion model decides
which trajectories are possible at all: the differential-drive model cannot
move sideways, the omnidirectional model can. Velocity and acceleration limits
(``vx_max``, ``wz_max``, ``ax_max`` …) are applied here, so every rollout is a
trajectory the robot could really drive.

3. Score
--------

Every **critic** looks at every trajectory and adds a cost:
``cost_weight`` × (critic's own measure) ^ ``cost_power``. The default critics:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Critic
     - Penalises
   * - ConstraintCritic
     - leaving the velocity and acceleration limits
   * - CostCritic
     - driving close to obstacles in the local costmap, collisions most of all
   * - GoalCritic / GoalAngleCritic
     - distance to the goal position and orientation, once the goal is near
   * - PathAlignCritic / PathFollowCritic / PathAngleCritic
     - leaving the global path, not making progress along it, not facing along it
   * - PreferForwardCritic
     - driving backwards

The weights decide which critic wins when they disagree. Tuning MPPI mostly
means tuning these weights.

4. Update
---------

The costs turn into weights with a softmax: a trajectory with cost *S* gets the
weight exp(−*S* / ``temperature``). The new control sequence is the weighted
average of all candidates. A low ``temperature`` follows the few best
trajectories closely; a high one averages over many and drives more smoothly
but less precisely. ``gamma`` adds a term that keeps the new sequence close to
the previous one.

The first command of the new sequence goes to the robot. Before that, the
**trajectory validator** (new in Lyrical) checks the optimal trajectory for
collisions. The rest of the sequence is kept as the starting point for the
next cycle, which is what makes MPPI fast enough for 20 Hz.

.. note::

   Changes since Nav2 Jazzy: MPPI was rewritten on Eigen and runs 40–50 %
   faster, motion models are plugins (``motion_model: "diff_drive"`` plus
   ``plugin: "mppi::DiffDriveMotionModel"``; old Jazzy configs with
   ``motion_model: DiffDrive`` no longer load), and the candidate trajectories
   can be coloured by a single critic's cost.

See the candidates
==================

Import ``lichtblick/mppi_layout.json`` in Lichtblick (**Layouts → Import from
file**). It follows the robot from close up and shows, besides the map, scan
and global plan:

* the **candidate trajectories**: every 25th of the 2000 rollouts, coloured
  from green (cheap) through yellow to red (expensive), collisions in magenta;
* the **optimal trajectory** in blue: what MPPI will actually drive.

Send a goal and watch the fan of candidates swing towards the plan.

.. figure:: ../assets/mppi/candidates_total_cost.jpg
   :alt: MPPI candidate trajectories coloured by total cost
   :width: 600px
   :align: center

   Candidate trajectories coloured by their total cost, with the optimal
   trajectory in blue and the global plan in green.

Colour by a single critic
-------------------------

``critic_index_to_visualize`` chooses what the colours show: ``0`` is the
total cost, ``1`` to ``8`` a single critic in the order of the ``critics``
list in the config. You can change it while the robot drives:

.. code-block:: bash

   ros2 param set /controller_server FollowPath.critic_index_to_visualize 2

.. figure:: ../assets/mppi/candidates_cost_critic.jpg
   :alt: MPPI candidate trajectories coloured by the CostCritic
   :width: 600px
   :align: center

   The same situation coloured by the CostCritic (index 2) alone: in the open
   aisle no candidate comes near an obstacle, so this critic is quiet.

Which critic dominates?
-----------------------

With ``visualize: true``, MPPI also publishes how much each critic added:

.. code-block:: bash

   ros2 topic echo /controller_server/critics_stats

``costs_sum`` lists the summed cost per critic, in the same order. Driving
along an open aisle, PathFollowCritic and PathAlignCritic dominate and the
CostCritic adds nothing; near shelves that changes.

Exercises
=========

Most MPPI parameters can be changed while Nav2 runs, so you can send a goal,
change one value and send the next goal:

.. code-block:: bash

   ros2 param set /controller_server FollowPath.temperature 0.05

Only ``motion_model``, the ``critics`` list and ``controller_frequency`` need
a restart; Nav2 rejects them with ``Rejected change to static parameter``.
Changed values are lost when you restart, so write the ones you like into
``config/mppi_diff_drive.yaml``.

#. **Critics in action.** Watch ``critics_stats`` while the robot drives along
   an aisle, then send a goal that passes close to a shelf. Which critic takes
   over? Colour the candidates by that critic.
#. **Obstacle weight.** Set ``FollowPath.CostCritic.cost_weight`` to ``0.5``,
   then to ``10.0``. How close does the robot pass the shelves? What does a
   too high weight do in a narrow aisle?
#. **Temperature.** Try ``FollowPath.temperature`` at ``0.05`` and ``1.0``.
   Which one drives smoother, which one follows the plan more precisely?
#. **Fewer samples.** Lower ``FollowPath.batch_size`` from ``2000`` to ``200``.
   What happens to the fan, and to the driving?
#. **Shorter horizon.** Set ``FollowPath.time_steps`` to ``15`` (0.75 s look
   ahead) and send a goal around a corner.

Omnidirectional base
====================

``config/mppi_omni.yaml`` uses the omnidirectional motion model: rollouts can
move sideways, so the sampling gets noise and limits on ``vy`` too, and Nav2's
velocity smoother is opened up for sideways motion. Restart with it:

.. code-block:: bash

   ros2 launch launch/mppi.launch.py mppi_config:=config/mppi_omni.yaml

Send the same goal as before, a little to the side of the robot. The
differential-drive config has to turn towards it; the omni config drives there
diagonally and barely turns.

Two critics only make sense on such a base:

* **OmniConstraintCritic** replaces the ConstraintCritic and keeps the
  combined forward and sideways velocity inside the velocity ellipse.
* **MecanumCritic** is stricter: mecanum wheels share their speed between
  forward, sideways and turning, so ``|vx|/vx_max + |vy|/vy_max + |wz|/wz_max``
  has to stay within 1. Swap it in for the OmniConstraintCritic in the
  ``critics`` list and restart.

#. Disable the PathAngleCritic (``FollowPath.PathAngleCritic.enabled false``).
   The robot no longer turns along the path: watch it strafe.
#. Switch to the MecanumCritic and compare how fast the robot drives diagonally.

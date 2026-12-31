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

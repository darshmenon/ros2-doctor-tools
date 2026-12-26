# ROS 2 Doctor Tools

One index for my ROS 2 tools: find out why a robot is not working, inject faults, and measure how it performs. Each tool lives in its own repository.

## Diagnosis

| Tool | What it does |
|---|---|
| [nav2_doctor](https://github.com/darshmenon/nav2_doctor) | Why isn't my robot moving? Read-only Nav2 debugger: frozen TF, dead odom or scan, inactive lifecycle servers, zero cmd_vel, stuck goals |
| [armdoc](https://github.com/darshmenon/armdoc) | Why isn't my arm moving? Read-only checks for ros2_control and MoveIt 2: inactive controllers, silent joint_states, joint limits, stalled trajectories |
| [slam_doctor](https://github.com/darshmenon/slam_doctor) | SLAM health monitor: map stalls, lost tracking, odometry drift, missing loop closures, feature-poor views |
| [percept_doctor](https://github.com/darshmenon/percept_doctor) | Why can't my robot see? Camera, depth and point cloud health: frozen streams, dark images, invalid depth, empty clouds, missing camera_info |
| [ros2_doctor_mcp](https://github.com/darshmenon/ros2_doctor_mcp) | Read-only MCP server that runs the Nav2, arm, MoveIt, SLAM and camera diagnosis from an MCP client |

## Fault injection

| Tool | What it does |
|---|---|
| [armchaos](https://github.com/darshmenon/armchaos) | Fault injection for ros2_control arms: freeze, lag, NaN, spoofed limits, deactivated controllers |
| [nav2_fault_inject](https://github.com/darshmenon/nav2_fault_inject) | Freezes nodes of a running Nav2 stack to see whether it notices and recovers |

## Evaluation and analysis

| Tool | What it does |
|---|---|
| [nav_explore_eval](https://github.com/darshmenon/nav_explore_eval) | Scores exploration runs: map coverage, wall recall and precision against ground truth, time to coverage |
| [trajlens](https://github.com/darshmenon/trajlens) | Offline arm trajectory analysis from CSV, JSON or rosbag2: jerk spikes, limit violations, slow profiles |
| [reachlens](https://github.com/darshmenon/reachlens) | Offline reachability, IK success and manipulability maps for robot arms in MuJoCo |
| [forcetrace](https://github.com/darshmenon/forcetrace) | Contact force analysis for insertion and press runs: peak and steady force, time in contact |
| [ctrlbench](https://github.com/darshmenon/ctrlbench) | Measured C++ vs Python benchmarks for arm control |

## Sensor fusion

| Tool | What it does |
|---|---|
| [lio-vio-fusion-tools](https://github.com/darshmenon/lio-vio-fusion-tools) | LIO/VIO helpers: bag to TUM, evo scoring, IMU time offset, robot_localization EKF |

## One-screen overview

`doctor_overview.py` shows your ROS distro, middleware and domain ID, counts live nodes, topics and services, runs whichever doctors apply to what is running, and merges their findings into one ranked list of probable causes. It is read-only and needs a sourced ROS 2 and the doctors you want checked, either on your `PATH` or checked out next to this repo (`--siblings DIR` to look elsewhere, `--siblings ''` to use `PATH` only).

```bash
source /opt/ros/<distro>/setup.bash
python3 doctor_overview.py              # add --ns robot1, --seconds 20, --json or --no-health
```

Output against armdoc's fake arm (nav2_doctor installed, nothing for it to check), recorded before the ranked list was added:

```
ROS 2 humble | rmw default | domain 97
nodes 1 | topics 4 | services 7

nav2_doctor      SKIPPED        not running: needs a Nav2 controller_server
armdoc           OK             no errors or warnings
slam_doctor      NOT_INSTALLED  pip install or build slam_doctor
percept_doctor   NOT_INSTALLED  pip install or build percept_doctor
```

### Ranked causes

Errors come before warnings, then upstream findings (a dead scan, TF or joint_states) before component state (an inactive controller) before symptoms (zero `cmd_vel`, a stalled map, log lines), then codes that more than one doctor reports. The order is a rule of thumb over finding codes, not a proof. `--json` carries the same list under `causes`, with every merged message.

The example below is **synthetic**: the graph and every finding are made up in `test_doctor_overview.py` to show the format. It is not output from a robot or a simulator.

```
ROS 2 humble | rmw default | domain 0
nodes 1 | topics 4 | services 0

nav2_doctor      ERROR          NO_CMD_VEL, SCAN_STALE
armdoc           ERROR          CTRL_INACTIVE
slam_doctor      ERROR          MAP_STALL, SCAN_STALE
percept_doctor   FAILED         no report: synthetic failure

Probable causes, most likely first:
 1. ERROR SCAN_STALE [nav2_doctor, slam_doctor] laser scan silent for 6.2s (+1 more)
 2. ERROR CTRL_INACTIVE [armdoc] arm_controller is inactive
 3. ERROR MAP_STALL [slam_doctor] no new free cells for 30s while the robot moves
 4. ERROR NO_CMD_VEL [nav2_doctor] goal active but nothing publishes cmd_vel - controller not producing output
Not checked: percept_doctor
```

`--diagnostics` also publishes each doctor's result once on `/diagnostics` (one status per doctor that ran: OK, WARN, ERROR, or STALE when it gave no report), so standard diagnostics viewers can show it. The level mapping is unit-tested; the publishing itself has not been run on a live ROS graph.

Exit code: 0 no errors, 1 a doctor reported an error, 2 ROS not sourced, 3 a check could not be done. It covers nav2_doctor, armdoc, slam_doctor and percept_doctor, and has been tested on Humble with fake data only. It is not related to `ros2 doctor`, which checks the ROS installation.

## ROS 2 versions in CI

| Tool | CI builds and tests on |
|---|---|
| nav2_doctor, slam_doctor, percept_doctor, nav2_fault_inject | Humble, Jazzy, Lyrical |
| nav_explore_eval | Humble, Jazzy, Kilted, Lyrical |
| armdoc, armchaos | Python: Humble, Lyrical. C++: Humble, Jazzy, Lyrical |

CI runs on fake data, not a robot. These are also on PyPI; source ROS 2 first, then `pip install nav2_doctor armdoc armchaos slam-doctor nav2_fault_inject nav_explore_eval ros2-doctor-mcp`.

## Get all of them

Needs [vcstool](https://github.com/dirk-thomas/vcstool).

```bash
git clone https://github.com/darshmenon/ros2-doctor-tools.git
mkdir -p ros2_tools_ws/src
vcs import ros2_tools_ws/src < ros2-doctor-tools/tools.repos
```

Requirements differ between tools, so follow each repository's README to install and run it.

## Related tools by others

These cover neighbouring ground and are not part of this set: `nav2_ready`-style readiness CLIs that check TF, odometry, sensors and lifecycle before starting Nav2; the ROS `diagnostics` stack (REP 107) with `diagnostic_updater` for publishing node health; and health-monitoring components that split checks into graph, hardware, resources and autonomy logic. The tools here are read-only checkers that explain a specific stuck robot, and are meant to be used next to those.

## Tested on

- 2026-12-18: `python3 -m pytest test_doctor_overview.py` on Python 3.10.12 with ROS 2 Humble sourced: 8 passed. Unit tests only, no robot or simulator.

## Works well with

| Repo | How |
|---|---|
| [ros2_doctor_mcp](https://github.com/darshmenon/ros2_doctor_mcp) | use them through an AI assistant |
| [ros2-doctor-bench](https://github.com/darshmenon/ros2-doctor-bench) | benchmarks them |

More robotics tools and stacks: [github.com/darshmenon](https://github.com/darshmenon?tab=repositories). If this helps you, a star on the repos you use is appreciated.

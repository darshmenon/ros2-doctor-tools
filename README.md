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

## Get all of them

Needs [vcstool](https://github.com/dirk-thomas/vcstool).

```bash
git clone https://github.com/darshmenon/ros2-doctor-tools.git
mkdir -p ros2_tools_ws/src
vcs import ros2_tools_ws/src < ros2-doctor-tools/tools.repos
```

Requirements differ between tools, so follow each repository's README to install and run it.

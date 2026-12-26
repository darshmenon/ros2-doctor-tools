# Four injected faults on fake publishers (2026-12-26)

Synthetic only: each fault was published by a small fake ROS 2 node, not by a simulator or a robot.
One run per case, on ROS 2 Humble, 14 s of watching. It shows that each check fires on its fault and
stays quiet on the matching healthy run. It says nothing about how often it would miss or false-alarm
on a real system.

| Fault | Doctor | Healthy run | Fault run |
|---|---|---|---|
| Image pixels frozen while stamps advance | percept_doctor | no findings | `IMAGE_FROZEN` (error) |
| Depth image with no valid pixels | percept_doctor | no findings (colour camera) | `DEPTH_DEAD`, `IMAGE_FROZEN` |
| 0.02 rad jitter on joint positions of a still arm | armdoc | no findings | `NOISY_JOINTS` (warn) |
| Map free cells fall from 2000 to 200 | slam_doctor | no findings | `MAP_RESET` (error) |

Notes:
- With 90% invalid depth instead of 100%, percept_doctor reported `DEPTH_POOR` (warn), as its threshold intends.
- `IMAGE_FROZEN` in the depth run follows from the input: an all-zero frame never changes.
- The healthy control for depth was a colour image, so a healthy depth stream was not checked.

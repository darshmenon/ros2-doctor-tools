# Innovation ideas, 2026-12-24

Scope: ideas that build on ros2-doctor-tools, armchaos, armdoc, nav2_doctor, nav2_fault_inject, slam_doctor, slam_score, run_hygiene, ros2-doctor-bench, ros2_doctor_mcp, rosnav, pickplace-rl-mobile, sim-parity-check and ctrlbench.

Method: each seed idea got 1-2 generic web searches (standard mode, no project details). Search coverage is shallow, so "nothing found" means "not found in two searches", not "does not exist". Check once more before announcing anything as first.

Standing caveat from the READMEs: the bench scenarios and expected findings are written by the tools' author, and all inputs are synthetic. Every idea below must keep that label until real-robot or third-party data exists.

## Ranking

| Rank | Idea | Verdict |
|---|---|---|
| 1 | Detector blind-spot map (seed 3, reshaped) | keep, cheapest, feeds the rest |
| 2 | Agent-debugging benchmark on seeded faults (seed 4) | keep, most novel |
| 3 | Root-cause incident timeline, scored against injected truth (seed 1, reshaped) | keep, but a rival exists |
| 4 | Pre-registered robot eval gate for PRs (seed 2, reshaped) | keep as a thin combination, stats are not new |
| 5 | Sim-parity release gate (seed 5) | keep, conditional on repeated runs |
| 6 | Calibrated finding confidence (own) | keep |
| 7 | Doctors on public rosbags, false-alarm budget (own) | keep |
| 8 | Combination fuzzing of faults (own) | keep, unsearched |
| - | Residual policy on the controller (seed 6) | drop as stated, see end |

---

## 1. Detector blind-spot map

**Pitch:** one public matrix of fault scenario (armchaos and nav2_fault_inject faults) by detector (armdoc, nav2_doctor, slam_doctor, percept_doctor), with detection rate, time-to-detect and a column of faults that NO doctor flags.

**Exists already:**
- [ros2_fault_injection](https://discourse.openrobotics.org/t/ros2-fault-injection-c-fault-injection-framework-for-ros-2-topics-services-and-assertions/57998) injects faults into odom, scan, joint state and IMU. Its own thread only suggests comparing injection logs with alerts; no published results.
- [ROS-RVFT tool directory](https://ros-rvft.github.io/tools) lists fuzzers and injectors (RoboFuzz, R2D2, CARE and others), not detector coverage.
- [Detection Latencies of Anomaly Detectors](https://arxiv.org/pdf/2402.09082) argues latency is overlooked, but on non-ROS datasets.
- ros2-doctor-bench already does this for two tools with a fixed list.

**Why ours differs:** the existing tools produce faults or fuzz for crashes; none score diagnosers against faults. The new part is the "undetected by anyone" column plus a shared fault taxonomy across the two injectors, which tells users which doctor to add next.

**Smallest first experiment (no sim):** in ros2-doctor-bench, add a `fault_id` to each existing scenario, run every doctor's ROS-free core on every scenario (not only its own), and print the matrix with Wilson intervals from the existing 20-seed runs. Success is a table with at least one empty column (a blind spot) and one cell where a doctor flags a fault outside its own domain.

**Repo:** ros2-doctor-bench.

## 2. Benchmark for LLM debugging agents using ros2_doctor_mcp

**Pitch:** an agent gets only the MCP tools and a seeded fault; the bench scores whether it names the right cause, how many tool calls it needed, and whether it made a false claim.

**Exists already:**
- [ROSBag MCP Server](https://www.arxiv.org/pdf/2511.03497) benchmarks LLMs on bag analysis, not fault debugging.
- [ROS Help Desk](https://arxiv.org/pdf/2507.07846) is a GenAI error-diagnosis framework, no MCP and no seeded-fault benchmark in the results.
- [AgentCheck](https://arxiv.org/pdf/2607.11098) and [MCP fault tolerance study](https://arxiv.org/pdf/2610.32555) inject faults into MCP tools, not into robots.
- [RoboDx](https://arxiv.org/pdf/2611.23816) covers repair and diagnosis of robot software faults (not checked in detail).

**Why ours differs:** the fault is in the robot, the agent's tools are read-only, and ground truth comes from the injector's own log, so scoring needs no LLM judge. Added metrics: wrong-confident answers, and whether the agent is led astray by a symptom finding instead of the cause.

**Smallest first experiment (no sim, no LLM):** replay the bench's synthetic scenarios through a fake MCP layer and score three scripted "agents": always-trust-first-finding, cause-ranked, and random. If the scripted baselines are not clearly separated by the scoring, the metric is bad and no model should be run yet. Then one cheap model, 20 seeds per fault, Wilson intervals.

**Risk:** scenarios are author-written, so contamination and overfitting to doctor wording are likely. Hold out some scenarios and lock the rule with run_hygiene before the first model run.

**Repo:** ros2-doctor-bench (scoring) with an agent harness folder in ros2_doctor_mcp.

## 3. Root-cause incident timeline

**Pitch:** merge findings from all doctors into one time-ordered report that names the probable first cause and marks the rest as symptoms.

**Exists already:** [ros2_medkit fault manager](https://docs.ros.org/en/jazzy/p/ros2_medkit_fault_manager/) with [fault correlation](https://selfpatch.github.io/ros2_medkit/tutorials/fault-correlation.html) and a [forum write-up](https://discourse.openrobotics.org/t/fault-correlation-for-ros-2-one-cause-many-faults-and-what-automotive-does-about-it/59959). It uses hand-configured rules (root-cause codes and symptom patterns inside a time window), mutes symptoms, and keeps freeze-frames. This is the closest rival and the seed is NOT novel as stated.

**Why ours could still differ:** medkit needs rules written per robot. Ours would infer cause order from the dependency chain the doctors already encode (TF stale, then odom stale, then costmap stale) and, uniquely, be scored against injected ground truth: did the first-cause pick equal the fault nav2_fault_inject actually applied? Claim only that, not "first correlation tool".

**Smallest first experiment (no sim):** use the existing demo logs (`nav2_fault_inject/docs/demo_raw.txt`, `demo_events.txt`). Write a 100-line script that merges findings, orders by first-seen time and a static upstream-of graph, and checks the top cause against the logged PAUSE target. Report cause accuracy over the bench's seeded scenarios.

**Repo:** new module `incident/` in ros2-doctor-tools (index repo), reading the JSON in `docs/json_schema.md`.

## 4. Pre-registered robot eval gate for pull requests

**Pitch:** a GitHub Action that runs N seeded episodes and returns pass, fail or INCONCLUSIVE using the Wilson bound against a rule locked by run_hygiene, and refuses to run if the rule changed after lock.

**Exists already (statistics side is crowded, in LLM evals, not robotics):**
- [llmci](https://pypi.org/project/llmci/) and [agent-regress-cli](https://pypi.org/project/agent-regress-cli/0.1.4/) gate on significance in CI.
- [NeMo Evaluator CI regression gate](https://docs.nvidia.com/nemo/evaluator/deployment/ci-regression.md) uses McNemar tests.
- [AgentAssay](https://arxiv.org/pdf/2603.02601) uses Wilson with a three-valued verdict.
- Practitioner notes: a [plain threshold goes red 40% of the time with no change](https://dev.to/garmdotcom/how-noisy-are-llm-evals-in-ci-16e9), and infra errors must not count as passes ([guide](https://oneuptime.com/blog/post/2026-08-31-llm-evaluation-ci-regression-gate/view)).

**Why ours differs:** two things I did not find elsewhere: the pass rule is hash-locked before the run (run_hygiene), and INVALID/INCONCLUSIVE are separate outcomes from FAIL (slam_score already does INVALID for too little travel). Use a paired comparison against the base branch on the same seeds, which is what the pickplace 43/44 result suggests is needed. Do not market the Wilson bound itself as new.

**Smallest first experiment (no sim):** a 60-line script that takes two JSON result files (base and PR), applies a one-sided paired non-inferiority check on the Wilson lower bound, and prints PASS/FAIL/INCONCLUSIVE. Test on pickplace-rl-mobile's existing seed results, with a deliberately broken policy that must fail and an identical rerun that must not fail (false-fail rate over 200 resamples).

**Repo:** run_hygiene (action wrapper) with the sample workflow in pickplace-rl-mobile.

## 5. Sim-parity release gate

**Pitch:** block a release when sim and real (or two sims) disagree on trajectory statistics beyond a locked tolerance.

**Exists already:** building blocks, no gate found. [Robot Policy Evaluation for Sim-to-Real Transfer](https://arxiv.org/pdf/2508.11117) suggests distribution tests (MMD, energy statistics); [The Reality Gap in Robotics](https://arxiv.org/pdf/2510.20808) is a survey; a [log-based realism metric patent family](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12367326) compares simulation versions to logged vehicle data.

**Why ours differs, and the weakness:** sim-parity-check has one recorded run per simulator and untrusted Gazebo effort, so a statistical gate is not yet possible. Novelty is limited to wiring a locked tolerance and an "effort not comparable" verdict into a release step. Do this after repeats exist.

**Smallest first experiment:** run `simparity agg` over 5 repeats per sim (MuJoCo is cheap and needs no Gazebo), then bootstrap the RMS tracking error to see if the intervals are narrower than the current tolerance. If not, the tolerance is meaningless and that is the finding.

**Repo:** sim-parity-check.

---

## Own ideas

### 6. Calibrated finding confidence

**Pitch:** every finding code carries a measured precision and recall from the blind-spot map (idea 1), so the report says "TF_EDGE_STALE: true cause in 18 of 20 seeded runs (Wilson 0.70-0.97)" rather than just a code.
**Why plausible:** [medkit](https://docs.ros.org/en/jazzy/p/ros2_medkit_fault_manager/) and `/diagnostics` give severity, not measured reliability. It also gives idea 2's agents something to weigh. Not searched further.
**First experiment (no sim):** from the existing bench JSON, compute per-code precision (finding present and expected) and recall; emit a `calibration.json` and print it in `--hints`. Caveat: synthetic data, label as such.
**Repo:** ros2-doctor-bench (data), consumed by nav2_doctor, armdoc and ros2_doctor_mcp.

### 7. Doctors on public rosbags, with a false-alarm budget

**Pitch:** run the doctors offline over public rosbag2 recordings of healthy robots and publish the false-alarm rate with a Wilson upper bound, because the bench's 0 of 4 healthy runs are synthetic.
**Why plausible:** every number so far is author-made; this is the first independent-data check. Not searched; check for existing public bag corpora first.
**First experiment (no sim):** pick 3 public bags, replay through the ROS-free core by converting messages to the bench's event format, count findings per hour on healthy data.
**Repo:** ros2-doctor-bench.

### 8. Combination fault fuzzing

**Pitch:** randomly compose two or three faults (for example freeze plus lag, or stale scan during a controller switch) from the two injectors and search for compositions where every doctor stays silent or names the wrong cause.
**Why plausible:** existing fuzzers ([ROS-RVFT list](https://ros-rvft.github.io/tools)) look for crashes, not for diagnoser misses. Not searched beyond that.
**First experiment (no sim):** extend the bench's event streams to overlay two scenarios with offsets, 200 random pairs, count pairs where the expected finding for either fault disappears. Any hit is a concrete bug report for a doctor.
**Repo:** ros2-doctor-bench.

---

## Dropped: residual policy on the controller (seed 6)

- Residual learning on a classical controller is old and well covered: [Residual Policy Learning](https://arxiv.org/pdf/1812.06298), [Residual Reactive Navigation](https://arxiv.org/pdf/1909.10972), [Multiplicative Controller Fusion](https://arxiv.org/pdf/2003.05117), and uncertainty-gated and performance-gated residuals ([arXiv 2506.17564](https://arxiv.org/pdf/2506.17564v2), [TRANSIC](https://arxiv.org/pdf/2405.10315)).
- The controller wins 43 of 44 seeds, so a residual has about one seed of headroom; any improvement would be inside the noise of a Wilson interval on 44 runs. Training one now would be hard to show as real.
- Only a narrow variant is unclaimed: enable the residual only when a paired-seed test shows it beats the controller, else fall back. I did not find that exact design, but its value depends on first widening the randomisation until the controller fails often. Revisit then; idea 4's gate is the reusable part.

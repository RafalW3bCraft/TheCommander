# Document Intelligence Evaluation

Adapter: `test_double`  
Model: `bharatgenai/Patram1.5-7B` @ `test-double`  
Commit: `18206d68fd3c8c452a82fb0fad1043aaae0158bb`  
Generated: `2026-12-21T08:08:14.699799+00:00`

> **Test double only.** These numbers verify harness behavior and are not Patram model accuracy.

| Configuration | Accepted accuracy | Accepted coverage | Incorrect accepts | Review rate | Abstain rate |
|---|---:|---:|---:|---:|---:|
| A_raw_single_pass | 1.0 | 0.8333333333333334 | 0 | 0.0 | 0.16666666666666666 |
| B_focused_reread | 1.0 | 0.8333333333333334 | 0 | 0.0 | 0.16666666666666666 |
| C_commander_verified | 1.0 | 0.5833333333333334 | 0 | 0.25 | 0.16666666666666666 |

All rates are accompanied by numerators and denominators in `metrics.json`. Accuracy is reported with coverage; refusing almost every document is not an improvement.

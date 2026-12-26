# Reconstructed ARC-AGI-1 v2 — completed 25 December 2026
Public evaluation: 400 tasks, 419 test inputs. Four augmented views, batch 4, seed 42, four CPU threads. No test answers passed to the solver; no local fine-tuning. Upstream checkpoint training exposure to public tasks is not independently established. No private leaderboard claim.

| System | Task-averaged pass@1 | Task-averaged pass@2 | Strict tasks pass@2 | Correct queries pass@2 |
|---|---:|---:|---:|---:|
| 19M transformer | 74.50% | 79.625% | 318/400 | 334/419 |
| 305K cognitive core | 61.125% | 65.875% | 261/400 | 277/419 |
| 19M + reconstructed crop/D4 router | 74.50% | 79.625% | 318/400 | 334/419 |

The router abstained on all 400 tasks, so the hybrid is identical to 19M. No evidence of a routing benefit in this run. The original unavailable router is not recovered. Results are a four-view reproduction, not the upstream README's 80-view evaluation (83.88% and 74.38%). Summed per-task model execution: 14,426.37 seconds (~4.01 hours) and 31,481.26 seconds (~8.74 hours); the compact model is about 62 times smaller by parameter count but took ~2.18 times as long in this CPU configuration. These wall-time sums are not matched-load throughput measurements; 19M resumed after an interruption. Hybrid factorized estimate 14,426.81 seconds, not directly timed.

Independent scoring of frozen predictions reproduced all accuracy and routing metrics. Predictions were not independently generated a second time. Existing manifests have per-file hashes in checkpoint-manifest.json. See PROTOCOL.md.

## Reproduction
Install Python 3.12, torch 2.9.1+cpu, NumPy 2.3.5 into .venv. Clone https://github.com/double-ai/arc-agi-cogcore.git at 74dd083d21f63d25b90fe00145c2a2be91274d95 into upstream; clone https://github.com/fchollet/ARC-AGI.git at 399030444e0ab0cc8b4e199870fb20b863846f34 into ARC-AGI. Exact frozen files and weights are in SHA256SUMS. Verify before execution. Use a separate workspace with no prediction manifests for a fresh inference run; bash run-all.sh. For scoring existing manifests, run verify_results.py after restoring the dataset. Original v1 rows excluded. No official hidden leaderboard claim.

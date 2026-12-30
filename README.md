# ARC-AGI-1: four-view cognitive-core evaluation

**Public reproducibility record — evaluation on public ARC-AGI-1 tasks, not a leaderboard submission or a new trained model.**

This is a reproducible local comparison of two frozen models released by doubleAI, plus a deliberately conservative symbolic router. We reduce the upstream inference budget from 80 augmented views to four and evaluate all 400 public ARC-AGI-1 evaluation tasks (419 test grids). Neither model was trained, fine-tuned, or altered locally. The compression and pretrained weights are doubleAI's work; this repository contributes the lower-view evaluation, reconstructed routing experiment, frozen predictions, and verification.

## Results

| System | Parameters (upstream) | Task-mean pass@1 | Task-mean pass@2 | All queries correct, pass@2 | Summed CPU task time |
|---|---:|---:|---:|---:|---:|
| Frozen looped transformer | 18,955,082 | 74.500% | 79.625% | 318/400 | 14,426 s |
| Frozen cognitive core | 305,203 | 61.125% | 65.875% | 261/400 | 31,481 s |
| Transformer + crop/D4 router | 18,955,082 + rule | 74.500% | 79.625% | 318/400 | 14,427 s (factorized estimate) |

Pass@k averages the fraction of the test grids solved within k attempts for each task, then averages over tasks. Strict task accuracy instead requires every test grid correct; the two are not interchangeable.

At four views, the roughly 62-fold parameter-count difference corresponds to 13.75 percentage points of pass@2 difference. Parameter count is not a serialized byte count (the models also differ in representation and auxiliary indices), nor is it a measure of latency. The smaller model took roughly 2.18 times as long in the particular CPU run. These are sums of individual task elapsed times from a run with interruptions, not a matched-load latency benchmark. The hybrid never routed a public evaluation task: its predictions equal the unmodified transformer, and it delivered neither a gain nor a regression. The measured model times are separate; the hybrid time is an arithmetic estimate.

For context, doubleAI's reported public ARC-AGI-1 pass@2 at 80 views is 83.88% and 74.38%. This is a four-view budget comparison, not an exact replication of their 80-view run or a measured speedup relative to it.

## Provenance and limitations

- [doubleAI's source and weights](https://github.com/double-ai/arc-agi-cogcore/tree/74dd083d21f63d25b90fe00145c2a2be91274d95) are pinned at the original commit, with exact checkpoint SHA-256 values in `SHA256SUMS`. Their architecture follows Mithil Vakde's [looped mdlARC](https://github.com/mvakde/mdlARC).
- Importantly, doubleAI [describes its training](https://www.doubleai.com/research/compression-and-mechanistic-intervention) as **transductive**: it used the evaluation tasks' demonstration pairs during upstream training, claiming no access to their test answers. It also reports excluding overlapping ARC-AGI-2 puzzles. We did not independently retrain or audit the entire upstream dataset pipeline. Therefore this is not a clean evaluation on wholly unseen tasks; lack of local fine-tuning does not remove the upstream exposure. No claim of private-set performance, official leaderboard verification, or model generalization is made.
- The original December 23–24 run was interrupted and its workspace lost. This publication contains the **reconstructed v2** run, not a mixture of rows from the previous experiment. The frozen rule was reconstructed from the previous description, not recovered byte-for-byte.
- Prediction input strips test outputs before the solver sees tasks. The scoring scripts access answers only after validating complete prediction manifests. No model settings were revised in response to the public evaluation outputs in this run.
- The recorded scores were independently recomputed from the frozen predictions, then all six task-mean metrics were cross-checked against [ARC Prize's local benchmarking scorer](https://github.com/arcprize/arc-agi-benchmarking/tree/82d20e6859f5e1bf7ebca20870d74d6929d9714f). This is scoring replication, not a second full generation of predictions. Official local scorer use does not confer verified-leaderboard status.
- The earlier targeted synthetic-task router experiment and separate object-language/near-miss studies are **not** included or pooled with this 400-task evaluation.

## Verify the frozen results

Clone this repository, then from its root:

```bash
bash restore-dependencies.sh --scoring-only
python3 verify_artifacts.py
python3 verify_results.py
# Optional official-harness recheck: requires Pydantic 2.13.4.
python3 -m venv .score-venv
.score-venv/bin/pip install pydantic==2.13.4
.score-venv/bin/python official_rescore.py
```

The official scorer input conversion uses synthetic metadata only to satisfy its schema; no remote inference, API costs, or telemetry are included. Exact 400-task and 419-query coverage is enforced before calling the scorer. See `official-rescore.json` for the observed output. No API key is needed.

## Generate fresh predictions

Use a separate clean clone (do not delete or overwrite the frozen review artifacts). Restore pinned sources and weights with `bash restore-dependencies.sh`. Create a Python 3.12 environment at `.venv` with torch 2.9.1+cpu and NumPy 2.3.5:

```bash
python3.12 -m venv .venv
.venv/bin/pip install torch==2.9.1+cpu --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install numpy==2.3.5
# In a fresh disposable clone only, remove the saved prediction manifests.
rm 19m_transformer-predictions.json 300k_cogcore-predictions.json router-predictions.json
bash run-all.sh
python verify_results.py
```

The originals reside in Git; the runner resumes partial manifests atomically. Expect a substantial CPU run (about 13 hours summed in the original setup), with hardware-dependent timing. For a smoke test using only one training task, use `.venv/bin/python predict.py 19m_transformer --smoke`. The frozen manifest hashes refer to the original archived predictions; timing fields will differ in a new inference run. The rescore scripts check consistency of the saved predictions, not deterministic equality of new wall times.

## Files and review

- `PROTOCOL.md`, `RESULTS.md`: original archived notes. This README adds the upstream provenance disclosure and official scoring audit.
- `router.py`, `predict.py`, `run-all.sh`, `score.py`, `verify_results.py`: frozen reconstructed experiment.
- `*-predictions.json`, `scores.json`, `independent-verification.json`, `checkpoint-manifest.json`: original evidence.
- `official_rescore.py`, `official-rescore.json`: independent official-harness schema conversion and recorded scores.
- `restore-dependencies.sh`, `verify_artifacts.py`: review helpers.

Third-party repositories and weights are fetched in place at pinned revisions, not redistributed here. doubleAI's project is MIT-licensed, fchollet/ARC-AGI's dataset is Apache-2.0, ARC Prize's scoring repository is MIT-licensed. See each upstream project for its notices. The local evaluation code and frozen predictions are published for inspection; no separate local-code license has been selected. All predictions correspond to the public evaluation set, not private benchmark data. See [ARC Prize guide](https://arcprize.org/guide/1) for evaluation guidelines.

## Next steps

A genuinely held-out evaluation and a controlled, matched-load timing study remain separate future work. This repository does not report either result.

Evaluation and reproducibility package: gqgs, with assistance from Horizon (OpenAI). The pretrained models, upstream training and compression method are doubleAI’s work.

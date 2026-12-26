"""Convert frozen prediction manifests to ARC Prize's schema and rescore locally.

No model generation, network requests, or API calls. Synthetic metadata fields
are structural placeholders only; do not treat them as measured cost or latency.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DATASET_PIN = "399030444e0ab0cc8b4e199870fb20b863846f34"
HARNESS_PIN = "82d20e6859f5e1bf7ebca20870d74d6929d9714f"


def verify_checkout(path, pin):
    assert subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip() == pin
    assert not subprocess.check_output(["git", "-C", str(path), "status", "--porcelain"], text=True).strip()


def metadata(system, task_id, pair_index):
    return {
        "model": system,
        "provider": "frozen-local-predictions",
        "start_timestamp": "2000-01-01T00:00:00Z",
        "end_timestamp": "2000-01-01T00:00:00Z",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": "Frozen grid"}}],
        "kwargs": {},
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
                  "completion_tokens_details": {"reasoning_tokens": 0, "accepted_prediction_tokens": 0,
                                                "rejected_prediction_tokens": 0}},
        "cost": {"prompt_cost": 0, "completion_cost": 0, "total_cost": 0},
        "task_id": task_id,
        "pair_index": pair_index,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ROOT / "ARC-AGI")
    parser.add_argument("--harness", type=Path, default=ROOT / "official-harness")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    verify_checkout(args.dataset, DATASET_PIN)
    verify_checkout(args.harness, HARNESS_PIN)
    data = args.dataset.resolve() / "data/evaluation"
    tasks = {p.stem: len(json.loads(p.read_text())["test"]) for p in data.glob("*.json")}
    assert len(tasks) == 400 and sum(tasks.values()) == 419
    large, small, router = [
        json.loads((ROOT / (name + "-predictions.json")).read_text())
        for name in ("19m_transformer", "300k_cogcore", "router")
    ]
    for m in (large, small, router):
        assert set(m) == set(tasks)
        assert all(m[k]["queries"] == n for k, n in tasks.items())
    for m in (large, small):
        assert all(len(m[k]["attempts"]) == n and all(len(a) == 2 for a in m[k]["attempts"])
                   for k, n in tasks.items())
    assert all(router[k]["attempts"] is None or
               (len(router[k]["attempts"]) == n and all(len(a) == 2 and a[0] == a[1]
                                                       for a in router[k]["attempts"]))
               for k, n in tasks.items())
    hybrid = {k: router[k] if router[k]["attempts"] is not None else large[k] for k in tasks}
    reference = json.loads((ROOT / "scores.json").read_text())
    src = args.harness.resolve() / "src"
    scorer = src / "arc_agi_benchmarking/scoring/scoring.py"
    env = {**os.environ, "PYTHONPATH": str(src)}
    results = {}
    with tempfile.TemporaryDirectory(prefix="arc-official-rescore-") as tmp:
        for system, manifest in (("19m", large), ("305k", small), ("hybrid", hybrid)):
            results[system] = {}
            for n_attempts in (1, 2):
                submission = Path(tmp) / f"{system}-{n_attempts}"
                submission.mkdir()
                for task_id, row in manifest.items():
                    pairs = []
                    for idx, attempts in enumerate(row["attempts"]):
                        pairs.append({
                            f"attempt_{number}": {"answer": grid, "metadata": metadata(system, task_id, idx)}
                            for number, grid in enumerate(attempts[:n_attempts], 1)
                        })
                    (submission / f"{task_id}.json").write_text(json.dumps(pairs))
                assert len(list(submission.glob("*.json"))) == 400
                result_dir = submission / "scored"
                res = subprocess.run([sys.executable, str(scorer), "--task_dir", str(data),
                                      "--submission_dir", str(submission), "--results_dir", str(result_dir)],
                                     env=env, check=True, text=True, capture_output=True)
                result = json.loads((result_dir / "results.json").read_text())
                assert result["total_tasks"] == 400 and result["total_attempts"] == 419 * n_attempts
                assert set(result["task_results"]) == set(tasks)
                score = result["score"] / 400
                metric = f"task_averaged_pass{n_attempts}"
                assert abs(score - reference[system][metric]) < 1e-12
                results[system][metric] = score
                print(system, f"pass@{n_attempts}={score:.6%}", file=sys.stderr)
    summary = {"harness_revision": HARNESS_PIN, "dataset_revision": DATASET_PIN,
               "tasks": 400, "queries": 419, "score_matches": True, "scores": results,
               "pydantic_version": __import__("pydantic").__version__,
               "metadata_note": "Placeholder cost/token/time fields for schema only; not measured."}
    if args.output:
        args.output.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()

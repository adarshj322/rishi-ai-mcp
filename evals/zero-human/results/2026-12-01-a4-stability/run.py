"""A4 stability re-check: 8 split items, 5 trials, default vs minimal reasoning.

Reuses the 2026-11-21 readings and reconstructs each chart at the run query date.
Run with OPENCODE_GO_API_KEY set. Writes partial.json after every item.
"""

import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))

import dashaflow  # noqa: E402
from eval_arms import ChatClient  # noqa: E402
from eval_runner import load_jsonl, load_ledger  # noqa: E402
from zero_human_screen import judge_consistency  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent
SOURCE = ROOT / "evals/zero-human/results/2026-11-21-grounding-hy4-crossfamily/results.json"
IDS = ["v2-g-03", "v2-g-07", "v2-g-08", "v2-g-09", "v2-g-12", "v2-g-14", "v2-g-19", "v2-g-20"]
# beam-free was deprecated 2026-12-06; beam-contributor is its documented replacement.
JUDGES = ["deepseek-v4.1-flash", "muse-spark-1.3-contributor", "beam-contributor"]
TRIALS = 5
# `none` is rejected by muse; `minimal` is the common floor all three judges accept.
CONDITIONS = {"default": None, "minimal": "minimal"}


def chart_for(item):
    birth = item["birth"]
    chart = dashaflow.cast_chart(
        birth["dob"], birth["time"], birth["lat"], birth["lon"], birth["tz"],
        query_date="2026-11-21",
    )
    if item.get("transit_date"):
        chart["transit"] = dashaflow.cast_transit(
            item["transit_date"], birth["dob"], birth["time"],
            birth["lat"], birth["lon"], birth["tz"],
        )
    return chart


def main():
    cases = {item["id"]: item for item in load_jsonl("grounding.jsonl", protocol="v2")}
    ledger = load_ledger(protocol="v2")
    source = {item["id"]: item for item in json.loads(SOURCE.read_text())["items"]}
    partial_path = OUT / "partial.json"
    done = json.loads(partial_path.read_text()) if partial_path.exists() else {}

    client = ChatClient(transport="opencode-go")
    for condition, effort in CONDITIONS.items():
        for item_id in IDS:
            key = f"{condition}:{item_id}"
            if key in done:
                continue
            item = cases[item_id]
            chart = chart_for(item)
            result = judge_consistency(
                client, item, ledger[item_id], chart, source[item_id]["real_text"],
                JUDGES, TRIALS,
                judge_reasoning={model: effort for model in JUDGES},
            )
            done[key] = result
            partial_path.write_text(json.dumps(done, indent=1), encoding="utf-8")
            print(f"[{len(done)}/{len(IDS) * len(CONDITIONS)}] {condition} {item_id}", flush=True)

    def summary(condition):
        rows = [done[f"{condition}:{item_id}"] for item_id in IDS]
        pairs = [row["pairwise_agreement"] for row in rows]
        clauses = [row["clause_agreement"] for row in rows]
        per_model = {
            model: statistics.mean(row["per_model"][model]["agreement"] for row in rows)
            for model in JUDGES
        }
        return {
            "mean_pairwise": statistics.mean(pairs),
            "min_pairwise": min(pairs),
            "mean_clause": statistics.mean(clauses),
            "passes": sum(
                1 for row in rows
                if row["pairwise_agreement"] >= 0.8 and row["judge_errors"] == 0
            ),
            "judge_errors": sum(row["judge_errors"] for row in rows),
            "per_model_agreement": per_model,
        }

    baseline_pairs = [source[item_id]["a4"]["pairwise_agreement"] for item_id in IDS]
    baseline_clauses = [source[item_id]["a4"]["clause_agreement"] for item_id in IDS]
    baseline = {
        "mean_pairwise": statistics.mean(baseline_pairs),
        "min_pairwise": min(baseline_pairs),
        "mean_clause": statistics.mean(baseline_clauses),
        "passes": sum(
            1 for item_id in IDS
            if source[item_id]["a4"]["pairwise_agreement"] >= 0.8
            and source[item_id]["a4"]["judge_errors"] == 0
        ),
        "judge_errors": sum(source[item_id]["a4"]["judge_errors"] for item_id in IDS),
        "per_model_agreement": {
            model: statistics.mean(
                source[item_id]["a4"]["per_model"][model]["agreement"]
                for item_id in IDS
            )
            if all(model in source[item_id]["a4"]["per_model"] for item_id in IDS)
            else None
            for model in JUDGES
        },
    }

    payload = {
        "items": IDS,
        "judges": JUDGES,
        "trials": TRIALS,
        "baseline": baseline,
        "conditions": {condition: summary(condition) for condition in CONDITIONS},
        "detail": done,
    }
    (OUT / "results.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")

    lines = [
        "# A4 stability re-check — 2026-12-01",
        "",
        "8 A4-split items from the 2026-11-21 run; 5 trials per judge; same three",
        "judges. Charts reconstructed at the run query date (2026-11-21).",
        "",
        "| condition | mean pairwise | min pairwise | mean clauses | A4 passes | judge errors |",
        "|---|---|---|---|---|---|",
        f"| max/xhigh (baseline, 3 trials) | {baseline['mean_pairwise']:.2f} | {baseline['min_pairwise']:.2f} | {baseline['mean_clause']:.2f} | {baseline['passes']}/8 | {baseline['judge_errors']} |",
    ]
    for condition, row in payload["conditions"].items():
        lines.append(
            f"| {condition} (5 trials) | {row['mean_pairwise']:.2f} | {row['min_pairwise']:.2f} "
            f"| {row['mean_clause']:.2f} | {row['passes']}/8 | {row['judge_errors']} |"
        )
    lines += [
        "",
        "## Within-model agreement",
        "",
        "| model | max/xhigh | default | minimal |",
        "|---|---|---|---|",
    ]
    for model in JUDGES:
        base = baseline["per_model_agreement"][model]
        base_cell = "n/a" if base is None else f"{base:.2f}"
        lines.append(
            f"| {model} | {base_cell} "
            f"| {payload['conditions']['default']['per_model_agreement'][model]:.2f} "
            f"| {payload['conditions']['minimal']['per_model_agreement'][model]:.2f} |"
        )
    lines += [
        "",
        "Pass = pairwise agreement >= 0.80 with zero judge errors.",
        "The baseline is the same eight items from the original 3-trial max/xhigh run,",
        "which used beam-free. That model was deprecated on 2026-12-06, so this",
        "re-check uses its documented replacement, beam-contributor; its baseline",
        "within-model cell is n/a because the two models are not interchangeable.",
        "",
    ]
    (OUT / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(OUT / "REPORT.md")


if __name__ == "__main__":
    main()

"""Compare activity codes with the frozen first-wave model judgments (two distinct constructs)."""
import argparse
import json
from collections import Counter
from pathlib import Path

from evaluate import LABELS, validated
from pilot import ROOT, read_csv, write_csv


def compare(source, output):
    cohort = {(r["soc"], r["task_id"]): r["category"] for r in read_csv(source / "cohort.csv")}
    first_wave = {r["sample_id"]: r for r in read_csv(source / "sample.csv") if r["wave"] == "1"}
    labels = validated(json.loads((source / "codex_wave1.json").read_text(encoding="utf-8")), first_wave)
    if labels.keys() != first_wave.keys():
        raise ValueError("模型判断与首组样本未完全配对。")
    counts = {group: Counter() for group in ("present", "absent")}
    for key, label in labels.items():
        row = first_wave[key]
        category = cohort[row["soc"], row["task_id"]]
        if category == "unmapped":
            raise ValueError(f"{key} 缺少官方活动映射。")
        group = "present" if category in {"both", "info_only"} else "absent"
        counts[group][label] += 1
    write_csv(output, [dict(information_gwa=group, **{k: c[k] for k in LABELS}, total=sum(c.values()))
                       for group, c in counts.items()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results")
    parser.add_argument("--output", type=Path, default=ROOT / "results/coverage/pilot_coding_comparison.csv")
    args = parser.parse_args()
    compare(args.input, args.output)

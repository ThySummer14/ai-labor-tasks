"""Rebuild the 100-task study from archived judgments, without model inference."""
import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from evaluate import LABELS, validated
from pilot import OCCUPATIONS, ROOT, read_csv, write_csv

GRADES = ("产物明示", "动作明示", "产物推定")
ORDERS = ("DANU", "UNAD")


def indexed(rows, keys, field):
    result = {r[field]: r for r in rows}
    if len(result) != len(rows) or result.keys() != set(keys):
        raise ValueError(f"编号缺失、重复或多出：{field}")
    return result


def local_choices(folder, sample, filename, free=False):
    records = read_csv(folder / filename)
    if set(r["order"] for r in records) != set(ORDERS):
        raise ValueError("模型输出缺少指定顺序或包含未知顺序")
    choices = {}
    for order in ORDERS:
        rows = indexed([r for r in records if r["order"] == order], sample, "sample_id")
        for key, r in rows.items():
            if free:
                match = re.fullmatch(r"([DANU])[.。!！]?", r["raw_response"].strip())
                label = match[1] if match else "invalid"
            else:
                logits = {k: float(r[f"logit_{k}"]) for k in LABELS}
                if not all(math.isfinite(x) for x in logits.values()):
                    raise ValueError(f"无效的候选分数 {order}/{key}")
                label = max(logits, key=logits.get)
            if label != r["label"]:
                raise ValueError(f"标签与原始响应不一致 {order}/{key}")
            choices[order, key] = label
    return choices


def summarize(name, rows):
    labels = Counter(r["codex_label"] for r in rows)
    grades = Counter(r["grade"] for r in rows)
    return dict(group=name, tasks=len(rows), **{k: labels[k] for k in LABELS},
                **{g: grades[g] for g in GRADES},
                supported_D=sum(r["codex_label"] == "D" and r["grade"] in GRADES[:2] for r in rows),
                supported_A=sum(r["codex_label"] == "A" and r["grade"] in GRADES[:2] for r in rows),
                model_agreement=sum(r["codex_label"] == r["qwen_DANU"] for r in rows),
                order_changes=sum(r["qwen_DANU"] != r["qwen_UNAD"] for r in rows))


def rebuild(output):
    base = ROOT / "results"
    folder = base / "round1"
    records = read_csv(base / "sample.csv")
    sample = indexed(records, (f"T{i:03d}" for i in range(1, 101)), "sample_id")
    metadata = json.loads((folder / "qwen_run.json").read_text())
    if hashlib.sha256((base / "sample.csv").read_bytes()).hexdigest() != metadata["sample_sha256"]:
        raise ValueError("样本与推理时的快照不一致")
    judgments = []
    for first, path in [(True, base / "codex_wave1.json"), (False, folder / "codex_wave2_to_5.json")]:
        batch = json.loads(path.read_text(encoding="utf-8"))
        keys = {k: r for k, r in sample.items() if (r["wave"] == "1") == first}
        if validated(batch, keys).keys() != keys.keys():
            raise ValueError(f"批次不完整 {path.name}")
        judgments.extend(batch)
    codes = indexed(judgments, sample, "sample_id")
    positive = [k for k, r in codes.items() if r["label"] in ("D", "A")]
    reviews = indexed(read_csv(folder / "evidence_review.csv"), positive, "sample_id")
    for k, r in reviews.items():
        if (r["grade"] not in GRADES or not r["note"].strip() or not r["evidence"].strip()
                or r["evidence"] not in sample[k]["task"]):
            raise ValueError(f"审读记录无法匹配 {k}")
    cohort = {(r["soc"], r["task_id"]): r for r in read_csv(base / "cohort.csv")}
    closed = local_choices(folder, sample, "qwen_choices.csv")
    free = local_choices(folder, sample, "qwen_free_decode.csv", free=True)
    detail = []
    for key, task in sample.items():
        code, review = codes[key], reviews.get(key, {})
        category = cohort[task["soc"], task["task_id"]]["category"]
        detail.append(dict(**task, codex_label=code["label"], evidence=code["evidence"], reason=code["reason"],
                           official_activity_group=category, grade=review.get("grade", ""),
                           review_evidence=review.get("evidence", ""), review_note=review.get("note", ""),
                           qwen_DANU=closed["DANU", key], qwen_UNAD=closed["UNAD", key],
                           free_DANU=free["DANU", key], free_UNAD=free["UNAD", key]))
    groups = [("全部", detail), ("首批", [r for r in detail if r["wave"] == "1"]),
              ("后四批", [r for r in detail if r["wave"] != "1"])]
    groups.extend((name, [r for r in detail if r["soc"] == soc]) for soc, name in OCCUPATIONS.items())
    write_csv(output / "task_results.csv", detail)
    write_csv(output / "summary.csv", [summarize(name, rows) for name, rows in groups])
    (output / "codex_all100.json").write_text(json.dumps(judgments, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/round1")
    rebuild(parser.parse_args().output)

"""Compare frozen AI predictions with independently completed human worksheets."""
import argparse
import json
from collections import Counter
from pathlib import Path

from pilot import ROOT, read_csv

LABELS = ("D", "A", "N", "U")


def validated(rows, sample, *, skip_blank=False):
    seen, valid = set(), {}
    for row in rows:
        key = row["sample_id"]
        if key not in sample or key in seen:
            raise ValueError(f"未知或重复样本编号 {key}")
        seen.add(key)
        if "task" in row and row["task"] != sample[key]["task"]:
            raise ValueError(f"{key} 的任务原文与样本编号不对应。")
        label, quote, reason = (str(row[k] or "").strip() for k in ("label", "evidence", "reason"))
        if skip_blank and not any((label, quote, reason)):
            continue
        if label not in LABELS or not quote or quote not in sample[key]["task"] or not reason:
            raise ValueError(f"{key} 请核查类别、连续原文引句和判断理由。")
        valid[key] = label
    return valid


def read_review(path):
    if path.suffix.lower() == ".csv":
        return read_csv(path)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("请选择 Excel 标注表或包含 sample_id,label,evidence,reason 的 CSV。")
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book["独立标注"]
        rows = sheet.iter_rows(min_row=9, min_col=2, max_col=7, values_only=True)
        return [dict(sample_id=key, task=task, label=label, evidence=quote, reason=reason)
                for key, occupation, task, label, quote, reason in rows
                if any(x is not None for x in (key, occupation, task, label, quote, reason))]
    finally:
        book.close()


def score(reference, predictions):
    keys = sorted(reference.keys() & predictions.keys())
    n = len(keys)
    result = dict(human_rows=len(reference), prediction_rows=len(predictions), paired=n)
    if not n:
        return dict(**result, metrics=None)
    pairs = Counter((reference[k], predictions[k]) for k in keys)
    human = Counter(reference[k] for k in keys)
    model = Counter(predictions[k] for k in keys)
    correct = sum(pairs[label, label] for label in LABELS)
    per_class = {l: (2 * pairs[l, l] / (human[l] + model[l]) if human[l] + model[l] else None)
                 for l in LABELS}
    measured = [v for v in per_class.values() if v is not None]
    chance_numerator = sum(human[l] * model[l] for l in LABELS)
    denom = n * n - chance_numerator
    return dict(**result, metrics=dict(accuracy=correct / n, macro_f1=sum(measured) / len(measured),
                kappa=(correct * n - chance_numerator) / denom if denom else None,
                f1=per_class, human_support={l: human[l] for l in LABELS},
                confusion_human_by_prediction={a: {b: pairs[a, b] for b in LABELS} for a in LABELS}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("--predictions", type=Path, default=ROOT / "results" / "codex_wave1.json")
    args = parser.parse_args()
    sample = {r["sample_id"]: r for r in read_csv(ROOT / "results" / "sample.csv")}
    predictions = validated(json.loads(args.predictions.read_text(encoding="utf-8")), sample)
    human = validated(read_review(args.review), sample, skip_blank=True)
    print(json.dumps(score(human, predictions), ensure_ascii=False, indent=2))

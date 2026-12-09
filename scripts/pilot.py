"""Rebuild the occupational task analysis from the pinned public O*NET snapshot."""
import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "onet-31.0"
SEED = "labour-tasks-v1"
OCCUPATIONS = {
    "13-2011.00": "会计师与审计师",
    "43-6014.00": "秘书与行政助理（一般类）",
    "29-1141.00": "注册护士",
    "47-2111.00": "电工",
    "49-3023.00": "汽车维修技师",
}
ACTIVITIES = {
    "information": {"4.A.2.a.2", "4.A.2.a.4", "4.A.3.b.6"},
    "physical": {"4.A.1.b.2", "4.A.3.a.1", "4.A.3.a.2",
                 "4.A.3.a.4", "4.A.3.b.4", "4.A.3.b.5"},
}
CATEGORIES = ("info_only", "physical_only", "both", "other", "unmapped")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rank(code, task_id, purpose):
    return hashlib.sha256(f"{SEED}/{purpose}/{code}/{task_id}".encode()).digest()


def category(gwas):
    if not gwas:
        return "unmapped"
    info = bool(gwas & ACTIVITIES["information"])
    physical = bool(gwas & ACTIVITIES["physical"])
    return {(True, True): "both", (True, False): "info_only",
            (False, True): "physical_only", (False, False): "other"}[info, physical]


def iter_task_activities():
    """Yield each source task with its distinct detailed and general activity codes."""
    for item in read_csv(SOURCE / "manifest.csv"):
        path = SOURCE / item["filename"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Source checksum mismatch: {path}")
    hierarchy = {r["DWA Element ID"]: r["GWA Element ID"] for r in read_csv(SOURCE / "gwas_to_iwas_to_dwas.csv")}
    links = defaultdict(set)
    for r in read_csv(SOURCE / "tasks_to_dwas.csv"):
        links[r["O*NET-SOC Code"], r["Task ID"]].add(r["DWA Element ID"])
    for task in read_csv(SOURCE / "task_statements.csv"):
        dwas = links[task["O*NET-SOC Code"], task["Task ID"]]
        yield task, dwas, {hierarchy[dwa] for dwa in dwas}


def rebuild(output):
    occupations = {r["O*NET-SOC Code"]: r["Title"] for r in read_csv(SOURCE / "occupation_data.csv")}
    elements = {r["Element ID"]: r["Element Name"] for r in read_csv(SOURCE / "content_model_reference.csv")}
    groups = defaultdict(list)
    for task, dwas, gwas in iter_task_activities():
        code, key = task["O*NET-SOC Code"], task["Task ID"]
        if code not in OCCUPATIONS:
            continue
        groups[code].append(dict(soc=code, occupation_zh=OCCUPATIONS[code], occupation_en=occupations[code],
                                 task_id=key, task=task["Task"], task_type=task["Task Type"],
                                 dwa_ids="|".join(sorted(dwas)), gwa_ids="|".join(sorted(gwas)),
                                 category=category(gwas)))

    cohort, summary, sensitivity, wave_rows = [], [], [], defaultdict(list)
    for code, occupation in OCCUPATIONS.items():
        rows = sorted(groups[code], key=lambda row: int(row["task_id"]))
        if len({r["task_id"] for r in rows}) != len(rows) or len(rows) < 20:
            raise ValueError(f"Ineligible or duplicated tasks for {code}")
        cohort.extend(rows)
        counts = Counter(r["category"] for r in rows)
        summary.append(dict(soc=code, occupation=occupation, total=len(rows),
                            **{k: counts[k] for k in CATEGORIES}))
        info = counts["info_only"] + counts["both"]
        added = sum("4.A.3.b.1" in r["gwa_ids"].split("|") and
                    r["category"] not in {"info_only", "both"} for r in rows)
        sensitivity.append(dict(soc=code, occupation=occupation, total=len(rows), strict_info=info,
                                info_or_computer=info + added, added=added))
        selected = sorted(rows, key=lambda r: rank(code, r["task_id"], "sample"))[:20]
        for i, row in enumerate(selected):
            wave_rows[i // 4 + 1].append(row)

    sample = []
    for wave, rows in sorted(wave_rows.items()):
        for r in sorted(rows, key=lambda r: rank(r["soc"], r["task_id"], "order")):
            sample.append(dict(sample_id=f"T{len(sample)+1:03d}", wave=wave, soc=r["soc"],
                               occupation_zh=r["occupation_zh"], occupation_en=r["occupation_en"],
                               task_id=r["task_id"], task=r["task"]))
    write_csv(output / "cohort.csv", cohort)
    write_csv(output / "occupation_counts.csv", summary)
    write_csv(output / "sensitivity.csv", sensitivity)
    write_csv(output / "sample.csv", sample)
    write_csv(output / "activity_definitions.csv",
              [dict(group=group, gwa_id=code, gwa_name=elements[code])
               for group, codes in ACTIVITIES.items() for code in sorted(codes)])
    return len(cohort), len(sample)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    n, m = rebuild(args.output)
    print(f"职业任务 {n} 条，分层样本 {m} 条。输出目录 {args.output}")

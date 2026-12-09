"""Count information and physical activities at the task and occupation levels."""
import argparse
from collections import defaultdict
from pathlib import Path

from pilot import ACTIVITIES, ROOT, iter_task_activities, write_csv

SCOPES = ("all_tasks", "all_in_core_occupations", "core_tasks", "include_computers")


def count_occupation(scope, soc, title, tasks):
    information = ACTIVITIES["information"]
    if scope == "include_computers":
        information = information | {"4.A.3.b.1"}
    info_count = physical_count = same_count = mapped_count = multi_gwa = 0
    for activities in tasks:
        info = bool(activities & information)
        physical = bool(activities & ACTIVITIES["physical"])
        mapped_count += bool(activities)
        multi_gwa += len(activities) > 1
        info_count += info
        physical_count += physical
        same_count += info and physical
    return dict(scope=scope, soc=soc, title=title, tasks=len(tasks), mapped_tasks=mapped_count,
                multiple_gwa_tasks=multi_gwa,
                information_tasks=info_count, physical_tasks=physical_count, same_task=same_count,
                occupation_has_both=int(info_count > 0 and physical_count > 0))


def rebuild(output):
    tasks = defaultdict(list)
    core = defaultdict(list)
    titles = {}
    for task, _, activities in iter_task_activities():
        soc = task["O*NET-SOC Code"]
        titles[soc] = task["Title"]
        tasks[soc].append(activities)
        if task["Task Type"] == "Core":
            core[soc].append(activities)
    detail, summary = [], []
    for scope in SCOPES:
        pool = core if scope == "core_tasks" else tasks
        occupations = core if scope in {"core_tasks", "all_in_core_occupations"} else tasks
        rows = [count_occupation(scope, soc, titles[soc], pool[soc]) for soc in sorted(occupations)]
        detail.extend(rows)
        both = sum(r["occupation_has_both"] for r in rows)
        within = sum(r["same_task"] > 0 for r in rows)
        summary.append(dict(scope=scope, occupations=len(rows), occupations_with_both=both,
                            occupations_with_same_task=within, occupations_across_tasks_only=both-within,
                            **{k: sum(r[k] for r in rows) for k in (
                                "tasks", "mapped_tasks", "multiple_gwa_tasks", "information_tasks",
                                "physical_tasks", "same_task")}))
    write_csv(output / "occupation_detail.csv", detail)
    write_csv(output / "summary.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "coverage")
    rebuild(parser.parse_args().output)

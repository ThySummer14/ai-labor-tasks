"""Plot the evidence underlying Codex's positive judgments by occupation."""
from figure import plt, set_chinese_font
from pilot import ROOT, read_csv


def draw(folder):
    set_chinese_font()
    rows = [r for r in read_csv(folder / "summary.csv") if r["group"] not in {"全部", "首批", "后四批"}]
    rows.sort(key=lambda r: -(int(r["D"]) + int(r["A"])))
    fig, ax = plt.subplots(figsize=(9.3, 4.7))
    fig.subplots_adjust(left=.27, right=.98, top=.74, bottom=.25)
    fig.text(.04, .91, "模型提出的辅助环节，原文支持多少？", fontsize=19, color="#183638", weight="bold")
    fig.text(.04, .82, "各职业抽取 20 条。柱长表示 Codex 初判可起草或可部分辅助的任务数。", fontsize=10)
    offsets = [0] * len(rows)
    for grade, color in [("产物明示", "#166860"), ("动作明示", "#458082"), ("产物推定", "#A55032")]:
        values = [int(r[grade]) for r in rows]
        ax.barh(range(len(rows)), values, left=offsets, label=grade, color=color, height=.65)
        for i, value in enumerate(values):
            if value:
                ax.text(offsets[i]+value/2, i, str(value), ha="center", va="center", color="white")
        offsets = [x+y for x,y in zip(offsets, values)]
    ax.set_yticks(range(len(rows)), [r["group"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", linewidth=.6, color="#DDE4E2")
    ax.set_axisbelow(True)
    ax.legend(loc="center", bbox_to_anchor=(.5,.144), bbox_transform=fig.transFigure, ncol=3, frameon=False)
    fig.text(.04,.047, "O*NET® 31.0 美国职业任务。证据等级由 Codex 对自身 43 条肯定判断逐条复读后给出。", fontsize=9)
    fig.savefig(folder / "判断与原文依据.png", dpi=160, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw(ROOT / "results/round1")

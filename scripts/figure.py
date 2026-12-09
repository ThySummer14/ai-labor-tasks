"""Draw the task counts for the five selected occupations."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import MultipleLocator

from pilot import ROOT, read_csv


def set_chinese_font():
    for name in ("PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", "Arial Unicode MS", "SimHei"):
        try:
            font_manager.findfont(name, fallback_to_default=False)
        except ValueError:
            continue
        plt.rcParams["font.family"] = name
        break
    else:
        raise SystemExit("请安装任一中文字体，例如 Noto Sans CJK SC，然后重新运行。")


def draw(folder, output):
    set_chinese_font()
    rows = read_csv(folder / "occupation_counts.csv")
    colors = ("#247B76", "#BA5835", "#574C88", "#DCE1E3", "#8C9499")
    fields = ("info_only", "physical_only", "both", "other", "unmapped")
    labels = ("仅信息记录／处理／分析", "仅实物操作／检修等", "两类均有", "其他已映射活动", "无活动映射")
    fig, ax = plt.subplots(figsize=(10.2, 4.9))
    fig.subplots_adjust(left=.265, right=.97, top=.73, bottom=.22)
    fig.text(.045,.92,"五种职业的任务如何分布？",fontsize=21,weight="bold",color="#182D33")
    fig.text(.045,.845,"依据 O*NET® 活动映射计数，每条任务归入一类，数字为任务条数。",fontsize=11,color="#405358")
    offsets = [0] * len(rows)
    for field, label, color in zip(fields, labels, colors):
        values = [int(r[field]) for r in rows]
        if not any(values):
            continue
        ax.barh(range(len(rows)), values, left=offsets, color=color, label=label, height=.62)
        for i, (left, value) in enumerate(zip(offsets, values)):
            if value:
                ax.text(left+value/2,i,str(value),color="#233C42" if field=="other" else "white",
                        ha="center",va="center",fontsize=10,weight="bold")
        offsets = [a+b for a,b in zip(offsets,values)]
    ax.set_yticks(range(len(rows)), [f"{r['occupation']}  ({r['total']})" for r in rows], fontsize=10)
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.set_axisbelow(True)
    ax.grid(axis="x",color="#E8EBEB",lw=.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors="#35494D")
    ax.legend(loc="center", bbox_to_anchor=(.5,.127),bbox_transform=fig.transFigure,
              ncol=4,frameon=False,fontsize=9,handlelength=1.15,columnspacing=1.7)
    fig.text(.045,.052,"数据来源：O*NET 31.0 Database（USDOL/ETA）。五种职业共 139 条任务，各条等权。",fontsize=9,color="#4F6266")
    fig.savefig(output,dpi=165,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "职业任务分布.png")
    args = parser.parse_args()
    draw(args.input, args.output)

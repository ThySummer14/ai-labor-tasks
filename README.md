# 生成式 AI 与劳动过程：文本模型能协助哪一步？

本项目结合马克思主义政治经济学中的劳动过程研究与计算社会科学。我们研究一项职业内部的劳动分工：一条具体任务中，文本模型能协助形成什么产物，哪些观察、执行、核验和决策仍由劳动者完成？美国 O*NET® 职业任务描述是数据来源，劳动者实际采用模型后的行为和结果需要额外证据。

[本轮一页简报（PDF）](outputs/round-01/百条任务研究简报.pdf) · [百条任务研究报告](research/百条任务研究报告.md) · [逐条结果](results/round1/task_results.csv) · [全库分析](research/全库劳动任务分析.md)

## 已完成的工作

仓库保留了 O*NET® 31.0 的五份官方源表、逐文件校验值和分析脚本。从五种职业共 139 条任务中，每个职业抽取 20 条。Codex 已完成 100 条任务编码并逐条复读 43 条肯定判断。其中 32 条能对应原文明确的产物或动作，11 条依赖额外假设。本地 Qwen 对同一批任务做选项顺序对照，交换展示顺序后 72 条改变类别。目前独立人工标注为 0 条。[实验方案](research/百条实验方案.md) · [分组统计](results/round1/summary.csv)

将相同口径扩展到全库的 18,838 条任务后，在有任务描述的 923 种职业中，565 种（61.2%）的活动编码同时覆盖信息处理与实物操作。另把首轮模型判断与活动编码按任务配对：模型判为可起草或可辅助的 9 条中，有 6 条缺少本研究定义的信息活动编码。这 6 条给下一轮人工复核提供了具体问题。[研究报告](research/全库劳动任务分析.md)

## 独立人工复核

1. 读[编码手册](research/编码手册.md)，打开[人工独立标注表](outputs/pilot-01/人工独立标注.xlsx)，另存一份供自己填写。
2. 对 T001 至 T020，每行填写 E 至 G 列：一个类别、一段逐字复制的英文依据、一句中文理由。保留真实的犹豫，证据不足可选 U。先保留这份独立判断，再看模型逐条结果。
3. 用下面的评测命令读取填好的表。程序按稳定编号配对，报告纳入条数、准确率、Macro-F1、Cohen’s κ、各类支持数与混淆矩阵。100 条均已有公开的模型判断，独立复核者应先保存自己的编码。

## 复现

在项目根目录运行。数据分析仅需 Python 3.9 或以上，使用随项目保存的原始文件即可离线重跑。

```sh
python3 scripts/pilot.py
python3 scripts/coverage.py
python3 scripts/compare_coding.py
python3 scripts/round1.py
```

以上命令依次重建五职业试验的派生 CSV、全库分职业统计、首组交叉表和百条实验统计。使用各脚本的 `--help` 查看输出位置选项。绘图需要 Matplotlib 和可用的中文字体，读取 Excel 需要 openpyxl。本次环境为 Python 3.12.9、Matplotlib 3.11.2 和 openpyxl 3.1.5。

```sh
python3 scripts/figure.py
python3 scripts/round1_figure.py
python3 scripts/evaluate.py outputs/pilot-01/人工独立标注.xlsx --predictions results/round1/codex_all100.json
```

将上面最后一个文件名替换为本人已填写的副本。空模板应显示 `paired: 0`、`metrics: null`。也可使用 UTF-8 CSV，列名为 `sample_id,label,evidence,reason`。将其他模型的同结构 JSON 数组交给 `--predictions` 即可复用评测。

## 数据文件

| 文件 | 用途 |
| --- | --- |
| [原始数据清单](data/onet-31.0/manifest.csv) | 五份官方 CSV 的下载地址、行数、SHA-256 |
| [五职业任务明细](results/cohort.csv) | 职业和任务编号、原文、细项与上层活动代码、归组结果 |
| [活动定义](results/activity_definitions.csv) | 纳入两组的九个上层活动代码及英文名称 |
| [分职业统计](results/occupation_counts.csv) / [口径敏感性](results/sensitivity.csv) | 各组任务数和扩大信息活动口径的变化 |
| [评测样本](results/sample.csv) | 100 条任务、稳定编号及组次，无模型答案 |
| [首批模型原始判断](results/codex_wave1.json) | 20 条探索标注，附连续原文与判断理由；独立填写后再打开 |
| [全库汇总](results/coverage/summary.csv) / [逐职业统计](results/coverage/occupation_detail.csv) | 四种口径下的职业并存、单条任务并存与映射覆盖 |
| [首组交叉表](results/coverage/pilot_coding_comparison.csv) | 官方信息活动编码与模型四类判断的配对计数 |

## 许可与署名

分析代码采用 [MIT 许可证](LICENSE)。项目编写的报告、图表、编码手册、标注表和派生数据采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，引用时请标注项目名与使用版本。

英文职业和任务信息来自美国劳工部就业与培训署（USDOL/ETA）的 O*NET 31.0 Database，由 National Center for O*NET Development 开发。O*NET® 是 USDOL/ETA 的商标。原始 CSV 按官方文件保存。本项目选取职业任务，添加了中文职业名、派生分类、样本编号、统计和模型判断。改编由本项目负责，未经 USDOL/ETA 审定。[官方数据库](https://www.onetcenter.org/database.html) · [官方授权说明](https://www.onetcenter.org/license_db.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

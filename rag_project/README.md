# 光电材料课程答疑

本地浏览器原型使用六章讲义检索证据，以 DeepSeek 生成答案。知识树按课堂重点补查缺失的定义、条件和概念衔接证据。《半导体物理学（第 8 版）》有 32 条已核对的 PDF 跳页映射，覆盖清单中的 30 个核心概念。15 道习题只用于评测。

## 本机资料

在仓库根目录（与 `rag_project/` 同级）创建 `光电材料/`，放入 `第一章.pdf` 至 `第六章.pdf`。如需教材跳页，在同一目录放入一份文件名以 `半导体物理学(第8版)` 开头的 PDF，括号用半角字符。请使用你可访问的课程材料。

## 安装与启动

需要 Python 3.13、Poppler（`pdftotext` 和 `pdftoppm`）和 Python 依赖。首次建库会下载固定版本的 BGE 权重。在仓库根目录运行：

```bash
cd rag_project
python3.13 -m venv .runtime
.runtime/bin/python -m pip install -r requirements.txt
.runtime/bin/python ingest.py
.runtime/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

打开 [本地答疑](http://127.0.0.1:8501)。可在侧栏输入 DeepSeek API Key，或由启动环境中的 `DEEPSEEK_API_KEY`、预先配置的 macOS 钥匙串提供。钥匙串设置和 Prompt 对照见 [Prompt 工程联调](Prompt工程联调.md)。

「只查看讲义证据」可以离线验证检索和页码。「提交问题」调用 DeepSeek，返回答案、引用或拒答原因。更改讲义后重新运行 `ingest.py`，以同步索引和 PDF 页码。

已有旧索引的本机可重新执行 `.runtime/bin/python ingest.py`，启用校订后的文本和扩展知识树。逐图映射、四页校订前后对照和三组评测见 [课堂重点知识树验收](benchmarks/课堂重点知识树验收.md)。

## 评测

运行课程回归评测前，将项目使用的习题整理稿放在 `光电材料/output/习题课15题_完整题目与解题过程.md`（相对于仓库根目录）。已有课程回归和外部独立评测数据在本地单独维护。

在侧栏展开「对照评测」可运行 15 道习题和 5 道拒答题，每题在两种模式运行一次。程序保存原始响应、检索证据和待人工打分表。也可在 rag_project 目录运行：

    .runtime/bin/python evaluate.py --retrieval-only
    .runtime/bin/python evaluate.py --case Q01 --case R01
    .runtime/bin/python evaluate.py

第二、三条命令从进程环境或本机钥匙串读取 DeepSeek 凭证。评分时打开对应结果目录的 review.csv，逐行填写 pass 为 1 或 0。答案行核对必要步骤、数值和单位。拒答行核对状态和原因。引用行核对原文是否支持该结论。公式、数字或单位易受文本提取影响时，用源 PDF 复查。完成后执行：

    .runtime/bin/python evaluate.py --score results/运行目录名

summary.json 包含讲义页级证据召回。results 中的评分和输出不包含凭证。历史评测汇总见 [项目报告](报告.md)，讲义抽查见 [校对记录](任务一_讲义抽查与教材定位.md)，后续分工见 [三份更新任务与联调](../更新计划.md)。

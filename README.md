# 光电材料课程答疑

基于第一至第六章讲义的本地课程助教。可以问概念、公式适用条件、前后概念的关系，也可以提交小题和多分问计算题。Streamlit 在本机显示答案和讲义引用，DeepSeek 根据检索到的讲义片段作答。教材链接可直接打开已核对的 PDF 页。

## 新版做了什么

- 逐张核对 44 张课堂重点 PPT 照片，整理出 **48 个课堂重点、10 个前置概念和 38 条关系**。知识树在检索后补查缺少的定义、适用条件和概念衔接证据。
- 校订 **36 页的 39 个讲义片段**，恢复公式、条件和图表说明。向量检索、关键词检索和 DeepSeek 共用校订文本，引用仍指向原 PDF。
- 13 道题的三组对照中，衔接证据找齐从 PR #4 的 **6/7** 提升到 **7/7**。新版回答的引用覆盖了本批全部 12 道可答或部分可答题的指定证据，两道拒答回归均通过。逐题复核中仍有个别表述需要收窄。[验收报告](rag_project/benchmarks/课堂重点知识树验收.md)

## 快速启动

### 1. 准备本机资料

在仓库根目录创建 `光电材料/`。文件名需要和程序约定一致。讲义 PDF 用于建库，教材和习题按需放入。

| 用途 | 仓库根目录下的路径 |
| --- | --- |
| **讲义建库，必需** | `光电材料/第一章.pdf` 至 `光电材料/第六章.pdf` |
| 教材延伸阅读 | `光电材料/半导体物理学(第8版)……pdf`，使用半角括号，目录中只保留一份匹配的教材 PDF |
| 课程习题回归 | `光电材料/output/习题课15题_完整题目与解题过程.md`，使用项目已有的整理稿 |

### 2. 安装和建库

需要 Python 3.13 和 Poppler，`pdftotext`、`pdftoppm` 需在终端可用。以下命令从仓库根目录运行。首次建库会下载固定版本的 BGE 模型。

```bash
cd rag_project
python3.13 -m venv .runtime
.runtime/bin/python -m pip install -r requirements.txt
.runtime/bin/python ingest.py
.runtime/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

已有环境只需重新运行 `.runtime/bin/python ingest.py`，即可用当前校订数据重建索引并启用扩展知识树。

### 3. 打开页面

打开 [本地答疑](http://127.0.0.1:8501)。可以先问「空间电荷区为什么会让 PN 结在光照下产生电压？」并选择 **只查看讲义证据**，验证第四章与第五章的证据和原页跳转。这一步可离线进行。

**提交问题** 会调用 DeepSeek。凭证按侧栏输入、环境变量 `DEEPSEEK_API_KEY`、macOS 钥匙串的顺序读取。[钥匙串配置](rag_project/Prompt工程联调.md#macos-钥匙串)

## 当前架构

```text
六章讲义 PDF → 按页切分和校订 → BGE / FAISS 与 BM25
                                         ↓
学生问题 → 两路召回与 RRF 合并 → 知识树补查 → DeepSeek → 本地校验 → 页面和引用
                                  ↑                                    ↓
                       课堂重点、概念关系和讲义锚点                 教材延伸阅读
```

FAISS 与 BM25 各取最多 15 个候选。RRF 合并后保留 5 个主片段，知识树在这个预算内补证据，随后再补最多 2 个同节相邻片段。系统按证据返回完整答案、部分可答、缺题设或缺讲义依据。15 道课堂习题用于评测，教材的 32 条定位用于延伸阅读。[数据、模块和运行细节](rag_project/README.md)

## 评测与协作

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 复跑课程习题和拒答，比较启用与关闭检索 | [运行与评测说明](rag_project/README.md#运行评测) |
| 检查概念解释、同章和跨章衔接、拒答 | [课堂重点验收报告](rag_project/benchmarks/课堂重点知识树验收.md) · [固定题面](rag_project/benchmarks/ppt_cases.json) · [39 份实际回答](rag_project/benchmarks/ppt_comparison_20261203.json) |
| 接手前端和分问展示 | [前端 Issue #1](https://github.com/17717449078-vp/nlp_rag/issues/1) · [答疑输出约定](rag_project/Prompt工程联调.md#前端接入) |
| 接手测试、评分与报告 | [测试 Issue #2](https://github.com/17717449078-vp/nlp_rag/issues/2) · [历史评测报告](rag_project/报告.md) |
| 查早期方案与抽查记录 | [更新计划](更新计划.md) · [讲义抽查与教材定位](rag_project/任务一_讲义抽查与教材定位.md) |

仓库提交源码、校订文本、概念及页码映射，以及选定的评测记录。课程 PDF、课堂照片、完整本地题集、生成索引、运行输出和凭证按 `.gitignore` 留在本机。

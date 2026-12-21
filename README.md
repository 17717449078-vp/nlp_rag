# 光电材料课程答疑 · RAG

> 空间电荷区为什么会让 PN 结在光照下产生电压？

这个问题要把第四章的 PN 结与第五章的光生电压联系起来。打开本地网页，选第一道示例并点击「仅查讲义」，就能看到两章的证据如何进入同一次检索。展开「检索过程」还可以对照向量与关键词两路排名。

[快速启动](#快速启动) · [检索过程截图](rag_project/preview/ranking.png) · [当前架构](#当前架构) · [运行与评测](rag_project/README.md#运行评测)

![光电材料答疑首页](rag_project/preview/home.png)

## 先选一种用法

| 你想做什么 | 需要准备什么 |
| --- | --- |
| 在本地查概念、公式条件或跨章关系 | Python 3.13 和项目依赖。首次运行下载 BGE 模型，之后可离线检索，无需 API Key。 |
| 生成带引用的解答，处理计算题或多个分问 | 在本地网页配置 DeepSeek。点击回答中的证据编号可核对依据。 |
| 只浏览概念摘要和教材定位 | 按下方静态网页说明启动，无需模型。 |
| 查看原页或重建索引 | 另备对应 PDF 和 Poppler，具体路径见下方说明。 |

## 快速启动

### 1. 启动新版课程助教

仓库已附六章讲义的 [480 条切片和 FAISS 索引](rag_project/artifacts/fa9d8b270a72489287d37395f5512455/) 以及 [15 道课程习题](rag_project/benchmarks/course_exercises.md)。使用 Python 3.13，从仓库根目录运行以下命令。首次检索需要联网下载固定版本的 BGE 模型，之后可离线测试。无需准备 PDF、安装 Poppler 或运行 `ingest.py`。

```bash
cd rag_project
python3.13 -m venv .runtime
.runtime/bin/python -m pip install -r requirements.txt
.runtime/bin/python demo.py
```

打开终端显示的地址，默认是 [本地答疑](http://127.0.0.1:8000/)。已安装上述环境的 Mac 也可以双击仓库根目录的 [启动系统.command](启动系统.command)。Windows 上可用 `py -3.13 -m venv .runtime` 建环境，并将上面的 `.runtime/bin/python` 替换为 `.runtime\Scripts\python.exe`。

- 点第一道样题和「仅查讲义」，查看第四、五章的证据。展开[「检索过程」](rag_project/preview/ranking.png)，移到任一片段即可对照其 FAISS、BM25 和 RRF 排名。
- 「生成解答」会将问题和最多 7 条相关讲义片段发送给 DeepSeek。可在「模型设置」填写临时密钥，或配置 `DEEPSEEK_API_KEY`、macOS 钥匙串。点击回答里的 E 编号查看对应证据。
- 只有本机安装 Poppler 并提供对应 PDF 时才显示原页链接。关闭服务请在启动窗口按 Control + C。
- 检索回归可运行 `.runtime/bin/python evaluate.py --retrieval-only`。旧版 Streamlit 仍可用 `.runtime/bin/python -m streamlit run app_update.py --server.address 127.0.0.1 --server.port 8501` 启动。

### 2. 静态网页测试

在 `rag_project/` 运行 `python3 -m http.server 8001 --bind 127.0.0.1 --directory docs`，打开 [静态网页](http://127.0.0.1:8001/)。浏览器从 [kb_public.json](rag_project/docs/data/kb_public.json) 读取 58 个概念摘要和 32 条教材定位。双击 HTML 可能只显示内置示例。修改知识树后用 `python3 build_static_kb.py` 重新导出。要评测 480 条切片的混合检索，请使用上面的新版网页或评测命令。

### 3. 可选的原页查看和重建

在仓库根目录创建 `光电材料/`，按需放入以下资料。查看原页需要 Poppler 的 `pdftoppm`。只有重建索引时才需六章 PDF 齐全，并使用 `pdftotext`。程序会核对本地已有讲义与索引的哈希值。

| 用途 | 仓库根目录下的路径 |
| --- | --- |
| **重建索引或查看原页** | `光电材料/第一章.pdf` 至 `光电材料/第六章.pdf` |
| 教材延伸阅读 | `光电材料/半导体物理学(第8版)……pdf`，使用半角括号，目录中只保留一份匹配的教材 PDF |
| 课程习题回归 | `光电材料/output/习题课15题_完整题目与解题过程.md`，可选，有此文件时优先使用它 |

需要重建时在 `rag_project/` 运行 `.runtime/bin/python ingest.py`。本地重建会更新 `artifacts/active`，请勿单独提交指向本地索引的指针。

## 当前架构

```text
六章讲义 PDF → 按页切分和校订 → BGE / FAISS 与 BM25
                                         ↓
学生问题 → 两路召回与 RRF 合并 → 知识树补查 → DeepSeek → 本地校验 → 页面和引用
                                  ↑                                    ↓
                       课堂重点、概念关系和讲义锚点                 教材延伸阅读
```

FAISS 与 BM25 各取最多 15 个候选。RRF 合并后保留 5 个主片段，知识树在这个预算内补证据，随后再补最多 2 个同节相邻片段。系统按证据返回完整答案、部分可答、缺题设或缺讲义依据。15 道课堂习题用于评测，教材的 32 条定位用于延伸阅读。[数据、模块和运行细节](rag_project/README.md)

## 课堂重点与评测结果

- 逐张核对 44 张课堂重点 PPT 照片，整理出 **48 个课堂重点、10 个前置概念和 38 条关系**。知识树在检索后补查缺少的定义、适用条件和概念衔接证据。
- 校订 **36 页的 39 个讲义片段**，恢复公式、条件和图表说明。向量检索、关键词检索和 DeepSeek 共用校订文本，引用仍指向原 PDF。
- 13 道题的三组对照中，7 道衔接题中，找齐证据的比例从基线版本的 **6/7** 提升到 **7/7**。新版回答的引用覆盖了本批全部 12 道可答或部分可答题的指定证据，两道拒答回归均通过。逐题复核中仍有个别表述需要收窄。[验收报告](rag_project/benchmarks/课堂重点知识树验收.md)

## 评测与协作

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 复跑课程习题和拒答，比较启用与关闭检索 | [运行与评测说明](rag_project/README.md#运行评测) |
| 检查概念解释、同章和跨章衔接、拒答 | [课堂重点验收报告](rag_project/benchmarks/课堂重点知识树验收.md) · [固定题面](rag_project/benchmarks/ppt_cases.json) · [39 份实际回答](rag_project/benchmarks/ppt_comparison_20261203.json) |
| 接手前端和分问展示 | [前端 Issue #1](https://github.com/17717449078-vp/nlp_rag/issues/1) · [答疑输出约定](rag_project/Prompt工程联调.md#前端接入) |
| 接手测试、评分与报告 | [测试 Issue #2](https://github.com/17717449078-vp/nlp_rag/issues/2) · [历史评测报告](rag_project/报告.md) |
| 查早期方案与抽查记录 | [更新计划](更新计划.md) · [讲义抽查与教材定位](rag_project/任务一_讲义抽查与教材定位.md) |

仓库提交源码、校订文本、概念及页码映射，以及选定的评测记录。课程 PDF、课堂照片、其他本地题集、模型缓存、本地重建的索引、运行输出和凭证按 `.gitignore` 留在本机。

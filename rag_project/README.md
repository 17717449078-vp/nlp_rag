# 实现与评测说明

[返回项目首页](../README.md)查看安装、课程资料和 DeepSeek 配置。以下命令从 `rag_project/` 运行。

## 数据与代码

| 模块 | 职责 |
| --- | --- |
| [`ingest.py`](ingest.py) · [`lecture_corrections.json`](lecture_corrections.json) | 提取六章讲义。按 PDF 页和段落切块，目标约 500 字符，上限 650 字符，并受 BGE 的 512 token 上限约束。按原片段 ID 应用校订，保留原始提取和原页。 |
| [`embedding.py`](embedding.py) · [`retrieval.py`](retrieval.py) | BGE small zh v1.5 生成 512 维向量，FAISS 做语义检索。BM25 使用中文双字词元及英文、数字等词元。RRF 合并，去重后选主片段。 |
| [`lecture_concepts.py`](lecture_concepts.py) · [`lecture_concepts.json`](lecture_concepts.json) | 按名称和别名匹配概念。单概念题补定义与适用条件，命中已登记关系的衔接题补前置概念、连接理由和后续概念。通过锚点取出相应讲义片段。 |
| [`ppt_review.json`](ppt_review.json) · [`textbook_concepts.json`](textbook_concepts.json) | 记录 44 张照片对应的讲义页及 32 条教材定位。教材映射负责页面跳转。 |
| [`qa.py`](qa.py) · [`prompt.txt`](prompt.txt) · [`model_api.py`](model_api.py) | 问题和编号讲义片段交给 DeepSeek。Prompt 定义概念、小题和分问的答法。本地代码校验 JSON、分问顺序、状态和引用编号。 |
| [`app.py`](app.py) · [`sources.py`](sources.py) | Streamlit 提供提问、讲义片段预览、答案与缺项展示、讲义原页及教材跳转。 |

建库将讲义清单、片段和 FAISS 索引写入 `artifacts/<索引ID>/`，由 `artifacts/active` 指定页面正在使用的版本。BM25 在应用加载时用同一版片段文本构建。讲义或校订发生变化后，用 `ingest.py` 重建。当前知识树补查依赖命中已登记的概念别名，纯描述性问法仍由混合检索兜底。模型回答的出处支持程度通过评测复核。

## 运行评测

### 固定样例与检索测试

已建库时可离线运行。下面第一条执行 10 项检索与校订单元测试，第二条验证 8 个固定答疑样例。

```bash
.runtime/bin/python -m unittest test_concept_links test_lecture_concepts
.runtime/bin/python prompt_eval.py --output results/prompt-fixtures-local.json
```

### 课程习题与拒答回归

[首页资料表](../README.md#1-准备本机资料)列出所需的习题整理稿。全量对照用 15 道课堂习题和 5 道拒答题比较启用与关闭检索。Streamlit 侧栏和以下 CLI 共用评测入口。

```bash
.runtime/bin/python evaluate.py --retrieval-only
.runtime/bin/python evaluate.py --case Q01 --case R01
.runtime/bin/python evaluate.py
```

第一条只统计讲义证据召回。后两条使用环境变量或本机钥匙串中的 DeepSeek 凭证。程序会打印本次输出目录。在对应的 `review.csv` 中补齐人工评分，再用 `.runtime/bin/python evaluate.py --score` 加上该目录路径汇总。题面、模型回复和证据保存在 `raw.jsonl`，检索证据覆盖见 `summary.json`。

### 概念与知识树对照

[课堂重点验收](benchmarks/课堂重点知识树验收.md)覆盖单概念、同章跨节、跨章、易混概念和拒答。三组共用同一批题、同一 Prompt 和每题最多 5 个主片段加 2 个邻页片段。第一组复现 PR #4 的原讲义文本和两条关系，第二组只替换校订文本，第三组再启用扩展知识树。

```bash
.runtime/bin/python ingest.py --raw --no-activate
.runtime/bin/python ingest.py --no-activate
```

把终端分别打印的第一、第二个索引 ID 填入下面两项。默认仅复跑检索与证据覆盖，加 `--online` 同时调用 DeepSeek 复跑回答和引用。

```bash
.runtime/bin/python benchmark_ppt.py \
  --baseline 原始索引ID --corrected 校订索引ID \
  --output /tmp/ppt-comparison.json
```

[题面与评分要点](benchmarks/ppt_cases.json) · [实测答案与引用](benchmarks/ppt_comparison_20261203.json) · [Prompt 联调与前端格式](Prompt工程联调.md)

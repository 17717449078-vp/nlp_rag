# Prompt 工程联调

答疑入口使用一份 Prompt，按概念、小题和多步骤题组织回答。主评测分别检查概念解释与前后概念衔接。`prompt_cases.json` 现含 8 个开发用例，含原 6 道初测题及新增的 2 道概念衔接题。习题、小计算和部分可答用例用于专项回归。

## 前端接入

`answer_question()` 继续返回 `status`、`answer`、`citations`、`reason` 和本地 `evidence`。明确分问时可带 `parts`。

| 状态 | 页面展示 |
| --- | --- |
| `answered` | 显示答案和引用，可按 `parts` 展开多个分问 |
| `partial` | 显示可答内容和缺项，按分问状态区分哪些已答 |
| `missing_conditions` | 显示题面需要补充的条件 |
| `insufficient_evidence` | 显示缺少的讲义依据，并提供已检索片段 |

`parts` 中每项包含 `id`、`status`、`answer`、`evidence_ids` 和 `reason`。`evidence_ids` 对应本次结果 `evidence` 的键。输入存在连续的阿拉伯数字分问编号时，答疑入口会把编号传给模型，并校验分问数量和顺序。讲义文件、章节和页码从本地 `evidence` 取值。API 失败继续由 `ModelError` 处理。

在项目目录生成带真实本地片段元数据的固定结果。前端可以取 `C01`（正常概念）和 `M02`（部分可答）联调：

```bash
.runtime/bin/python prompt_eval.py --output results/prompt-fixtures-local.json
```

## 测试组复跑

在已建立讲义索引的环境中运行。以下是 GitHub 首版 Prompt 与工作区新版 Prompt 的对照。从仓库根目录运行：

```bash
baseline_file=$(mktemp -t nlp-rag-prompt-old)
git show 4761faa:rag_project/prompt.txt > "$baseline_file"
cd rag_project
.runtime/bin/python prompt_eval.py --baseline-prompt "$baseline_file"
```

对同一道题固定讲义片段、模型、输入与生成参数，只替换 Prompt。两组各保留首次返回并经过同一基础校验，另计是否输出完整分问，避免重试掩盖差异。JSONL 记录 Prompt 版本、证据 ID、状态、原始返回和逐题评分要点。答案、公式条件和引用是否支持结论按评分要点复核。正式评测另用留出的外部题。

## 概念解释与前后衔接

概念解释用 C01、C02 检查定义、原因与适用条件。概念衔接用 C03、C04 检查前置概念、连接理由和后续概念。两个新增用例各提供两处讲义证据。

| 用例 | 概念顺序 | 评分重点 |
| --- | --- | --- |
| C03 | 第一章禁带宽度 → 第五章本征吸收阈值 | 说明带隙为何是带间跃迁所需的最小光子能量 |
| C04 | 第二章热平衡浓度乘积 → 第三章准费米能级 | 说明光注入破坏热平衡，以及导带与价带各自近似平衡时为何可分别描述 |

单独验证上述两题时，在对照命令末尾加 `--case C03 --case C04`。该补测实际发出 4 次 DeepSeek 请求。两个版本都在 2/2 题讲清核心衔接关系并引用了对应两处讲义。正式报告仍需分别统计概念解释和概念衔接，在同章跨节和跨章实例上增加独立样本。

## 已完成的初测

同一组 6 道开发题跑了两轮真实 DeepSeek 对照，每轮 12 次请求。首轮新旧 Prompt 都在缺讲义公式的 M02 算出了扩散长度。加强分问、缺项和逐问证据要求后，使用相同题目及证据复跑。

| 最终对照 | 旧 Prompt | 新 Prompt |
| --- | ---: | ---: |
| 首次返回通过基础 JSON 与引用编号校验 | 6/6 | 6/6 |
| 整体状态与预期一致 | 5/6 | 6/6 |
| 编号大题返回完整 `parts` | 0/2 | 2/2 |

- M02 新版给出第 1 问的净复合率 `3.0×10¹⁷ cm⁻³ s⁻¹`，第 2 问标明缺扩散长度的讲义公式。M01 两问数值及单位正确。
- C02 新版正确说明热平衡、非简并及不能直接套用到非平衡态，但额外给出的浓度乘积趋势超出固定证据。测试组仍要逐条核对引用是否支持结论。以上是开发题结果。
- 本地已验证 6 个固定样例、非法或多余引用、编号分问漏项时的一次格式重试、凭证读取顺序和 Streamlit 的概念／部分可答展示。

最终 12 条初测响应见 [Prompt 对照原始结果](prompt_ab_result.jsonl)。概念衔接补测的 4 条响应见 [概念衔接对照结果](prompt_concept_link_result.jsonl)。旧／新 Prompt 版本为 `dfff4f7fa6c4` 和 `27c71954ce55`。

## macOS 钥匙串

本地需要长期复用 DeepSeek Key 时，在自己的 Mac 终端执行一次，按隐藏提示输入并确认：

```bash
/usr/bin/security add-generic-password -U -a deepseek -s org.nlp-rag.deepseek -w
```

应用按页面显式输入、`DEEPSEEK_API_KEY`、macOS 钥匙串的顺序加载。评测脚本复用同一个客户端。登录钥匙串应可用，macOS 如提示授权，按你的账户设置确认。

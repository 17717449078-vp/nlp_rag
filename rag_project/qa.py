import hashlib
import json
import re

from model_api import MAX_TOKENS, ModelError
from sources import PROJECT

PROMPT = (PROJECT / "prompt.txt").read_text(encoding="utf-8")
PROMPT_VERSION = hashlib.sha256(PROMPT.encode()).hexdigest()[:12]
STATES = {"answered", "insufficient_evidence", "missing_conditions"}
MARKER = re.compile(r"\[(E\d+)\]")


def parse_answer(content, evidence_ids, mode):
    try:
        answer = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("返回为空或无法解析为 JSON") from exc
    if not isinstance(answer, dict):
        raise ValueError("JSON 顶层必须是对象")
    status = answer.get("status")
    body = answer.get("answer")
    reason = answer.get("reason")
    citations = answer.get("citations")
    if not isinstance(status, str) or status not in STATES:
        raise ValueError("status 无效")
    if not isinstance(body, str) or not isinstance(reason, str) or not isinstance(citations, list):
        raise ValueError("answer、reason 或 citations 类型错误")
    if status != "answered":
        if not reason.strip() or body.strip() or citations:
            raise ValueError("拒答需填写 reason，且 answer 与 citations 应为空")
        return answer
    if not body.strip() or reason.strip():
        raise ValueError("有答案时应填写 answer，且 reason 应为空")
    for citation in citations:
        if (
            not isinstance(citation, dict)
            or not isinstance(citation.get("evidence_id"), str)
            or not isinstance(citation.get("claim"), str)
            or not citation["claim"].strip()
        ):
            raise ValueError("引用须包含 evidence_id 和 claim")
    cited = {citation["evidence_id"] for citation in citations}
    mentioned = set(MARKER.findall(body))
    if mode == "rag":
        if not cited or not cited <= evidence_ids or cited != mentioned:
            raise ValueError("引用必须与正文对应，且只能使用本次检索提供的编号")
    elif cited or mentioned:
        raise ValueError("基线答案的引用列表与正文引用标记应为空")
    return answer


def answer_question(question, service, retriever=None, *, mode="rag"):
    question = question.strip()
    if not question:
        raise ValueError("请输入问题。")
    if mode not in {"rag", "baseline"} or (mode == "rag" and retriever is None):
        raise ValueError("问答模式或检索器配置无效。")

    primary, extra = retriever.search(question) if mode == "rag" else ([], [])
    evidence = {
        f"E{i}": chunk for i, chunk in enumerate([*primary, *extra], 1)
    }
    payload = {
        "mode": mode,
        "question": question,
        "evidence": [
            {"id": key, "section": chunk["section"], "text": chunk["text"]}
            for key, chunk in evidence.items()
        ],
    }
    base = {
        "prompt_version": PROMPT_VERSION, "mode": mode,
        "primary_ids": [chunk["id"] for chunk in primary],
        "evidence": evidence, "attempts": [],
    }
    if mode == "rag" and not evidence:
        return {
            **base, "model": None, "status": "insufficient_evidence",
            "answer": "", "citations": [], "reason": "没有检索到可用的讲义片段。",
        }

    max_tokens = MAX_TOKENS
    for _ in range(2):
        content, finish, model, usage = service.generate(PROMPT, payload, max_tokens=max_tokens)
        base["attempts"].append({"content": content, "finish_reason": finish, "model": model, "usage": usage})
        try:
            if finish == "length":
                raise ValueError("生成达到长度上限")
            if finish not in {"stop", None}:
                raise ValueError("生成提前停止")
            parsed = parse_answer(content, set(evidence), mode)
            return {**base, **parsed, "model": model}
        except ValueError as exc:
            payload["format_correction"] = str(exc)
            if finish == "length":
                max_tokens = MAX_TOKENS * 2
            last_error = exc
    error = ModelError(f"DeepSeek 返回未通过校验。{last_error}。请重试。")
    error.attempts = base["attempts"]
    raise error

#!/usr/bin/env python3
"""
从获准展示的结构化知识文件构建静态网页使用的脱敏知识库。
注意：严禁读取原始讲义 PDF 或未脱敏原文索引，确保私有讲义版权安全。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_FILE = ROOT / "docs" / "data" / "kb_public.json"


def load_json_safe(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    lecture_raw = load_json_safe(ROOT / "lecture_concepts.json", [])
    textbook_raw = load_json_safe(ROOT / "textbook_concepts.json", [])
    links_raw = load_json_safe(ROOT / "concept_links.json", {})

    # 兼容 list 或 dict 格式的 lecture_concepts.json
    items = lecture_raw if isinstance(lecture_raw, list) else lecture_raw.get("nodes", lecture_raw.get("concepts", []))

    if not items:
        raise ValueError("讲义知识点为空，请检查 lecture_concepts.json")
    if isinstance(lecture_raw, dict) and "links" in lecture_raw:
        links_raw = lecture_raw["links"]

    evidence_items = []
    for idx, item in enumerate(items, start=1):
        # 仅导出脱敏后的知识点摘要、章节与页码，不导出完整讲义原文
        summary = (
            item.get("summary")
            or item.get("definition")
            or item.get("description")
            or item.get("quote", "")[:140]
        )
        chapter = item.get("chapter", "课程讲义")
        page = item.get("page") or item.get("pdf_page", 1)
        keywords = item.get("keywords") or []
        if isinstance(lecture_raw, dict) and "nodes" in lecture_raw:
            # 定义引用使用讲义的章内 PDF 页码。
            source, number, _ = item["evidence"]["definition"][0].split(":")
            chapter = f"第{int(source.removeprefix('lecture-'))}章"
            page = int(number)
            keywords = [item["name"], *item.get("aliases", [])]
        if isinstance(keywords, str):
            keywords = [k.strip() for k in keywords.split(",") if k.strip()]

        evidence_items.append(
            {
                "evidence_id": item.get("id") or f"E{idx:03d}",
                "chapter": chapter,
                "section": item.get("section") or item.get("title") or item.get("name", "核心知识点"),
                "page": page,
                "summary": summary.strip(),
                "keywords": keywords,
            }
        )

    tb_items = textbook_raw if isinstance(textbook_raw, list) else textbook_raw.get("concepts", [])
    textbook_concepts = [
        {
            "name": c.get("name", ""),
            "section": c.get("section", ""),
            "pdf_page": c.get("pdf_page") or c.get("page", 1),
            "keywords": c.get("keywords", c.get("aliases", [])),
        }
        for c in tb_items
        if c.get("name")
    ]

    payload = {
        "meta": {
            "course": "光电材料 · 智能课堂",
            "retrieval_mode": "browser_keyword_summary",
            "note": "静态版仅包含获准展示的知识点摘要与页码定位，不包含讲义原文。",
        },
        "evidence": evidence_items,
        "textbook_concepts": textbook_concepts,
        "concept_links": links_raw,
    }

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成脱敏静态知识库：{OUT_FILE}（共 {len(evidence_items)} 条知识点）")


if __name__ == "__main__":
    main()

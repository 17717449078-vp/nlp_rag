import json
import re
from collections import defaultdict

from embedding import DIMENSION, MAX_TOKENS, MODEL, REVISION, load_model
from ingest import digest

import numpy as np
from sources import ARTIFACTS, LECTURES, normalized

QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："
TERM = re.compile(r"[\u3400-\u9fff]+|[A-Za-z0-9]+(?:[_./^-][A-Za-z0-9]+)*|[λΔμρτσφϕΩ]+")
SUBSCRIPT = re.compile(r"([A-Za-z])_\{([A-Za-z0-9]+)\}")


def tokens(text):
    text = SUBSCRIPT.sub(r"\1_\2", normalized(text))
    result = []
    for term in TERM.findall(text):
        if "\u3400" <= term[0] <= "\u9fff":
            result.extend(term[i:i + 2] for i in range(max(1, len(term) - 1)))
        else:
            result.append(term.casefold())
    return result


def fuse(semantic, lexical):
    scores = defaultdict(float)
    for ranking in (semantic, lexical):
        for rank, index in enumerate(ranking, 1):
            scores[index] += 1 / (60 + rank)
    semantic_rank = {index: rank for rank, index in enumerate(semantic)}
    return sorted(scores, key=lambda i: (-scores[i], semantic_rank.get(i, len(semantic)), i))


def active_generation():
    try:
        value = (ARTIFACTS / "active").read_text(encoding="ascii").strip()
    except FileNotFoundError as exc:
        raise FileNotFoundError("请先运行 python ingest.py 建立讲义索引。") from exc
    if not re.fullmatch(r"[0-9a-f]{32}", value):
        raise ValueError("索引版本无效，请重新运行 ingest.py。")
    return value


class Retriever:
    def __init__(self, generation=None):
        import faiss
        from rank_bm25 import BM25Okapi

        directory = ARTIFACTS / (generation or active_generation())
        metadata = json.loads((directory / "lectures.json").read_text(encoding="utf-8"))
        if (metadata["embedding_model"], metadata.get("embedding_revision"), metadata["dimension"]) != (MODEL, REVISION, DIMENSION):
            raise ValueError("向量配置有变更，请重建索引。")
        if metadata["sources"] != {source: digest(path) for source, path in LECTURES.items()}:
            raise ValueError("讲义 PDF 有变更，请重建索引以保证引用正确。")
        self.generation = metadata["generation"]
        self.chunks = metadata["chunks"]
        self.vector_index = faiss.read_index(str(directory / "lectures.faiss"))
        if self.vector_index.ntotal != len(self.chunks) or self.vector_index.d != DIMENSION:
            raise ValueError("索引与片段清单不匹配，请重建索引。")
        lexical_tokens = [tokens(chunk["text"]) for chunk in self.chunks]
        self.term_sets = [set(entries) for entries in lexical_tokens]
        self.lexical = BM25Okapi(lexical_tokens)
        self.model = load_model()
        faiss.omp_set_num_threads(1)
        self.by_page = defaultdict(list)
        for chunk in self.chunks:
            self.by_page[chunk["source_id"], chunk["page"]].append(chunk)

    def search(self, question):
        query = QUERY_PREFIX + question
        if len(self.model.tokenizer.encode(query, verbose=False)) > MAX_TOKENS:
            raise ValueError("问题过长，请精简后再试。")
        vector = self.model.encode([query], normalize_embeddings=True, convert_to_numpy=True).astype("float32")
        if not np.isfinite(vector).all():
            raise ValueError("问题向量包含无效数值。")
        _, neighbors = self.vector_index.search(vector, 15)
        semantic = [int(index) for index in neighbors[0] if index >= 0]
        query_terms = set(tokens(question))
        scores = self.lexical.get_scores(sorted(query_terms))
        matching = [i for i, terms in enumerate(self.term_sets) if terms & query_terms]
        lexical = sorted(matching, key=lambda i: (-scores[i], i))[:15]

        primary = []
        seen = set()
        for index in fuse(semantic, lexical):
            chunk = self.chunks[index]
            signature = " ".join(normalized(chunk["quote"]).split())
            if signature not in seen:
                primary.append(chunk)
                seen.add(signature)
            if len(primary) == 5:
                break

        selected = {chunk["id"] for chunk in primary}
        supplemental = []
        for chunk in primary[:2]:
            if chunk["part"] == 0:
                adjacent = self.by_page.get((chunk["source_id"], chunk["page"] - 1), [])
                candidates = adjacent[-1:]
            else:
                candidates = []
            if chunk["part"] == chunk["page_parts"] - 1:
                adjacent = self.by_page.get((chunk["source_id"], chunk["page"] + 1), [])
                candidates += adjacent[:1]
            for candidate in candidates:
                if candidate["id"] not in selected and candidate["section"] == chunk["section"]:
                    supplemental.append(candidate)
                    selected.add(candidate["id"])
                    break
        return primary, supplemental

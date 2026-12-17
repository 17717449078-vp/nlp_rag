"""Recheck retrieval locally. Only --online plus an explicit output path triggers generation."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


class Evidence:
    """Capture the exact passages once, then let the official QA function build its payload."""
    def __init__(self, case, retriever):
        if 'fixed' not in case:
            self.pair = retriever.search(case['question'])
            return
        primary = []
        for name in case['fixed']:
            items = [v for k, v in retriever.by_id.items()
                     if k == name or (name.endswith('*') and k.startswith(name[:-1]))]
            if not items:
                raise ValueError('Missing fixture: ' + name)
            primary.extend(items)
        if len(case['fixed']) > 1:
            # Only the positive controls add the square root lost in PDF text extraction.
            n = next(i for i, v in enumerate(primary) if v['id'] == 'lecture-3:53:2')
            text = primary[n]['text'] + '\n【第三章 PDF 第 53 页图中公式转写】L_p = √(D_p τ)。'
            primary[n] = dict(primary[n], text=text, transcribed=True)
        self.pair = primary, []

    def search(self, question):
        return self.pair


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--group', choices=['formal','fixed','regression','all'], default='all')
    cli.add_argument('--online', action='store_true', help='billable DeepSeek run')
    cli.add_argument('--output', type=Path, help='new JSONL path, never overwrites')
    cli.add_argument('--cache', type=Path, help='existing BGE hub cache')
    args = cli.parse_args()
    if args.online and not (args.output and os.environ.get('DEEPSEEK_API_KEY')):
        cli.error('Online mode requires DEEPSEEK_API_KEY and a new --output path')
    if args.output and args.output.exists():
        cli.error('Output exists')
    if not args.online:
        os.environ['HF_HUB_OFFLINE'] = '1'
    import embedding
    if args.cache:
        embedding.CACHE = args.cache.resolve()
    if os.name == 'nt':
        import faiss
        import numpy as np
        native = faiss.read_index
        def read_path(path, *args):
            if not isinstance(path, (str, os.PathLike)):
                return native(path, *args)
            return faiss.deserialize_index(np.frombuffer(Path(path).read_bytes(), dtype=np.uint8).copy())
        faiss.read_index = read_path
    from retrieval import Retriever
    from qa import answer_question, PROMPT_VERSION
    from model_api import DeepSeek, ModelError, MODEL, MAX_TOKENS

    def read(name):
        return json.loads((HERE/name).read_text(encoding='utf8'))
    old = {x['id']:x for line in (HERE/'observations.jsonl').read_text(encoding='utf8').splitlines()
           if (x:=json.loads(line))['mode']=='rag'}
    cases = [q for q in read('questions.json') if args.group in [q['batch'],'all']]
    version = read('version.json')['runs']['formal']
    retriever = Retriever()
    if (retriever.generation, PROMPT_VERSION, MODEL, MAX_TOKENS) != (
        version['index'],version['prompt'],version['model'],version['max_tokens']):
        raise SystemExit('Model, prompt or index mismatch')
    service = DeepSeek() if args.online else None
    output = args.output.open('x',encoding='utf8') if args.output else None
    changes = []
    try:
        for q in cases:
            ev = Evidence(q,retriever)
            prim, extra = ev.pair
            observed = dict(primary=[c['id'] for c in prim], extra=[c['id'] for c in extra])
            prev = old[q['id']]
            if (observed['primary'] != prev['primary'] or
                    observed['primary'] + observed['extra'] != list(prev['evidence'].values())):
                changes.append(q['id'])
                if args.online:
                    raise SystemExit('Retrieval mismatch: '+q['id'])
            if not args.online:
                if output:
                    print(json.dumps(dict(id=q['id'],**observed),ensure_ascii=False),file=output)
                continue
            for mode in ['rag'] if q['batch']=='fixed' else ['rag','baseline']:
                try:
                    row = answer_question(q['question'],service,ev,mode=mode)
                except ModelError as exc:
                    if not getattr(exc,'attempts',None):
                        raise
                    row = dict(status='error',error=str(exc),attempts=exc.attempts)
                row.update(id=q['id'],question=q['question'],mode=mode,batch=q['batch'],
                           generation=retriever.generation,prompt_version=PROMPT_VERSION)
                print(json.dumps(row,ensure_ascii=False),file=output,flush=True)
    finally:
        if output:
            output.close()
    print('Cases:',len(cases),'Changed retrieval:',changes)
    if changes:
        raise SystemExit(1)


if __name__=='__main__':
    main()

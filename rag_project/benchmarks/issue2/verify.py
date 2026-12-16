"""Recompute results offline from reviewed records. Uses only the Python standard library."""
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(test, label):
    if not test:
        raise ValueError(label)


def ratio(values):
    return [sum(values), len(values)]


def summarize(rows):
    answer, boundary, recall, cited, auto, complete = [], [], [], [], [], []
    errors = omissions = invented = 0
    labels = Counter()
    for r in rows:
        g, q, a = r['batch'], r['id'], r['review']
        labels[a['flag']] += 1
        (answer if g == 'fixed' or r['expected'] == 'answered' else boundary).append(a['pass'])
        if r['mode'] == 'rag' and g != 'fixed':
            auto.extend(r['hits'])
        if r['status'] == 'error':
            errors += 1
            continue
        invented += int(a['fake'] == '是')
        recall.extend(a['points'])
        if r['group'] in ('同章跨节', '跨章衔接') and a['points']:
            complete.append(int(all(a['points'])))
        cited.extend(a['citations'])
        cited.extend([0] * a['miss'])
        omissions += a['miss']
    return dict(n=len(rows), answers=ratio(answer), refusals=ratio(boundary),
                recall=ratio(recall), citation=ratio(cited), links=ratio(complete),
                automatic=ratio(auto), uncited=omissions, fabricated=invented,
                errors=errors, causes=dict(sorted(labels.items())))


def compute():
    cases = json.loads((HERE/'questions.json').read_text(encoding='utf8'))
    records = [json.loads(line) for line in (HERE/'observations.jsonl').read_text(encoding='utf8').splitlines()]
    groups, seen = defaultdict(list), set()
    targets = {(q['id'], m) for q in cases for m in (['rag'] if q['batch']=='fixed' else ['rag','baseline'])}
    qs = {q['id']:q for q in cases}
    require(len(qs)==len(cases)==54 and len(targets)==104, 'question count')
    pairs = defaultdict(dict)
    for r in records:
        key = (r['id'],r['mode'])
        require(key in targets and key not in seen, str(key))
        seen.add(key)
        q = qs[r['id']]
        for field in ('group','batch','expected'):
            require(q[field]==r[field],field)
        rev = r['review']
        require(rev['pass'] in [0,1] and rev['miss']>=0,str(key))
        require(r['mode']=='rag' or not (r['evidence'] or r['citations']), 'baseline evidence')
        require(all(c['evidence_id'] in r['evidence'] for c in r['citations']), 'citation ID')
        if r['batch']!='fixed' and r['mode']=='rag':
            ids = set(r['primary'] if r['batch']=='regression' else r['evidence'].values())
            hits = [int(bool(ids.intersection(p['ids']))) for p in q['points']]
            require(hits==r['hits'], 'evidence positions '+str(key))
            if r['status']!='error':
                require(len(hits)==len(rev['points']) and all(0<=h<=v for h,v in zip(rev['points'],hits)), 'evidence review')
                require(len(r['citations'])==len(rev['citations']), 'citation review')
        if r['batch']=='formal' and r['expected']=='answered':
            pairs[r['id']][r['mode']] = rev['pass']
        for typ in ['全部', r['group']]:
            groups[r['batch'], r['mode'],typ].append(r)
    require(seen==targets,'missing output')
    report = {}
    for (batch,mode,typ), group in groups.items():
        report.setdefault(batch,{}).setdefault(mode,{})[typ] = summarize(group)
    report['pairs']={k:[i for i,v in pairs.items() if (v['rag'],v['baseline'])==t]
                     for k,t in [('both',(1,1)),('rag_only',(1,0)),('baseline_only',(0,1)),('neither',(0,0))]}
    return report


if __name__=='__main__':
    result = compute()
    saved = json.loads((HERE/'metrics.json').read_text(encoding='utf8'))
    require(result==saved, 'metric mismatch')
    print(json.dumps(result,ensure_ascii=False,indent=2))

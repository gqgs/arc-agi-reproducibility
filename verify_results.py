"""Independent post-completion scoring. Run after restoring pinned ARC-AGI repo."""
from pathlib import Path
from fractions import Fraction
import json, hashlib, subprocess
root=Path(__file__).resolve().parent
dataset=root/'ARC-AGI'
assert subprocess.check_output(['git','-C',str(dataset),'rev-parse','HEAD'],text=True).strip()=='399030444e0ab0cc8b4e199870fb20b863846f34'
assert not subprocess.check_output(['git','-C',str(dataset),'status','--porcelain'],text=True).strip()
files={p.stem:p for p in (dataset/'data/evaluation').glob('*.json')}
assert len(files)==400
manifests=[json.loads((root/(n+'-predictions.json')).read_text()) for n in ['19m_transformer','300k_cogcore','router']]
# Before accessing outputs, validate every prediction row and exact coverage.
for m in manifests:
    assert m.keys()==files.keys()
    assert sum(row['queries'] for row in m.values())==419
for k in files:
    assert len({m[k]['queries'] for m in manifests})==1
    for m in manifests[:2]:
        assert len(m[k]['attempts'])==m[k]['queries']
        assert all(len(a)==2 for a in m[k]['attempts'])
    a=manifests[2][k]['attempts']
    assert a is None or (len(a)==manifests[2][k]['queries'] and all(len(x)==2 and x[0]==x[1] for x in a))
# Read ground truth only after these guards.
answers={k:[t['output'] for t in json.loads(p.read_text())['test']] for k,p in files.items()}
assert sum(map(len,answers.values()))==419
assert all(len(answers[k])==m[k]['queries'] for m in manifests for k in files)
big,small,router=manifests
hybrid={k: (big[k] if router[k]['attempts'] is None else router[k]) for k in files}
def score(m):
    out={}
    for tries in (1,2):
        counts={k:sum(any(pred==ans for pred in cand[:tries]) for cand,ans in zip(m[k]['attempts'],answers[k])) for k in files}
        out[f'task_averaged_pass{tries}']=float(sum(Fraction(n,len(answers[k])) for k,n in counts.items())/len(files))
        out[f'strict_task_pass{tries}']=float(Fraction(sum(n==len(answers[k]) for k,n in counts.items()),len(files)))
        out[f'query_pass{tries}']=sum(counts.values())
    return out
result={label:score(m) for label,m in zip(['19m','305k','hybrid'],[big,small,hybrid])}
routed=[k for k in files if router[k]['attempts'] is not None]
comparisons=[(ans in ra,ans in ba) for k in routed for ans,ra,ba in zip(answers[k],router[k]['attempts'],big[k]['attempts'])]
result.update(routed_tasks=len(routed),routed_queries=len(comparisons),routed_rule_correct_queries=sum(a for a,b in comparisons),routing_gains_queries=sum(a and not b for a,b in comparisons),routing_losses_queries=sum(not a and b for a,b in comparisons),routing_tied_queries=sum(a==b for a,b in comparisons))
old=json.loads((root/'scores.json').read_text())
for k,v in result.items():
    if isinstance(v,dict):
        for metric,x in v.items(): assert abs(x-old[k][metric])<1e-12,(k,metric,x,old[k][metric])
    else: assert v==old[k],(k,v,old[k])
print(json.dumps({'verified':True,**result},indent=2))

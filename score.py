"""Scoring locked behind all three complete prediction manifests."""
import json
from pathlib import Path
ROOT=Path(__file__).parent;D=ROOT/'ARC-AGI/data/evaluation'
names={p.stem:p for p in sorted(D.glob('*.json'))};assert len(names)==400
def load(name):
 j=json.loads((ROOT/(name+'-predictions.json')).read_text());assert set(j)==set(names);assert sum(v['queries'] for v in j.values())==419;return j
large=load('19m_transformer');small=load('300k_cogcore');rule=load('router')
for n in names:
 assert large[n]['queries']==small[n]['queries']==rule[n]['queries']
 assert len(large[n]['attempts'])==len(small[n]['attempts'])==large[n]['queries']
 if rule[n]['attempts'] is not None:assert len(rule[n]['attempts'])==rule[n]['queries']
truth={n:[q['output'] for q in json.loads(p.read_text())['test']] for n,p in names.items()}
def metric(rows):
 p1=p2=strict1=strict2=total1=total2=0.
 for n,ans in truth.items():
  a=rows[n]['attempts'];x=[q[0]==y for q,y in zip(a,ans)];z=[y in q for q,y in zip(a,ans)]
  p1+=sum(x)/len(ans);p2+=sum(z)/len(ans);strict1+=all(x);strict2+=all(z);total1+=sum(x);total2+=sum(z)
 return dict(task_averaged_pass1=p1/400,task_averaged_pass2=p2/400,strict_task_pass1=strict1/400,strict_task_pass2=strict2/400,query_pass1=int(total1),query_pass2=int(total2))
hybrid={n:rule[n] if rule[n]['attempts'] is not None else large[n] for n in names};routed=[n for n in names if rule[n]['attempts'] is not None]
gain=loss=tied=0;raw_rule_correct=0
for n in routed:
 for a,b,y in zip(rule[n]['attempts'],large[n]['attempts'],truth[n]):
  x=y in a;z=y in b;raw_rule_correct+=x;gain+=x and not z;loss+=z and not x;tied+=x==z
res={'run':'reconstructed-v2','tasks':400,'queries':419,'19m':metric(large),'305k':metric(small),'hybrid':metric(hybrid),'routed_tasks':len(routed),'routed_queries':sum(rule[n]['queries'] for n in routed),'routed_rule_correct_queries':raw_rule_correct,'routing_gains_queries':gain,'routing_losses_queries':loss,'routing_tied_queries':tied,'measured_model_seconds':{'19m':sum(x['seconds'] for x in large.values()),'305k':sum(x['seconds'] for x in small.values())},'factorized_hybrid_seconds':sum(x['seconds'] for x in rule.values())+sum(large[n]['seconds'] for n in names if n not in routed)}
(ROOT/'scores.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))

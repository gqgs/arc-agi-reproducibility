"""Resumable, answer-blind prediction-only evaluator. v2, not original run."""
import argparse,importlib,json,os,random,sys,time
from pathlib import Path
import numpy as np
from router import route
ROOT=Path(__file__).parent.resolve()
UP=ROOT/'upstream';DATA=ROOT/'ARC-AGI/data'
def read_tasks(split):
 tasks={}
 for p in sorted((DATA/split).glob('*.json')):
  raw=json.loads(p.read_text())
  tasks[p.stem]={'train':raw['train'],'test':[{'input':q['input']} for q in raw['test']]}
 return tasks
def atomic(path,data):
 tmp=path.with_suffix('.tmp')
 with tmp.open('w') as f:json.dump(data,f,separators=(',',':'));f.flush();os.fsync(f.fileno())
 tmp.replace(path)
def validate(rows,tasks,mode):
 for name,row in rows.items():
  assert name in tasks and row['queries']==len(tasks[name]['test'])
  if mode=='router':
   assert row['attempts'] is None or len(row['attempts'])==row['queries']
  else:assert len(row['attempts'])==row['queries'] and all(len(q)==2 for q in row['attempts'])
def model_init(mode):
 import torch
 torch.set_num_threads(4);torch.set_num_interop_threads(1)
 torch.manual_seed(42);np.random.seed(42);random.seed(42)
 torch.use_deterministic_algorithms(True)
 sys.path.insert(0,str(UP));directory=UP/mode;sys.path.insert(0,str(directory))
 model=importlib.import_module('model').load(directory,torch.device('cpu'));model.eval()
 from arc.solve import solve
 def predict_one(name,task):
  with torch.inference_mode():return solve(model,{name:task},torch.device('cpu'),views=4,batch_size=4,seed=42)[name]
 return predict_one
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['router','300k_cogcore','19m_transformer']);ap.add_argument('--smoke',action='store_true');a=ap.parse_args()
 tasks=read_tasks('training' if a.smoke else 'evaluation')
 if a.smoke:tasks=dict(list(tasks.items())[:1])
 else:assert len(tasks)==400 and sum(len(t['test']) for t in tasks.values())==419
 path=ROOT/(('smoke-' if a.smoke else '')+a.mode+'-predictions.json')
 rows=json.loads(path.read_text()) if path.exists() else {}
 validate(rows,tasks,a.mode)
 if len(rows)==len(tasks):print(a.mode,'complete',len(rows),flush=True);return
 predict=model_init(a.mode) if a.mode!='router' else None
 for name,task in tasks.items():
  if name in rows:continue
  t=time.monotonic()
  if a.mode=='router':
   vals,n=route(task);attempts=None if vals is None else [[g,g] for g in vals]
   row={'queries':len(task['test']),'attempts':attempts,'survivors':n}
  else:row={'queries':len(task['test']),'attempts':predict(name,task)}
  row['seconds']=time.monotonic()-t;rows[name]=row;validate({name:row},tasks,a.mode);atomic(path,rows)
  if len(rows)%10==0 or len(rows)==len(tasks):print(a.mode,len(rows),'/',len(tasks),flush=True)
if __name__=='__main__':main()

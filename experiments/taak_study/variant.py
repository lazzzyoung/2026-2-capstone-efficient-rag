"""Only widen the search bounds; use the exact official fitting/selection function."""
import sys
from pathlib import Path
import numpy as np
from scipy.stats import genpareto,cramervonmises
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'taak'))
from taak import knee_detection,evt_truncation,source_function

def check(scores):
 s=np.asarray(scores,dtype=np.float64)
 if s.ndim!=1 or not np.all(np.isfinite(s)) or np.any(np.diff(s)>0):raise ValueError('finite descending scores required')
 return s.tolist()

def bounds(scores):
 n=len(scores);knee=min(knee_detection(scores,min_topn=0),n);r=int(np.sqrt(n*np.log10(max(n,2))))
 return dict(knee=knee,window_radius=r,window_min=max(0,knee-r),window_max=min(n,knee+r))

def full_window(scores,trace=False):
 scores=check(scores);n=len(scores)
 if n<6:raise ValueError('This study requires at least six candidates; production singleton behavior is unchanged elsewhere')
 b=bounds(scores);records=[]
 if trace:
  # Function body stays unchanged; transparent proxies log its exact fit and statistic calls.
  fn=source_function('TAA-k.py','evtCvmWindowTruncation')
  class FitProxy:
   @staticmethod
   def fit(values,**kwargs):
    record=dict(k=n-len(values));records.append(record)
    try:
     params=genpareto.fit(values,**kwargs);record['params']=[float(x) for x in params];return params
    except Exception as e:record['error']=type(e).__name__;raise
  def cvm(values,*args,**kwargs):
   try:
    result=cramervonmises(values,*args,**kwargs);records[-1]['statistic']=float(result.statistic) if np.isfinite(result.statistic) else None;return result
   except Exception as e:records[-1]['error']=type(e).__name__;raise
  fn.__globals__['genpareto']=FitProxy;fn.__globals__['cramervonmises']=cvm
 else:fn=evt_truncation
 k=fn(scores,1,n,1)
 return dict(cutoff=min(k,n),original_window=b,expanded_min=1,expanded_max=n-5,trace=records)

def from_trace(records,minimum,maximum,n=40):
 minimum=max(1,int(minimum));last=min(max(minimum,int(maximum)),n-5);best=min(n,minimum);value=float('inf')
 if last<minimum:return best
 for r in records:
  stat=r.get('statistic')
  if minimum<=r['k']<=last and stat is not None and stat<value:best=r['k'];value=stat
 return best

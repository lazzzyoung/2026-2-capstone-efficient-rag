"""Adapt the author's exact selector functions to frozen Top-40 score arrays.

Original files are preserved verbatim in sources/official. AST extraction loads
only the two pure functions; embedding/reranker API and dataset drivers are not
executed. Window construction follows processOneQuestion in original TAA-k.py.
"""
import ast
from pathlib import Path
from typing import List
import numpy as np
from scipy.stats import genpareto,cramervonmises
ROOT=Path(__file__).resolve().parent

def source_function(file,name):
    tree=ast.parse((ROOT/'sources/official'/file).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    namespace=dict(np=np,genpareto=genpareto,cramervonmises=cramervonmises,List=List)
    exec(compile(ast.Module(body=[node],type_ignores=[]),file,'exec'),namespace)
    return namespace[name]

knee_detection=source_function('reranker.py','_knee_detection')
evt_truncation=source_function('TAA-k.py','evtCvmWindowTruncation')

def select(scores):
    s=np.asarray(scores,dtype=np.float64)
    if s.ndim!=1 or not np.all(np.isfinite(s)) or np.any(np.diff(s)>0):
        raise ValueError('Expected finite descending one-dimensional scores')
    # Valid Top-40 inputs pass through unchanged; no score or cutoff corrections.
    scores=s.tolist();n=len(scores)
    if n==0:return dict(cutoff=0,knee=0,window_min=0,window_max=0,window_radius=0)
    if n==1:return dict(cutoff=1,knee=1,window_min=1,window_max=1,window_radius=0)
    knee=min(knee_detection(scores,min_topn=0),n)
    radius=int(np.sqrt(n*np.log10(max(n,2))))
    window_min=max(0,knee-radius);window_max=min(n,knee+radius)
    k=min(evt_truncation(scores,window_min,window_max,1),n)
    return dict(cutoff=k,knee=knee,window_min=window_min,window_max=window_max,
                window_radius=radius)

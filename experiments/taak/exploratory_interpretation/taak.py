"""Paper-inspired independent TAA-k implementation; NOT official reproduction.

arXiv:2606.11907v1 has two incompatible signs for descending similarities:
Eq.6 y-x is always maximized at rank 1; Eq.3 s_i-s_k is nonpositive.
Our explicit interpretation uses the descending diagonal deviation 1-x-y
and positive reflected deficits s_k-s_i. A literal-knee diagnostic retains
Eq.6 but still uses positive deficits to make GPD fitting mathematically valid.
Eq.5 is the CVM integral (W^2 / tail_size), not the sample-scaled statistic.
GPD MLE uses scipy, fixed loc=0, unrestricted shape (paper doesn't specify
an optimizer/constraint). Shape and every candidate fit are logged.
"""
import math
import warnings
import numpy as np
from scipy.stats import genpareto


def geometry(scores, literal=False):
    s = np.asarray(scores, dtype=float)
    if s.ndim != 1 or not np.all(np.isfinite(s)) or np.any(np.diff(s) > 0):
        raise ValueError('scores must be finite, descending, and one-dimensional')
    n = len(s)
    if n < 6 or np.ptp(s) <= 1e-12:
        return s, None, []
    x = np.arange(1, n + 1) / n
    y = (s - s[-1]) / np.ptp(s)
    # Corrected descending chord uses x from 0 to 1 (rank-1)/(N-1).
    delta = y-x if literal else 1-(np.arange(n)/(n-1))-y
    knee = int(np.argmax(delta)) + 1
    window = math.ceil(math.sqrt(n*math.log(n)))
    return s, knee, list(range(max(1,knee-window), min(n-5,knee+window)+1))


def cvm_integral(cdf):
    f = np.sort(np.asarray(cdf, dtype=float)); m=len(f)
    w2 = 1/(12*m) + np.sum((f-(2*np.arange(1,m+1)-1)/(2*m))**2)
    return float(w2/m)


def select(scores, literal_knee=False):
    s,knee,candidates=geometry(scores,literal_knee)
    if knee is None:
        return dict(cutoff=len(s),knee=None,reason='short_or_flat_keep_all',fits=[])
    fits=[]
    for k in candidates:
        z=s[k-1]-s[k:]
        if np.ptp(z)<=1e-12:
            fits.append(dict(k=k,valid=False,reason='constant_tail'));continue
        # Unit rescaling is an affine-invariant numerical conditioning step.
        z=z/z.max()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',RuntimeWarning)
                shape,loc,scale=genpareto.fit(z,floc=0)
                f=genpareto.cdf(z,shape,loc=0,scale=scale)
            valid=bool(scale>0 and np.all(np.isfinite(f)) and np.all(1+shape*z/scale>0))
            fits.append(dict(k=k,valid=valid,shape=float(shape),scale=float(scale),
                             cvm=cvm_integral(f) if valid else None,tail_size=len(z)))
        except (ValueError,FloatingPointError,RuntimeError) as e:
            fits.append(dict(k=k,valid=False,reason=type(e).__name__))
    valid=[f for f in fits if f['valid']]
    if not valid:return dict(cutoff=len(s),knee=knee,reason='no_valid_fit_keep_all',fits=fits)
    best=min(valid,key=lambda f:(f['cvm'],f['k']))
    return dict(cutoff=best['k'],knee=knee,reason='minimum_cvm_integral',fits=fits,
                shape=best['shape'],cvm=best['cvm'])

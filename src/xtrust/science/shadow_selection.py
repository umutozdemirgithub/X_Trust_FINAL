"""Training-only shadow screening and internal holdout permutation ranking.
Shadow screening is Boruta-inspired, not the canonical Boruta hypothesis test.
"""
from dataclasses import dataclass
from scipy.stats import binomtest
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.utils.multiclass import type_of_target
from .feature_filter import _matrix

@dataclass(frozen=True)
class ShadowSelection:
    columns: tuple
    indices: tuple
    scores: tuple
    variability: tuple
    method: str
    decisions: tuple = ()
    pvalues: tuple = ()
    @property
    def names(self):
        return tuple(self.columns[i] for i in self.indices)
    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        return _matrix(rows, self.columns)[:, self.indices]

def fit_shadow_selection(rows, columns, target, *, task='regression', method='shadow', repeats=10, seed=42, k=None):
    columns=tuple(columns)
    if not columns or len(columns)>256 or len(set(columns))!=len(columns) or any(not isinstance(c,str) or not c for c in columns):
        raise ValueError('Invalid feature schema')
    if task not in ('regression','classification') or method not in ('shadow','permutation','shadow_binomial'):
        raise ValueError('Invalid task or method')
    if type(repeats) is not int or not 3<=repeats<=50 or (k is not None and (type(k) is not int or not 1<=k<=len(columns))):
        raise ValueError('Invalid selection parameters')
    x=_matrix(rows,columns); y=np.asarray(target)
    if y.ndim!=1 or len(y)!=len(x) or not 20<=len(x)<=50000:
        raise ValueError('Invalid training size')
    if task=='regression':
        y=y.astype(float)
        if not np.isfinite(y).all() or np.unique(y).size<2: raise ValueError('Invalid target')
    elif type_of_target(y) not in ('binary','multiclass') or np.unique(y).size<2:
        raise ValueError('Invalid target')
    cls=RandomForestRegressor if task=='regression' else RandomForestClassifier
    rng=np.random.default_rng(seed)
    decisions=(); pvalues=()
    if method in ('shadow','shadow_binomial'):
        samples=[]
        for _ in range(repeats):
            shadow=np.column_stack([rng.permutation(x[:,i]) for i in range(x.shape[1])])
            model=cls(n_estimators=64,random_state=int(rng.integers(2**31-1)),n_jobs=1).fit(np.column_stack((x,shadow)),y)
            imp=model.feature_importances_; samples.append(imp[:len(columns)]>max(imp[len(columns):]))
        scores=np.mean(samples,axis=0); variability=np.std(samples,axis=0); eligible=np.flatnonzero(scores>=.8)
        if method=='shadow_binomial':
            decisions,pvalues=shadow_decisions(np.sum(samples,axis=0),repeats)
            eligible=np.flatnonzero(np.asarray(decisions)=='confirmed')
    else:
        a,b,ya,yb=train_test_split(x,y,test_size=.3,random_state=seed,stratify=y if task=='classification' else None)
        model=cls(n_estimators=64,random_state=seed,n_jobs=1).fit(a,ya)
        result=permutation_importance(model,b,yb,n_repeats=repeats,random_state=seed,n_jobs=1,scoring='neg_mean_squared_error' if task=='regression' else 'balanced_accuracy')
        scores=result.importances_mean; variability=result.importances_std; eligible=np.flatnonzero(scores>0)
    if not np.isfinite(scores).all() or not np.isfinite(variability).all() or not len(eligible) or (k is not None and len(eligible)<k):
        raise ValueError('Insufficient supported features')
    ranked=sorted(eligible,key=lambda i:(-scores[i],i))
    indices=tuple(sorted(map(int,ranked[:k])))
    return ShadowSelection(columns,indices,tuple(map(float,scores)),tuple(map(float,variability)),method,decisions,pvalues)


def shadow_decisions(hits, repeats, alpha=.05):
    """Fixed-horizon binomial screening with Bonferroni across both tails.

    This is not canonical iterative Boruta; the Bernoulli null is a heuristic
    for repeated shadow comparisons, not a calibrated population inference.
    """
    hits=tuple(hits)
    if not hits or type(repeats) is not int or repeats<1 or not 0<alpha<1:
        raise ValueError('Invalid shadow test parameters')
    if any(not isinstance(h,(int,np.integer)) or not 0<=h<=repeats for h in hits):
        raise ValueError('Invalid hit counts')
    pvalues=[]; decisions=[]
    for h in hits:
        up=min(1.,2*len(hits)*binomtest(int(h),repeats,.5,alternative='greater').pvalue)
        down=min(1.,2*len(hits)*binomtest(int(h),repeats,.5,alternative='less').pvalue)
        decisions.append('confirmed' if up<=alpha else 'rejected' if down<=alpha else 'tentative')
        pvalues.append((up,down))
    return tuple(decisions),tuple(pvalues)

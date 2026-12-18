"""Advanced numeric fitting and guarded ordered operations, no external dependencies."""
import math
import statistics as st
from collections import defaultdict
from xtrust.science.statistics import number

ADVANCED = {"boxcox", "yeojohnson", "knn", "ffill", "bfill", "interpolate"}
ORDERED = {"ffill", "bfill", "interpolate"}


def power(x, lam, kind):
    def p(log_x, exp):
        return log_x if abs(exp)<1e-10 else math.expm1(exp*log_x)/exp
    if kind=="boxcox":
        if x<=0: raise ValueError("Box-Cox requires strictly positive values in every partition")
        return p(math.log(x),lam)
    if x>=0: return p(math.log1p(x),lam)
    return -p(math.log1p(-x),2-lam)


def fit_power(xs, kind):
    if len(xs)<3 or len(set(xs))<2:
        raise ValueError("Power transform requires at least 3 finite training values and variation")
    if kind=="boxcox" and min(xs)<=0:
        raise ValueError("Box-Cox requires strictly positive training values")
    # Bounded deterministic profile log-likelihood search (not an exact continuous optimizer).
    logs=sum(math.log(x) if kind=="boxcox" else math.copysign(math.log1p(abs(x)),x) for x in xs)
    sample=xs
    if len(xs)>10000:raise ValueError("Power fitting limit: 10,000 finite training values")
    best=None
    for i in range(-20,21):
        lam=i/10
        try:
            transformed=[power(x,lam,kind) for x in sample]
            sd=st.pstdev(transformed)
            if sd<=0 or not math.isfinite(sd):continue
            score=-len(xs)*math.log(sd)+(lam-1)*logs
            if math.isfinite(score) and (best is None or score>best[0]):best=score,lam
        except (ValueError,OverflowError):continue
    if best is None:raise ValueError("Power fit failed")
    return best[1]


def fit_knn(parts,pos,predictors,k):
    """Complete-case train donors, standardized Euclidean distance for multivariate KNN."""
    donors=[]
    for _,row in parts["train"]:
        vals=[number(row[j]) for j in predictors]+[number(row[pos])]
        if all(v is not None for v in vals):donors.append(vals)
    if not donors:raise ValueError("KNN requires finite training donor pairs")
    if len(donors)>50000:raise ValueError("KNN donor limit: 50,000")
    scales=[(st.pstdev(d[j] for d in donors) or 1.0) if len(predictors)>1 else 1.0 for j in range(len(predictors))]
    if any(not math.isfinite(v) for v in scales):raise ValueError("Invalid KNN predictor scale")
    return {"k":k,"donors":donors,"scales":scales,"fallback":st.median(d[-1] for d in donors)}


def apply_knn(parts,pos,predictors,model,fmt):
    donors=model["donors"];scales=model["scales"];k=model["k"]
    missing=sum(number(row[pos]) is None for rows in parts.values() for _,row in rows)
    if missing*len(donors)*len(predictors)>2_000_000:raise ValueError("KNN work budget exceeded (2 million coordinate comparisons)")
    changed={key:0 for key in parts};fallbacks={key:0 for key in parts}
    for key,rows in parts.items():
        for _,row in rows:
            if number(row[pos]) is not None:continue
            x=[number(row[j]) for j in predictors]
            if any(v is None for v in x):
                val=model["fallback"];fallbacks[key]+=1
            else:
                # Stable ties by training record order, no query-to-query learning.
                nearest=sorted(donors,key=lambda d:math.hypot(*[(a-b)/s for a,b,s in zip(x,d,scales)]))[:k]
                val=st.mean(d[-1] for d in nearest)
            row[pos]=fmt(val);changed[key]+=1
    return changed,{"neighbors_requested":k,"donor_count":len(donors),"fallback_median":model["fallback"],"fallback_counts":fallbacks}


def knn_fill(parts,pos,predictor,k,fmt):
    return apply_knn(parts,pos,[predictor],fit_knn(parts,pos,[predictor],k),fmt)


def ordered_fill(parts,pos,group_pos,kind,fmt):
    """Partition-local and group-local; retrospective operations explicitly use future values."""
    changed={key:0 for key in parts}
    for key,rows in parts.items():
        series=defaultdict(list)
        for source,row in rows:
            series[row[group_pos] if group_pos is not None else ""].append((source,row))
        for values in series.values():
            if kind in ("ffill","bfill"):
                last=None
                for _,row in values if kind=="ffill" else reversed(values):
                    v=number(row[pos])
                    if v is not None:last=v
                    elif last is not None:row[pos]=fmt(last);changed[key]+=1
            else:
                known=[(i,number(row[pos])) for i,(_,row) in enumerate(values) if number(row[pos]) is not None]
                for (a,va),(b,vb) in zip(known,known[1:]):
                    for i in range(a+1,b):
                        row=values[i][1]
                        row[pos]=fmt(va+(vb-va)*(i-a)/(b-a));changed[key]+=1
    return changed

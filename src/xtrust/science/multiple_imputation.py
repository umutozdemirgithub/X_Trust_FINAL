"""Numeric Gaussian chained equations with posterior parameter and residual draws.
Training-only fitting; independent chains; no target or categorical handling.
"""
import numpy as np
from xtrust.science.iterative_imputation import _matrix


def fit_multiple(rows, *, m=5, sweeps=10, seed=42):
    a = _matrix(rows)
    if type(m) is not int or not 2 <= m <= 20 or type(sweeps) is not int or not 1 <= sweeps <= 20 or type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError('Invalid multiple imputation configuration')
    mask = np.isnan(a)
    n, p = a.shape
    if np.any((~mask).sum(axis=0) <= p) or m*sweeps*n*p > 20_000_000:
        raise ValueError('Insufficient observations or computation budget exceeded')
    center = np.nanmedian(a, axis=0)
    scale = np.nanstd(a, axis=0)
    scale[scale == 0] = 1
    models = []
    for child in np.random.SeedSequence(seed).spawn(m):
        rng = np.random.default_rng(child)
        z = (a-center)/scale
        z[mask] = 0
        equations = []
        for _ in range(sweeps):
            for j in range(p):
                ix = [k for k in range(p) if k != j]
                obs = ~mask[:, j]
                x = np.column_stack((np.ones(obs.sum()), z[obs][:, ix]))
                y = z[obs, j]
                beta, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
                if rank != p:
                    raise ValueError('Rank deficient conditional regression')
                residual = y-x@beta
                rss = float(residual@residual)
                if rss <= np.finfo(float).eps:
                    raise ValueError('Degenerate conditional residual variance')
                variance = rss/rng.chisquare(len(y)-p)
                cov = variance*np.linalg.inv(x.T@x)
                draw = rng.multivariate_normal(beta, cov, check_valid='raise')
                sigma = float(np.sqrt(variance))
                z[mask[:, j], j] = draw[0]+z[mask[:, j]][:, ix]@draw[1:]+rng.normal(0, sigma, mask[:, j].sum())
                equations.append({'column': j, 'beta': draw.tolist(), 'sigma': sigma})
            if not np.isfinite(z).all():
                raise ValueError('Nonfinite chain')
        models.append({'equations': equations, 'completed_training': np.where(mask, z*scale+center, a).tolist()})
    return {'center': center.tolist(), 'scale': scale.tolist(), 'chains': models, 'sweeps': sweeps, 'seed': seed}


def rubin_pool(estimates, variances):
    """Scalar estimand, valid complete-data variance required for each chain."""
    q, u = np.asarray(estimates, dtype=float), np.asarray(variances, dtype=float)
    if q.ndim != 1 or q.shape != u.shape or len(q) < 2 or not np.isfinite(q).all() or not np.isfinite(u).all() or (u < 0).any():
        raise ValueError('Invalid pooling inputs')
    within, between = float(u.mean()), float(q.var(ddof=1))
    total = within+(1+1/len(q))*between
    if not np.isfinite(total):
        raise ValueError('Nonfinite pooled variance')
    return {'estimate': float(q.mean()), 'within': within, 'between': between, 'total': total, 'standard_error': float(np.sqrt(total))}


def transform_multiple(rows, model, *, seed=42):
    """Replay frozen posterior draws; never fit on evaluation rows."""
    a = _matrix(rows)
    p = a.shape[1]
    center, scale = (np.asarray(model[k], dtype=float) for k in ('center', 'scale'))
    chains, sweeps = model['chains'], model['sweeps']
    if (center.shape != (p,) or scale.shape != (p,) or not np.isfinite(center).all()
            or not np.isfinite(scale).all() or (scale <= 0).any()
            or type(sweeps) is not int or not 1 <= sweeps <= 20
            or not 2 <= len(chains) <= 20 or type(seed) is not int or not 0 <= seed < 2**32
            or len(chains)*sweeps*len(a)*p > 20_000_000):
        raise ValueError('Invalid fitted MICE configuration or budget')
    mask = np.isnan(a)
    outputs = []
    for chain, child in zip(chains, np.random.SeedSequence(seed).spawn(len(chains))):
        rng = np.random.default_rng(child)
        z = (a-center)/scale
        z[mask] = 0
        equations = chain['equations']
        if len(equations) != sweeps*p:
            raise ValueError('Invalid equation count')
        for i, eq in enumerate(equations):
            j = eq['column']
            beta, sigma = np.asarray(eq['beta'], dtype=float), float(eq['sigma'])
            if type(j) is not int or j != i%p or beta.shape != (p,) or not np.isfinite(beta).all() or not np.isfinite(sigma) or sigma <= 0:
                raise ValueError('Invalid fitted MICE equation')
            ix = [k for k in range(p) if k != j]
            # Draw for every row so changing another row's missingness does not shift draws.
            noise = rng.normal(0, sigma, len(a))
            z[mask[:, j], j] = beta[0]+z[mask[:, j]][:, ix]@beta[1:]+noise[mask[:, j]]
        out = np.where(mask, z*scale+center, a)
        if not np.isfinite(out).all():
            raise ValueError('Nonfinite transformed chain')
        outputs.append(out.tolist())
    return outputs


def fit_transform_fold(rows, train_ids, validation_ids, *, m=5, sweeps=10, seed=42):
    """Numeric feature matrix, explicit one-based fold membership; no test output."""
    import hashlib
    import json
    a = _matrix(rows)
    train, val = list(train_ids), list(validation_ids)
    for ids in (train, val):
        if not ids or any(type(i) is not int or not 1 <= i <= len(a) for i in ids) or len(set(ids)) != len(ids):
            raise ValueError('Invalid fold membership')
    if set(train)&set(val):
        raise ValueError('Overlapping fold membership')
    model = fit_multiple(a[np.array(train)-1], m=m, sweeps=sweeps, seed=seed)
    transform_seed = int(np.random.SeedSequence([seed, 1]).generate_state(1)[0])
    validation = transform_multiple(a[np.array(val)-1], model, seed=transform_seed)
    digest = lambda ids: hashlib.sha256(json.dumps(ids, separators=(',', ':')).encode()).hexdigest()
    return {'model': model, 'validation': validation, 'provenance': {'fit_scope': 'train_only', 'train_ids_sha256': digest(train), 'validation_ids_sha256': digest(val), 'fit_seed': seed, 'transform_seed': transform_seed}}

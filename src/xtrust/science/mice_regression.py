"""Experimental fold-local OLS inference across numeric MICE chains."""
import numpy as np
from xtrust.science.multiple_imputation import fit_transform_fold, rubin_pool


def evaluate_fold(rows, target, train_ids, validation_ids, *, m=5, sweeps=10, seed=42, scaling=()):
    """Target is separate from predictors; pool OLS coefficients, not metrics."""
    train, val = list(train_ids), list(validation_ids)
    y = np.asarray(target, dtype=float)
    if y.shape != (len(rows),):
        raise ValueError('Target shape mismatch')
    result = fit_transform_fold(rows, train, val, m=m, sweeps=sweeps, seed=seed)
    yt, yv = y[np.array(train)-1], y[np.array(val)-1]
    if not np.isfinite(yt).all() or not np.isfinite(yv).all():
        raise ValueError('Nonfinite fold target')
    estimates, variances, predictions, fitted = [], [], [], []
    for chain, validation in zip(result['model']['chains'], result['validation']):
        x = np.asarray(chain['completed_training']); v = np.asarray(validation)
        mapping = np.eye(x.shape[1]+1)
        parameters = []
        for j, method in scaling:
            col = x[:, j]
            if method == 'standard': center, scale = col.mean(), col.std()
            elif method == 'minmax': center, scale = col.min(), np.ptp(col)
            else: raise ValueError('Unsupported MICE scaling')
            scale = scale or 1.0
            if not np.isfinite([center, scale]).all(): raise ValueError('Nonfinite scaling')
            x[:, j] = (col-center)/scale
            v[:, j] = (v[:, j]-center)/scale
            step = np.eye(x.shape[1]+1)
            step[0,j+1] = -center/scale
            step[j+1,j+1] = 1/scale
            mapping = mapping @ step
            parameters.append(dict(column=j, method=method, center=float(center), scale=float(scale)))
        fitted.append(parameters)
        x = np.column_stack((np.ones(len(x)), x)); v = np.column_stack((np.ones(len(v)), v))
        beta, _, rank, _ = np.linalg.lstsq(x, yt, rcond=None)
        if rank != x.shape[1] or len(x) <= rank:
            raise ValueError('Insufficient OLS rank or degrees of freedom')
        residual = yt-x@beta
        cov = (residual@residual)/(len(x)-rank)*np.linalg.inv(x.T@x)
        estimates.append(mapping@beta); variances.append(np.diag(mapping@cov@mapping.T)); predictions.append(v@beta)
    q, u, pred = np.asarray(estimates), np.asarray(variances), np.asarray(predictions)
    if not np.isfinite(pred).all():
        raise ValueError('Nonfinite predictions')
    return {'coefficients': [rubin_pool(q[:,j],u[:,j]) for j in range(q.shape[1])],
            'chain_scaling': fitted, 'chain_predictions': pred.tolist(), 'mean_prediction': pred.mean(axis=0).tolist(),
            'chain_mae': np.abs(pred-yv).mean(axis=1).tolist(), 'provenance': result['provenance']}

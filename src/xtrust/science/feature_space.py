"""Bounded exploratory embeddings; never fit a production preprocessing pipeline."""
import inspect
import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from xtrust.science.statistics import number


def feature_space(rows, columns, method='pca', dimensions=2, seed=42, perplexity=30, neighbors=15):
    if method not in ('pca','tsne','umap') or dimensions not in (2,3):
        raise ValueError('Unsupported embedding')
    if not dimensions <= len(columns) <= 50 or len(set(columns)) != len(columns) or len(rows)> (50000 if method=='pca' else 5000):
        raise ValueError('Invalid selection or resource budget')
    if not isinstance(seed,int) or not 0<=seed<2**32: raise ValueError('Invalid seed')
    ids=[]; values=[]
    for i,row in enumerate(rows):
        v=[number(row[c]) for c in columns]
        if all(a is not None and np.isfinite(a) for a in v): ids.append(i); values.append(v)
    if len(ids)<=dimensions: raise ValueError('Insufficient complete observations')
    x=np.asarray(values,dtype=float)
    active=np.std(x,axis=0)>0
    if active.sum()<dimensions: raise ValueError('Insufficient nonconstant features')
    z=StandardScaler().fit_transform(x[:,active])
    if not np.isfinite(z).all(): raise ValueError('Nonfinite standardized values')
    result=dict(method=method,dimensions=dimensions,seed=seed,row_indices=ids,excluded_rows=len(rows)-len(ids),features=[c for c,a in zip(columns,active) if a],constant_features=[c for c,a in zip(columns,active) if not a],scope='exploratory_only',available=True)
    with threadpool_limits(limits=1):
        if method=='pca':
            model=PCA(svd_solver='full'); scores=model.fit_transform(z)
            ratio=model.explained_variance_ratio_
            result.update(explained_variance_ratio=ratio.tolist(),cumulative_variance=np.cumsum(ratio).tolist(),components=model.components_[:dimensions].tolist(),loadings=(model.components_[:dimensions].T*np.sqrt(model.explained_variance_[:dimensions])).tolist())
            embedding=scores[:,:dimensions]
        elif method=='tsne':
            if not 0<perplexity<len(ids): raise ValueError('Perplexity must be below sample count')
            kw={'max_iter' if 'max_iter' in inspect.signature(TSNE).parameters else 'n_iter': 750}
            embedding=TSNE(n_components=dimensions,perplexity=perplexity,random_state=seed,init='random',learning_rate='auto',**kw).fit_transform(z)
            result['perplexity']=perplexity
        else:
            if not 2<=neighbors<len(ids): raise ValueError('Invalid neighbor count')
            try: from umap import UMAP
            except ImportError:
                return dict(result,available=False,reason='Optional umap-learn dependency unavailable')
            embedding=UMAP(n_components=dimensions,n_neighbors=neighbors,random_state=seed,n_jobs=1,init='random').fit_transform(z)
            result['neighbors']=neighbors
    if not np.isfinite(embedding).all(): raise ValueError('Nonfinite embedding')
    result['embedding']=embedding.tolist()
    return result

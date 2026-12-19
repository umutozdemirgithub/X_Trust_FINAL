import json
import numpy as np
import pytest
from xtrust.science.iterative_imputation import fit_iterative, transform_iterative

TRAIN=[[1,2],[2,4],[3,6],[4,np.nan],[np.nan,10],[6,12]]

def test_replay_and_observed():
    m=fit_iterative(TRAIN); a=transform_iterative(TRAIN,json.loads(json.dumps(m,allow_nan=False)))
    mask=np.isfinite(TRAIN); assert np.array_equal(a[mask],np.asarray(TRAIN)[mask]); assert np.isfinite(a).all()
    assert 5<a[3,1]<10

def test_query_isolation():
    m=fit_iterative(TRAIN); a=transform_iterative([[3,np.nan]],m)
    b=transform_iterative([[3,np.nan],[100000,99999]],m)
    np.testing.assert_allclose(a[0],b[0]); assert m==fit_iterative(TRAIN)

def test_invalid():
    with pytest.raises(ValueError):fit_iterative([[1,np.nan],[2,np.nan]])
    m=fit_iterative(TRAIN); m['equations'][0]['coef']=[float('inf')]
    with pytest.raises(ValueError):transform_iterative([[1,np.nan]],m)

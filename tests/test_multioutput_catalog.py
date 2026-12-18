import numpy as np
import pytest
from xtrust.science.multioutput_training import fit_fold
@pytest.mark.parametrize('task,name',[('multilabel','mlp'),('multioutput_regression','mlp'),('multilabel','tree'),('multilabel','rf'),('multilabel','extra'),('multioutput_regression','linear'),('multioutput_regression','tree_reg'),('multioutput_regression','rf'),('multioutput_regression','extra')])
def test_catalog(task,name):
    x=np.arange(60).reshape(30,2); y=np.column_stack([np.arange(30)%2,np.arange(30)%3==0]) if task=='multilabel' else x*2
    r=fit_fold(x,y,list(range(20)),list(range(20,30)),['a','b'],task,name=name,params={"max_iter":20} if name=="mlp" else None)
    assert np.asarray(r['predictions']).shape==(10,2)

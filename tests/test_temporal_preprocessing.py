from datetime import datetime,timedelta
import copy
import numpy as np
import pytest
from xtrust.science.temporal_preprocessing import apply_temporal,frequency_audit,sorted_records,causal_resample,normalize_temporal
from xtrust.science.preprocessing import prepare
from xtrust.science.model_training import refit_fold,run_experiment
from xtrust.application.preprocessing import temporal_resample_preview,plan_validation,export_temporal_sorted
from xtrust.science.torch_cnn import ordered_windows,purged_split

def ts(i):return (datetime(2026,1,1)+timedelta(seconds=i)).isoformat()
def data():return [[ts(i),str(i+0.2),str(i%17*2+i%5+0.1)] for i in range(120)]
def pipeline(rows,steps=None):
    return prepare(rows,["time","x","y"],"test",2,-1,"chronological",60,20,42,False,steps if steps is not None else [
      {"method":"ts_lag","column":1,"window":2},{"method":"ts_rolling_mean","column":1,"window":3},
      {"method":"ts_expanding_mean","column":1},{"method":"ts_cyclic","column":0,"cycle":"hour"}],0)

def test_sort_frequency_resample(tmp_path):
    rows=[[ts(5),"3"],[ts(1),"1"],[ts(11),"9"]];before=copy.deepcopy(rows)
    assert [i for i,_ in sorted_records(rows,0)]==[2,1,3]
    assert rows==before
    result=causal_resample(rows,0,[1],interval_seconds=5)
    assert [r["values"] for r in result["rows"]]==[[2],[9]]
    assert result["rows"][0]["source_ids"]==[2,1]
    assert result["rows"][0]["timestamp"]==ts(5)
    assert not result["target_aggregated"]
    with pytest.raises(ValueError,match="Duplicate"):sorted_records([rows[0],rows[0]],0)
    a=frequency_audit([datetime.fromisoformat(ts(i)) for i in [0,5,10,20]])
    assert a["candidate_interval_seconds"]==5 and a["missing_grid_points"]==1 and not a["regular"]
    p=tmp_path/"sorted.csv";assert export_temporal_sorted(rows,["t","x"],0,-1,p)==3
    with pytest.raises(FileExistsError):export_temporal_sorted(rows,["t","x"],0,-1,p)

def test_past_group_partition_local():
    rows={"train":[(1,[ts(0),"A","10"]),(2,[ts(1),"B","55"]),(3,[ts(2),"A","99"]),(4,[ts(3),"B","100"])],
          "test":[(5,[ts(4),"A","999"]),(6,[ts(5),"A","1000"])]}
    _,audit=apply_temporal(rows,2,0,1,{"method":"ts_lag","window":1},str)
    assert [r[-2:] for _,r in rows["train"]]==[["0","0"],["0","0"],["10.0","1"],["55.0","1"]]
    assert rows["test"][0][1][-2:]==["0","0"] and audit["unavailable"]["test"]==1
    rows={"train":[(1,[ts(1),""]),(2,[ts(2),"4"]),(3,[ts(3),""])]}
    apply_temporal(rows,1,0,None,{"method":"ts_causal_fill"},str)
    assert [r[1] for _,r in rows["train"]]==["","4","4.0"]

def test_pipeline_and_fold():
    rows=data();before=copy.deepcopy(rows);p=pipeline(rows)
    assert rows==before
    assert "x__lag_2_available" in p.columns and "time__hour_cos" in p.columns
    assert not p.manifest["fitted_exportable"]
    assert p.manifest["temporal_audit"]["series"][0]["interval_seconds"]==1
    i=p.columns.index("x__lag_2")
    for part in p.partitions.values():
        assert part[0][1][i:i+2]==["0","0"] and float(part[2][1][i])==float(part[0][1][1])
    preview=temporal_resample_preview(rows,p,1,5,"mean")
    assert set(i for row in preview["rows"] for i in row["source_ids"])=={i for i,_ in p.partitions["train"]}
    with pytest.raises(ValueError):temporal_resample_preview(rows,p,2,5,"mean")
    with pytest.raises(ValueError):plan_validation(rows,p,"kfold",3,42)
    fit=refit_fold(rows,p.manifest,{"train_ids":list(range(1,31)),"validation_ids":list(range(35,45))})
    assert fit.partitions["validation"][0][1][i:i+2]==["0","0"]
    res=run_experiment(rows,p,"regression","ridge","walk",3,42,1,{})
    assert res["folds"] and all(f["temporal_steps"] for f in res["folds"])

def test_invalid_temporal_and_windows():
    with pytest.raises(ValueError):normalize_temporal({"method":"ts_rolling_std","column":1,"window":1})
    with pytest.raises(ValueError):pipeline(data(),[{"method":"ts_lag","column":2}])
    with pytest.raises(ValueError):pipeline(data(),[{"method":"bfill","column":1},{"method":"ts_lag","column":1}])
    x=np.arange(20,dtype=float).reshape(10,2);y=np.arange(10)
    a,b,m=ordered_windows(x,y,length=2,horizon=1,segments=[0]*5+[1]*5,window_stride=2)
    assert list(b)==[2,4,7,9]
    assert a.shape==(4,2,2)
    tr,va=purged_split(m,5,embargo=1)
    assert all(max(m[i])<5 for i in tr) and all(min(m[i])>=6 for i in va)

def test_future_perturbation_and_proxy_audit():
    from xtrust.science.leakage_audit import audit_leakage
    rows=data();a=pipeline(rows);changed=copy.deepcopy(rows)
    changed[85][1]="99999";b=pipeline(changed)
    assert a.partitions["train"]==b.partitions["train"]
    assert a.partitions["validation"][:13]==b.partitions["validation"][:13]
    assert a.manifest["temporal_audit"]==b.manifest["temporal_audit"]
    assert not audit_leakage(rows,a)["blocked"]
    a.manifest["steps"][0]["future_values"]=True
    assert audit_leakage(rows,a)["blocked"]

def test_nondefault_sequence_arena():
    from xtrust.application.sequence_training import run_csv_sequence
    r=run_csv_sequence(data(),["time","x","y"],"regression",2,[1],0,-1,
                       {"length":4,"horizon":2,"window_stride":2,"embargo":2,"epochs":1},arena=True)
    m=r["manifest"]
    assert m["window_stride"]==2 and m["embargo"]==2 and m["horizon"]==2
    assert m["horizon_basis"]=="observations_not_elapsed_time"
    assert m["cadence_train_only"]["regular"]
    assert r["folds"]

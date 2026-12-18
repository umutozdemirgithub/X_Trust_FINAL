from pathlib import Path
from zipfile import ZipFile
import csv
import io
import json
import pytest

from xtrust.science.preprocessing import prepare
from xtrust.application.preprocessing import preview,export_bundle


def run(rows, steps=(), target=2, group=-1, mode="ordered", train=50, val=25, seed=42,dedup=False, columns=("id","x","y")):
    return prepare(rows,columns,"source-test",target,group,mode,train,val,seed,dedup,steps)


def test_training_only_fit_and_target_preserved():
    rows=[(str(i),x,str(i*10)) for i,x in enumerate(["1","3","","5","100","200","300","400"],1)]
    original=rows.copy()
    plan=[{"column":1,"method":"mean"},{"column":1,"method":"standard"}]
    d=run(rows,plan)
    assert d.manifest["counts"]=={"train":4,"validation":2,"test":2}
    assert d.manifest["steps"][0]["fill"]==3
    assert d.manifest["steps"][1]["center"]==3
    assert d.manifest["steps"][1]["scale"]==pytest.approx(2**.5)
    assert rows==original
    for part in d.partitions.values():
        for i,row in part:assert row[2]==rows[i-1][2]
    other=rows[:4]+[(str(i),str(100000*i),str(i*10)) for i in range(5,9)]
    changed=run(other,plan)
    assert changed.manifest["steps"][0]["fill"]==3
    assert changed.manifest["steps"][1]["scale"]==pytest.approx(2**.5)


def test_random_duplicate_and_group_isolation_and_determinism():
    rows=[("1","2","a","1"),("2","2.0","a","2"),("3","3","a","3"),("4","4","b","4"),("5","5","c","5"),("6","6","d","6"),("7","7","e","7"),("8","8","f","8")]
    steps=[{"column":0,"method":"drop"},{"column":2,"method":"drop"}]
    d=run(rows,steps,target=3,group=2,mode="random",columns=("id","x","group","y"))
    assert d.columns==["x","y"]
    assignments={i:k for k,part in d.partitions.items() for i,_ in part}
    assert assignments[1]==assignments[2]==assignments[3]
    assert len(assignments)==8
    assert d.manifest["cross_partition_raw_groups"]==0
    assert d.partitions==run(rows,steps,target=3,group=2,mode="random",columns=("id","x","group","y")).partitions


def test_ordered_conflicting_group_rejected():
    rows=[(str(i),str(i),"a" if i in (1,8) else str(i),str(i)) for i in range(1,9)]
    with pytest.raises(ValueError,match="Ordered split"):
        run(rows,target=3,group=2,columns=("id","x","group","y"))


def test_onehot_train_schema_unknown_and_missing():
    rows=[(str(i),v,str(i)) for i,v in enumerate(["A","B","A","B","C","","B","D"],1)]
    d=run(rows,[{"column":1,"method":"onehot"}])
    assert d.columns==["id","x__cat_1","x__cat_2","x__missing","x__unknown","y"]
    assert d.manifest["steps"][0]["categories"]==["A","B"]
    assert d.manifest["steps"][0]["unseen"]=={"train":0,"validation":1,"test":1}
    assert d.partitions["validation"][0][1][1:5]==["0","0","0","1"]
    assert d.partitions["validation"][1][1][1:5]==["0","0","1","0"]


def test_ordinal_mode_and_scaling():
    rows=[(str(i),v,str(i)) for i,v in enumerate(["A","A","B","","C","","B","D"],1)]
    d=run(rows,[{"column":1,"method":"mode"},{"column":1,"method":"ordinal"}])
    assert d.manifest["steps"][0]["fill"]=="A"
    assert d.partitions["validation"][0][1][1]=="-1"
    assert d.partitions["validation"][1][1][1]=="0"
    rows=[(str(i),str(i),str(i)) for i in range(1,9)]
    d=run(rows,[{"column":1,"method":"minmax"}])
    assert d.partitions["train"][0][1][1]=="0"
    assert d.partitions["train"][-1][1][1]=="1"
    assert float(d.partitions["test"][-1][1][1])>1


@pytest.mark.parametrize("method",["median","robust","clip_iqr","clip_z","log1p"])
def test_numeric_transform(method):
    rows=[(str(i),str(i),str(i)) for i in range(1,9)]
    d=run(rows,[{"column":1,"method":method}])
    assert len(d.manifest["steps"])==1
    assert all(len(r)==3 for p in d.partitions.values() for _,r in p)


def test_dedup_is_explicit_and_provenance():
    rows=[(str(i),str(i),str(i)) for i in range(1,9)]
    rows.append(rows[1])
    d=run(rows,mode="random",dedup=True)
    assert d.manifest["removed_exact_duplicates"]==1
    assert sum(d.manifest["counts"].values())==8
    assert 9 not in [i for part in d.partitions.values() for i,_ in part]
    assert len(rows)==9


def test_unsafe_plans_rejected():
    rows=[(str(i),str(i),str(i)) for i in range(1,9)]
    for steps in ([{"column":2,"method":"mean"}],[{"column":1,"method":"onehot"},{"column":1,"method":"mean"}],[{"column":0,"method":"drop"},{"column":1,"method":"drop"}]):
        with pytest.raises(ValueError):run(rows,steps)
    with pytest.raises(ValueError):run(rows,train=90,val=20)
    with pytest.raises(ValueError):run([("1","2","")]+rows)
    with pytest.raises(ValueError):run([("1","2","1")]*4)
    with pytest.raises(ValueError):run(rows[:4]+[("5","-2","5")]+rows[5:],[{"column":1,"method":"log1p"}])


def test_export_exact_bundle_and_no_overwrite(tmp_path):
    rows=[(str(i),str(i),str(i)) for i in range(1,9)]
    d=run(rows,[{"column":1,"method":"standard"}])
    p=tmp_path/"out.zip"
    export_bundle(d,p)
    before=p.read_bytes()
    with ZipFile(p) as z:
        assert set(z.namelist())=={"train.csv","validation.csv","test.csv","row_provenance.csv","pipeline_manifest.json"}
        assert z.testzip() is None
        m=json.loads(z.read("pipeline_manifest.json"))
        assert m["source_sha256"]=="source-test" and m["fit_scope"]=="train_only"
        assert len(list(csv.reader(io.StringIO(z.read("train.csv").decode("utf-8-sig")))))==5
        assert len(list(csv.reader(io.StringIO(z.read("row_provenance.csv").decode("utf-8-sig")))))==9
    with pytest.raises(FileExistsError):export_bundle(d,p)
    assert before==p.read_bytes()
    assert preview(d,"test")["total"]==2
    assert preview(d,"test")["rows"][0][0]==7

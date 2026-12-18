import math
from pathlib import Path

import pytest

from xtrust.application.dashboard import dashboard, report_text
from xtrust.application.explorer import Explorer
from xtrust.science.data_hub import inspect_csv


def demo():
    data = inspect_csv(Path(__file__).resolve().parents[1] / "DATA_HUB_DEMO.csv", retain_records=True)
    e = Explorer(data.pop("records"), data["types"])
    return e, data


def test_full_snapshot_and_rules():
    e,p=demo()
    original=e.records.copy()
    e.select("Winter")
    d=dashboard(e,p,1,3)
    assert d["rows"]==6 and d["statistics"]["finite"]==5
    assert d["missing"]==1 and d["duplicates"]==1
    assert sum(y for x,y in d["charts"]["hist"])==5
    assert d["correlation"]["n"]==5
    assert len(d["matrix"])==4
    assert any(a[0]=="Missing cells" for a in d["advice"])
    assert any(a[0]=="Duplicate rows" for a in d["advice"])
    assert e.records==original
    assert p["sha256"] in report_text(d,True)
    assert "Bilimsel rapor" in report_text(d,True)
    assert "Scientific report" in report_text(d)


def test_text_and_undefined_correlation():
    e,p=demo()
    d=dashboard(e,p,4,1)
    assert d["statistics"]["finite"]==0
    assert d["charts"]["hist"]==[]
    assert d["correlation"]["pearson"] is None
    assert sum(c for _,c in d["charts"]["categories"])==6


def test_matrix_and_chart_limits():
    rows=[tuple(str(i+j) for j in range(8)) for i in range(1001)]
    p=dict(columns=list("ABCDEFGH"), types=["numeric"]*8, missing=[0]*8, nonfinite=[0]*8, duplicates=0, sha256="test")
    d=dashboard(Explorer(rows,p["types"]),p,7,6)
    assert d["matrixLabels"][:2]==["H","G"]
    assert len(d["matrix"])==6
    assert d["matrix"][0][1]==pytest.approx(1)
    assert d["correlation"]["n"]==1001
    assert sum(y for _,y in d["charts"]["hist"])==1001
    for key in ("ecdf","qq","scatter","outliers"):
        assert len(d["charts"][key])==500
    assert d["charts"]["ecdf"][-1][-1]==1
    assert len(d["charts"]["kde"])==48
    assert all(y>=0 and math.isfinite(y) for _,y in d["charts"]["kde"])


def test_constant_data_and_outlier():
    rows=[("1","4")]*19+[("100","4")]
    p=dict(columns=["a","b"],types=["numeric"]*2,missing=[0,0],nonfinite=[0,0],duplicates=18,sha256="test")
    d=dashboard(Explorer(rows,p["types"]),p,0,1)
    assert d["statistics"]["iqr_outliers"]==1
    assert d["correlation"]["pearson"] is None
    assert d["charts"]["outliers"][-1][2]==1
    assert any(a[0]=="IQR flags" for a in d["advice"])


def test_invalid_column():
    e,p=demo()
    with pytest.raises(ValueError):
        dashboard(e,p,-1,2)

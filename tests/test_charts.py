import base64
from pathlib import Path

import pytest

from xtrust.application.dashboard import dashboard
from xtrust.application.explorer import Explorer
from xtrust.science.data_hub import inspect_csv
from xtrust.ui.chart_export import write_chart_png


def test_reference_lines_and_limits():
    data=inspect_csv(Path(__file__).resolve().parents[1] / "DATA_HUB_DEMO.csv",retain_records=True)
    explorer=Explorer(data.pop("records"),data["types"])
    d=dashboard(explorer,data,1,3)
    meta=d["chartMeta"]
    assert meta["hist_end"]==25 and not meta["hist_constant"]
    assert meta["iqr_limits"]==pytest.approx([7.5,35.5])
    assert len(meta["qq_reference"])==2
    assert len(meta["ols_reference"])==2
    assert meta["ols_reference"][0][0]==8
    assert meta["ols_reference"][1][0]==25
    assert d["correlation"]["pearson"]==pytest.approx(.944796,abs=1e-6)


def test_constant_reference_unavailable():
    p=dict(columns=["a","b"],types=["numeric"]*2,missing=[0,0],nonfinite=[0,0],duplicates=0,sha256="test")
    d=dashboard(Explorer([("5","2"),("5","3")],p["types"]),p,0,1)
    assert d["chartMeta"]["hist_constant"]
    assert "ols_reference" not in d["chartMeta"]
    assert "qq_reference" not in d["chartMeta"]


def test_chart_export_is_exclusive(tmp_path):
    # Minimal actual PNG file (1×1).
    url="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aR1sAAAAASUVORK5CYII="
    path=tmp_path/"chart.png"
    write_chart_png(path,url)
    assert path.read_bytes()==base64.b64decode(url.split(",",1)[1])
    with pytest.raises(FileExistsError):
        write_chart_png(path,url)
    for bad in ("", "data:image/png;base64,AAA=", "data:image/png;base64,???"):
        with pytest.raises(ValueError):
            write_chart_png(tmp_path/"bad.png",bad)
    with pytest.raises(ValueError):
        write_chart_png(tmp_path/"chart.csv",url)

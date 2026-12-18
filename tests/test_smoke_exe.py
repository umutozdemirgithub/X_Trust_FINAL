import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location(
    "smoke_exe", Path(__file__).parents[1] / "scripts/smoke_exe.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


@pytest.mark.parametrize(
    "change,expected",
    [
        ({}, True),
        ({"visible": False}, False),
        ({"modules": 14}, False),
        ({"device_pixel_ratio": 1}, False),
        ({"width": 400}, False),
    ],
)
def test_validate(change, expected):
    report = dict(
        visible=True,
        modules=15,
        device_pixel_ratio=1.5,
        width=1100,
        height=700,
        minimum_width=800,
        minimum_height=500,
    )
    report.update(change)
    assert module.validate(report, 1.5) is expected

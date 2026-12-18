from types import SimpleNamespace
from xtrust.infrastructure.resources import ResourceMonitor


def test_nonblocking_telemetry():
    calls = []

    def cpu_percent(interval):
        calls.append(interval)
        return 12.5

    backend = SimpleNamespace(
        cpu_percent=cpu_percent,
        virtual_memory=lambda: SimpleNamespace(percent=40, available=12345),
    )
    snapshot = ResourceMonitor(backend).sample()
    assert calls == [None, None]
    assert (snapshot.cpu_percent, snapshot.ram_percent, snapshot.available_bytes) == (
        12.5,
        40,
        12345,
    )


def test_real_telemetry():
    sample = ResourceMonitor().sample()
    assert 0 <= sample.cpu_percent <= 100
    assert 0 <= sample.ram_percent <= 100
    assert sample.available_bytes >= 0

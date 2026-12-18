"""Read-only resource telemetry; unavailable readings are never fabricated."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceSnapshot:
    cpu_percent: float
    ram_percent: float
    available_bytes: int


class ResourceMonitor:
    def __init__(self, backend=None):
        if backend is None:
            import psutil

            backend = psutil
        self.backend = backend
        self.backend.cpu_percent(interval=None)  # prime nonblocking counter

    def sample(self) -> ResourceSnapshot:
        memory = self.backend.virtual_memory()
        return ResourceSnapshot(
            float(self.backend.cpu_percent(interval=None)),
            float(memory.percent),
            int(memory.available),
        )

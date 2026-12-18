from pathlib import Path
from typing import Any, Callable
from xtrust.science.data_hub import inspect_csv


def profile_file(path: str, *, cancelled: Callable[[], bool] = lambda: False,
                 progress: Callable[[int], None] = lambda n: None, retain_records: bool = False) -> dict[str, Any]:
    return inspect_csv(Path(path), cancelled=cancelled, progress=progress, retain_records=retain_records)

"""GUI-independent run freshness ledger. Revisions are monotonic, not hashes.

Configurations are opaque UI snapshots; the scientific engines remain responsible
for validating and executing the typed request. Changing then reverting a draft
still requires a fresh run (conservative scientific provenance).
"""
from dataclasses import dataclass

CHANNELS = ("prep", "model", "comparison", "cnn", "multi", "validation", "science", "search", "analysis_preview")
FITTED_DEPENDENTS = ("model", "comparison", "validation", "search", "science", "analysis_preview")


@dataclass
class Entry:
    revision: int = 0
    config: str | None = None
    running: int | None = None
    result: int | None = None
    terminal: str = "NOT_RUN"


class Workflow:
    def __init__(self):
        self.entries = {name: Entry() for name in CHANNELS}
        self.role_identity = None
        self.protocol_identity = None

    def reset(self):
        self.role_identity = None
        self.protocol_identity = None
        for e in self.entries.values():
            e.revision += 1
            e.running = e.result = None
            e.terminal = "NOT_RUN"

    def _invalidate(self, names):
        for name in names:
            self.entries[name].revision += 1

    def update_roles(self, identity: str | None):
        """Invalidate all role-dependent results, including active runs."""
        if identity == self.role_identity:
            return False
        self.role_identity = identity
        self.protocol_identity = None
        self._invalidate(CHANNELS)
        return True

    def update_protocol(self, identity):
        if identity == self.protocol_identity:
            return False
        self.protocol_identity = identity
        self._invalidate(("model", "comparison", "cnn", "multi", "science", "search", "analysis_preview"))
        return True

    def update(self, name, config):
        e = self.entries[name]
        if e.config == config:
            return False
        # First registration is also a change, including legacy/API callers.
        e.config = config
        self._invalidate((name,))
        if name in ("prep", "validation"):
            self.update_protocol(None)
        if name == "prep":
            self._invalidate(FITTED_DEPENDENTS)
        return True

    def start(self, name):
        e = self.entries[name]
        if e.running is not None:
            raise RuntimeError("Run already active")
        if name in ("prep", "validation"):
            self.update_protocol(None)
        if name == "prep":
            self._invalidate(FITTED_DEPENDENTS)
        # Distinguish even two executions of the same request in history.
        e.revision += 1
        e.running = e.revision
        e.result = None
        e.terminal = "NOT_RUN"

    def complete(self, name):
        e = self.entries[name]
        if e.running is None:
            raise RuntimeError("No active run")
        e.result, e.running = e.running, None
        e.terminal = "COMPLETE"
        return e.result

    def fail(self, name, cancelled=False):
        e = self.entries[name]
        e.running = e.result = None
        e.terminal = "CANCELLED" if cancelled else "FAILED"

    def clear(self, name):
        e = self.entries[name]
        e.running = e.result = None
        e.terminal = "NOT_RUN"

    def select(self, name, revision):
        e = self.entries[name]
        if e.running is not None:
            raise RuntimeError("Cannot select history while running")
        e.result = revision
        e.terminal = "COMPLETE"

    def status(self, name):
        e = self.entries[name]
        if e.running is not None:
            return "RUNNING"
        if e.result is not None:
            return "CURRENT" if e.result == e.revision else "STALE"
        return e.terminal

    def current(self, name):
        return self.status(name) == "CURRENT"

    def snapshot(self):
        return {name: self.status(name) for name in CHANNELS}

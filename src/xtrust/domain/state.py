from enum import StrEnum


class State(StrEnum):
    NOT_RUN = "NOT RUN"
    READY = "READY"
    RUNNING = "RUNNING"
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    STALE = "STALE"
    CANCELLED = "CANCELLED"
    TIME_LIMIT = "TIME LIMIT"
    FAILED = "FAILED"
    UNSUPPORTED = "UNSUPPORTED"


class Workflow:
    def __init__(self, steps: tuple[str, ...]):
        if not steps or len(set(steps)) != len(steps):
            raise ValueError("Unique steps required")
        self.steps = steps
        self.states = dict.fromkeys(steps, State.NOT_RUN)
        self.states[steps[0]] = State.READY

    def start(self, step: str) -> None:
        if self.states[step] != State.READY:
            raise ValueError("Step not ready")
        self.states[step] = State.RUNNING

    def finish(self, step: str, result: State) -> None:
        if self.states[step] != State.RUNNING or result not in (
            State.COMPLETE,
            State.FAILED,
            State.CANCELLED,
            State.TIME_LIMIT,
            State.PARTIAL,
            State.UNSUPPORTED,
        ):
            raise ValueError("Invalid transition")
        self.states[step] = result
        i = self.steps.index(step)
        if result == State.COMPLETE and i + 1 < len(self.steps):
            self.states[self.steps[i + 1]] = State.READY

    def invalidate(self, step: str) -> None:
        i = self.steps.index(step)
        if State.RUNNING in self.states.values():
            raise ValueError("Cancel active work first")
        self.states[step] = State.READY
        for later in self.steps[i + 1 :]:
            self.states[later] = State.STALE

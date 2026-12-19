"""Causal Hampel detection with immutable, explicit history updates."""
from dataclasses import dataclass
import math
from xtrust.science.statistics import number
from xtrust.science.outlier_detection import fit_outlier_rule


@dataclass(frozen=True)
class CausalHampel:
    history: tuple
    window: int
    threshold: float

    @classmethod
    def fit(cls, training_values, window=7, threshold=3.5):
        if type(window) is not int or window < 4:
            raise ValueError('Window must be an integer >= 4')
        threshold = float(threshold)
        if not math.isfinite(threshold) or threshold <= 0:
            raise ValueError('Invalid threshold')
        return cls(tuple(number(v) for v in training_values)[-window:], window, threshold)

    def evaluate(self, values, *, update_history=False):
        """Score against preceding observations; optionally advance with observed values.

        Default frozen history is suitable for independent holdout evaluation.
        Online updates require chronological input and explicit opt-in.
        Missing observations occupy a window position; no values are repaired.
        """
        history = self.history
        flags, rules = [], []
        for value in values:
            rule = fit_outlier_rule(history, 'modified_zscore', self.threshold)
            flags.append(rule.detect([value])[0])
            rules.append(rule)
            if update_history:
                history = (*history, number(value))[-self.window:]
        return tuple(flags), tuple(rules), CausalHampel(history, self.window, self.threshold)

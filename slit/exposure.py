"""Accumulate detections for one optical setup, target and random seed."""

from math import isfinite

from .experiment import Experiment
from .photons import PhotonSampler

DEFAULT_SEED = 42
DEFAULT_TARGET = 10_000
DEFAULT_RATE = 1_000
MAX_TARGET = 100_000
MAX_RATE = 10_000


class Exposure:
    """A bounded sequence of detector hits and the corresponding bin counts."""

    def __init__(self, setup: Experiment, target: int = DEFAULT_TARGET,
                 seed: int = DEFAULT_SEED):
        """Start empty with a fresh sampling stream for the selected experiment."""
        if type(target) is not int or not 1 <= target <= MAX_TARGET:
            raise ValueError(f"Choose a target from 1 to {MAX_TARGET}.")
        self.setup = setup
        self.target = target
        self.seed = seed
        profile = setup.profile()
        self._sampler = PhotonSampler(profile, seed)
        self.hits: list[int] = []
        self.counts = [0] * len(profile)
        self._fraction = 0.0

    @property
    def available(self) -> bool:
        """Allow further detections only with light and room below the target."""
        return (self.setup.upper_open or self.setup.lower_open) and len(self.hits) < self.target

    def add(self, count: int = 1) -> None:
        """Append at most the remaining number of hits in their original order."""
        if type(count) is not int or count < 0:
            raise ValueError("The number of detections must be a non-negative integer.")
        hits = self._sampler.expose(min(count, self.target - len(self.hits)))
        self.hits.extend(hits)
        for index in hits:
            self.counts[index] += 1

    def advance(self, seconds: float, rate: int) -> None:
        """Accumulate fractional arrivals across frames at the chosen hits per second."""
        if type(rate) is not int or not 1 <= rate <= MAX_RATE:
            raise ValueError(f"Choose a rate from 1 to {MAX_RATE}.")
        if type(seconds) not in (int, float) or not isfinite(seconds) or seconds < 0:
            raise ValueError("Elapsed time must be finite and non-negative.")
        due = self._fraction + min(seconds, self.target) * rate
        whole = int(due)
        self._fraction = due - whole
        self.add(whole)

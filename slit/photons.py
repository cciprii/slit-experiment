"""Sample individual detector positions from a discrete wave intensity profile."""

from bisect import bisect_right
from math import isfinite
from random import Random


def cumulative_profile(intensities: tuple[float, ...]) -> tuple[float, ...]:
    """Return normalized cumulative weights, or an empty tuple for a dark screen."""
    if not intensities:
        raise ValueError("The detector needs at least one sample.")
    for value in intensities:
        if type(value) not in (int, float) or value < 0 or not isfinite(value):
            raise ValueError("Intensities must be finite, non-negative numbers.")
    peak = max(intensities)
    if peak == 0:
        return ()

    # Scale first so even very bright samples cannot overflow the running sum.
    total = 0.0
    cumulative = []
    for value in intensities:
        total += value / peak
        cumulative.append(total)
    return tuple(weight / total for weight in cumulative)


class PhotonSampler:
    """Draw independent hits for one fixed profile using a private random stream."""

    def __init__(self, intensities: tuple[float, ...], seed: int):
        """Prepare the distribution once and start a repeatable exposure."""
        if type(seed) is not int:
            raise ValueError("The seed must be an integer.")
        self._random = Random(seed)
        self._cumulative = cumulative_profile(intensities)

    def detect(self) -> int | None:
        """Return one detector index, or None if no light reaches the detector."""
        if not self._cumulative:
            return None
        # The first endpoint strictly above the draw skips all zero-width bins.
        return bisect_right(self._cumulative, self._random.random())

    def expose(self, count: int) -> tuple[int, ...]:
        """Draw count detections in arrival order, returning no hits in darkness."""
        if type(count) is not int or count < 0:
            raise ValueError("The number of detections must be a non-negative integer.")
        if not self._cumulative:
            return ()
        return tuple(self.detect() for _ in range(count))

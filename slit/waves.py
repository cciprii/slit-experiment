"""Small complex-amplitude toolkit for coherent waves."""

from dataclasses import dataclass
from math import cos, isfinite, sin


@dataclass(frozen=True)
class Amplitude:
    """A complex wave amplitude given by its real and imaginary components."""

    real: float
    imag: float

    def __post_init__(self) -> None:
        """Reject undefined components before they contaminate an intensity."""
        if not (isfinite(self.real) and isfinite(self.imag)):
            raise ValueError("Both amplitude components must be finite.")

    @classmethod
    def unit(cls, phase: float) -> "Amplitude":
        """Create a wave of unit magnitude at the given phase in radians."""
        return cls(cos(phase), sin(phase))

    def __add__(self, other: "Amplitude") -> "Amplitude":
        """Superpose two waves by adding their components."""
        return Amplitude(self.real + other.real, self.imag + other.imag)

    def intensity(self) -> float:
        """Return the squared magnitude of this amplitude."""
        return self.real**2 + self.imag**2

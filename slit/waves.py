"""Small complex-amplitude toolkit for coherent waves."""

from dataclasses import dataclass
from math import cos, isfinite, pi, sin, tau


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


def fresnel_profile(wavelength: float, separation: float, width: float,
                    source: float, screen: float, step: float, radius: int) -> tuple[float, ...]:
    """Integrate a centred slit pair in millimetres and return 2*radius+1 intensities.

    The first six arguments are positive lengths in mm. Each opening is narrower
    than the centre separation. The phase at aperture coordinate u is
    pi/λ * ((1/source + 1/screen)*u² - 2*x*u/screen), up to a common term.
    Symmetric points ±u share the quadratic term and combine into a cosine.
    """
    lengths = (wavelength, separation, width, source, screen, step)
    if not all(isfinite(value) and value > 0 for value in lengths) or width >= separation:
        raise ValueError("Lengths must be positive and the two slits must be distinct.")
    if type(radius) is not int or radius < 0:
        raise ValueError("Sample radius must be a nonnegative integer.")

    # Composite Simpson weights integrate one opening. Its mirror is included
    # by the cosine, so the normalized weights sum to one.
    intervals = 128
    curvature = pi / wavelength * (1 / source + 1 / screen)
    phase_step = tau * step / (wavelength * screen)
    samples = []
    for i in range(intervals + 1):
        u = separation / 2 + width * (i / intervals - 0.5)
        weight = 1 if i in (0, intervals) else (4 if i % 2 else 2)
        wave = Amplitude.unit(curvature * u * u)
        samples.append((phase_step * u, weight * wave.real, weight * wave.imag))

    half = []
    for index in range(radius + 1):
        real = imag = 0.0
        for phase, re, im in samples:
            factor = cos(index * phase)
            real += factor * re
            imag += factor * im
        amplitude = Amplitude(real / (3 * intervals), imag / (3 * intervals))
        half.append(amplitude.intensity())
    return tuple(half[:0:-1] + half)

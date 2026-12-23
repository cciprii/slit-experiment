"""Model a symmetric optical bench with a centred, coherent point source."""

from dataclasses import dataclass
from functools import lru_cache
from math import tau

from .waves import Amplitude, fresnel_profile

WAVELENGTH_NM = (400, 700)
SEPARATION_UM = (100, 500)
DISTANCE_CM = (50, 250)
SOURCE_CM = (10, 250)
SLIT_WIDTH_UM = (5, 150)
HALF_SCREEN_MM = 10
SAMPLES_PER_MM = 40


def width_limit(separation_um: int) -> int:
    """Keep at least one micrometre of barrier between the two openings."""
    return min(SLIT_WIDTH_UM[1], separation_um - 1)


@dataclass(frozen=True)
class Experiment:
    """Optical settings in slider units, with an optional ideal point-slit comparison."""

    wavelength_nm: int = 520
    separation_um: int = 260
    distance_cm: int = 150
    source_cm: int = 100
    slit_width_um: int = 65
    ideal: bool = False

    def __post_init__(self) -> None:
        """Reject invalid dimensions, overlapping openings and invalid model choices."""
        for value, (low, high), name in (
            (self.wavelength_nm, WAVELENGTH_NM, "Wavelength (nm)"),
            (self.separation_um, SEPARATION_UM, "Slit separation (µm)"),
            (self.distance_cm, DISTANCE_CM, "Screen distance (cm)"),
            (self.source_cm, SOURCE_CM, "Source distance (cm)"),
            (self.slit_width_um, SLIT_WIDTH_UM, "Slit width (µm)"),
        ):
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{name} must be an integer from {low} to {high}.")
        if self.slit_width_um > width_limit(self.separation_um):
            raise ValueError("Slit width must be less than centre separation.")
        if type(self.ideal) is not bool:
            raise ValueError("The ideal model flag must be a boolean.")

    @property
    def spacing_mm(self) -> float:
        """Return the nominal small-angle fringe period λL/d in millimetres."""
        return self.wavelength_nm * self.distance_cm / (100 * self.separation_um)

    @lru_cache(maxsize=8)
    def profile(self) -> tuple[float, ...]:
        """Sample both detector edges and reuse the result while only the probe moves."""
        radius = HALF_SCREEN_MM * SAMPLES_PER_MM
        if not self.ideal:
            return fresnel_profile(
                self.wavelength_nm * 1e-6, self.separation_um * 1e-3,
                self.slit_width_um * 1e-3, self.source_cm * 10,
                self.distance_cm * 10, 1 / SAMPLES_PER_MM, radius,
            )

        # A centred source contributes the same phase to both point openings.
        first = Amplitude.unit(0)
        values = []
        for index in range(-radius, radius + 1):
            x_mm = index / SAMPLES_PER_MM
            second = Amplitude.unit(tau * x_mm / self.spacing_mm)
            values.append((first + second).intensity() / 4)
        return tuple(values)

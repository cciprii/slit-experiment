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
    upper_open: bool = True
    lower_open: bool = True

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
        if type(self.upper_open) is not bool or type(self.lower_open) is not bool:
            raise ValueError("Each slit must be either open or closed.")

    @property
    def slit_status(self) -> str:
        """Name the open paths consistently in the diagram and intensity graph."""
        if self.upper_open and self.lower_open:
            return "Double slit"
        if self.upper_open:
            return "Upper slit only"
        if self.lower_open:
            return "Lower slit only"
        return "Both slits closed"

    @property
    def spacing_mm(self) -> float:
        """Return the nominal small-angle fringe period λL/d in millimetres."""
        return self.wavelength_nm * self.distance_cm / (100 * self.separation_um)

    def first_minimum(self) -> int | None:
        """Find the first positive local minimum with both slits open, if visible."""
        if not (self.upper_open and self.lower_open):
            return None
        values = self.profile()
        for index in range(len(values) // 2 + 1, len(values) - 1):
            if values[index - 1] > values[index] <= values[index + 1]:
                return index
        return None

    @lru_cache(maxsize=8)
    def profile(self) -> tuple[float, ...]:
        """Keep both-open normalization for every shutter state, including darkness."""
        radius = HALF_SCREEN_MM * SAMPLES_PER_MM
        if not (self.upper_open or self.lower_open):
            return (0.0,) * (2 * radius + 1)
        single = self.upper_open != self.lower_open
        if not self.ideal:
            values = fresnel_profile(
                self.wavelength_nm * 1e-6, self.separation_um * 1e-3,
                self.slit_width_um * 1e-3, self.source_cm * 10,
                self.distance_cm * 10, 1 / SAMPLES_PER_MM, radius,
                upper_only=single,
            )
            # The centred source makes the lower opening a mirror of the upper.
            return values if self.upper_open else values[::-1]

        if single:
            return (0.25,) * (2 * radius + 1)

        # A centred source contributes the same phase to both point openings.
        first = Amplitude.unit(0)
        values = []
        for index in range(-radius, radius + 1):
            x_mm = index / SAMPLES_PER_MM
            second = Amplitude.unit(tau * x_mm / self.spacing_mm)
            values.append((first + second).intensity() / 4)
        return tuple(values)

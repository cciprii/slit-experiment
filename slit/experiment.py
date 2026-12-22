"""Compute a normalized, small-angle interference pattern for two narrow slits."""

from dataclasses import dataclass
from math import tau

from .waves import Amplitude

# Each range is shared by the validation rules and the corresponding slider.
WAVELENGTH_NM = (400, 700)
SEPARATION_UM = (100, 500)
DISTANCE_CM = (50, 250)
HALF_SCREEN_MM = 10
SAMPLES_PER_MM = 40


@dataclass(frozen=True)
class Experiment:
    """An optical setup with integer slider values in the indicated units."""

    wavelength_nm: int = 520
    separation_um: int = 260
    distance_cm: int = 150

    def __post_init__(self) -> None:
        """Reject invalid inputs, including booleans and non-finite numbers."""
        for value, (low, high), name in (
            (self.wavelength_nm, WAVELENGTH_NM, "Wavelength (nm)"),
            (self.separation_um, SEPARATION_UM, "Slit separation (µm)"),
            (self.distance_cm, DISTANCE_CM, "Screen distance (cm)"),
        ):
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{name} must be an integer from {low} to {high}.")

    @property
    def spacing_mm(self) -> float:
        """Return the distance between adjacent maxima, λL/d in millimetres."""
        return self.wavelength_nm * self.distance_cm / (100 * self.separation_um)

    def profile(self) -> list[float]:
        """Sample relative intensity left to right, including both detector edges."""
        radius = HALF_SCREEN_MM * SAMPLES_PER_MM
        first = Amplitude.unit(0)
        values = []
        for index in range(-radius, radius + 1):
            x_mm = index / SAMPLES_PER_MM
            second = Amplitude.unit(tau * x_mm / self.spacing_mm)
            # Equal waves in phase have amplitude 2 and intensity 4.
            values.append((first + second).intensity() / 4)
        return values

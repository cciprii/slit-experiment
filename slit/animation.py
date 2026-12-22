"""Draw slowed, schematic wavefronts beside a quantitative detector."""

from functools import lru_cache
from math import atan2, degrees, hypot, isfinite

from PIL import Image, ImageDraw, ImageFont

from .detector import BACKGROUND, LEFT, MUTED, TEXT, WIDTH, intensity_color, readout
from .experiment import Experiment, HALF_SCREEN_MM

SOURCE_X, SCREEN_X = 90, 700
TOP, BOTTOM = 62, 342
CENTRE = (TOP + BOTTOM) // 2
SCALE = 3  # Draw thin arcs at subpixel resolution before downsampling.
SPEED = 46  # Illustrative pixels per second.
NM_PER_PIXEL = 23


def probe_at(y: int) -> int:
    """Map a vertical pointer position to a detector sample, positive upwards."""
    return min(WIDTH, max(0, round(WIDTH * (BOTTOM - y) / (BOTTOM - TOP))))


@lru_cache(maxsize=1)
def _apparatus(setup: Experiment, probe: int) -> Image.Image:
    """Cache stationary labels, detector colours and probe for the current setup."""
    image = Image.new("RGB", (WIDTH + 2 * LEFT, 426), BACKGROUND)
    draw = ImageDraw.Draw(image)
    label = ImageFont.load_default(size=15)
    draw.text((LEFT, 22), "Double slit   /   Wavefronts", TEXT,
              font=ImageFont.load_default(size=22))
    draw.text((LEFT + WIDTH, 26), f"Fringe spacing   {setup.spacing_mm:.3f} mm",
              "#74ebdc", font=label, anchor="ra")
    profile = setup.profile()
    for y in range(TOP, BOTTOM + 1):
        draw.line((714, y, 782, y), intensity_color(profile[probe_at(y)]))
    for mm in range(-HALF_SCREEN_MM, HALF_SCREEN_MM + 1, 2):
        y = CENTRE - mm * (BOTTOM - TOP) / (2 * HALF_SCREEN_MM)
        draw.line((788, y, 795, y), MUTED)
        draw.text((804, y), str(mm), MUTED, font=label, anchor="lm")
    marker = BOTTOM - round(probe * (BOTTOM - TOP) / WIDTH)
    draw.polygon([(707, marker - 5), (714, marker), (707, marker + 5)], "#ffca70")
    draw.line((714, marker, 795, marker), "#ffca70")
    draw.text((LEFT, 394), readout(probe, profile), "#ffca70", font=label)
    draw.text((860, 394), "Drag vertically to measure", MUTED, font=label, anchor="ra")
    return image


def _crests(draw: ImageDraw.ImageDraw, x: int, y: int, angles: tuple[float, float],
            offset: float, pitch: float, extent: float, color: str) -> None:
    """Draw successive crests in a forward-facing cone, spaced by one wavelength."""
    radius = offset % pitch
    while radius < extent:
        bounds = ((x - radius) * SCALE, (y - radius) * SCALE,
                  (x + radius) * SCALE, (y + radius) * SCALE)
        draw.arc(bounds, *angles, fill=color, width=5)
        radius += pitch


def render_waves(setup: Experiment, seconds: float, probe: int = WIDTH // 2) -> Image.Image:
    """Render a frame at a nonnegative simulation time with the given probe sample."""
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds < 0:
        raise ValueError("Elapsed time must be finite and nonnegative.")
    if type(probe) is not int or not 0 <= probe <= WIDTH:
        raise ValueError("Choose a sample on the detector.")
    image = _apparatus(setup, probe).copy()
    # Stylized optical dimensions keep both openings visible at every setting.
    plate = 330 - round((setup.distance_cm - 150) * 0.65)
    half_gap = round(setup.separation_um / 7)
    pitch = setup.wavelength_nm / NM_PER_PIXEL
    travel = SPEED * seconds
    source_path = hypot(plate - SOURCE_X, half_gap)
    field = Image.new("RGB", (SCREEN_X * SCALE, (BOTTOM - TOP) * SCALE), BACKGROUND)
    wave = ImageDraw.Draw(field)
    mid = CENTRE - TOP
    angle = degrees(atan2(half_gap + 22, plate - SOURCE_X))
    for sign in (-1, 1):
        end_y = mid + sign * half_gap
        wave.line((SOURCE_X * SCALE, mid * SCALE, plate * SCALE, end_y * SCALE),
                  fill="#44647a", width=SCALE)
    _crests(wave, SOURCE_X, mid, (-angle, angle), travel, pitch, source_path + 20, "#71d9de")
    wave.rectangle((plate * SCALE, 0, field.width, field.height), BACKGROUND)
    for sign, color in ((-1, "#76ead6"), (1, "#78baff")):
        y = mid + sign * half_gap
        angles = (degrees(atan2(-y, SCREEN_X - plate)),
                  degrees(atan2(2 * mid - y, SCREEN_X - plate)))
        _crests(wave, plate, y, angles, travel - source_path, pitch,
                hypot(SCREEN_X - plate, mid + half_gap), color)
    image.paste(field.resize((SCREEN_X, BOTTOM - TOP), Image.Resampling.BILINEAR), (0, TOP))

    draw = ImageDraw.Draw(image)
    slit_a, slit_b = CENTRE - half_gap, CENTRE + half_gap
    for start, end in ((TOP + 10, slit_a - 7), (slit_a + 7, slit_b - 7),
                       (slit_b + 7, BOTTOM - 10)):
        draw.rounded_rectangle((plate - 4, start, plate + 4, end), 2, "#98adc0")
    draw.rounded_rectangle((SCREEN_X - 4, TOP, SCREEN_X + 3, BOTTOM), 2, "#98adc0")
    draw.rounded_rectangle((SOURCE_X - 15, CENTRE - 43, SOURCE_X - 5, CENTRE + 43), 3, "#98adc0")
    draw.ellipse((SOURCE_X - 7, CENTRE - 7, SOURCE_X + 7, CENTRE + 7), "#74ebdc")
    draw.ellipse((SOURCE_X - 3, CENTRE - 3, SOURCE_X + 3, CENTRE + 3), TEXT)
    label = ImageFont.load_default(size=15)
    for x, name in ((SOURCE_X, "Light source"), (plate, "Double slit"), (756, "Screen (mm)")):
        draw.text((x, 363), name, MUTED, font=label, anchor="mm")
    return image

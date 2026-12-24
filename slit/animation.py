"""Draw slowed, schematic wavefronts beside a quantitative detector."""

from functools import lru_cache
from math import atan2, degrees, hypot, isfinite

from PIL import Image, ImageDraw, ImageFont

from .detector import BACKGROUND, FRAME_SIZE, LEFT, MUTED, TEXT, WIDTH, intensity_color, readout
from .experiment import DISTANCE_CM, SOURCE_CM, Experiment, HALF_SCREEN_MM

PLATE_X = 410
PIXELS_PER_CM = 1.4  # One fixed horizontal scale for both arms of the bench.
TOP, BOTTOM = 62, 342
CENTRE = (TOP + BOTTOM) // 2
SCALE = 3  # Draw thin arcs at subpixel resolution before downsampling.
SPEED = 46  # Illustrative pixels per second.
NM_PER_PIXEL = 23


def probe_at(y: int) -> int:
    """Map a vertical pointer position to a detector sample, positive upwards."""
    return min(WIDTH, max(0, round(WIDTH * (BOTTOM - y) / (BOTTOM - TOP))))


def bench_positions(setup: Experiment) -> tuple[int, int]:
    """Place source and screen independently, measured from the fixed barrier."""
    source = PLATE_X - round(setup.source_cm * PIXELS_PER_CM)
    screen = PLATE_X + round(setup.distance_cm * PIXELS_PER_CM)
    return source, screen


def plate_geometry(setup: Experiment) -> tuple[int, int]:
    """Magnify the transverse slit spacing and width, returning half-sizes in pixels."""
    half_gap = round(setup.separation_um / 7)
    half_width = 2 if setup.ideal else min(half_gap - 2, max(3, round(setup.slit_width_um / 7)))
    return half_gap, half_width


def _ruler(draw: ImageDraw.ImageDraw, setup: Experiment) -> None:
    """Mark each 25 cm along the bench and label the two active distances."""
    source, screen = bench_positions(setup)
    left = PLATE_X - round(SOURCE_CM[1] * PIXELS_PER_CM)
    right = PLATE_X + round(DISTANCE_CM[1] * PIXELS_PER_CM)
    draw.line((left, 50, right, 50), "#344457")
    for cm in range(-SOURCE_CM[1], DISTANCE_CM[1] + 1, 25):
        x = PLATE_X + round(cm * PIXELS_PER_CM)
        draw.line((x, 47, x, 53), "#527087")
    draw.line((source, 50, screen, 50), MUTED)
    for x in (source, PLATE_X, screen):
        draw.line((x, 43, x, 57), TEXT, width=2)
    label = ImageFont.load_default(size=15)
    for start, end, cm in ((source, PLATE_X, setup.source_cm),
                           (PLATE_X, screen, setup.distance_cm)):
        # Put short-span labels outside the span so both end marks stay visible.
        centre = (start + end) // 2 if end - start >= 65 else start - 34
        draw.rectangle((centre - 28, 40, centre + 28, 59), BACKGROUND)
        draw.text((centre, 49), f"{cm} cm", TEXT, font=label, anchor="mm")


@lru_cache(maxsize=1)
def _apparatus(setup: Experiment, probe: int) -> Image.Image:
    """Cache stationary labels, detector colours and probe for the current setup."""
    image = Image.new("RGB", FRAME_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)
    label = ImageFont.load_default(size=15)
    draw.text((LEFT, 8), f"{setup.slit_status}   /   Schematic", TEXT,
              font=ImageFont.load_default(size=22))
    opening = "Ideal slits" if setup.ideal else f"Width  {setup.slit_width_um} microns"
    geometry = f"{opening}     Centres  {setup.separation_um} microns"
    if setup.upper_open and setup.lower_open:
        geometry += f"     Period  {setup.spacing_mm:.3f} mm"
    draw.text((LEFT + WIDTH, 13), geometry, "#74ebdc", font=label, anchor="ra")
    _ruler(draw, setup)
    _, screen = bench_positions(setup)
    profile = setup.profile()
    for y in range(TOP, BOTTOM + 1):
        draw.line((screen + 14, y, screen + 82, y), intensity_color(profile[probe_at(y)]))
    for mm in range(-HALF_SCREEN_MM, HALF_SCREEN_MM + 1, 2):
        y = CENTRE - mm * (BOTTOM - TOP) / (2 * HALF_SCREEN_MM)
        draw.line((screen + 88, y, screen + 95, y), MUTED)
        draw.text((screen + 104, y), str(mm), MUTED, font=label, anchor="lm")
    marker = BOTTOM - round(probe * (BOTTOM - TOP) / WIDTH)
    draw.polygon([(screen + 7, marker - 5), (screen + 14, marker),
                  (screen + 7, marker + 5)], "#ffca70")
    draw.line((screen + 14, marker, screen + 95, marker), "#ffca70")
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
    source, screen = bench_positions(setup)
    half_gap, half_width = plate_geometry(setup)
    pitch = setup.wavelength_nm / NM_PER_PIXEL
    travel = SPEED * seconds
    source_path = hypot(PLATE_X - source, half_gap)
    field = Image.new("RGB", (screen * SCALE, (BOTTOM - TOP) * SCALE), BACKGROUND)
    wave = ImageDraw.Draw(field)
    mid = CENTRE - TOP
    angle = degrees(atan2(half_gap + half_width + 12, PLATE_X - source))
    for sign in (-1, 1):
        end_y = mid + sign * half_gap
        wave.line((source * SCALE, mid * SCALE, PLATE_X * SCALE, end_y * SCALE),
                  fill="#44647a", width=SCALE)
    _crests(wave, source, mid, (-angle, angle), travel, pitch, source_path + 20, "#71d9de")
    wave.rectangle((PLATE_X * SCALE, 0, field.width, field.height), BACKGROUND)
    for sign, color, opened in ((-1, "#76ead6", setup.upper_open),
                                (1, "#78baff", setup.lower_open)):
        if not opened:
            continue
        y = mid + sign * half_gap
        angles = (degrees(atan2(-y, screen - PLATE_X)),
                  degrees(atan2(2 * mid - y, screen - PLATE_X)))
        _crests(wave, PLATE_X, y, angles, travel - source_path, pitch,
                hypot(screen - PLATE_X, mid + half_gap), color)
    image.paste(field.resize((screen, BOTTOM - TOP), Image.Resampling.BILINEAR), (0, TOP))

    draw = ImageDraw.Draw(image)
    slit_a, slit_b = CENTRE - half_gap, CENTRE + half_gap
    for start, end in ((TOP + 10, slit_a - half_width),
                       (slit_a + half_width, slit_b - half_width),
                       (slit_b + half_width, BOTTOM - 10)):
        draw.rounded_rectangle((PLATE_X - 4, start, PLATE_X + 4, end), 2, "#98adc0")
    for y, opened in ((slit_a, setup.upper_open), (slit_b, setup.lower_open)):
        if not opened:
            draw.rectangle((PLATE_X - 6, y - half_width, PLATE_X + 6, y + half_width),
                           fill="#ff996d")
    draw.rounded_rectangle((screen - 4, TOP, screen + 3, BOTTOM), 2, "#98adc0")
    draw.rounded_rectangle((source - 15, CENTRE - 43, source - 5, CENTRE + 43), 3, "#98adc0")
    draw.ellipse((source - 7, CENTRE - 7, source + 7, CENTRE + 7), "#74ebdc")
    draw.ellipse((source - 3, CENTRE - 3, source + 3, CENTRE + 3), TEXT)
    label = ImageFont.load_default(size=15)
    if PLATE_X - source < 100:
        draw.text((source - 25, CENTRE), "Light source", MUTED, font=label, anchor="rm")
    else:
        draw.text((source, 363), "Light source", MUTED, font=label, anchor="mm")
    draw.text((PLATE_X, 363), "Barrier", MUTED, font=label, anchor="mm")
    draw.text((screen + 50, 363), "Screen (mm)", MUTED, font=label, anchor="mm")
    return image

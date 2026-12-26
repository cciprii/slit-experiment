"""Draw a repeatable photon exposure and inspect a small region of the screen."""

from functools import lru_cache
from random import Random

from PIL import Image, ImageDraw, ImageFont

from .detector import BACKGROUND, FRAME_SIZE, LEFT, MUTED, TEXT, WIDTH
from .experiment import Experiment, HALF_SCREEN_MM, SAMPLES_PER_MM
from .photons import PhotonSampler

SEED = 42
DETECTIONS = 10_000
TOP, BOTTOM = 65, 238
TEAL = "#74ebdc"
AMBER = "#ffca70"


@lru_cache(maxsize=2)
def _exposure(setup: Experiment) -> tuple[Image.Image, tuple[int, ...]]:
    """Cache the unmarked image and exact counts so moving the probe adds no hits."""
    hits = PhotonSampler(setup.profile(), SEED).expose(DETECTIONS)
    image = Image.new("RGB", FRAME_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)
    label = ImageFont.load_default(size=15)
    title = ImageFont.load_default(size=22)
    draw.text((LEFT, 21), f"{setup.slit_status}   /   Photon hits", TEXT, font=title)
    draw.text((LEFT + WIDTH, 26), f"{len(hits):,} detections      Seed {SEED}",
              TEAL, font=label, anchor="ra")
    draw.rectangle((LEFT, TOP, LEFT + WIDTH, BOTTOM), fill="#050c14")
    counts = [0] * (WIDTH + 1)
    # Vertical scatter only separates marks. It must never affect the optical draws.
    rows = Random(0)
    for index in hits:
        counts[index] += 1
        draw.point((LEFT + index, rows.randint(TOP, BOTTOM)), TEAL)
    for mm in range(-HALF_SCREEN_MM, HALF_SCREEN_MM + 1, 2):
        x = LEFT + (HALF_SCREEN_MM + mm) * SAMPLES_PER_MM
        draw.line((x, BOTTOM + 1, x, BOTTOM + 7), MUTED)
        draw.text((x, BOTTOM + 20), str(mm), MUTED, font=label, anchor="mm")
    draw.text((LEFT + WIDTH // 2, 285), "Detector position (mm)", TEXT,
              font=label, anchor="mm")
    return image, tuple(counts)


def render_snapshot(setup: Experiment, probe: int = WIDTH // 2) -> Image.Image:
    """Mark the probe and count hits within 0.100 mm, clipped to the detector."""
    if type(probe) is not int or not 0 <= probe <= WIDTH:
        raise ValueError("Choose a sample on the detector.")
    exposure, counts = _exposure(setup)
    image = exposure.copy()
    draw = ImageDraw.Draw(image)
    label = ImageFont.load_default(size=15)
    title = ImageFont.load_default(size=21)
    radius = SAMPLES_PER_MM // 10
    start, end = max(0, probe - radius), min(WIDTH, probe + radius)
    x = LEFT + probe
    draw.rectangle((LEFT + start - 1, TOP - 1, LEFT + end + 1, BOTTOM + 1), outline=AMBER)
    draw.polygon([(x - 5, TOP - 9), (x + 5, TOP - 9), (x, TOP - 2)], fill=AMBER)
    draw.line((LEFT, 308, LEFT + WIDTH, 308), "#344457")
    position = probe / SAMPLES_PER_MM - HALF_SCREEN_MM
    local = counts[start:end + 1]
    draw.text((LEFT, 326), f"Probe   {position:+.3f} mm", AMBER, font=title)
    draw.text((LEFT, 360), f"{sum(local):,} hits across {len(local)} samples", TEXT, font=label)
    draw.text((LEFT, 386), f"At the probe   {counts[probe]:,} hits", MUTED, font=label)
    # Keep the probe centred in the detail view even at either detector edge.
    scale = 45 / max(50, max(counts))
    for index in range(start, end + 1):
        centre = LEFT + WIDTH - 212 + (index - probe) * 47
        color = AMBER if index == probe else TEAL
        height = max(1, round(counts[index] * scale)) if counts[index] else 0
        if height:
            draw.rectangle((centre - 14, 396 - height, centre + 14, 395), fill=color)
        draw.text((centre, 390 - height), str(counts[index]), color, font=label, anchor="mb")
    draw.line((LEFT + WIDTH - 424, 396, LEFT + WIDTH, 396), MUTED)
    return image

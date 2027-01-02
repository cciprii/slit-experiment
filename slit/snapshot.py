"""Draw live and completed exposures with a movable detector probe."""

from random import Random

from PIL import Image, ImageDraw, ImageFont

from .detector import BACKGROUND, FRAME_SIZE, LEFT, MUTED, TEXT, WIDTH
from .experiment import Experiment, HALF_SCREEN_MM, SAMPLES_PER_MM
from .exposure import Exposure

TOP, BOTTOM = 65, 238
TEAL = "#74ebdc"
AMBER = "#ffca70"


class PhotonScreen:
    """Keep an incremental detector image for a single exposure."""

    def __init__(self, run: Exposure):
        """Draw the fixed scale and prepare a separate stream for vertical scatter."""
        self.run = run
        self._rows = Random(0)
        self._painted = 0
        self._base = Image.new("RGB", FRAME_SIZE, BACKGROUND)
        draw = ImageDraw.Draw(self._base)
        label = ImageFont.load_default(size=15)
        title = ImageFont.load_default(size=22)
        draw.text((LEFT, 21), f"{run.setup.slit_status}   /   Photon hits", TEXT, font=title)
        draw.rectangle((LEFT, TOP, LEFT + WIDTH, BOTTOM), fill="#050c14")
        for mm in range(-HALF_SCREEN_MM, HALF_SCREEN_MM + 1, 2):
            x = LEFT + (HALF_SCREEN_MM + mm) * SAMPLES_PER_MM
            draw.line((x, BOTTOM + 1, x, BOTTOM + 7), MUTED)
            draw.text((x, BOTTOM + 20), str(mm), MUTED, font=label, anchor="mm")
        draw.text((LEFT + WIDTH // 2, 285), "Detector position (mm)", TEXT,
                  font=label, anchor="mm")

    def render(self, probe: int = WIDTH // 2, message: str = "") -> Image.Image:
        """Plot only new hits, then overlay the count, progress and current probe."""
        if type(probe) is not int or not 0 <= probe <= WIDTH:
            raise ValueError("Choose a sample on the detector.")
        run = self.run
        dots = ImageDraw.Draw(self._base)
        for index in run.hits[self._painted:]:
            self._last = (LEFT + index, self._rows.randint(TOP, BOTTOM))
            dots.point(self._last, TEAL)
        self._painted = len(run.hits)
        image = self._base.copy()
        draw = ImageDraw.Draw(image)
        # A small ring makes the first few individual arrivals easy to spot.
        if 0 < self._painted <= 100:
            x, y = self._last
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), outline=TEAL)
        label = ImageFont.load_default(size=15)
        status = f"{self._painted:,} / {run.target:,} hits      Seed {run.seed}"
        if not self._painted:
            status = f"0 hits      Seed {run.seed}"
        draw.text((LEFT + WIDTH, 26), message or status, AMBER if message else TEAL,
                  font=label, anchor="ra")
        draw.line((LEFT, 51, LEFT + WIDTH, 51), "#344457", width=2)
        if self._painted:
            end = LEFT + round(WIDTH * self._painted / run.target)
            draw.line((LEFT, 51, end, 51), TEAL, width=2)
        _draw_probe(draw, run.counts, probe)
        return image


def render_snapshot(setup: Experiment, probe: int = WIDTH // 2) -> Image.Image:
    """Render a completed default exposure for the lab manual and comparisons."""
    run = Exposure(setup)
    run.add(run.target)
    return PhotonScreen(run).render(probe)


def _draw_probe(draw: ImageDraw.ImageDraw, counts: list[int], probe: int) -> None:
    """Mark the probe and count hits within 0.100 mm, clipped to the detector."""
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

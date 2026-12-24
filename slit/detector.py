"""Draw the detector and its aligned intensity trace without a GUI session."""

from dataclasses import replace

from PIL import Image, ImageDraw, ImageFont

from .experiment import Experiment, HALF_SCREEN_MM, SAMPLES_PER_MM

BACKGROUND = "#101923"
TEXT = "#eef5fa"
MUTED = "#a8bbce"
LEFT = 60
WIDTH = HALF_SCREEN_MM * 2 * SAMPLES_PER_MM
FRAME_SIZE = (WIDTH + 2 * LEFT, 426)


def intensity_color(intensity: float) -> tuple[int, int, int]:
    """Map a normalized intensity to the shared teal display scale."""
    return (8 + round(106 * intensity), 15 + round(220 * intensity),
            26 + round(194 * intensity))


def readout(probe: int, profile: tuple[float, ...]) -> str:
    """Format the position and relative intensity of a detector sample."""
    mm = probe / SAMPLES_PER_MM - HALF_SCREEN_MM
    return f"Probe   {mm:+.3f} mm       Relative intensity   {profile[probe]:.1%}"


def render(setup: Experiment, probe: int = WIDTH // 2) -> Image.Image:
    """Plot the pattern and mark a zero-based detector sample in amber."""
    if type(probe) is not int or not 0 <= probe <= WIDTH:
        raise ValueError("Choose a sample on the detector.")
    image = Image.new("RGB", FRAME_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)
    label = ImageFont.load_default(size=15)
    title = ImageFont.load_default(size=22)
    draw.text((LEFT, 22), f"{setup.slit_status}   /   Wave intensity", TEXT, font=title)
    model = "Ideal slits" if setup.ideal else f"Fresnel   /   {setup.slit_width_um} microns wide"
    if setup.upper_open and setup.lower_open:
        model += f"      Nominal period   {setup.spacing_mm:.3f} mm"
    draw.text((LEFT + WIDTH, 26), model, "#74ebdc", font=label, anchor="ra")
    curve = []
    profile = setup.profile()
    for offset, intensity in enumerate(profile):
        x = LEFT + offset
        draw.line((x, 69, x, 196), intensity_color(intensity))
        curve.append((x, 316 - round(88 * intensity)))

    for level, y in (("1", 228), ("0.5", 272), ("0", 316)):
        draw.text((LEFT - 12, y), level, MUTED, font=label, anchor="rm")
        draw.line((LEFT, y, LEFT + WIDTH, y), "#344457")
    for mm in range(-HALF_SCREEN_MM, HALF_SCREEN_MM + 1, 2):
        x = LEFT + (HALF_SCREEN_MM + mm) * SAMPLES_PER_MM
        draw.line((x, 222, x, 322), "#566b7f" if mm == 0 else "#273747")
        draw.text((x, 335), str(mm), MUTED, font=label, anchor="mm")
    if setup.upper_open != setup.lower_open:
        reference = replace(setup, upper_open=True, lower_open=True).profile()
        points = [(LEFT + i, 316 - round(88 * v)) for i, v in enumerate(reference)]
        for i in range(0, WIDTH, 9):
            draw.line(points[i:i + 6], "#a1a5d6", width=1)
        legend_x = LEFT if probe > WIDTH // 2 else LEFT + WIDTH
        draw.text((legend_x, 206), "Dashed curve = both open", "#a1a5d6",
                  font=label, anchor="la" if legend_x == LEFT else "ra")
    draw.line(curve, "#74ebdc", width=2)
    draw.text((LEFT + WIDTH // 2, 362), "Detector position (mm)", TEXT,
              font=label, anchor="mm")
    x, y = curve[probe]
    amber = "#ffca70"
    draw.polygon([(x - 5, 60), (x + 5, 60), (x, 67)], fill=amber)
    draw.line((x, 198, x, 320), amber)
    draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=BACKGROUND, outline=amber, width=2)
    draw.text((LEFT, 394), readout(probe, profile), amber, font=label)
    draw.text((LEFT + WIDTH, 394), "Click or drag to measure", MUTED, font=label, anchor="ra")
    return image

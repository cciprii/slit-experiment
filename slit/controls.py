"""Size the desktop controls and handle direct selection on a slider track."""

import tkinter as tk

from .detector import FRAME_SIZE


def control_size(width: int, height: int) -> int:
    """Choose a readable pixel font size from the whole window, including controls."""
    scale = min(width / FRAME_SIZE[0], height / (FRAME_SIZE[1] + 210))
    return max(12, min(32, round(14 * scale)))


def resize_controls(sliders: list[tk.Scale], buttons: tuple[tk.Button, ...], size: int) -> None:
    """Grow labels, handles, tracks and buttons together, limiting drag distance."""
    font = ("DejaVu Sans", -size)  # Negative Tk font sizes are in pixels.
    for slider in sliders:
        slider.configure(font=font, width=size, sliderlength=2 * size,
                         length=min(420, 18 * size))
        slider.grid_configure(pady=(0, size))
    for button in buttons:
        button.configure(font=font, padx=size, pady=size // 2)
        button.grid_configure(pady=(0, size))


def select_value(event: tk.Event) -> None:
    """Jump to a track click before Tk starts its normal handle drag."""
    slider = event.widget
    if slider.identify(event.x, event.y) in ("trough1", "trough2"):
        # Tk's coordinate-aware get accounts for the handle size and end stops.
        slider.set(slider.tk.call(str(slider), "get", event.x, event.y))


def positive_number(text: str, name: str, limit: int) -> int:
    """Parse a bounded decimal field without converting arbitrarily long input."""
    digits = text.strip().lstrip("0")
    if (digits.isascii() and digits.isdecimal() and len(digits) <= len(str(limit))
            and int(digits) <= limit):
        return int(digits)
    raise ValueError(f"{name} must be a whole number from 1 to {limit:,}.")

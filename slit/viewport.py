"""Fit the optical display to its canvas and translate pointer coordinates."""

from dataclasses import dataclass

from PIL import Image

from .detector import FRAME_SIZE


@dataclass(frozen=True)
class Viewport:
    """Pixel size and top-left corner of the image within the canvas."""

    width: int
    height: int
    left: int
    top: int

    @classmethod
    def fit(cls, width: int, height: int) -> "Viewport":
        """Centre the largest proportional image that fits the available space."""
        if width < 1 or height < 1:
            raise ValueError("Canvas dimensions must be positive.")
        scale = min(width / FRAME_SIZE[0], height / FRAME_SIZE[1])
        w = max(1, round(FRAME_SIZE[0] * scale))
        h = max(1, round(FRAME_SIZE[1] * scale))
        return cls(w, h, (width - w) // 2, (height - h) // 2)

    def project(self, frame: Image.Image) -> Image.Image:
        """Scale an original frame once, avoiding copies at the native size."""
        if frame.size == (self.width, self.height):
            return frame
        return frame.resize((self.width, self.height), Image.Resampling.BICUBIC)

    def frame_point(self, x: int, y: int) -> tuple[int, int]:
        """Map canvas pixels to the original frame, including drags past its edges."""
        # Pillow samples at pixel centres, half a pixel from the top-left edges.
        return (round((x - self.left + 0.5) * FRAME_SIZE[0] / self.width - 0.5),
                round((y - self.top + 0.5) * FRAME_SIZE[1] / self.height - 0.5))

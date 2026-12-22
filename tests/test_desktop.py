"""Exercise the real renderer and simulated Tk events without a display."""

import runpy
import unittest
from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from slit.animation import render_waves
from slit.detector import render
from slit.experiment import Experiment


def keep_image(image):
    """Keep the rendered pixels available for comparison without a Tk display."""
    return image


def slider_value(slider):
    """Read the most recent value assigned to a simulated slider."""
    return slider.set.call_args.args[0]


class DesktopTests(unittest.TestCase):
    """Check rendering and event handling together."""

    def test_pattern_and_plot_are_aligned(self):
        """Check that the plotted peaks and troughs align with the detector bands."""
        image = render(Experiment(), probe=0)
        self.assertEqual(image.size, (920, 426))
        for x, curve_y, green in ((460, 228, 235), (520, 316, 15), (580, 228, 235)):
            self.assertEqual(image.getpixel((x, 120))[1], green)
            self.assertEqual(image.getpixel((x, curve_y)), (116, 235, 220))

    def test_invalid_probe_index(self):
        """Reject probe coordinates outside the detector or of the wrong type."""
        for index in (-1, 801, 1.5, None, False):
            with self.assertRaises(ValueError):
                render(Experiment(), index)

    @patch("slit.desktop.ImageTk.PhotoImage", side_effect=keep_image)
    @patch("slit.desktop.tk.Button")
    @patch("slit.desktop.tk.Label")
    @patch("slit.desktop.tk.Scale", autospec=True)
    @patch("slit.desktop.tk.Tk")
    @patch("slit.desktop.monotonic", return_value=10.0)
    def test_launch_probe_sliders_and_reset(self, clock, root, scale, label, button, photo):
        """Verify that the probe stays pinned as settings change and resets to centre."""
        sliders = [MagicMock() for _ in range(3)]
        scale.side_effect = sliders
        for slider in sliders:
            slider.get.side_effect = partial(slider_value, slider)
        playback, switch, reset = MagicMock(), MagicMock(), MagicMock()
        button.side_effect = [playback, switch, reset]
        runpy.run_module("slit", run_name="__main__")
        root.return_value.mainloop.assert_called_once()
        display = label.return_value
        events = dict(call.args for call in display.bind.call_args_list)
        pause, change_view, restore = [call.kwargs["command"] for call in button.call_args_list]
        window = root.return_value
        self.assertEqual(display.image, render_waves(Experiment(), 0))
        clock.return_value += 0.125
        window.after.call_args.args[1]()
        moving = render_waves(Experiment(), 0.125)
        self.assertEqual(display.image, moving)
        pause()
        window.after_cancel.assert_called_once_with(window.after.return_value)
        playback.configure.assert_called_with(text="Resume", state="normal")
        clock.return_value += 60
        events["<Button-1>"](SimpleNamespace(y=181))
        self.assertEqual(display.image, render_waves(Experiment(), 0.125, 460))
        self.assertEqual(window.after.call_count, 2)
        change_view()
        self.assertEqual(display.image, render(Experiment(), 460))
        playback.configure.assert_called_with(text="Resume", state="disabled")
        change_view()
        pause()
        self.assertEqual(window.after.call_count, 3)
        clock.return_value += 0.125
        window.after.call_args.args[1]()
        self.assertEqual(display.image, render_waves(Experiment(), 0.25, 460))
        change_view()
        self.assertEqual(window.after_cancel.call_count, 2)
        self.assertEqual(display.image, render(Experiment(), 460))

        events["<Button-1>"](SimpleNamespace(x=520))
        self.assertEqual(display.image, render(Experiment(), 460))
        settings = [520, 260, 150]
        for index, (slider, new_value, limits) in enumerate(zip(
            sliders, (650, 200, 200), ((400, 700), (100, 500), (50, 250))
        )):
            options = scale.call_args_list[index].kwargs
            self.assertEqual((options["from_"], options["to"]), limits)
            slider.set.assert_called_once_with(settings[index])
            settings[index] = new_value
            slider.set(new_value)
            slider.configure.call_args.kwargs["command"](str(new_value))
            self.assertEqual(display.image, render(Experiment(*settings), 460))

        for x, index in ((-100, 0), (999, 800)):
            events["<B1-Motion>"](SimpleNamespace(x=x))
            self.assertEqual(display.image, render(Experiment(*settings), index))
        restore()
        self.assertEqual(display.image, render(Experiment()))
        change_view()
        self.assertEqual(display.image, render_waves(Experiment(), 0))

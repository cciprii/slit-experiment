"""Exercise the real renderer and simulated Tk events without a display."""

import runpy
import unittest
from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from slit.animation import render_waves
from slit.detector import render
from slit.experiment import Experiment
from slit.controls import positive_number
from slit.exposure import Exposure
from slit.snapshot import PhotonScreen, render_snapshot


def keep_image(image):
    """Keep the rendered pixels available for comparison without a Tk display."""
    return image


def slider_value(slider):
    """Read the most recent value assigned to a simulated slider."""
    return slider.set.call_args.args[0]


class DesktopTests(unittest.TestCase):
    """Check rendering and event handling together."""

    def test_numeric_fields(self):
        """Accept decimal counts and reject empty, nondecimal and oversized entries."""
        self.assertEqual(positive_number(" 00010 ", "Target", 10), 10)
        for text in ("", "0", "1.5", "-2", "11", "⓪", "9" * 5000):
            with self.assertRaises(ValueError):
                positive_number(text, "Target", 10)

    def test_incremental_detector(self):
        """Match a one-shot exposure after successive renders and repeated probes."""
        run = Exposure(Experiment())
        screen = PhotonScreen(run)
        run.add()
        self.assertEqual(screen.render(200), screen.render(200))
        run.add(499)
        screen.render(800)
        run.add(9500)
        self.assertEqual(screen.render(460), render_snapshot(Experiment(), 460))

    def test_pattern_and_plot_are_aligned(self):
        """Check that the plotted peaks and troughs align with the detector bands."""
        image = render(Experiment(ideal=True), probe=0)
        self.assertEqual(image.size, (920, 426))
        for x, curve_y, green in ((460, 228, 235), (520, 316, 15), (580, 228, 235)):
            self.assertEqual(image.getpixel((x, 120))[1], green)
            self.assertEqual(image.getpixel((x, curve_y)), (116, 235, 220))

    def test_invalid_probe_index(self):
        """Reject probe coordinates outside the detector or of the wrong type."""
        for index in (-1, 801, 1.5, None, False):
            with self.assertRaises(ValueError):
                render(Experiment(), index)
            with self.assertRaises(ValueError):
                render_snapshot(Experiment(), index)

    def test_photon_snapshot_pixels(self):
        """Check fixed hits, the amber probe bar and the empty detector independently."""
        setup = Experiment()
        first = render_snapshot(setup, 460)
        moved = render_snapshot(setup, 400)
        region = (60, 65, 430, 239)
        self.assertEqual(first.crop(region), moved.crop(region))
        self.assertGreater(len(first.crop(region).getcolors()), 1)
        self.assertEqual(first, render_snapshot(setup, 460))
        single = render_snapshot(Experiment(lower_open=False), 460)
        self.assertEqual(single.getpixel((648, 395)), (255, 202, 112))
        self.assertNotEqual(first.getpixel((648, 395)), (255, 202, 112))
        dark = render_snapshot(Experiment(upper_open=False, lower_open=False), 460)
        self.assertEqual(len(dark.crop(region).getcolors()), 1)

    def test_graph_compares_single_slit_against_both(self):
        """Check that the reference keeps the original peak and the live trace drops."""
        for probe in (200, 600):
            image = render(Experiment(ideal=True, upper_open=False), probe)
            self.assertEqual(image.getpixel((459, 228)), (161, 165, 214))
            self.assertEqual(image.getpixel((459, 294)), (116, 235, 220))
        closed = render(Experiment(upper_open=False, lower_open=False), 200)
        self.assertEqual(closed.getpixel((459, 316)), (116, 235, 220))
        self.assertNotEqual(closed.getpixel((459, 228)), (161, 165, 214))


class InteractionTests(unittest.TestCase):
    """Drive the desktop with simulated Tk events and the actual image renderers."""

    def setUp(self):
        """Start the application with a controlled clock, canvas and slider values."""
        self.clock = self.enterContext(patch("slit.desktop.monotonic", return_value=10.0))
        self.window = self.enterContext(patch("slit.desktop.tk.Tk")).return_value
        self.display = self.enterContext(patch("slit.desktop.tk.Canvas")).return_value
        self.enterContext(patch("slit.desktop.tk.Frame"))
        self.enterContext(patch("slit.desktop.tk.Label"))
        self.target_field, self.rate_field = MagicMock(), MagicMock()
        self.enterContext(patch("slit.desktop.tk.Entry", side_effect=[
            self.target_field, self.rate_field]))
        self.target, self.rate = MagicMock(), MagicMock()
        for value in (self.target, self.rate):
            value.get.side_effect = partial(slider_value, value)
        self.enterContext(patch("slit.desktop.tk.StringVar", side_effect=[self.target, self.rate]))
        self.scale = self.enterContext(patch("slit.desktop.tk.Scale", autospec=True))
        button = self.enterContext(patch("slit.desktop.tk.Button"))
        self.enterContext(patch("slit.desktop.ImageTk.PhotoImage", side_effect=keep_image))
        self.sliders = [MagicMock() for _ in range(5)]
        self.scale.side_effect = self.sliders
        for slider in self.sliders:
            slider.get.side_effect = partial(slider_value, slider)
        self.playback = MagicMock()
        self.upper, self.lower = MagicMock(), MagicMock()
        self.play_button = MagicMock()
        self.step_button = MagicMock()
        button.side_effect = [self.playback, MagicMock(), MagicMock(), MagicMock(),
                              self.upper, self.lower, MagicMock(), self.step_button,
                              self.play_button, MagicMock(), MagicMock(), MagicMock()]
        runpy.run_module("slit", run_name="__main__")
        self.window.mainloop.assert_called_once()
        self.events = dict(call.args for call in self.display.bind.call_args_list)
        (self.playback_action, self.change_view, self.restore, self.toggle_model,
         self.toggle_upper, self.toggle_lower, self.toggle_photons,
         self.step, self.play, self.finish, self.clear, self.new_seed) = [
            call.kwargs["command"] for call in button.call_args_list
        ]

    def test_photon_comparison(self):
        """Keep the probe when a shutter or a view changes, clearing obsolete hits."""
        self.toggle_photons()
        self.window.after_cancel.assert_called_once()
        self.assertEqual(self.display.image, PhotonScreen(Exposure(Experiment())).render())
        self.playback_action()
        self.finish()
        self.assertEqual(self.display.image, render_snapshot(Experiment(), 460))
        self.toggle_lower()
        self.playback.configure.assert_called_with(text="Find dark band", state="disabled")
        single = Experiment(lower_open=False)
        self.assertEqual(self.display.image, PhotonScreen(Exposure(single)).render(460))
        self.finish()
        self.assertEqual(self.display.image, render_snapshot(single, 460))
        self.toggle_upper()
        closed = Experiment(upper_open=False, lower_open=False)
        self.assertEqual(self.display.image, render_snapshot(closed, 460))
        self.play_button.configure.assert_called_with(text="Play", state="disabled")
        self.step_button.configure.assert_called_with(state="disabled")
        self.toggle_photons()
        self.assertEqual(self.display.image, render(closed, 460))
        self.toggle_lower()
        self.toggle_upper()
        self.toggle_photons()
        self.assertEqual(self.display.image, PhotonScreen(Exposure(Experiment())).render(460))
        self.change_view()
        self.assertEqual(self.display.image, render_waves(Experiment(), 0, 460))
        self.assertEqual(self.window.after.call_count, 2)

    def test_snapshot_settings_and_probe(self):
        """Keep the probe when a slider changes and stop an active exposure."""
        self.playback_action()
        self.change_view()
        self.playback_action()
        self.assertEqual(self.display.image, render(Experiment(), 460))
        self.toggle_photons()
        self.step()
        self.play()
        slider = self.sliders[2]
        slider.set(75)
        slider.configure.call_args.kwargs["command"]("75")
        self.clock.return_value += 1
        self.window.after.call_args.args[1]()
        setup = Experiment(distance_cm=75)
        self.assertEqual(self.display.image, PhotonScreen(Exposure(setup)).render(460))
        self.play_button.configure.assert_called_with(text="Play", state="normal")
        self.playback_action()
        self.finish()
        self.assertEqual(self.display.image, render_snapshot(setup, 430))
        for x, index in ((0, 0), (999, 800)):
            self.events["<B1-Motion>"](SimpleNamespace(x=x, y=100))
            self.assertEqual(self.display.image, render_snapshot(setup, index))
        self.restore()
        self.assertEqual(self.display.image, PhotonScreen(Exposure(Experiment())).render())
        self.change_view()
        self.playback.configure.assert_called_with(text="Resume", state="normal")

    def test_timing_target_and_view_changes(self):
        """Pause while away, resume at a new rate and stop exactly at the chosen count."""
        self.toggle_photons()
        self.target.set("37")
        self.rate.set("20")
        self.step()
        run = Exposure(Experiment(), 37)
        run.add()
        self.assertEqual(self.display.image, PhotonScreen(run).render())
        self.target_field.configure.assert_called_with(state="disabled")
        self.play()
        self.step_button.configure.assert_called_with(state="disabled")
        self.clock.return_value += 0.5
        self.window.after.call_args.args[1]()
        run.add(10)
        self.assertEqual(self.display.image, PhotonScreen(run).render())
        self.play()
        self.rate_field.configure.assert_called_with(state="normal")
        self.clock.return_value += 100
        self.rate.set("40")
        self.play()
        self.clock.return_value += 0.25
        self.window.after.call_args.args[1]()
        run.add(10)
        self.toggle_photons()
        self.clock.return_value += 10
        self.toggle_photons()
        self.assertEqual(self.display.image, PhotonScreen(run).render())
        self.play_button.configure.assert_called_with(text="Play", state="normal")
        self.play()
        self.clock.return_value += 5
        calls = self.window.after.call_count
        self.window.after.call_args.args[1]()
        self.assertEqual(self.window.after.call_count, calls)
        run.add(16)
        self.assertEqual(self.display.image, PhotonScreen(run).render())
        self.play_button.configure.assert_called_with(text="Play", state="disabled")
        self.clear()
        self.target_field.configure.assert_called_with(state="normal")
        self.finish()
        self.assertEqual(self.display.image, PhotonScreen(run).render())

    def test_seed_and_reset(self):
        """Change only the seed, clear a running exposure and restore the defaults."""
        self.toggle_photons()
        self.playback_action()
        self.target.set("17")
        self.rate.set("55")
        self.play()
        with patch("slit.desktop.randrange", return_value=8):
            self.new_seed()
        run = Exposure(Experiment(), 17, 50)
        self.assertEqual(self.display.image, PhotonScreen(run).render(460))
        self.finish()
        run.add(17)
        self.assertEqual(self.display.image, PhotonScreen(run).render(460))
        self.toggle_model()
        ideal = Exposure(Experiment(ideal=True), 17, 50)
        self.assertEqual(self.display.image, PhotonScreen(ideal).render(460))
        self.restore()
        self.assertEqual((self.target.get(), self.rate.get()), ("10000", "1000"))
        self.finish()
        self.assertEqual(self.display.image, render_snapshot(Experiment()))

    def test_invalid_inputs_and_recovery(self):
        """Reject invalid fields before starting and keep already recorded hits."""
        self.toggle_photons()
        self.target.set("100001")
        self.step()
        blank = PhotonScreen(Exposure(Experiment()))
        self.assertEqual(self.display.image, blank.render(
            message="Target must be a whole number from 1 to 100,000."))
        self.target.set("10")
        self.step()
        self.rate.set("invalid")
        self.play()
        run = Exposure(Experiment(), 10)
        run.add()
        self.assertEqual(self.display.image, PhotonScreen(run).render(
            message="Rate must be a whole number from 1 to 10,000."))
        self.rate.set("2")
        self.play()
        self.assertEqual(self.display.image, PhotonScreen(run).render())
        self.finish()
        run.add(9)
        self.assertEqual(self.display.image, PhotonScreen(run).render())

    def test_shutters_share_the_probe_and_preserve_pause(self):
        """Close either opening across both views and restore the original settings."""
        self.playback_action()
        self.events["<Button-1>"](SimpleNamespace(x=640, y=181))
        self.toggle_lower()
        self.assertEqual(self.lower.configure.call_args.kwargs["text"], "Open lower slit")
        self.assertEqual(self.display.image, render_waves(Experiment(lower_open=False), 0, 460))
        self.change_view()
        self.assertEqual(self.display.image, render(Experiment(lower_open=False), 460))
        self.toggle_upper()
        self.assertEqual(self.display.image,
                         render(Experiment(upper_open=False, lower_open=False), 460))
        self.toggle_lower()
        self.assertEqual(self.display.image, render(Experiment(upper_open=False), 460))
        self.toggle_model()
        self.assertEqual(self.display.image, render(Experiment(ideal=True, upper_open=False), 460))
        self.restore()
        self.assertEqual(self.display.image, render(Experiment()))
        self.assertEqual(self.upper.configure.call_args.kwargs["text"], "Close upper slit")
        self.assertEqual(self.lower.configure.call_args.kwargs["text"], "Close lower slit")
        self.window.after.assert_called_once()

    def test_shutters_during_playback(self):
        """Toggle the openings in motion without introducing another animation timer."""
        self.toggle_upper()
        self.toggle_lower()
        self.window.after.assert_called_once()
        self.clock.return_value += 0.125
        self.window.after.call_args.args[1]()
        dark = Experiment(upper_open=False, lower_open=False)
        self.assertEqual(self.display.image, render_waves(dark, 0.125))
        self.toggle_upper()
        self.assertEqual(self.display.image, render_waves(Experiment(lower_open=False), 0.125))

    def test_controls_follow_window_size(self):
        """Check that the labels, tracks, handles and buttons resize together."""
        configure = self.window.bind.call_args.args[1]
        configure(SimpleNamespace(widget=self.display, width=920, height=426))
        configure(SimpleNamespace(widget=self.window, width=1920, height=1080))
        for slider in self.sliders:
            options = slider.configure.call_args.kwargs
            self.assertEqual(options["font"][1], -24)
            self.assertEqual(options["sliderlength"], 48)
            self.assertEqual(options["width"], 24)
            self.assertEqual(options["length"], 420)
        self.assertEqual(self.playback.configure.call_args.kwargs["font"][1], -24)
        calls = self.playback.configure.call_count
        configure(SimpleNamespace(widget=self.window, width=1919, height=1080))
        self.assertEqual(self.playback.configure.call_count, calls)
        configure(SimpleNamespace(widget=self.window, width=720, height=480))
        self.assertEqual(self.playback.configure.call_args.kwargs["font"][1], -12)
        self.assertEqual(self.sliders[0].configure.call_args.kwargs["length"], 216)

    def test_track_click_and_handle_drag(self):
        """Jump on a track click and leave ordinary dragging to Tk."""
        slider = self.sliders[0]
        select = slider.bind.call_args.args[1]
        event = SimpleNamespace(widget=slider, x=140, y=40)
        slider.identify.return_value = "slider"
        select(event)
        slider.set.assert_called_once_with(520)
        slider.identify.return_value = "trough2"
        slider.tk.call.return_value = 580
        select(event)
        slider.tk.call.assert_called_once_with(str(slider), "get", 140, 40)
        slider.set.assert_called_with(580)

    def test_rapid_slider_events_share_one_frame(self):
        """Draw the newest value only, both during playback and while paused."""
        slider = self.sliders[0]
        changed = slider.configure.call_args.kwargs["command"]
        for value in range(521, 621):
            slider.set(value)
            changed(str(value))
        self.window.after.assert_called_once()
        self.display.itemconfigure.assert_called_once()
        self.window.after.call_args.args[1]()
        self.assertEqual(self.display.image, render_waves(Experiment(620), 0))
        self.playback_action()
        self.window.after.reset_mock()
        self.display.itemconfigure.reset_mock()
        for value in range(619, 519, -1):
            slider.set(value)
            changed(str(value))
        self.window.after.assert_called_once()
        self.display.itemconfigure.assert_not_called()
        self.window.after.call_args.args[1]()
        self.assertEqual(self.display.image, render_waves(Experiment(), 0))
        self.window.after.assert_called_once()

    def test_width_limit_and_model_switch(self):
        """Keep openings distinct, retain the probe on comparison and reset the model."""
        self.playback_action()
        self.change_view()
        self.events["<Button-1>"](SimpleNamespace(x=580, y=0))
        separation, width = self.sliders[1], self.sliders[4]
        width.set(140)
        separation.set(100)
        changed = separation.configure.call_args.kwargs["command"]
        changed("100")
        self.window.after.call_args.args[1]()
        width.configure.assert_called_with(to=99)
        expected = Experiment(separation_um=100, slit_width_um=99)
        self.assertEqual(self.display.image, render(expected, 520))
        self.toggle_model()
        width.configure.assert_called_with(state="disabled")
        self.assertEqual(self.display.image, render(Experiment(separation_um=100, ideal=True), 520))
        self.toggle_model()
        width.configure.assert_called_with(state="normal")
        self.assertEqual(self.display.image, render(expected, 520))
        self.toggle_model()
        self.restore()
        width.configure.assert_called_with(to=150)
        self.assertEqual(self.display.image, render(Experiment()))

    def test_resize_both_views(self):
        """Keep phase, probe and timers intact through tall, wide and restored sizes."""
        self.playback_action()
        canvas = self.display
        resize = self.events["<Configure>"]
        resize(SimpleNamespace(width=1000, height=800))
        resize(SimpleNamespace(width=1840, height=952))
        canvas.after_idle.assert_called_once()
        canvas.winfo_width.return_value = 1840
        canvas.winfo_height.return_value = 952
        canvas.after_idle.call_args.args[0]()
        canvas.coords.assert_called_with(canvas.create_image.return_value, 0, 50)
        self.assertEqual(canvas.image.size, (1840, 852))

        # In a doubled frame, a probe at y=181 is 362 pixels below the top margin.
        self.events["<Button-1>"](SimpleNamespace(x=1500, y=412))
        self.assertEqual(canvas.image, render_waves(Experiment(), 0, 460).resize((1840, 852)))
        self.change_view()
        self.assertEqual(canvas.image, render(Experiment(), 460).resize((1840, 852)))

        canvas.winfo_width.return_value = 1120
        canvas.winfo_height.return_value = 426
        resize(SimpleNamespace(width=1120, height=426))
        canvas.after_idle.call_args.args[0]()
        canvas.coords.assert_called_with(canvas.create_image.return_value, 100, 0)
        self.assertEqual(canvas.image, render(Experiment(), 460))
        self.events["<B1-Motion>"](SimpleNamespace(x=500, y=150))
        self.assertEqual(canvas.image, render(Experiment(), 340))
        self.change_view()
        self.assertEqual(canvas.image, render_waves(Experiment(), 0, 340))
        self.window.after.assert_called_once()
        self.playback.configure.assert_called_with(text="Resume", state="normal")

    def test_resize_while_playing(self):
        """Keep a single animation timer and render each new frame at the fitted size."""
        canvas = self.display
        canvas.winfo_width.return_value = 720
        canvas.winfo_height.return_value = 400
        self.events["<Configure>"](SimpleNamespace(width=720, height=400))
        canvas.after_idle.call_args.args[0]()
        self.window.after.assert_called_once()
        self.clock.return_value += 0.125
        self.window.after.call_args.args[1]()
        self.assertEqual(canvas.image, render_waves(Experiment(), 0.125).resize((720, 333)))

    def test_launch_probe_sliders_and_reset(self):
        """Verify that the probe stays pinned as settings change and resets to centre."""
        self.assertEqual(self.display.image, render_waves(Experiment(), 0))
        self.clock.return_value += 0.125
        self.window.after.call_args.args[1]()
        moving = render_waves(Experiment(), 0.125)
        self.assertEqual(self.display.image, moving)
        self.playback_action()
        self.window.after_cancel.assert_called_once_with(self.window.after.return_value)
        self.playback.configure.assert_called_with(text="Resume", state="normal")
        self.clock.return_value += 60
        self.events["<Button-1>"](SimpleNamespace(x=750, y=181))
        self.assertEqual(self.display.image, render_waves(Experiment(), 0.125, 460))
        self.assertEqual(self.window.after.call_count, 2)
        self.change_view()
        self.assertEqual(self.display.image, render(Experiment(), 460))
        self.playback.configure.assert_called_with(text="Find dark band", state="normal")
        self.change_view()
        self.playback_action()
        self.assertEqual(self.window.after.call_count, 3)
        self.clock.return_value += 0.125
        self.window.after.call_args.args[1]()
        self.assertEqual(self.display.image, render_waves(Experiment(), 0.25, 460))
        self.change_view()
        self.assertEqual(self.window.after_cancel.call_count, 2)
        self.assertEqual(self.display.image, render(Experiment(), 460))

        self.events["<Button-1>"](SimpleNamespace(x=520, y=150))
        self.assertEqual(self.display.image, render(Experiment(), 460))
        settings = [520, 260, 150, 100, 65]
        for index, (slider, new_value, limits) in enumerate(zip(
            self.sliders, (650, 200, 200, 35, 125),
            ((400, 700), (100, 500), (50, 250), (10, 250), (5, 150))
        )):
            options = self.scale.call_args_list[index].kwargs
            self.assertEqual((options["from_"], options["to"]), limits)
            slider.set.assert_called_once_with(settings[index])
            settings[index] = new_value
            slider.set(new_value)
            slider.configure.call_args.kwargs["command"](str(new_value))
            self.window.after.call_args.args[1]()
            self.assertEqual(self.display.image, render(Experiment(*settings), 460))

        for x, index in ((-100, 0), (999, 800)):
            self.events["<B1-Motion>"](SimpleNamespace(x=x, y=150))
            self.assertEqual(self.display.image, render(Experiment(*settings), index))
        self.restore()
        self.assertEqual(self.display.image, render(Experiment()))
        self.change_view()
        self.assertEqual(self.display.image, render_waves(Experiment(), 0))

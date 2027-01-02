"""Interactive desktop controls for the double-slit experiment."""

import tkinter as tk
from functools import partial
from random import randrange
from time import monotonic

from PIL import Image, ImageTk

from .animation import probe_at, render_waves
from .controls import control_size, positive_number, resize_controls, select_value
from .detector import BACKGROUND, FRAME_SIZE, LEFT, TEXT, WIDTH, render
from .experiment import (
    DISTANCE_CM, SEPARATION_UM, SLIT_WIDTH_UM, SOURCE_CM, WAVELENGTH_NM,
    Experiment, width_limit,
)
from .exposure import DEFAULT_RATE, DEFAULT_SEED, DEFAULT_TARGET, MAX_RATE, MAX_TARGET, Exposure
from .snapshot import PhotonScreen
from .viewport import Viewport


def main() -> None:
    """Open the desktop window and update the pattern as sliders move."""
    root = tk.Tk()
    root.title("Double slit | 2D experiment")
    root.configure(bg=BACKGROUND)
    root.minsize(720, 540)
    root.rowconfigure(0, weight=1)
    for column in range(3):
        root.columnconfigure(column, weight=1, uniform="controls")
    display = tk.Canvas(root, bg=BACKGROUND, borderwidth=0, highlightthickness=0,
                        width=FRAME_SIZE[0], height=FRAME_SIZE[1], cursor="crosshair")
    display.grid(row=0, column=0, columnspan=3, sticky="nsew")
    picture = display.create_image(0, 0, anchor="nw")
    viewport = Viewport.fit(*FRAME_SIZE)
    frame: Image.Image
    resize_pending = False
    defaults = Experiment()
    probe = WIDTH // 2
    view = "waves"
    playing = True
    collecting = False
    screen = None
    seed = DEFAULT_SEED
    rate = DEFAULT_RATE
    warning = ""
    ideal = False
    upper_open = lower_open = True
    seconds = 0.0
    previous = monotonic()
    timer = None
    sliders = []
    controls = (
        ("Wavelength (nm)", WAVELENGTH_NM, defaults.wavelength_nm),
        ("Slit separation (µm)", SEPARATION_UM, defaults.separation_um),
        ("Slits to screen (cm)", DISTANCE_CM, defaults.distance_cm),
        ("Source to slits (cm)", SOURCE_CM, defaults.source_cm),
        ("Slit width (µm)", SLIT_WIDTH_UM, defaults.slit_width_um),
    )
    for index, (name, limits, _) in enumerate(controls):
        slider = tk.Scale(root, from_=limits[0], to=limits[1], label=name,
                          orient="horizontal", resolution=1,
                          bg=BACKGROUND, fg=TEXT, troughcolor="#334455",
                          activebackground="#319f98", highlightthickness=0)
        slider.grid(row=2 + index // 3, column=index % 3)
        slider.bind("<Button-1>", select_value)
        sliders.append(slider)

    wavelength, separation, distance, source, width = sliders
    current_limit = SLIT_WIDTH_UM[1]

    def settings() -> Experiment:
        """Read a valid geometry, narrowing the width range if the slits approach."""
        nonlocal current_limit
        spacing = separation.get()
        limit = width_limit(spacing)
        if limit != current_limit:
            current_limit = limit
            width.configure(to=limit)
        return Experiment(wavelength.get(), spacing, distance.get(), source.get(),
                          min(width.get(), limit), ideal, upper_open, lower_open)

    def fit_controls(event: tk.Event) -> None:
        """React only to changes in the window size, not child widget geometry."""
        nonlocal size
        if event.widget is root:
            new_size = control_size(event.width, event.height)
            if new_size != size:
                size = new_size
                resize_all()

    def resize_all() -> None:
        """Scale the optical and photon controls with the same pixel font."""
        resize_controls(sliders, buttons, size)
        for widget in fields:
            widget.configure(font=("DejaVu Sans", -size))
            widget.grid_configure(pady=(0, size))

    def paint() -> None:
        """Display the current frame at the canvas scale without advancing time."""
        display.image = ImageTk.PhotoImage(viewport.project(frame))
        display.itemconfigure(picture, image=display.image)

    def resize() -> None:
        """Apply the latest canvas size, including while paused or showing the graph."""
        nonlocal viewport, resize_pending
        resize_pending = False
        viewport = Viewport.fit(display.winfo_width(), display.winfo_height())
        display.coords(picture, viewport.left, viewport.top)
        paint()

    def request_resize(_event: tk.Event) -> None:
        """Combine consecutive geometry events into one redraw at idle."""
        nonlocal resize_pending
        if not resize_pending:
            resize_pending = True
            display.after_idle(resize)

    def sync_setup(setup: Experiment) -> None:
        """Discard the old detector as soon as the optical settings change."""
        nonlocal screen, collecting, warning
        if screen is not None and screen.run.setup != setup:
            screen = None
            collecting = False
            warning = ""

    def photon_frame(setup: Experiment, elapsed: float) -> Image.Image:
        """Accumulate the current frame and synchronize controls with the detector."""
        nonlocal screen, collecting
        if screen is None:
            screen = PhotonScreen(Exposure(setup, seed=seed))
        run = screen.run
        if collecting:
            run.advance(elapsed, rate)
            collecting = run.available
        enabled = "normal" if run.available else "disabled"
        start.configure(text="Pause" if collecting else "Play", state=enabled)
        step.configure(state="disabled" if collecting else enabled)
        finish.configure(state=enabled)
        target_field.configure(state="disabled" if collecting or run.hits else "normal")
        rate_field.configure(state="disabled" if collecting else "normal")
        return screen.render(probe, warning)

    def update(elapsed: float = 0.0) -> None:
        """Redraw the selected view and advance only an active exposure."""
        nonlocal frame
        setup = settings()
        sync_setup(setup)
        if view == "waves":
            frame = render_waves(setup, seconds, probe)
        else:
            state = "normal" if setup.first_minimum() is not None else "disabled"
            playback.configure(text="Find dark band", state=state)
            frame = photon_frame(setup, elapsed) if view == "photons" else render(setup, probe)
        paint()

    def request_update(_value: str) -> None:
        """Let the next frame read the latest slider values after a burst of input."""
        nonlocal timer
        if timer is None:
            timer = root.after(12, tick)

    def animating() -> bool:
        """Report whether the visible view needs another frame."""
        return (view == "waves" and playing) or (view == "photons" and collecting)

    def tick() -> None:
        """Drive waves or photon arrivals from one elapsed-time clock."""
        nonlocal seconds, previous, timer
        timer = None
        now = monotonic()
        elapsed = now - previous if animating() else 0.0
        previous = now
        if view == "waves":
            seconds += elapsed
        update(elapsed)
        if animating():
            render_ms = round(1000 * (monotonic() - now))
            timer = root.after(max(8, 33 - render_ms), tick)

    def refresh_playback() -> None:
        """Restart just the visible clock, excluding time spent paused or away."""
        nonlocal timer, previous, collecting
        if timer is not None:
            root.after_cancel(timer)
            timer = None
        if view == "photons":
            panel.grid()
        else:
            collecting = False
            panel.grid_remove()
        if view == "waves":
            playback.configure(text="Pause" if playing else "Resume", state="normal")
        switch.configure(text="Intensity graph" if view == "waves" else "Wave animation")
        photons.configure(text="Intensity graph" if view == "photons" else "Photon hits")
        update()
        if animating():
            previous = monotonic()
            timer = root.after(24, tick)

    def collect(action: str) -> None:
        """Start, pause, step or finish the run using validated input fields."""
        nonlocal collecting, screen, rate, warning
        warning = ""
        setup = settings()
        sync_setup(setup)
        if action == "play" and collecting:
            collecting = False
        else:
            try:
                target = positive_number(target_value.get(), "Target", MAX_TARGET)
                if action == "play":
                    rate = positive_number(rate_value.get(), "Rate", MAX_RATE)
            except ValueError as error:
                warning = str(error)
                update()
                return
            if screen is None or screen.run.target != target:
                screen = PhotonScreen(Exposure(setup, target, seed))
            run = screen.run
            collecting = action == "play" and run.available
            if not collecting:
                run.add(1 if action == "step" else run.target)
        refresh_playback()

    def clear(new_seed: bool = False) -> None:
        """Stop the exposure, optionally changing the seed while keeping the probe."""
        nonlocal screen, collecting, seed, warning
        screen = None
        collecting = False
        warning = ""
        if new_seed:
            seed = (seed + randrange(1, 1_000_000)) % 1_000_000
        refresh_playback()

    def playback_or_probe() -> None:
        """Control the wave clock or pin the detector to the first dark band."""
        nonlocal playing, probe
        if view == "waves":
            playing = not playing
            refresh_playback()
        else:
            minimum = settings().first_minimum()
            if minimum is not None:
                probe = minimum
                update()

    def toggle_view() -> None:
        """Return to the wave diagram or inspect its intensity graph."""
        nonlocal view
        view = "intensity" if view == "waves" else "waves"
        refresh_playback()

    def toggle_photons() -> None:
        """Compare a seeded exposure with the intensity at the same probe."""
        nonlocal view
        view = "intensity" if view == "photons" else "photons"
        refresh_playback()

    def select_model(use_ideal: bool) -> None:
        """Retain the chosen physical width while comparing with point openings."""
        nonlocal ideal
        ideal = use_ideal
        model.configure(text="Use finite slits" if ideal else "Use ideal slits")
        width.configure(state="disabled" if ideal else "normal")

    def toggle_model() -> None:
        """Switch models at the current probe and phase without disturbing playback."""
        select_model(not ideal)
        update()

    def set_shutters(upper: bool, lower: bool) -> None:
        """Synchronize both shutters and show the next action on each button."""
        nonlocal upper_open, lower_open
        upper_open, lower_open = upper, lower
        for button, name, opened in ((upper_button, "upper", upper),
                                     (lower_button, "lower", lower)):
            action = "Close" if opened else "Open"
            button.configure(text=f"{action} {name} slit", bg="#234456" if opened else "#724432")

    def toggle_upper() -> None:
        """Change only the upper opening while keeping the probe and clock fixed."""
        set_shutters(not upper_open, lower_open)
        update()

    def toggle_lower() -> None:
        """Change only the lower opening while keeping the probe and clock fixed."""
        set_shutters(upper_open, not lower_open)
        update()

    def measure(event: tk.Event) -> None:
        """Pin the probe at the nearest sample, clamping drags to the screen."""
        nonlocal probe
        x, y = viewport.frame_point(event.x, event.y)
        probe = probe_at(y) if view == "waves" else min(WIDTH, max(0, x - LEFT))
        update()

    def reset() -> None:
        """Restore the optical defaults and move the probe to the centre."""
        nonlocal probe, seconds, seed
        seed = DEFAULT_SEED
        target_value.set(str(DEFAULT_TARGET))
        rate_value.set(str(DEFAULT_RATE))
        select_model(False)
        set_shutters(True, True)
        probe = WIDTH // 2
        seconds = 0.0
        for slider, (_, _, initial) in zip(sliders, controls):
            slider.set(initial)
        clear()

    display.bind("<Configure>", request_resize)
    display.bind("<Button-1>", measure)
    display.bind("<B1-Motion>", measure)
    toolbar = tk.Frame(root, bg=BACKGROUND)
    toolbar.grid(row=4, column=0, columnspan=3, sticky="ew", padx=8)
    style = dict(bg="#234456", fg=TEXT, activebackground="#319f98", relief="flat")
    playback = tk.Button(toolbar, command=playback_or_probe, **style)
    switch = tk.Button(toolbar, command=toggle_view, **style)
    reset_button = tk.Button(toolbar, text="Reset experiment", command=reset, **style)
    options = tk.Frame(root, bg=BACKGROUND)
    options.grid(row=3, column=2)
    model = tk.Button(options, command=toggle_model, width=17, **style)
    model.grid(row=0, column=0)
    upper_button = tk.Button(toolbar, command=toggle_upper, **style)
    lower_button = tk.Button(toolbar, command=toggle_lower, **style)
    actions = (playback, switch, upper_button, lower_button, reset_button)
    for column, button in enumerate(actions):
        toolbar.columnconfigure(column, weight=1, uniform="actions")
        button.grid(row=0, column=column, sticky="ew", padx=4)
    photons = tk.Button(options, command=toggle_photons, width=17, **style)
    photons.grid(row=1, column=0)
    panel = tk.Frame(root, bg=BACKGROUND)
    panel.grid(row=1, column=0, columnspan=3, sticky="ew", padx=8)
    target_value, rate_value = tk.StringVar(), tk.StringVar()
    fields = []
    for column, name, value in ((0, "Target", target_value), (2, "Hits/s", rate_value)):
        label = tk.Label(panel, text=name, bg=BACKGROUND, fg=TEXT)
        label.grid(row=0, column=column, padx=4)
        field = tk.Entry(panel, textvariable=value, width=7, justify="center",
                         bg="#234456", fg=TEXT, insertbackground=TEXT, relief="flat",
                         disabledbackground="#192e3e", disabledforeground="#a8bbce")
        field.grid(row=0, column=column + 1, padx=4)
        fields.extend((label, field))
    _, target_field, _, rate_field = fields
    step = tk.Button(panel, text="+1 photon", command=partial(collect, "step"), **style)
    start = tk.Button(panel, command=partial(collect, "play"), **style)
    finish = tk.Button(panel, text="Finish", command=partial(collect, "finish"), **style)
    erase = tk.Button(panel, text="Clear", command=clear, **style)
    shuffle = tk.Button(panel, text="New seed", command=partial(clear, True), **style)
    exposure_buttons = (step, start, finish, erase, shuffle)
    for column, button in enumerate(exposure_buttons, start=4):
        panel.columnconfigure(column, weight=1, uniform="exposure")
        button.grid(row=0, column=column, sticky="ew", padx=3)
    buttons = (*actions, model, photons, *exposure_buttons)
    size = 14
    resize_all()
    root.bind("<Configure>", fit_controls)
    reset()
    for slider in sliders:
        slider.configure(command=request_update)
    root.mainloop()

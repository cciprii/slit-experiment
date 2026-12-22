"""Interactive desktop controls for the double-slit experiment."""

import tkinter as tk
from time import monotonic

from PIL import ImageTk

from .animation import probe_at, render_waves
from .detector import BACKGROUND, LEFT, TEXT, WIDTH, render
from .experiment import DISTANCE_CM, SEPARATION_UM, WAVELENGTH_NM, Experiment


def main() -> None:
    """Open the desktop window and update the pattern as sliders move."""
    root = tk.Tk()
    root.title("Double slit | 2D experiment")
    root.configure(bg=BACKGROUND)
    display = tk.Label(root, bg=BACKGROUND, borderwidth=0, padx=0, pady=0, cursor="crosshair")
    display.grid(row=0, column=0, columnspan=3)
    defaults = Experiment()
    probe = WIDTH // 2
    show_waves = True
    playing = True
    seconds = 0.0
    previous = monotonic()
    timer = None
    sliders = []
    controls = (
        ("Wavelength (nm)", WAVELENGTH_NM, defaults.wavelength_nm),
        ("Slit separation (µm)", SEPARATION_UM, defaults.separation_um),
        ("Screen distance (cm)", DISTANCE_CM, defaults.distance_cm),
    )
    for column, (name, limits, _) in enumerate(controls):
        slider = tk.Scale(root, from_=limits[0], to=limits[1], label=name,
                          orient="horizontal", length=250, resolution=1,
                          bg=BACKGROUND, fg=TEXT, troughcolor="#334455",
                          activebackground="#319f98", highlightthickness=0)
        slider.grid(row=1, column=column, pady=(0, 24))
        sliders.append(slider)

    def update(_value: str = "") -> None:
        """Read all three bounded controls and retain the new Tk image."""
        setup = Experiment(*(slider.get() for slider in sliders))
        frame = render_waves(setup, seconds, probe) if show_waves else render(setup, probe)
        display.image = ImageTk.PhotoImage(frame)
        display.configure(image=display.image)

    def tick() -> None:
        """Advance by real elapsed time so a delayed frame never slows the waves."""
        nonlocal seconds, previous, timer
        now = monotonic()
        seconds += now - previous
        previous = now
        update()
        timer = root.after(24, tick)

    def refresh_playback() -> None:
        """Keep exactly one animation timer while the wave view is playing."""
        nonlocal timer, previous
        if timer is not None:
            root.after_cancel(timer)
            timer = None
        playback.configure(text="Pause" if playing else "Resume",
                           state="normal" if show_waves else "disabled")
        switch.configure(text="Intensity graph" if show_waves else "Wave animation")
        update()
        if show_waves and playing:
            previous = monotonic()
            timer = root.after(24, tick)

    def toggle_playback() -> None:
        """Pause or resume the moving crests without changing their phase."""
        nonlocal playing
        playing = not playing
        refresh_playback()

    def toggle_view() -> None:
        """Switch between the wave diagram and graph while retaining the probe."""
        nonlocal show_waves
        show_waves = not show_waves
        refresh_playback()

    def measure(event: tk.Event) -> None:
        """Pin the probe at the nearest sample, clamping drags to the screen."""
        nonlocal probe
        probe = probe_at(event.y) if show_waves else min(WIDTH, max(0, event.x - LEFT))
        update()

    def reset() -> None:
        """Restore the optical defaults and move the probe to the centre."""
        nonlocal probe, seconds
        probe = WIDTH // 2
        seconds = 0.0
        for slider, (_, _, initial) in zip(sliders, controls):
            slider.set(initial)
        refresh_playback()

    display.bind("<Button-1>", measure)
    display.bind("<B1-Motion>", measure)
    style = dict(bg="#234456", fg=TEXT, activebackground="#319f98",
                 relief="flat", padx=16, pady=6, width=17)
    playback = tk.Button(root, command=toggle_playback, **style)
    switch = tk.Button(root, command=toggle_view, **style)
    reset_button = tk.Button(root, text="Reset experiment", command=reset, **style)
    for column, button in enumerate((playback, switch, reset_button)):
        button.grid(row=2, column=column, pady=(0, 20))
    reset()
    for slider in sliders:
        slider.configure(command=update)
    root.mainloop()

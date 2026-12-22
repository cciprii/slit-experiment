# Double slit

An interactive Python desktop experiment for measuring how light interferes.
Move the detector probe to a dark band, then adjust the apparatus until the same
spot becomes bright.

![Moving wavefronts pass through two openings and reach the detector](docs/waves.gif)

The 2D detector shows the predicted intensity of light across a 20 mm screen.

## Run locally

Use a graphical desktop with Python 3.13, Tk 8.6 and Pillow. No GPU is required.
From the repository root, check the current Python installation.

```bash
python3 -c "import tkinter, PIL.ImageTk, PIL; print(tkinter.TkVersion, PIL.__version__)"
```

If it prints `8.6 12.3.0`, launch directly with `python3 -m slit`.
For a fresh installation with a Tk-enabled Python, run the following in a terminal.

```bash
git clone https://github.com/cciprii/slit-experiment.git
cd slit-experiment
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m slit
```

Skip the clone and directory change if you already have the project open.
In a new shell, reactivate the environment before launching. On Ubuntu with
system Python, install missing Tk and venv support using
`sudo apt install python3-tk python3-venv`. A Conda installation needs Tk in
the same environment as Python. A display error means the app needs a graphical
session. The automated tests and report generation also work headlessly.

## Watch the waves

The experiment opens in motion. Follow the curved crests from the light source
to the barrier. Each slit emits a new set of crests. Teal and blue distinguish
the two paths of the same light. Where the waves meet, their relative phase
determines the brightness on the screen.

- **Pause** freezes the crests. Adjust a slider to inspect the new setup, then
  click **Resume** to continue. The screen shows time-averaged intensity, so
  its bands stay still while the crests travel.
- Drag vertically to move the amber probe along the screen. Positive positions
  are above the centre. The spacing between wavefronts, the gap between the
  openings and the barrier position respond to the three sliders.
- **Intensity graph** displays the same detector horizontally for precise
  measurements. **Wave animation** brings back the apparatus. Both views keep
  the settings and probe position.
- **Reset experiment** restores the optical defaults, centres the probe and
  restarts the wave phase. It preserves the current view and pause state.

The wave diagram uses exaggerated distances and a slowed clock to make the
motion visible. Use the detector scale and intensity graph for measurements.

## Resize the window

Drag a corner or maximize the window. The animation and graph stay centred
and keep their proportions. Extra space appears at the sides or above and
below the image. Labels, buttons, slider handles and tracks resize together.
Tracks stop growing at 420 pixels to keep the full range within easy reach.
The minimum window size is 720 × 480 pixels.

Click anywhere on a slider track to jump to a value, or drag the handle.
The simulation uses the latest slider values for each frame. With the
animation paused, you can still adjust the settings and see the result.

To check the probe, pause the animation and place it on a dark band.
Resize the window and switch to **Intensity graph**. The position and
intensity should be unchanged. Switch back to **Wave animation** and click
**Resume** to continue from the same phase.

## Try a measurement

1. Click **Reset experiment** and select **Intensity graph**. The centre reads 100% and
   adjacent bright bands are 3.000 mm apart.
2. Click the band or graph just to the right of centre. Drag the amber probe
   to **+1.500 mm**. The first minimum reads 0%.
3. Keep the probe there. Move **Screen distance** from 150 to **75 cm**.
   The bright bands move closer together. The same point now reads 100%.
4. Reset, then change one of the other controls. Drag to move quickly or focus
   a slider and use the arrow keys for one-unit changes. Close the window to quit.

| Control | Range | Default | What happens when it increases |
| --- | --- | --- | --- |
| Wavelength | 400–700 nm | 520 nm | Bands spread apart |
| Slit separation, centre to centre | 100–500 µm | 260 µm | Bands move closer |
| Slit-to-screen distance | 50–250 cm | 150 cm | Bands spread apart |
| Probe position | −10 to +10 mm | 0 mm | The probe moves up on the screen or right on the graph |

The two images below come from the graph view. They show the same
measurement before and after halving the distance.

![Dark at +1.500 mm with the screen at 150 cm](docs/dark.png)
![Bright at +1.500 mm with the screen at 75 cm](docs/bright.png)

## How the calculation works

Two equally bright, coherent, narrow slits illuminate a flat detector. In the
small-angle far-field model, the fringe spacing is `s = λL/d`. At position
`x` the relative phase is `2πx/s`. Each slit contributes a unit amplitude.
Adding the two amplitudes, squaring their magnitude and dividing by four
gives relative intensity. The independent check is `cos²(πx/s)`.
See [Two-Slit Interference, University of Texas at Austin](https://farside.ph.utexas.edu/teaching/315/Waveshtml/node91.html).

The teal scale shows intensity at every wavelength. It is a fixed display
colour. The model samples 801 positions at 0.025 mm intervals. The graph
shows every sample and the vertical screen displays the nearest sample per row. This model omits the diffraction envelope
of finite apertures and the time evolution of individual detections.

## Architecture and verification

- [Math](slit/waves.py) implements complex amplitudes, addition and squared
  magnitude using real components and elementary functions from `math`.
- [Experiment](slit/experiment.py) validates integer inputs, handles units
  and computes the detector profile independently of the window.
- [Presentation](slit/desktop.py) binds Tkinter events to the
  [wave animation](slit/animation.py) and [intensity graph](slit/detector.py).

Run these from the project root using the same interpreter as the app.

```bash
python3 -m unittest -v tests.test_waves
python3 -m unittest -v
python3 reports.py
```

The first command tests the math alone. The second runs the full unit and
integration suite. The last reruns the tests, rebuilds the [line coverage
report](docs/coverage.md), [API reference](docs/api.md), animation preview and detector images,
and fails below 99% application line coverage. Python's standard `trace`
measures the files under `slit/`. The integration test simulates Tk events
and checks real rendered images. Use the measurement above to check a live
window, including keyboard controls and reset.

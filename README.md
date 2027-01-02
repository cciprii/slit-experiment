# Double slit

An interactive Python desktop experiment for measuring how light interferes.
Move the detector probe to a dark band, then adjust the apparatus until the same
spot becomes bright.

![Moving wavefronts pass through two openings and reach the detector](docs/waves.gif)

The 20 mm detector opens with two finite slits. Switch to ideal narrow slits
to see how much of the pattern comes from the width of each opening.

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
  are above the centre. The barrier stays fixed. **Source to slits** moves
  the light source, and **Slits to screen** moves the screen and its detector.
  The horizontal ruler marks 25 cm intervals on both sides. Halving either
  distance halves its drawn length without changing the other side. The slit
  widths and vertical separation are magnified for visibility.
- **Use ideal slits** treats each opening as a point and disables the width
  slider. **Use finite slits** restores the physical model. The probe stays
  in place so you can compare the two readings directly.
- **Intensity graph** displays the same detector horizontally for precise
  measurements. **Wave animation** brings back the apparatus. All views keep
  the settings and probe position.
- **Reset experiment** opens both slits, restores the finite-slit defaults,
  centres the probe and restarts the wave phase. It keeps the current
  view and wave playback state, clears any photon hits and restores the
  default target, rate and seed.

The animation slows the optical oscillations so the wavefronts are visible.

## Can closing a slit make a dark spot brighter?

1. Reset the experiment. Choose **Intensity graph** and click **Find dark band**.
   The probe moves to **+1.500 mm**. Leave it there for the comparison.
2. Click **Close lower slit**. The upper opening alone now lights the same
   spot. The solid teal curve follows the open slit. The dashed curve shows
   what both slits would produce at the current settings.
3. Click **Close upper slit**. Both openings are blocked and the detector
   goes dark. Switch to **Wave animation** to see the orange shutters.
   The incoming wave still reaches the barrier.
4. Click **Open lower slit** to measure the lower opening alone. Finally,
   click **Open upper slit** to recover the original interference pattern.

| Openings | At +1.500 mm | At the centre |
| --- | ---: | ---: |
| Both | 0.0% | 99.8% |
| Upper only | 24.2% | 24.9% |
| Neither | 0.0% | 0.0% |
| Lower only | 23.2% | 24.9% |

These are rounded readings with the default finite slits. At +1.500 mm
the waves nearly cancel. Blocking one path removes that cancellation. At
the centre the waves reinforce each other, so closing either slit reduces
the intensity to a quarter of its previous value.

![Four shutter settings with the probe pinned at +1.500 mm](docs/shutters.gif)

## Watch the interference pattern build up

Choose **Photon hits**. Enter a **Target** of `2500` and set **Hits/s** to
`500`. Click **+1 photon** to see a single detection, then **Play** to watch
the bands form. The counter stops at exactly 2,500 hits. The thin teal line
shows how much of the exposure is complete. A ring marks the latest hit
during the first 100 detections.

![A single photon grows into a 10,000-hit interference pattern](docs/arrivals.gif)

| Control | How it works |
| --- | --- |
| Target | Enter a whole number from 1 to 100,000 before starting. The default is 10,000. Clear the detector to change it after the first hit. |
| Hits/s | Enter 1 to 10,000 detections per second. The default is 1,000. Pause to change the rate. |
| +1 photon | Add exactly one hit while stopped. |
| Play / Pause | Collect hits until the target is reached, or pause and resume the same sequence. |
| Finish | Add all remaining hits immediately, even during playback. |
| Clear | Stop and empty the detector. Keep the target, rate, seed, optical settings and probe. |
| New seed | Clear the detector and start a different random sequence on the next exposure. |

Switching away pauses collection. Return to **Photon hits** and press **Play**
to resume. Dragging the probe or resizing the window preserves every hit.
Changing the optics, model or shutters clears the old detections and stops
collection. With both slits closed, the controls for adding hits are disabled.

## Count photon hits at the dark band

1. Reset the experiment and open **Photon hits**. Click **Find dark band**,
   then **Finish**. The amber box marks the first minimum to the right of
   centre and its neighbours. Predict what will happen if you close one slit.
2. Click **Close lower slit**, then **Finish** again. Compare the counts at
   the same position. Close the upper slit too and observe the empty screen.
   Open either slit and press **Finish** to repeat the measurement.
3. Drag horizontally to inspect a different region. The amber bar counts
   hits at the probe itself. The other bars show individual samples up to
   0.100 mm on either side. At a detector edge the box covers fewer samples.
4. Switch to **Intensity graph** to check the wave prediction. **Find dark
   band** works with both slits open in the graph and photon views. Changing
   a slider keeps the probe fixed until you move it or find the minimum again.

With the default settings and seed 42, you can reproduce these counts.

| Openings | At +1.500 mm | From +1.400 to +1.600 mm | Total detections |
| --- | ---: | ---: | ---: |
| Both | 0 | 3 | 10,000 |
| Upper only | 19 | 217 | 10,000 |
| Neither | 0 | 0 | 0 |
| Lower only | 16 | 205 | 10,000 |

![Photon detections at the same dark band with both slits open and with only the upper slit open](docs/photons.png)

The target counts **detected** photons. The probability of landing at a
sample is its intensity divided by the sum of all 801 intensities. Choosing
the same target lets you compare the patterns at equal counts. **Hits/s**
controls playback speed. It does not predict physical exposure time.

The seed fixes the random sequence. With the same settings and seed, stepping,
playing and finishing all produce the same hits in the same order. Only the
horizontal coordinate comes from the wave model. Vertical scatter separates
the dots for display. Overlapping dots still count as separate detections.

## Resize the window

Drag a corner or maximize the window. All three views stay centred
and keep their proportions. Extra space appears at the sides or above and
below the image. Labels, buttons, slider handles and tracks resize together.
Tracks stop growing at 420 pixels to keep the full range within easy reach.
The minimum window size is 720 × 540 pixels.

Click anywhere on a slider track to jump to a value, or drag the handle.
The simulation uses the latest slider values for each frame. With the
animation paused, you can still adjust the settings and see the result.

To check the probe, pause the animation and place it on a dark band.
Resize the window and switch to **Intensity graph**. The position and
intensity should be unchanged. Switch back to **Wave animation** and click
**Resume** to continue from the same phase.

## Try a measurement

1. Click **Reset experiment**, then **Intensity graph**. The centre reads
   99.8% and the nominal period is 3.000 mm.
2. Drag the probe to **+1.500 mm**. The first minimum reads 0.0% after rounding.
3. Set **Slits to screen** to **75 cm**. The same point now reads **80.7%**.
   Click **Use ideal slits** to see a prediction of **100.0%** at that point.
4. Reset, then move the probe to **+6.000 mm**. Double **Slit width** from
   **65 to 130 µm**. The reading falls from **40.5% to 0.0%** after rounding.
   The nominal fringe period stays at 3.000 mm.
5. Reset again and leave the probe at the centre. Bring **Source to slits**
   from **100 to 10 cm**. The reading drops from **99.8% to 90.5%** as the
   incident wavefront curves more sharply. Try that change with ideal slits.
   The centred source remains equally far from both points, so the two
   amplitudes still add in phase at the centre.
6. Focus a slider and use the arrow keys for one-unit changes. Close the window to quit.

| Control | Range | Default | Effect |
| --- | --- | --- | --- |
| Wavelength | 400–700 nm | 520 nm | Longer waves spread the fringes apart |
| Slit separation | 100–500 µm | 260 µm | Greater centre separation brings fringes closer |
| Slits to screen | 50–250 cm | 150 cm | A more distant screen spreads the fringes apart |
| Source to slits | 10–250 cm | 100 cm | Controls the curvature of the incident wave |
| Slit width | 5–150 µm | 65 µm | Wider openings narrow the far-field diffraction envelope |
| Probe position | −10 to +10 mm | 0 mm | Moves up on the screen or right on the graph |

The width slider stops at least 1 µm below the centre separation. If you bring
the slits closer, the slider reduces its upper limit and clamps the current
width as needed. For example, 100 µm separation allows at most 99 µm width.

![Probe at +1.500 mm with the detector 150 cm from the slits](docs/dark.png)
![The same point receives 80.7 percent at 75 cm](docs/bright.png)
![Ideal point openings give 100 percent there at 75 cm](docs/ideal.png)

## How the calculation works

The source is centred and coherent. Both slits have the same width. The
calculation uses one transverse dimension, a small-angle approximation and
uniform amplitude across each opening. It ignores polarization and absolute
power loss with distance. All four shutter settings use the same reference
intensity, obtained when every contribution from both openings arrives
in phase. The brightest point in a finite-width run can be below 100%.

**Ideal slits.** With wavelength λ, screen distance L and centre separation d,
the nominal period is `s = λL/d`. At detector position x the two amplitudes
have relative phase `2πx/s`, giving `cos²(πx/s)` after normalization.
See [Two-Slit Interference, University of Texas at Austin](https://farside.ph.utexas.edu/teaching/315/Waveshtml/node91.html).

**Finite slits.** The [Fresnel approximation](https://www.mit.edu/~birge/fresnel/)
keeps quadratic changes in path length. For aperture position u, source distance
R and detector position x, the phase after removing a common term is

```text
φ(u, x) = (π / λ) [u² (1/R + 1/L) − 2xu/L]
```

All lengths are converted to millimetres. The code integrates the real and
imaginary parts of the wave across the openings with composite Simpson's rule
using 128 intervals per slit. With both slits open, symmetry pairs opposite
points and halves the number of detector positions computed. With one open,
the calculation keeps the full complex phase across that opening and the
normalization for two slits. The lower-slit profile mirrors the upper one
because the source is centred. The tests compare the results with a direct
sum using 4,096 midpoints in each opening. They also check the far-field limit,
where the single-slit diffraction envelope multiplies the ideal fringe pattern.

The screen and graph use the same 801 samples, spaced 0.025 mm apart.
Teal brightness represents relative intensity at every wavelength.

## Architecture and verification

- [Math](slit/waves.py) implements complex amplitudes, addition and squared
  magnitude, plus the numerical integration for finite openings.
- [Experiment](slit/experiment.py) validates integer inputs, handles units
  and computes the detector profile independently of the window.
- [Photon sampling](slit/photons.py) adds up the relative weights and finds
  the first cumulative probability above each random draw. A zero-weight
  position has no interval to select.
- [Exposure](slit/exposure.py) keeps one run's detections in arrival order,
  accumulates per-position counts and carries fractional hits between frames.
- [Presentation](slit/desktop.py) binds Tkinter events to the
  [wave animation](slit/animation.py), [intensity graph](slit/detector.py) and
  [live photon detector](slit/snapshot.py).

Run these from the project root using the same interpreter as the app.

```bash
python3 -m unittest -v tests.test_waves tests.test_photons tests.test_exposure
python3 -m unittest -v
python3 reports.py
```

The first command tests the optics, sampler and exposure timing. The second
runs the full unit and integration suite. The last reruns the tests, rebuilds the [line coverage
report](docs/coverage.md), [API reference](docs/api.md), animation previews and detector images,
and fails below 99% application line coverage. Python's standard `trace`
measures the files under `slit/`. The integration test simulates Tk events
and checks real rendered images. Use the measurement above to check a live
window, including keyboard controls and reset.

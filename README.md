# ArchaeoSun

![ArchaeoSun logo](ArchaeoSun-logo-3a.png)

**Accurate sun positioning in Blender for ancient epochs (BC/AD).**

ArchaeoSun is a Blender add-on (4.x / 5.x) that places and animates the Sun lamp for any historical or prehistoric epoch, such as 1800 BC. It was developed within a doctoral research project on the digital reconstruction and solar analysis of Bronze Age dwellings in southern Italy, and it fills a real gap: Blender's bundled *Sun Position* add-on only accepts **AD** years (no BC dates), making it unusable for archaeology.

## Features

- **BC dates**: enter the year and pick BC/AD; the astronomical year convention (1800 BC = year -1799) is handled internally.
- **Astronomical days, not calendar days**: the four sample days (equinoxes and solstices) are computed from the true solar longitude for the chosen epoch. This deliberately sidesteps the ambiguities of the proleptic calendar and of Delta T (~12 hours around 1800 BC).
- **Epoch-correct astronomy**: obliquity of the ecliptic from the Laskar (1986) series (valid within +/-10,000 years of J2000, the same series adopted by the NREL SPA algorithm); secular orbital elements (eccentricity, longitude of the solar perigee) from Meeus (1998), with the equation of center expanded to the fifth order in eccentricity, used to locate the event days within the anomalistic year (on those days the declination depends, by construction, only on the obliquity); Saemundsson (1986) atmospheric refraction (optional).
- **Local apparent solar time**: hours are defined by the hour angle (12:00 = sun due south), which makes Delta T irrelevant by construction.
- **Multi-sun workflow**: a Sun-lamp picker (with eyedropper) lets you keep one lamp per sample day (e.g. `Sun_equinox`, `Sun_winter`) and compare days by toggling lamps.
- **Day animation with duration control**: one click creates sunrise-to-sunset keyframes at a chosen time step, spread over a chosen video length (e.g. 30 s at the scene frame rate), with LINEAR interpolation for constant angular speed.
- **Time format option**: 24-hour clock (default) or AM/PM, applied to the panel readout, messages and the solar clock.
- **Solar clock**: the animation can generate a 3D text object that displays the solar time (HH:MM) and the day label on every frame - place it in front of the camera for timelapse videos.
- **Two-click north calibration**: a button spawns a red arrow; rotate it onto the north arrow of your reference plan and confirm - the North offset is computed automatically (alternative: read it from any object's +Y axis, or type the exact value from GIS). The panel warns when the compass in the scene no longer matches the current settings, and confirming a new north regenerates it automatically.
- **Orientation compass on the site's real horizon**: one click creates a true-north orientation rose, rotated with your north offset, showing the epoch's sunrise/sunset azimuths at the solstices and equinoxes with numeric labels. When a horizon profile is loaded, those azimuths are solved **against your own skyline**, not against an ideal level horizon, and the ideal rays are drawn faint alongside so you can see what the terrain does: at a site with a 3.4-degree western horizon the summer-solstice sunset moves by 3.5 degrees. Geographic north only, by design: magnetic declination cannot be reliably reconstructed for remote epochs.
- **Indicated declination**: type the true azimuth of a wall, doorway or building axis and the panel reports the horizon altitude at that azimuth and the declination the alignment indicates, with the nearest solar target of the epoch. Azimuth, horizon altitude and declination are the three quantities archaeoastronomical best practice requires an orientation to be reported with (Ruggles 2015, p. 375).
- **Contact convention exposed**: upper limb (first gleam at rise, last gleam at set), centre, or full disc. The choice is worth about 0.3 degrees of azimuth and is yours to make and to state, rather than being hard-wired. Refraction is evaluated at the altitude the event actually happens at, not held at its horizon value: over a 3.4-degree skyline the real figure is 13.9 arcminutes, not 34.
- **Local horizon support**: load a CSV profile (azimuth;altitude, linear interpolation between points) extracted from a DEM; the add-on validates it on load, flags when the sun is behind the real terrain, and uses it for rise/set and the compass.
- **Permanent visibility readout**: whenever a profile is loaded, the panel shows live how high your skyline stands in the direction the Sun currently occupies, and whether the Sun is `above` or `below` it. It is a standing readout, not a message that disappears - see [Is the Sun actually visible?](#is-the-sun-actually-visible-read-this-before-interpreting-a-render) below, which is the one section to read before interpreting a render.
- **The panel and the scene cannot disagree in silence**: every field that changes where the Sun is moves the lamp immediately (*Live update*, on by default). When the lamp deliberately stays put - because it is animated, or because you switched Live update off - the panel says so in red until the two agree again. The readout is recomputed on every redraw; the lamp is not, and that gap used to be invisible.
- **CSV export**: full day table (decimal hour, HH:MM, azimuth, elevation, local-horizon visibility).

## Validity range

The year field accepts 1-8000 in both eras. The obliquity uses the same Laskar series adopted by the NREL SPA algorithm, whose declared validity spans **2000 BC to 6000 AD** (Reda, Andreas 2004); ArchaeoSun itself is a two-body model and has not been independently verified against numerical ephemerides over that whole interval. Outside it, accuracy degrades gradually, and the hard limit corresponds to the +/-10,000-year validity of the Laskar obliquity series. For sub-arcminute needs on arbitrary dates, cross-check with numerical ephemerides (e.g. Skyfield/DE441) or Stellarium.

## Installation

1. Download `archaeosun.py` from this repository (or the latest Release).
2. In Blender: `Edit > Preferences > Add-ons > (top-right arrow) > Install from Disk...` and select the file.
3. Enable the checkbox. The panel appears in the 3D Viewport sidebar (press `N`), tab **ArchaeoSun**.

This "Install from Disk" route (Blender 4.0+, tested through the 5.x series) is the supported distribution channel. The `blender_manifest.toml` in the repository is provided for a possible future release on the Blender Extensions platform (4.2+), which requires a differently packaged ZIP (see the comments inside the manifest): installing this repository as-is through the Extensions dialog will not work.

## Quick start

Full walkthrough with tips and FAQ: see [USER_GUIDE.md](USER_GUIDE.md).

1. (Optional) pick the Sun lamp to drive in the **Sun lamp** field; leave empty to use/create one automatically.
2. Set the year and era (e.g. `1800` + `BC`).
3. Choose the day (spring/autumn equinox, summer/winter solstice - computed astronomically).
4. Set the site latitude and the north offset of your scene (rotation of true north with respect to +Y).
5. Drag the solar-hour slider: the lamp follows immediately (*Live update*, on by default). If you switch it off, press **Update Sun** - and the panel will tell you, in red, whenever the lamp and the numbers have drifted apart.
6. **Animate the day** creates sunrise-to-sunset keyframes (and, if enabled, the solar clock text object). **Export CSV** writes the day table next to your .blend file.

## Scientific basis

| Component | Source |
|---|---|
| Two-body Kepler model, secular orbital elements | Meeus J. 1998, *Astronomical Algorithms*, 2nd edn., Willmann-Bell |
| Obliquity of the ecliptic (epoch-dependent) | Laskar J. 1986, *Astronomy and Astrophysics*, 157, 59-70 |
| Validity framework (-2000 to +6000) | Reda I., Andreas A. 2004, *Solar Energy*, 76, 577-589 (SPA) |
| Atmospheric refraction (true-to-apparent) | Saemundsson T. 1986, *Sky and Telescope*, 72, 70 (cf. Meeus 1998, ch. 16) |

Declared assumptions: the solar ecliptic latitude is taken as zero (its true value never exceeds ~1.2 arcseconds, i.e. < 0.0004 degrees, irrelevant at archaeological scales). A second declared simplification: the solar longitude is held at its exact event value (0/90/180/270) for the whole sample day, so the declination is constant from sunrise to sunset; at the solstices this is exact to ~0.001 degrees, at the equinoxes it shifts the sunrise/sunset azimuths by up to ~0.3 degrees at mid-latitudes. Expected accuracy on event days is therefore a few hundredths of a degree at the solstices and up to ~0.3 degrees on equinox rise/set azimuths - in all cases well below the typical 1-2 degree uncertainty in the archaeological orientation of excavated structures, and below the ~0.2-0.5 degree irreducible variability of atmospheric refraction at the horizon itself (Schaefer, Liller 1990; Sampson et al. 2003).

## Validation

The test battery ships with the repository and runs on the very code that ships (functions are extracted from `archaeosun.py` with the `ast` module, so there is no second copy to drift out of sync). Two commands, plain Python, no Blender required:

```
python test_archaeosun.py    # the assertion battery
python make_golden.py --check # the regression net (see below)
```

**What the battery actually asserts.** Obliquity at J2000 = 23.43929 and at 1800 BC = 23.903, both to 5e-4 deg; the event round-trip `day_fraction_of_event` <-> `sun_lambda_at` to 1e-9 deg; sunrise azimuths and the compass azimuths against the independent closed form `cos A = (sin d - sin h sin phi)/(cos h cos phi)`; the exact identity `equinox noon elevation = 90 - |latitude|`; season lengths at J2000 against modern values (92.8/93.7/89.8/89.0 days), which is what guards the solar-perigee phase; polar day and polar night; `plan_frames` monotonicity, frame budget and clock synchronisation in both duration modes; apparent-elevation continuity through the horizon; azimuth-to-declination inversion; horizon-aware sunrise/sunset; the polar latitudes at which no event has a rise or set at all; the local-horizon visibility verdict the panel displays, including the case where the Sun sets behind the terrain before the astronomical sunset; and 20 horizon-parser format and robustness cases.

**Epoch values, recomputable with the shipped code** (not assertions, but reproducible in three lines of Python): at 1800 BC the eccentricity is 0.018123, the longitude of the solar perigee 218.28 degrees, i.e. an Earth perihelion of 38.28 degrees.

**Regression net.** `make_golden.py` freezes every number the add-on shows the user - azimuth, elevation, sunrise, sunset and the six compass azimuths - over 6 epochs x 4 events x 9 latitudes x 13 hours x refraction on/off, plus a SHA-256 of a 15-minute sweep of the same grid. Any change that is not meant to move the output must leave `golden_master.csv` byte-identical; when a change *is* meant to move it, the file is regenerated in the same commit so the diff shows exactly which values moved and by how much.

**Independent cross-check (sanity check, not a validation).** Patat & Corazza (2014, see below) publish refraction- and horizon-corrected sunrise/sunset azimuths for three protohistoric sites in Friuli at 1500 BC, for three contact conventions, with the horizon altitude quoted for each direction. Inverting those azimuths through `declination_from_azimuth()` recovers the declination each one indicates, which can then be compared with the declination the event actually had.

The agreement is **+0.051 degrees on average, with a scatter of 0.010** across the eight directions - i.e. a clean constant offset, not a drift. That offset is the difference between two refraction models: ArchaeoSun uses Saemundsson throughout, which gives about 37.7 arcminutes at the horizon, while a ray-traced treatment over real atmospheric profiles gives a somewhat different value (Sampson et al. measured a mean of 40.1). It sits an order of magnitude inside the 0.16-0.29 degree standard deviations Patat & Corazza attach to their own numbers, and two orders inside the physical spread of horizon refraction.

*This check is how the altitude-dependent refraction of 1.6.0 was found.* Against the fixed depression first implemented, the same comparison gave a scatter of 0.086 degrees with residuals running from -0.184 to +0.063 and growing with horizon altitude - the signature of a refraction held at its horizon value. Two independent computations landing this close is reassuring; it is not a validation, and it is reported as what it is.

**What is NOT claimed.** ArchaeoSun has not been validated against numerical ephemerides over the whole 2000 BC - 6000 AD interval; see *Validity range* above. Independent cross-checking is possible with Stellarium, which supports BC dates, or with Skyfield/DE441.

## Horizon CSV format

Plain text, one point per line: `azimuth;altitude` in degrees (any separator among `;`, space, tab or comma; decimal commas accepted when the comma is not the column separator).

**The azimuth column is TRUE azimuth** - geographic, clockwise from true north - which is what a DEM extraction gives you. **Do not rotate it by the North offset.** Everything astronomical inside ArchaeoSun lives in the true frame: the sun's azimuth, the horizon profile, the compass labels and the `Structure azimuth` field are all true azimuths, and the North offset is applied once, at the very end, only to place the lamp and to draw the compass mesh in your scene's coordinates. Your *model* is the only thing that sits in the scene frame, and it is the one thing that must never be rotated. Pre-rotating the profile would apply the offset twice and silently corrupt every horizon-dependent result. Points need not be integer azimuths and any number of points is accepted: the profile is linearly interpolated with 360-degree wrap-around. A minimal template (`example_horizon_template.csv`) is included; for real use, extract the profile from a DEM of your site (with Earth-curvature and refraction corrections; on horizon synthesis from digital terrain models for archaeoastronomical purposes see Patat F. 2011, *Horizon synthesis for archaeo-astronomical purposes*, Astronomische Nachrichten 332, 743-751, arXiv:1107.1957). Convention: the exported `elevation` column and the visibility check use the APPARENT solar elevation (Saemundsson refraction, when enabled), so the horizon profile is expected in apparent altitudes too - which is exactly what a curvature+refraction-corrected DEM extraction produces.

Values are validated on load: non-finite entries are discarded, altitudes beyond +/-45 degrees and lines whose format is ambiguous (comma used both as separator and as decimal mark) are reported as warnings, and when a file repeats an azimuth the HIGHEST altitude is kept, since a horizon profile is a skyline.

**No longitude field, by design.** Hours are local apparent solar time, defined by the hour angle, so the site's longitude never enters the computation: only latitude does. This is the same choice that makes Delta T irrelevant.

## Is the Sun actually visible? (read this before interpreting a render)

**The Sun lamp keeps lighting your scene after the Sun has gone behind the terrain.** This is deliberate - the lamp spans the whole astronomical day - but it means a render can show a lit facade at a moment when, at the real site, the Sun had already set behind a ridge twenty minutes earlier. Nothing in the viewport tells you this. The panel does.

Whenever a horizon profile is loaded, the info box carries a standing line:

```
Local horizon: 3.3 deg  ->  below
```

The number is the height of *your* skyline at the azimuth the Sun currently occupies; `above` / `below` compares it with the Sun's current apparent elevation. It is live - drag the hour slider and it follows - and it is shown whether or not *Rise/set on local horizon* is enabled, because it answers a different question: not "when does the day end" but "can this Sun be seen from here, right now".

In earlier versions this verdict existed only as a transient `INFO` message emitted by **Update Sun**, which vanished from the status bar after a second or two; if you were dragging the hour slider - the normal way to work - you never saw it at all. **If you produced renders or stills with 1.5.x at a site with a non-flat horizon, check them against this readout.**

Worked example, the case-study site (Posta Rivolta, latitude 41.3546, summer solstice 1800 BC, real 360-point DEM profile peaking at 3.44 degrees):

| Solar time | Azimuth | Apparent elevation | Skyline there | Readout |
|---|---|---|---|---|
| 18:53 | 296.4 | +6.55 | 3.23 | `above` |
| 19:08 | 298.7 | +4.11 | 3.29 | `above` |
| 19:23 | 301.1 | +1.80 | 3.33 | **`below`** |
| 19:38 | 303.6 | -0.27 | 3.37 | `below` |

The astronomical sunset is 19:38 at azimuth 303.62. The Sun actually disappears behind the ridge at **19:14, azimuth 299.78** - 23 minutes and 3.8 degrees of azimuth earlier. Treating the first figure as the observable sunset is exactly the error this readout exists to prevent.

The same fact is available in two other places, for two other purposes: the `visible_above_local_horizon` column of the exported CSV (the whole day at once, rather than the current instant), and the solid-versus-faint rays of the compass (the rise/set azimuths specifically). The check is reproducible outside Blender in three lines - it is the same `horizon_at()` comparison the panel makes, and the test battery asserts it directly (section 19).

**One caveat that belongs here.** The windows in which the Sun hides behind a ridge can be very short, and the hour slider spans 24 hours: a 37-minute window is 2.6% of its travel, about 8 pixels. Do not go looking for it by dragging - type the hour into the field (Ctrl+click), or press **Export CSV** and read the `visible_above_local_horizon` column, which gives you the whole day at once and does not require aiming at anything.

### Two ways to drive time, and you have to pick one

On any given lamp the two modes are mutually exclusive, and knowing which one you are in explains most of what the panel does:

- **Manual** - you do not animate. **Solar hour** is the steering wheel, the lamp follows it immediately, you read the hour off the panel. This is the mode for studying a site: alignments, indicated declination, the moment the Sun clears a ridge, CSV export.
- **Animated** - you pressed **Animate the Day**. The lamp now has keyframes and **the timeline owns it**: the current frame decides where the Sun is. Solar hour still updates every number in the panel but no longer moves the lamp, because the animated pose is re-applied at every frame evaluation. You scrub the timeline, and you read the hour off the 3D solar clock in the scene. This is the mode for producing a video.

The panel says which one you are in - in animated mode it shows `Lamp animated: timeline drives it (frame N)`, permanently. That is not an error message; it is the add-on telling you the Solar hour field is no longer the steering wheel. To go back to manual, delete the lamp's keyframes (Dope Sheet, `A`, `X` - there are keys on both the rotation and the light energy). To have both at once, keep **two Sun lamps** and switch with the Sun lamp picker: they are independent, which is also how you compare two different days side by side.

### The panel and the lamp are two different things

Everything in the info box is recomputed on every redraw. The lamp in your scene only moves when something actually aims it. Those are not the same event, and when they diverge a render can show light the numbers never described.

Since 1.6.0 they are kept together from both ends. *Live update* is on by default and is wired to every field that changes where the Sun is - hour, year, era, day, latitude, north offset, refraction, and the lamp picker - so in normal use the lamp follows the panel with no button to press. Before, only the hour slider did: changing the **year** moved the numbers to the new epoch while the lamp went on pointing at the old one.

When the lamp deliberately does not follow, the panel says so, in red, permanently:

| Message | Meaning |
|---|---|
| `Lamp animated: timeline drives it (frame N)` | The lamp has keyframes from *Animate the Day*. The animated pose wins at every frame evaluation, so aiming it from the panel would be undone immediately; scrub the timeline instead, or clear the lamp's keyframes. |
| `Lamp not updated: click Update Sun` | Live update is off, or the lamp was moved by hand. Stays until the two agree. |
| `No Sun lamp yet: click Update Sun` | The scene has no Sun lamp. Nothing is created from a redraw, by design. |

The comparison is a dot product against the lamp's own `matrix_basis` +Z axis, with a deliberately coarse 0.5-degree tolerance: the question is *did you forget to press the button*, whose honest answer is off by tens of degrees, not *is the aim numerically exact*. Reading the object's own transform rather than its world matrix means parenting the lamp to a rotated rig does not raise a false alarm.

## Limitations

- Only event days (equinoxes/solstices) are exposed, by methodological choice: calendar dates are ambiguous for remote epochs. Intermediate days may be added in a future release.
- Lamp energy during animations is a qualitative ramp tied to elevation, intended for visual output.
- When the chosen hour is before sunrise or after sunset the lamp is clamped at the horizon and keeps illuminating the scene: the panel flags it, but visually it is indistinguishable from a grazing sunset. See *Is the Sun actually visible?* above.
- 'Animate the Day' overwrites the scene frame range (frame_start/frame_end) with the animation span, and always spans the ASTRONOMICAL day even when a horizon profile is loaded: the lamp keeps lighting the scene once the sun is behind a ridge, because that is what happens outdoors. Which instants the terrain hides is in the panel readout, in the CSV `visible_above_local_horizon` column and in the compass - it is never in the render itself.
- **The `Atmospheric refraction` checkbox does not reach sunrise/sunset or the compass.** Turning it off makes the panel and the exported `elevation` column geometric, but rise/set times and the compass azimuths keep the refracted -0.895 degree depression: they are solved by `event_true_altitude()`, which always applies the refraction model. The difference is about 0.6 degrees of elevation at the horizon. The checkbox is a display and export option, not a global physics switch.
- The two equinoxes share one compass entry. In this model the declination is exactly 0 on both, so their rise/set azimuths coincide by construction; in reality they differ by a few hundredths of a degree.
- When the horizon profile is so broken that the rise or set condition has several solutions, the fixed-point solver does not settle and the add-on falls back to the ideal-horizon instant rather than picking one arbitrarily. Sites with a nearby vertical obstruction (a cliff, a wall) are the realistic case.
- The declination is held constant within each sample day (see Scientific basis): exact at the solstices, up to ~0.3 degrees on equinox rise/set azimuths.
- Below -1 degree of true elevation (the validity floor of the Saemundsson formula) the exported apparent elevation uses a linear fade of the horizon refraction down to -5 degrees: sub-horizon values are indicative only.
- **Observer height is not modelled.** The dip of the horizon (about -0.0293 x sqrt(height in m) degrees, i.e. -0.16 degrees at 30 m) is accounted for only if your DEM extraction used the observer's true eye height. On a site standing above the surrounding plain this is comparable to every other correction combined.
- **Refraction is a single model** (Saemundsson, evaluated at the true altitude), not a distribution. The 34 arcminutes implied by the -0.833 degree rise/set convention sit about 0.1 degrees below the mean of 0.669 degrees measured over 379 sunrises and sunsets by Sampson et al. (2003), whose observed range spans 0.402-2.081 degrees (Schaefer & Liller 1990 report 0.234-1.678 degrees). At the horizon this variability, not the algorithm, is the dominant source of uncertainty, and no software can remove it.
- **No uncertainty is propagated.** Azimuths are printed to 0.1 degrees and declinations to 0.01 degrees because that is the arithmetic precision, not the accuracy: the accuracy is set by your survey, your DEM resolution and the refraction spread above. Quote your own error bars (Ruggles 2015 on precision versus accuracy).
- **Lunar targets are not implemented.** Only solar declinations are computed; major and minor lunar standstills, which are part of the standard target set in archaeoastronomy, are out of scope for this version.
- Season lengths derived from the model are fractions of the ANOMALISTIC year: the orbital elements are held constant within the single year, so the model's equinox-to-equinox interval is about 25 minutes longer than the true tropical year. This never reaches the user, because no calendar date is ever emitted, but it is the reason the season-length test is quoted with the anomalistic year as its scale.

## Why a tool like this: further reading

Archaeoastronomical claims about structure orientation stand or fall on how honestly uncertainty is handled: Ruggles (2015) is the methodological standard on evaluating the astronomical significance of alignments, and the reason this add-on prefers declared simplifications and event days over false calendar precision. Background on the research context this tool was built for, and on comparable analyses:

- Ruggles C.L.N. 2015, *Best Practice for Evaluating the Astronomical Significance of Archaeological Sites*, in C.L.N. Ruggles (ed.), *Handbook of Archaeoastronomy and Ethnoastronomy*, New York, 373-389.
- Ruggles C.L.N. 1999, *Astronomy in Prehistoric Britain and Ireland*, New Haven.
- Pasztor E., Barna J.P. 2015, *Neolithic Longhouses and Bronze Age Houses in Central Europe*, in C.L.N. Ruggles (ed.), *Handbook of Archaeoastronomy and Ethnoastronomy*, New York, 1307-1316.
- Patat F., Corazza S. 2014, *Astronomical orientation analysis of three proto-historical sites in Friuli, Italy*, arXiv:1409.6982 (preprint; the file circulates in the Astronomische Nachrichten template but still carries the template's placeholder volume and page numbers, so the preprint is what is cited here). This is the methodological model ArchaeoSun 1.6.0 follows: they tabulate azimuths **corrected for refraction and horizon altitude**, give the horizon altitude alongside every azimuth, report Sun centre, lower limb and upper limb as three separate tables, and quote a standard deviation on each value - and they note that a horizon-corrected treatment "is often neglected in orientation analyses published in the literature".
- Antonello E., Polcaro V.F., Tunzi A.M., Lo Zupone M. 2013, *Prehistoric sanctuaries in Daunia*, arXiv:1306.5893.
- Silva F., Pimenta F., Tirapicos L. 2021, *Symbolism and Archaeoastronomy in Prehistory*, in N. Gontier, A. Lock, C. Sinha (eds.), *The Oxford Handbook of Human Symbolic Evolution*, Oxford (DOI 10.1093/oxfordhb/9780198813781.013.23).
- Vodolazhskaya L.N. 2022, *Inverted analemmatic sundial of the Bronze Age*.

## License

GPL-3.0 (required for Blender add-ons). See `LICENSE`.

## Citing

If you use ArchaeoSun in academic work, please cite it (see `CITATION.cff`) together with the underlying algorithm sources listed above.

## Acknowledgements

Developed with AI-assisted programming. The scientific design (algorithm selection, event-day methodology, validity envelope), the validation strategy and the testing on real archaeological case studies are the author's own work, carried out within a doctoral research project on the digital reconstruction of Bronze Age dwellings in southern Italy.

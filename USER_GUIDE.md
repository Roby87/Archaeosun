# ArchaeoSun - Official User Guide

**Version:** 1.6.0
**Compatibility:** Blender 4.x and 5.x (including Animation 2.0 slotted actions)

ArchaeoSun is a Blender add-on specifically designed for archaeoastronomy. It accurately positions the sun for ancient epochs (e.g., 1800 BC), overcoming the limitations of the official 'Sun Position' add-on which only supports AD years (no BC dates).

---

## 1. Installation

1. Open Blender.
2. Go to **Edit > Preferences > Add-ons**.
3. Click the downward arrow in the top right corner and choose **Install from Disk**.
4. Select the `archaeosun.py` file and confirm.
5. Check the box next to **Lighting: ArchaeoSun** to enable it.
6. Close the preferences window. In the 3D Viewport, press the **N** key to open the sidebar. You will find the **ArchaeoSun** tab there.

---

## 2. Usage in Five Steps

**First: Choose the Sun lamp.**
At the top of the panel, use the **Sun lamp** field (or the eyedropper tool) to select the lamp you want to control. If left empty, the add-on will use the first Sun lamp in the scene or create a new one named *ArchaeoSun*. 
*Pro-tip:* You can create multiple sun lamps (e.g., `Sun_Summer`, `Sun_Winter`), select them one by one in the panel, and animate them separately to compare different days.

**Second: Set the Year and Era.**
Enter the year (e.g., `1800`) and select the era (`BC` or `AD`). The add-on automatically handles the conversion to the astronomical numbering convention (e.g., 1800 BC = astronomical year -1799).

**Third: Select the Day.**
Choose one of the four available astronomical events (Equinoxes or Solstices) from the **Day** dropdown menu. These days are calculated based on exact solar longitude rather than calendar dates, eliminating the ambiguities of ancient proleptic calendars.

**Fourth: Set Location and Time.**
- **Latitude:** Enter your site's decimal latitude (North is positive).
- **Solar Hour:** Use the slider to set the local apparent solar time (12.00 = sun exactly due south).
- **North offset:** Adjust the rotation of true North relative to the scene's +Y axis.
*Note:* **Live update** is on by default, moving the sun in real-time as you drag the time slider or change coordinates.

**Fifth: Update Sun.**
Click the **Update Sun** button. The lamp will rotate to the exact position. The summary box above the button will display the calculated azimuth, elevation, epoch obliquity, sunrise, and sunset times. *Note: This button only positions the sun; it does not create animation keyframes.*

---

## 3. Animating the Day (Timelapse)

### First: two ways to drive time, and you have to pick one

This is the single thing most worth understanding about the add-on, because the two modes are mutually exclusive on any given lamp and swapping between them without realising is the easiest way to get confused.

**Mode A - manual.** You do not animate. Time is whatever the **Solar hour** field says, the lamp follows it immediately (*Live update* is on by default), and you read the hour off the panel. This is the mode for studying a site: checking an alignment, reading the indicated declination, finding the moment the sun clears a ridge, exporting a CSV.

**Mode B - animated.** You press **Animate the Day**. From that moment the lamp carries keyframes, and **the timeline owns it**: the current frame decides where the sun is. The Solar hour field still updates every number in the panel, but it no longer moves the lamp - it cannot, because the animated pose is re-applied at every frame evaluation. You scrub the timeline instead, and you read the hour off the **3D solar clock** in the scene rather than off the panel. This is the mode for producing a video.

The panel tells you which mode you are in. In mode B it shows, permanently and in red:

```
Lamp animated: timeline drives it (frame 412)
```

That message is not an error. It is the add-on saying "the Solar hour field is no longer the steering wheel".

**To go from B back to A**, remove the lamp's keyframes: select the lamp, open a **Dope Sheet**, press `A` to select everything, then `X` → *Delete Keyframes*. There are keys on two channels - the object's rotation and the light's energy - and the Dope Sheet shows both. If you no longer want the animation at all, deleting the lamp and pressing **Update Sun** gives you a clean one faster.

**A third option**, if you want both: keep **two Sun lamps**. Animate one for the video, leave the other free for measuring, and switch between them with the **Sun lamp** picker at the top of the panel. They are independent, and each can sit on a different day - which is also how you compare a solstice with an equinox side by side.

### Creating the animation

To create a full sunrise-to-sunset animation:
1. Set the **Animation step (min)**. A smaller value (e.g., 1 or 2 minutes) generates more keyframes for a smoother, highly accurate curve.
2. Set the **Video length (s)**. This spaces the generated keyframes so that the animation lasts as close to the requested number of seconds as the scene frame rate allows (rounding costs at most one frame). If the sampling step produces more samples than the requested length has frames, the requested length cannot be honoured: the animation comes out longer and the add-on says so in a warning. Either raise the video length or coarsen the animation step.
3. Enable **Create clock** if you want a 3D text object to appear in the scene, showing the live solar time and event name during the animation. You can choose between `24 h` and `AM/PM` in the **Time format** dropdown.
4. Click **Animate the Day**. 

*Warning:* Generating a new animation will overwrite any existing ArchaeoSun keyframes on that specific lamp.

---

## 4. Aligning Your Model with Reality (read this first!)

Most models are built from an excavation plan or architectural drawing whose "up" direction is NOT true north. The rule is simple and absolute: **never rotate the building or the excavation data - rotate the sky instead**, by setting the **North offset**. Your model stays untouched and aligned with the documented excavation grid; the sun and the compass rotate around it.

**What the North offset is.** The clockwise angle (seen from above) from the scene +Y axis to the direction of TRUE north.

**How to compute it exactly.** Pick any feature of your model whose true azimuth you know from the plan (a wall, the main axis of the building, the grid of the excavation). Then:

> North offset = (scene bearing of that feature, clockwise from +Y) - (its true azimuth)

normalized to -180/+180. The most common case is also the simplest: if you built that feature along the scene +Y axis (scene bearing = 0), the formula reduces to **offset = 360 - true azimuth**. Worked example: a hut axis with a true azimuth of 294 degrees, modelled along +Y, gives offset = 360 - 294 = 66.

**The practical shortcut (recommended): two-click calibration.** Import your plan into the scene as a reference image (Add > Image > Reference). Click **Calibrate North**: a red arrow appears at the anchor point. From top view (Numpad 7), rotate it (press R, then Z, or use the rotate gizmo) until it lies exactly along the north arrow printed on the plan - zoom in for sub-degree precision. Click the button again (now labelled **Confirm North**): the offset is computed, filled in, and the arrow is removed. Then verify with the compass as below. No formulas, no manual objects.

*Alternative:* align any object's +Y with the plan's north and click the small arrow button next to the North offset field: same computation from that object.

**How to measure a scene bearing** if the feature is not along +Y: from top view (Numpad 7), add an Empty of type Plain Axes at the feature, rotate it around Z until its +Y arrow lies along the feature, and read the Z rotation R in the N panel: the scene bearing is -R (Blender's Z rotation is counterclockwise-positive).

**Verification (always do it).** Create the compass: its N must point in the same scene direction as the north arrow of your plan. If they coincide, model, sun and compass are consistent; if not, fix the offset - never the building. The compass can also be used the other way around, as a visual calibration: adjust the offset and regenerate until N matches the plan arrow (good to a degree or two; the formula above is exact).

## 5. The Orientation Compass

Click **Create Compass** to generate a flat orientation rose (radius set by **Compass radius**) at the anchor point described at the end of this section: the X/Y of the selected Sun lamp, with the height taken from the 3D cursor. It shows: the cardinal directions of TRUE geographic north (rotated consistently with your North offset); tick marks every 15 degrees; and colored rays with numeric labels marking the sunrise and sunset azimuths of the chosen epoch at the winter solstice (blue), equinoxes (green) and summer solstice (orange), computed for your latitude with the contact convention you selected. **If a Horizon CSV is loaded and 'Rise/set on local horizon' is on, these azimuths are solved against your site's own skyline**, and the ideal level-horizon rays are drawn faint and shorter alongside them: the gap between the two is what the terrain does to the event, and at a site with a 3.4-degree western horizon it reaches 3.5 degrees on the solstitial sunset. The solid rays are the ones to quote. Between the blue and the orange rays lies the range of directions in which the sun can rise or set at your site in that epoch - but treat this as a first screening, not as proof: an axis pointing there still has to be shown to be intentional (see Ruggles 2015 on data selection), and the declination readout in section 6 is what makes the case comparable with other sites. Re-click the button after changing year, latitude or north offset to regenerate it: the compass is a snapshot and does NOT follow the panel automatically. You do not have to remember this: the panel shows a red 'Compass outdated' warning whenever the compass in the scene was generated with different settings, and confirming a new north via 'Calibrate North' regenerates it for you. 'Update Sun' and 'Animate the Day' always use the CURRENT panel values, so after changing the north offset simply re-run them. You can MOVE the compass root freely (everything follows rigidly), but do not ROTATE it: its orientation encodes true north; to reorient, change the North offset and regenerate. The clock and the compass spawn at the X/Y of the selected Sun lamp (so they appear where you are working) with the height taken from the 3D cursor, which acts as the ground reference; if no Sun lamp exists yet, they spawn at the 3D cursor. A newly created Sun lamp spawns above the 3D cursor. Everything is linked to the active collection, so the add-on behaves correctly in complex scenes built far from the world origin (the Sun lamp itself is directional: its position never affects the lighting). Note: the compass is geographic by design; a "magnetic north" for remote epochs is not shown because palaeomagnetic declination cannot be reconstructed with useful accuracy.

## 6. Exporting Data and Local Horizon

Click **Export CSV** to save a complete timetable of the day (azimuth and elevation for every step) in the same folder as your `.blend` file. 

**Local Horizon (strongly recommended, not really optional):**
In the **Horizon CSV** field, load a file with your site's topographical horizon profile (`azimuth;altitude`, extracted from a DEM).

> **Which north are those azimuths measured from?** True north, always - the profile goes in exactly as your GIS produced it, and **must not be rotated by the North offset**. It is worth being clear about why, because the instinct to rotate it is a reasonable one. ArchaeoSun keeps two frames apart. Everything astronomical - the sun's azimuth, the horizon profile, the compass labels, the `Structure azimuth` field - lives in the TRUE frame, measured from geographic north. Your model lives in the SCENE frame, aligned to the excavation grid or the drawing it was built from. The North offset is the single bridge between them, and it is crossed once, at the very end, only to point the lamp and to lay the compass mesh down in your scene. Rotate the profile as well and you cross that bridge twice: the horizon would end up displaced by the offset, and every azimuth, sunrise time and declination that depends on it would be wrong - by degrees, silently, with no error message. The rule that section 4 states for the building holds here too: rotate nothing, set the offset. Once loaded it does three things: it tells you when the sun is above the astronomical horizon but hidden behind your local relief; it fills the `visible` column of the exported CSV; and - this is the part that matters scientifically - **it is used to compute sunrise, sunset and the compass azimuths**, through the **Rise/set on local horizon** switch, which is on by default.

Leave that switch off only if you deliberately want the pre-1.6.0 numbers, for instance to reproduce an earlier analysis. There is no third option that is scientifically defensible: an azimuth quoted on a level horizon at a site that does not have one is simply the wrong number, by roughly one degree per degree of horizon altitude.

### Is the sun actually visible? (the readout to watch)

**The lamp keeps lighting your scene after the sun has gone behind the terrain.** That is deliberate - the animation spans the whole astronomical day - but it is also the easiest way to publish a wrong image. A render can show a sunlit facade at a moment when, at the real site, the sun had set behind a ridge twenty minutes earlier, and nothing in the viewport says so.

The panel does. With a profile loaded, the info box carries a standing line:

```
Local horizon: 3.3 deg  ->  below
```

The number is how high your skyline stands in the direction the sun currently occupies; `above` / `below` compares it with the sun's apparent elevation. Drag the hour slider and it follows. It appears whether or not **Rise/set on local horizon** is enabled, because it answers a different question - not *when does the day end* but *can this sun be seen from here, right now*.

Before 1.6.0 this verdict existed only as a brief `INFO` message from **Update Sun** that disappeared from the status bar after a second, and never appeared at all if you were working the way most people do, by dragging the slider. **If you made renders or stills with 1.5.x at a site whose horizon is not flat, check them against this readout.**

At the case study (Posta Rivolta, latitude 41.3546, summer solstice 1800 BC, real DEM profile peaking at 3.44 degrees) the astronomical sunset is 19:38 at azimuth 303.62, but the sun is already gone behind the ridge at **19:14, azimuth 299.78** - 23 minutes and 3.8 degrees earlier. Three places carry this same fact, for three different jobs: this readout for the current instant, the `visible_above_local_horizon` column of the exported CSV for the whole day at once, and the faint-versus-solid rays of the compass for the rise/set azimuths.

The file is validated on load. Non-finite values are discarded, altitudes beyond +/-45 degrees are flagged as probably swapped columns, lines using the comma both as separator and as decimal mark are flagged as ambiguous, and where a file repeats an azimuth the highest altitude wins, because a horizon profile is a skyline. Warnings appear in the Info log when you press Update Sun, Create Compass or Export CSV.

**Rise/set contact.** Choose which part of the solar disc defines the event: **Upper limb** (first gleam at rise, last gleam at set - the classic convention, and the default), **Centre**, or **Full disc**. The three differ by about 0.3 degrees of azimuth at mid-latitudes. There is no universally right answer; there is only the obligation to say which one you used.

Whichever you pick, the refraction is computed at the altitude the event actually occurs at, not held at its horizon value. This matters more than it sounds: refraction is 37.7 arcminutes at the horizon but only 13.9 over a skyline 3.4 degrees high, and treating it as constant would have given such a site nearly 0.4 degrees of spurious azimuth - as much as the horizon correction itself. One consequence worth knowing: on a level horizon ArchaeoSun puts the Sun's centre at -0.895 degrees for the upper limb, not at the textbook -0.833. The textbook figure bakes in 34 arcminutes of refraction from the standard tables; ArchaeoSun uses Saemundsson everywhere, which gives about 37.7 there. The 0.06-degree difference is deliberate: one refraction model throughout is worth more than agreement with a shorthand, and it is a tenth of the physical variability of refraction at the horizon anyway.

## 6b. Indicated Declination (the number to publish)

Azimuth alone does not travel: the same azimuth means different things at different latitudes and on different horizons. What travels is the **declination** the alignment indicates, and stating it is what best practice requires (Ruggles 2015, *Best Practice for Evaluating the Astronomical Significance of Archaeological Sites*, p. 375: *"best practice demands that the (true) azimuth, horizon altitude, and indicated declination be stated clearly to an appropriate level of precision"*).

Type the true azimuth of your wall, doorway or building axis into **Structure azimuth**. The panel reports:

- the **horizon altitude** at that azimuth, read from your profile (or 0 if none is loaded, and it says so);
- the **indicated declination**, from `sin(dec) = sin(alt) sin(lat) + cos(alt) cos(lat) cos(az)`;
- the **nearest solar target** of your epoch (summer solstice, equinox, winter solstice) and the gap, with a check mark when it is within one degree.

Worked example, Bronze Age site at latitude 41.35, 1800 BC (obliquity 23.90): a wall on true azimuth 122.0 over a horizon 0.19 degrees high indicates declination -23.90 - the winter solstice sunrise, to the hundredth of a degree. Read on a level horizon the same wall would give -24.04, off target by 0.14 degrees. Conversely azimuth 303.5, which the pre-1.6.0 compass drew as the summer-solstice sunset, indicates +26.3 over the real 3.37-degree western horizon: nowhere near the solstice.

**A warning about that check mark.** It compares numbers, nothing more. A match within a degree is a necessary condition, never a sufficient one: the gap has to be weighed against the accuracy of your survey, the resolution of your DEM and the 0.2-0.5 degree spread of horizon refraction, and the alignment then has to be argued archaeologically - fair data selection, cultural plausibility, the whole apparatus Ruggles sets out. ArchaeoSun gives you a defensible number, not a conclusion.

---

## 7. Scientific Basis & Domain of Validity

**Domain of Validity:**
ArchaeoSun is strictly constrained to the mathematical limits of its core algorithms.
- **Declared validity of the underlying obliquity series:** 2000 BC to 6000 AD, the range stated for the SPA algorithm that adopts the same Laskar (1986) series (Reda & Andreas 2004). ArchaeoSun itself is a two-body model and **has not been independently validated against numerical ephemerides over that whole interval**: what the shipped test battery verifies is listed in the README under *Validation*.
- **Mathematical Limit:** The UI is capped at 8000 BC / 8000 AD. The Laskar (1986) polynomial series for the obliquity of the ecliptic degrades outside the ±10,000 years range from J2000. For extreme epochs beyond these limits, cross-verification with numerical ephemerides (Skyfield/DE441) or Stellarium is strongly advised.

**Core Algorithms:**
- **Solar Position:** Computed using a two-body Keplerian model with epoch-dependent orbital elements (variable eccentricity and longitude of perihelion) as described by **Meeus (1998)**. The equation of the center is expanded up to the fifth order in eccentricity.
- **Obliquity:** Calculated using the polynomial expressions provided by **Laskar (1986)**, the same analytical model adopted by the highly accurate SPA algorithm (**Reda & Andreas, 2004**).
- **Time:** All calculations use *Local Apparent Solar Time*, rendering the uncertainties of historical Delta T ($\Delta T$) irrelevant.
- **Refraction:** Atmospheric refraction is applied with the **Saemundsson (1986)** formula, the correct one for converting TRUE to apparent altitude (Bennett's classic formula expects the apparent altitude as input); sunrise/sunset solve for the altitude at which the chosen part of the disc meets the horizon, with the refraction evaluated at that altitude rather than assumed to be its horizon value (on a level horizon and the upper limb this gives -0.895 degrees, where the textbook shorthand is -0.833; see section 6). Below -1 degree of true elevation (the formula's validity floor) the horizon refraction is faded linearly to zero at -5 degrees, keeping the exported apparent-elevation curve continuous; sub-horizon values are indicative only. *Caveat:* As noted in archaeoastronomical literature (Schaefer & Liller 1990; Sampson et al. 2003), observations near the horizon are subject to highly variable local climatic conditions, introducing an unavoidable physical uncertainty of ~0.17 to 0.5 degrees that pure mathematics cannot resolve.
- **Simplifications:** The solar ecliptic latitude is assumed to be zero (maximum error ~1.2 arcseconds, or <0.0004 degrees). The solar longitude is held at its exact event value for the whole sample day, so the declination is constant from sunrise to sunset: exact to ~0.001 degrees at the solstices, worth up to ~0.3 degrees on the equinox sunrise/sunset azimuths at mid-latitudes.

*Validation:* The computational core provides an accuracy on event days of a few hundredths of a degree at the solstices, and up to ~0.3 degrees on equinox rise/set azimuths (from the fixed-declination simplification above) - in both cases well within the standard 1-2 degrees of uncertainty typical of archaeological structural alignments, and below the irreducible ~0.2-0.5 degree variability of refraction at the horizon.

### Bibliography
- **Saemundsson, T. (1986).** *Astronomical Refraction.* Sky and Telescope, 72, 70.
- **Laskar, J. (1986).** *Secular terms of classical planetary theories using the results of general theory.* Astronomy and Astrophysics, 157, 59-70.
- **Meeus, J. (1998).** *Astronomical Algorithms (2nd ed.).* Willmann-Bell.
- **Reda, I., & Andreas, A. (2004).** *Solar position algorithm for solar radiation applications.* Solar Energy, 76(5), 577-589.
- **Schaefer, B.E., & Liller, W. (1990).** *Refraction near the horizon.* Publications of the Astronomical Society of the Pacific, 102, 796-805.
- **Sampson, R.D., Lozowski, E.P., Peterson, A.E., & Hube, D.P. (2003).** *Variability in the Astronomical Refraction of the Rising and Setting Sun.* Publications of the Astronomical Society of the Pacific, 115(812), 1256-1261.
- **Ruggles, C.L.N. (2015).** *Best Practice for Evaluating the Astronomical Significance of Archaeological Sites.* In C.L.N. Ruggles (ed.), *Handbook of Archaeoastronomy and Ethnoastronomy*, Springer, New York, 373-389.

---

## 8. FAQ

**I work at tropical latitudes and the sun seems to swing quickly around noon. Is that a bug?**
No: it is real astronomy. When the site latitude equals the solar declination (e.g. the equator at the equinoxes, or latitude ~23.9 at the solstices for remote epochs), the sun passes through the zenith and its azimuth genuinely flips by 180 degrees within minutes, with shadows sweeping around while the light is nearly vertical. The animation reproduces this physical behaviour.

**I work in the southern hemisphere. Are the event names correct for me?**
The events are defined by true solar longitude, which is hemisphere-independent, but their season names follow the northern convention: at southern latitudes the "Winter solstice" (longitude 270) is your LONGEST day and the "Summer solstice" (longitude 90) your shortest. The computed azimuths, day lengths and the compass are always correct for your latitude; also note that at southern latitudes the midday sun stands due north (azimuth 0).

**My scene is still lit, but the panel says the sun is below the local horizon. Which one do I believe?**
The panel. The lamp deliberately keeps shining for the whole astronomical day, because turning it off would also kill the ambient light of dusk; what it cannot do is know that a ridge is in the way. When the info box reads `Local horizon: 3.3 deg -> below`, the sun is behind your terrain and the light in that render did not exist at the real site. See section 6.

**I turned off `Atmospheric refraction` but sunrise and sunset did not move. Why?**
That checkbox governs the elevation shown in the panel and written to the CSV, nothing else. Sunrise, sunset and the compass azimuths always solve on the refracted depression (-0.895 degrees for the upper limb on a level horizon), because a rise/set time without refraction is not a quantity anyone wants. Treat it as a display and export option, not a global physics switch.

**Do I need to select the sun lamp in the 3D viewport before clicking buttons?**
No. The add-on only looks at the "Sun lamp" field in its panel.

**Does the sun move automatically if I change the year or the day?**
Yes, since 1.6.0: **Live update** is on by default and now covers every field that changes where the sun is - hour, year, era, day, latitude, north offset, refraction and the lamp picker. Before, only the hour slider did this, so changing the year moved the numbers while the lamp kept pointing at the previous epoch.

Two cases where the lamp deliberately stays put, both of which the panel now states in red rather than leaving you to notice:

- **`Lamp animated: timeline drives it`** - the lamp has keyframes from *Animate the Day*, so the animated pose wins on every frame evaluation and aiming it from here would be undone immediately. Scrub the timeline instead, or delete the lamp's keyframes (select it, open a Dope Sheet, `A` then `X`; there are keys on both the rotation and the light energy).
- **`Lamp not updated: click Update Sun`** - you turned Live update off, or the lamp was moved by hand. The warning stays on screen until the two agree again.

If you keep Live update off on a heavy scene, that second warning is your safety net: the panel will not let the readout and the scene disagree in silence.

**Can I set a specific calendar date, like July 15th?**
Not in this version. Calendar dates in remote epochs are heavily distorted by calendar drifts. Using the four astronomical events (Equinoxes and Solstices) provides a robust, unambiguous methodological standard.

**Does it work for any archaeological site?**
Yes, but latitude and north offset are not enough. Set them, and then **load the horizon profile of your site** (section 6): rise and set azimuths depend on how high the terrain stands in the direction you are looking, and ignoring that costs roughly one degree of azimuth per degree of horizon altitude - more than the tolerance usually quoted for excavated orientations. A level horizon is an assumption, and on most sites it is a wrong one. Note that longitude is never asked for: hours are local apparent solar time, so it does not enter the computation.

**I upgraded from 1.5.x and my compass azimuths changed. Is that a bug?**
No, it is the fix. If a horizon profile is loaded, 1.6.0 solves sunrise and sunset against your skyline instead of an ideal level horizon; the faint rays on the compass are the old values, kept for comparison. Analyses run with 1.5.x on sites with a non-flat horizon should be recomputed. If you need the old numbers exactly - to reproduce a published figure, say - switch off **Rise/set on local horizon** and they come back bit for bit.

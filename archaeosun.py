# -*- coding: utf-8 -*-
# ============================================================
#  ArchaeoSun - Sun positioning in Blender for ancient epochs (BC/AD)
#  Author: Roberto Malinconico
#  License: GPL-3.0 (as required for Blender add-ons)
#
#  SCIENTIFIC BASIS
#  - Solar position from a two-body Kepler model with secular
#    orbital elements (epoch-dependent eccentricity and longitude
#    of the Sun's apparent perigee, i.e. Earth's perihelion + 180;
#    Meeus 1998, chs. 25 and 31). The Kepler subsystem locates the
#    event days within the anomalistic year: on those days the
#    declination depends, by construction, only on the obliquity.
#    NOTE, so that no reader over-reads it: because
#    day_fraction_of_event() inverts exactly what sun_lambda_at()
#    recomputes, the true solar longitude on the four exposed days is
#    always exactly 0/90/180/270. The Kepler code therefore does NOT
#    influence any number this add-on shows: tripling the
#    eccentricity, shifting the perigee by 137 degrees or setting the
#    orbit perfectly circular all leave the exposed azimuth and
#    elevation unchanged to 5e-10 degrees. It is kept because it is
#    correct, because it guards the perigee phase through the
#    season-length test, and because it is the infrastructure any
#    future arbitrary-date feature would need.
#  - Obliquity of the ecliptic from the Laskar (1986) series,
#    valid within +/-10,000 years of J2000 (the same series
#    adopted by the SPA algorithm: Reda, Andreas 2004).
#  - Days are defined by astronomical events (equinoxes and
#    solstices computed on the true solar longitude), not by
#    calendar dates: this removes the ambiguities of the proleptic
#    calendar and of Delta T for remote epochs.
#  - Hours are in local apparent solar time (noon = sun due
#    south), via the hour angle: this too makes Delta T
#    irrelevant.
#  - Optional atmospheric refraction (Saemundsson 1986, the
#    true-to-apparent formula; cf. Meeus 1998, ch. 16).
#  Expected accuracy on event days: a few hundredths of a degree
#  at the solstices, up to ~0.3 degrees on equinox rise/set azimuths
#  (declared simplification: the declination is held constant within
#  each sample day) - in both cases well beyond archaeological needs
#  (typical uncertainty of excavated orientations: 1-2 degrees).
# ============================================================

bl_info = {
    "name": "ArchaeoSun (sun for ancient epochs BC/AD)",
    "author": "Roberto Malinconico",
    "version": (1, 6, 0),
    "blender": (4, 0, 0),
    "location": "3D Viewport > N panel > ArchaeoSun",
    "description": "Sun positioning for ancient epochs (e.g. 1800 BC): astronomical equinoxes/solstices, epoch obliquity, local solar time, day animation, CSV export",
    "category": "Lighting",
}

import bpy, math, mathutils, os

# ---------------- NUCLEO ASTRONOMICO ------------------------

def julian_centuries_from_year(year_astronomical):
    """Julian centuries from J2000 at the start of the given astronomical year.
    Astronomical year numbering: 1800 BC = -1799."""
    return (365.25 * (year_astronomical - 2000)) / 36525.0

def obliquity_laskar(T):
    """Mean obliquity of the ecliptic (degrees). Laskar 1986, U = T/100."""
    U = T / 100.0
    sec = (-4680.93 * U - 1.55 * U**2 + 1999.25 * U**3 - 51.38 * U**4
           - 249.67 * U**5 - 39.05 * U**6 + 7.12 * U**7 + 27.87 * U**8
           + 5.79 * U**9 + 2.45 * U**10)
    return 23.0 + 26.0/60.0 + (21.448 + sec) / 3600.0

def orbital_elements(T):
    """Eccentricity and longitude of the SUN'S apparent perigee (degrees)
    at epoch T. The perigee is the Earth's perihelion + 180 (Meeus 1998:
    L0 - M = 282.93735 at J2000, eq. 25.2/25.3). Using the bare Earth
    perihelion (102.93735) here would rotate the seasons by half a cycle:
    on the four event days the error cancels by construction, but any
    intermediate day would be off by up to ~7 degrees of solar longitude.
    Phase fixed in 1.5.2; event-day output unchanged
    (verified bit-identical to machine precision)."""
    e = 0.016708634 - 0.000042037 * T - 0.0000001267 * T**2
    varpi = (282.93735 + 1.71946 * T + 0.00046 * T**2) % 360.0
    return e, varpi

def true_lon_from_mean_anomaly(M_deg, e):
    """Equation of center, full expansion to e^5 (Meeus 1998).
    Returns nu - M in degrees. Note: the solar ecliptic latitude
    (beta, at most ~1.2 arcseconds due to planetary perturbations)
    is taken as zero: a declared assumption, irrelevant at
    archaeological scales (< 0.0004 degrees)."""
    M = math.radians(M_deg)
    C = ((2*e - e**3/4 + 5*e**5/96) * math.sin(M)
         + (5*e**2/4 - 11*e**4/24) * math.sin(2*M)
         + (13*e**3/12 - 43*e**5/64) * math.sin(3*M)
         + (103*e**4/96) * math.sin(4*M)
         + (1097*e**5/960) * math.sin(5*M))
    return math.degrees(C)

def day_fraction_of_event(event_lon_deg, T):
    """Year fraction (0-1 from the spring equinox) at which the TRUE solar
    longitude reaches the requested value, solved by iterating Kepler.
    Declared simplification: the orbital elements are held constant over
    the single year (perihelion advances ~0.017 deg/yr; error ~1e-4 deg)."""
    e, varpi = orbital_elements(T)
    # find the mean anomaly M such that lambda_true = M + varpi + C(M) = target
    target = event_lon_deg % 360.0
    M = (target - varpi) % 360.0  # starting guess: mean longitude
    for _ in range(10):
        lam = (M + varpi + true_lon_from_mean_anomaly(M, e)) % 360.0
        diff = ((target - lam + 180) % 360) - 180
        M = (M + diff) % 360.0
    # year fraction from the M of the spring equinox
    M_eq = M  # M of the requested event
    # repeat for the spring equinox (lambda = 0)
    M0 = (0.0 - varpi) % 360.0
    for _ in range(10):
        lam = (M0 + varpi + true_lon_from_mean_anomaly(M0, e)) % 360.0
        diff = ((0.0 - lam + 180) % 360) - 180
        M0 = (M0 + diff) % 360.0
    return ((M_eq - M0) % 360.0) / 360.0

def sun_lambda_at(day_frac_from_spring_eq, T):
    """True solar longitude (degrees) at the given year fraction
    (0 = spring equinox)."""
    e, varpi = orbital_elements(T)
    M0 = (0.0 - varpi) % 360.0
    for _ in range(10):
        lam = (M0 + varpi + true_lon_from_mean_anomaly(M0, e)) % 360.0
        diff = ((0.0 - lam + 180) % 360) - 180
        M0 = (M0 + diff) % 360.0
    M = (M0 + 360.0 * day_frac_from_spring_eq) % 360.0
    return (M + varpi + true_lon_from_mean_anomaly(M, e)) % 360.0

def refraction_saemundsson(h_true):
    """Atmospheric refraction (degrees) for a TRUE altitude in degrees.
    Saemundsson (1986) as given in Meeus ch. 16 - the true-to-apparent form;
    Bennett's classic formula expects the apparent altitude and would
    overestimate here. Below the -1 degree validity floor the horizon value
    (38.79') is faded linearly to zero at -5 degrees, which keeps the apparent
    altitude continuous and monotonic instead of jumping by ~0.65 degrees.
    Single source of truth: solar_position() and the rise/set solver both
    call this, so the add-on cannot end up with two refraction models."""
    if h_true > -1.0:
        return (1.02 / math.tan(math.radians(h_true + 10.3 / (h_true + 5.11)))) / 60.0
    if h_true > -5.0:
        return (38.79 / 60.0) * (h_true + 5.0) / 4.0
    return 0.0

def true_altitude_from_apparent(h_app):
    """Inverse of refraction_saemundsson(): the true altitude whose apparent
    value is h_app. Fixed point; converges to machine precision in a few
    iterations because the refraction varies far more slowly than the
    altitude itself."""
    h = h_app
    for _ in range(60):
        h_new = h_app - refraction_saemundsson(h)
        if abs(h_new - h) < 1e-12:
            return h_new
        h = h_new
    return h

def solar_declination(day_frac, T):
    """Solar declination (radians) on the sample day. On the four exposed
    days lambda is exactly 0/90/180/270, so this reduces to 0 or +/-eps."""
    lam = math.radians(sun_lambda_at(day_frac, T))
    eps = math.radians(obliquity_laskar(T))
    return math.asin(math.sin(eps) * math.sin(lam))

def azimuth_from_dec(lat_deg, delta, hour_solar):
    """Azimuth (degrees from north, clockwise) of a body of declination
    `delta` (radians) at the given local apparent solar hour. Undefined at
    the zenith and the nadir, where it returns 180: the add-on clamps the
    lamp below 89.9 degrees, and the CSV row is flagged in the docs."""
    phi = math.radians(lat_deg)
    H = math.radians((hour_solar - 12.0) * 15.0)
    az = math.degrees(math.atan2(
        math.sin(H),
        math.cos(H) * math.sin(phi) - math.tan(delta) * math.cos(phi)))
    return (az + 180.0) % 360.0

def declination_from_azimuth(lat_deg, az_deg, alt_deg=0.0):
    """Declination indicated by a structural azimuth, given the altitude of
    the horizon at that azimuth:

        sin(dec) = sin(alt) sin(lat) + cos(alt) cos(lat) cos(az)

    This is the inverse of what the compass draws, and the quantity that
    archaeoastronomical best practice requires to be stated alongside azimuth
    and horizon altitude (Ruggles 2015, Handbook of Archaeoastronomy and
    Ethnoastronomy, p. 375). It is what makes an orientation comparable
    across sites, latitudes and epochs, and what is compared with the
    canonical targets (0, +/-eps, and the lunar standstills, which this
    version does not compute).

    Geocentric and geometric: solar parallax (8.8 arcseconds) is ignored, and
    `alt_deg` is taken as given - pass the true altitude of the Sun's centre
    at the moment of interest, i.e. the horizon altitude plus the depression
    of the chosen contact convention, if you want to reproduce a rise or set
    azimuth exactly."""
    phi = math.radians(lat_deg)
    h = math.radians(alt_deg)
    A = math.radians(az_deg)
    s = math.sin(h) * math.sin(phi) + math.cos(h) * math.cos(phi) * math.cos(A)
    return math.degrees(math.asin(max(-1.0, min(1.0, s))))

def solar_position(lat_deg, day_frac, hour_solar, T, refraction=True):
    """Solar azimuth (from north, clockwise) and elevation (degrees).
    day_frac: year fraction from the spring equinox; local solar hour."""
    delta = solar_declination(day_frac, T)
    phi = math.radians(lat_deg)
    H = math.radians((hour_solar - 12.0) * 15.0)
    sin_el = (math.sin(phi) * math.sin(delta)
              + math.cos(phi) * math.cos(delta) * math.cos(H))
    el = math.degrees(math.asin(max(-1.0, min(1.0, sin_el))))
    az = azimuth_from_dec(lat_deg, delta, hour_solar)
    if refraction:
        el += refraction_saemundsson(el)
    return az, el

# Contact conventions, as an offset of the Sun's CENTRE from the horizon line
# in APPARENT altitude: pure geometry, one solar semidiameter, no refraction.
# Upper limb = first gleam at rise / last gleam at set; centre = the classic
# "sun on the horizon"; lower limb = the whole disc clear of it. Worth about
# 0.3 deg of azimuth at mid-latitudes, which is why it is exposed rather than
# hard-wired.
SEMIDIAMETER = 16.0 / 60.0
CONTACT_LIMB = {'UPPER': -SEMIDIAMETER, 'CENTRE': 0.0, 'LOWER': +SEMIDIAMETER}

def event_true_altitude(horizon_alt, contact='UPPER'):
    """True altitude of the Sun's CENTRE at the instant the chosen part of the
    disc meets a horizon standing `horizon_alt` APPARENT degrees high.

    Refraction is evaluated AT THAT ALTITUDE rather than assumed to be its
    horizon value. This matters: 34.4' at 0 degrees, but only 18.2' at 2 and
    13.2' at 3.4, so a site with an elevated skyline was being given up to
    0.35 degrees too much refraction - about 0.4 degrees of azimuth, which is
    the same order as the horizon correction itself and would have quietly
    eaten a good part of its benefit.

    On a level horizon and the upper limb this returns -0.894 rather than the
    textbook -0.833: the two differ because -0.833 bakes in 34' of refraction
    from the standard tables while ArchaeoSun uses Saemundsson throughout, and
    Saemundsson gives ~37' there. Using one refraction model everywhere is the
    deliberate choice - the discrepancy is 0.06 degrees, roughly a tenth of
    the physical variability of horizon refraction itself (Schaefer & Liller
    1990; Sampson et al. 2003), and having two models in one add-on is worse
    than the difference between them."""
    return true_altitude_from_apparent(horizon_alt + CONTACT_LIMB.get(contact, -SEMIDIAMETER))

def half_day_hours(lat_deg, delta, h_deg):
    """Half the time the Sun spends above true altitude h_deg, in hours.
    None = it never gets there (polar night); -1.0 = it never drops to it
    (polar day)."""
    phi = math.radians(lat_deg)
    cosH0 = ((math.sin(math.radians(h_deg)) - math.sin(phi) * math.sin(delta))
             / (math.cos(phi) * math.cos(delta)))
    if cosH0 > 1:  return None
    if cosH0 < -1: return -1.0
    return math.degrees(math.acos(cosH0)) / 15.0

def sunrise_sunset(lat_deg, day_frac, T, horizon=None, contact='UPPER'):
    """Solar time of sunrise and sunset.

    With `horizon=None` the Sun is set against an ideal, level horizon and the
    answer is exactly the one 1.5.x gave (upper limb, standard refraction).

    When a profile is supplied - the point list returned by load_horizon() -
    the instants are solved against the SITE's own skyline: the depression is
    taken at the azimuth where the Sun actually is, so the condition becomes
    h = horizon_at(azimuth) + depression, solved as a damped fixed point.
    This is what archaeoastronomical best practice requires (Ruggles 2015,
    p. 375: azimuth, horizon altitude and indicated declination). Ignoring it
    costs roughly one degree of azimuth per degree of horizon altitude: at a
    site with a 3.4 deg western skyline the solstitial sunset azimuth moves by
    about 3.5 deg, well past the 1-2 deg tolerance usually quoted for
    excavated orientations.

    Returns (None, None) for polar night and (0.0, 24.0) for polar day. If the
    profile makes the event disappear (a ridge so high the Sun never clears
    it) or the fixed point fails to settle - possible on a broken skyline with
    several crossings - the level-horizon answer is returned instead, so the
    caller always gets a usable day; use horizon_rise_set() when you need to
    know which of the two happened."""
    delta = solar_declination(day_frac, T)
    H0 = half_day_hours(lat_deg, delta, event_true_altitude(0.0, contact))
    if H0 is None:  return None, None      # polar night
    if H0 < 0:      return 0.0, 24.0       # polar day
    rise, sset = 12.0 - H0, 12.0 + H0
    if not horizon:
        return rise, sset
    return (_solve_on_horizon(lat_deg, delta, horizon, rise, True, contact)[0],
            _solve_on_horizon(lat_deg, delta, horizon, sset, False, contact)[0])

def _solve_on_horizon(lat_deg, delta, horizon, t0, rising, contact='UPPER',
                      tol=1e-7, itmax=100):
    """Damped fixed point on h = horizon_at(azimuth) + depression.
    Returns (solar_hour, converged). Falls back to t0 when the profile pushes
    the event out of the day. The 0.5 damping costs iterations but keeps
    jagged profiles - where the azimuth and the altitude chase each other -
    from oscillating between two ridges."""
    t = t0
    for _ in range(itmax):
        az = azimuth_from_dec(lat_deg, delta, t)
        H = half_day_hours(lat_deg, delta,
                           event_true_altitude(horizon_at(horizon, az), contact))
        if H is None or H < 0:
            return t0, False
        target = 12.0 - H if rising else 12.0 + H
        t_new = t + 0.5 * (target - t)
        if abs(t_new - t) < tol:
            return t_new, True
        t = t_new
    return t, False

def horizon_rise_set(lat_deg, day_frac, T, horizon, contact='UPPER'):
    """Same as sunrise_sunset() with a profile, but also reports whether each
    solution converged: (rise, sset, rise_ok, set_ok). Used by the operators
    to warn the user when a skyline is too broken to give a single answer."""
    delta = solar_declination(day_frac, T)
    H0 = half_day_hours(lat_deg, delta, event_true_altitude(0.0, contact))
    if H0 is None:  return None, None, True, True
    if H0 < 0:      return 0.0, 24.0, True, True
    r, r_ok = _solve_on_horizon(lat_deg, delta, horizon, 12.0 - H0, True, contact)
    s, s_ok = _solve_on_horizon(lat_deg, delta, horizon, 12.0 + H0, False, contact)
    return r, s, r_ok, s_ok

def plan_frames(rise, sset, step_min, duration_s, fps):
    """Sampling and frame-mapping plan for the day animation. Pure function
    (no bpy): returns (times, frames) of equal length n >= 2, with frames
    strictly increasing from 1, or (None, None) for a degenerate day.
    Two modes:
    - duration_s <= 0 (one frame per sample): uniform samples, the index is
      the time axis and the animation ends on the LAST SAMPLE, which can
      fall up to one step before the true sunset. Appending the sunset here
      would break the index<->time linearity that the linear clock relies
      on (two samples would round to the same frame and the monotonicity
      guard would shear the mapping).
    - duration_s > 0 (video length): the sunset is appended as the final
      sample and samples are mapped to round(fps*duration_s) frames by
      TIME, not by index: the appended interval is shorter than the step,
      and an index-proportional mapping would desynchronize a linear clock
      from the sun by up to a whole step mid-animation."""
    step = step_min / 60.0
    times = []
    t = rise
    while t <= sset + 1e-9:
        times.append(t)
        t += step
    one_frame_per_sample = duration_s <= 0
    if not one_frame_per_sample and times and times[-1] < sset - 1e-9:
        times.append(sset)
    n = len(times)
    if n < 2:
        return None, None
    if one_frame_per_sample:
        frames = list(range(1, n + 1))
    else:
        total = max(int(round(fps * duration_s)), n)
        span = sset - rise
        frames = [1 + int(round((ti - rise) / span * (total - 1))) for ti in times]
        for i in range(1, n):  # guarantee strictly increasing frames
            if frames[i] <= frames[i - 1]:
                frames[i] = frames[i - 1] + 1
        # The forward repair can push the last frame one past `total`, making
        # the clip a frame longer than asked for. Pull it back and propagate
        # backwards: with n <= total this always terminates without touching
        # frame 1 (frames[i] >= total - (n-1-i) >= i+1).
        if frames[-1] > total:
            frames[-1] = total
            for i in range(n - 2, 0, -1):
                if frames[i] >= frames[i + 1]:
                    frames[i] = frames[i + 1] - 1
    return times, frames

# ---------------- UTILITA' BLENDER --------------------------

# Season names follow the NORTHERN hemisphere convention (events are
# defined by true solar longitude, which is hemisphere-independent):
# in the southern hemisphere the 'winter solstice' (lon 270) is the
# longest day and the 'summer solstice' (lon 90) the shortest.
EVENTS = [
    ('SPRING', "Spring equinox", "True solar longitude 0 (northern-hemisphere season names)", 0.0),
    ('SUMMER', "Summer solstice", "True solar longitude 90: longest day in the north, shortest in the south", 90.0),
    ('AUTUMN', "Autumn equinox", "True solar longitude 180 (northern-hemisphere season names)", 180.0),
    ('WINTER', "Winter solstice", "True solar longitude 270: shortest day in the north, longest in the south", 270.0),
]

EVENT_LABEL = {'SPRING': "Spring equinox", 'SUMMER': "Summer solstice",
               'AUTUMN': "Autumn equinox", 'WINTER': "Winter solstice"}

def fmt_h(t, mode='H24'):
    """Decimal hour -> HH:MM string (or 12-hour AM/PM). Negative inputs are
    clamped to 0: they are unreachable through the UI (the hour slider starts
    at 0 and the clock handler clamps to the day), but the unclamped code
    emitted a malformed '00:-30' if they ever arrived."""
    t = max(0.0, t)
    hh = int(t); mm = int(round((t - hh) * 60))
    if mm == 60: hh += 1; mm = 0
    if mode == 'AMPM':
        h24 = hh % 24
        suffix = "AM" if h24 < 12 else "PM"
        h12 = h24 % 12 or 12
        return f"{h12}:{mm:02d} {suffix}"
    return f"{hh:02d}:{mm:02d}"

def get_day_frac(props, T):
    lon_map = {e[0]: e[3] for e in EVENTS}
    return day_fraction_of_event(lon_map[props.event], T)

def get_T(props):
    year = props.year if props.era == 'AD' else -(props.year - 1)  # 1800 a.C. -> -1799
    return julian_centuries_from_year(year)

def get_contact(props):
    """Contact convention key chosen in the panel."""
    return props.contact

def event_horizon(props, hz):
    """The profile to use for rise/set and compass azimuths: the loaded one
    when 'Rise/set on local horizon' is on, otherwise None. Passing None makes
    every downstream computation identical to 1.5.x, bit for bit - which is
    what the switch is for."""
    return hz if (hz and props.use_horizon_events) else None

def fcurve_collections(id_data):
    """F-curve collections of the datablock. Compatible with both the
    legacy API (Blender <= 4.4: action.fcurves) and the slotted actions
    of Blender 5.x (action.layers/strips/channelbag)."""
    ad = id_data.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return [act.fcurves]
    slot = getattr(ad, "action_slot", None)
    if slot is None:
        return []
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            if getattr(strip, "type", 'KEYFRAME') != 'KEYFRAME':
                continue
            cb = strip.channelbag(slot)
            if cb:
                out.append(cb.fcurves)
    return out

def remove_fcurves(id_data, data_path):
    """Removes the F-curves with the given data_path (version-safe)."""
    for coll in fcurve_collections(id_data):
        for fc in [f for f in coll if f.data_path == data_path]:
            coll.remove(fc)

def set_linear_interpolation(id_data, data_path):
    """Sets LINEAR interpolation on the keyframes of the given channel:
    constant angular speed of the sun between samples (no Bezier easing)."""
    for coll in fcurve_collections(id_data):
        for fc in coll:
            if fc.data_path == data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
                fc.update()

def link_to_active(obj):
    """Links the object to the active collection (falls back to the scene
    root collection): keeps complex scenes organised."""
    coll = getattr(bpy.context, "collection", None) or bpy.context.scene.collection
    coll.objects.link(obj)

def cursor_loc():
    """3D-cursor location: new objects spawn there (Blender convention),
    so everything works in scenes built far from the world origin."""
    return bpy.context.scene.cursor.location.copy()

def anchor_loc(props):
    """Spawn anchor for clock and compass: X/Y from the selected (or first)
    Sun lamp, so they appear where the user is working; Z from the 3D
    cursor, which stays the ground reference. Falls back entirely to the
    cursor when no Sun lamp exists yet."""
    sun = props.sun_object
    if not (sun and sun.name in bpy.context.scene.objects
            and sun.type == 'LIGHT' and sun.data.type == 'SUN'):
        sun = next((o for o in bpy.context.scene.objects
                    if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
    c = cursor_loc()
    if sun is None:
        return c
    return mathutils.Vector((sun.location.x, sun.location.y, c.z))

def find_or_create_sun():
    # search the CURRENT SCENE, not bpy.data: a Sun living in another scene
    # (or unlinked) must not be driven invisibly; this also keeps the button
    # and the live-update slider consistent (both resolve the same lamp).
    sun = next((o for o in bpy.context.scene.objects
                if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
    if sun is None:
        data = bpy.data.lights.new("ArchaeoSun", type='SUN')
        sun = bpy.data.objects.new("ArchaeoSun", data)
        link_to_active(sun)
        sun.location = cursor_loc() + mathutils.Vector((0, 0, 10))
    return sun

def get_sun(props):
    """The lamp chosen in the panel, else the first Sun lamp in the scene."""
    o = props.sun_object
    if o and o.name in bpy.data.objects and o.type == 'LIGHT' and o.data.type == 'SUN':
        return o
    return find_or_create_sun()

def existing_sun(props, scene=None):
    """The lamp the add-on would drive, resolved exactly as get_sun() does but
    WITHOUT ever creating one - None when the scene has no Sun yet.

    Shared by the live-update callback and by the panel's draw(), so the
    'lamp not updated' warning and the lamp it is warning about can never
    resolve to two different objects. Creating a datablock is what this
    function exists to avoid: both callers run mid-redraw, where allocating an
    ID can invalidate RNA iterators and crash Blender."""
    scene = scene or bpy.context.scene
    o = props.sun_object
    if o and o.name in bpy.data.objects and o.type == 'LIGHT' and o.data.type == 'SUN':
        return o
    return next((x for x in scene.objects
                 if x.type == 'LIGHT' and x.data.type == 'SUN'), None)

def scene_bearing(az_true, north_offset):
    """Direction IN THE SCENE, as a clockwise bearing from the +Y axis, of a
    true (geographic) azimuth.

    This is the single bridge between the two frames ArchaeoSun keeps apart.
    Everything astronomical - solar azimuth, horizon profile, compass labels,
    structure azimuth - is a TRUE azimuth measured from geographic north. The
    model lives in the SCENE frame, aligned to the excavation grid. Both the
    Sun lamp (aim_sun) and the compass geometry go through this one function,
    so the two can never drift apart, and the offset is applied exactly once:
    the horizon profile in particular must NOT be pre-rotated."""
    return (az_true + north_offset) % 360.0

def sun_direction(az, el, north_offset):
    """Unit vector pointing FROM the site TOWARDS the sun, in SCENE
    coordinates, as a plain tuple (so it is testable without mathutils).

    The elevation is clamped to [0, 89.9] here rather than in aim_sun(): the
    89.9 cap avoids the exact-zenith singularity of the track orientation
    (degenerate up vector at 90), and the 0 floor keeps the lamp at the horizon
    once the sun is below it. Both clamps must live in ONE place, because
    sun_is_aimed_at() has to reproduce the aim exactly - a warning that fired
    every time the sun was below the horizon would be worse than no warning."""
    a = math.radians(scene_bearing(az, north_offset))
    e = math.radians(max(min(el, 89.9), 0.0))
    return (math.sin(a) * math.cos(e),
            math.cos(a) * math.cos(e),
            math.sin(e))

def aim_sun(sun, az, el, north_offset, prev=None):
    """Orients the sun lamp. If prev (an Euler) is given, the new angles are
    made compatible with it (no +/-180-degree wraps): this prevents the
    360-degree spin that interpolation would otherwise produce when the
    scene azimuth (azimuth + north offset) crosses north. Returns the Euler."""
    v = mathutils.Vector(sun_direction(az, el, north_offset))
    q = (-v).to_track_quat('-Z', 'Y')
    sun.rotation_mode = 'XYZ'
    rot = q.to_euler('XYZ', prev) if prev is not None else q.to_euler('XYZ')
    sun.rotation_euler = rot
    return rot

def sun_is_aimed_at(sun, az, el, north_offset, tol_deg=0.5):
    """Does the lamp already point where (az, el) says it should?

    aim_sun() maps the object's -Z onto -v, so its +Z axis ends up along v:
    the check is one dot product against that axis. Read from matrix_basis,
    i.e. the object's OWN transform - the same space aim_sun() writes to - so
    that parenting the lamp to a rotated rig does not raise a false alarm.
    Returns True on a degenerate matrix rather than crying wolf.

    The 0.5-degree tolerance is deliberately coarse: this answers 'has the user
    forgotten to press Update Sun', a question whose true answer is off by tens
    of degrees, not 'is the aim numerically exact'."""
    z = sun.matrix_basis.col[2]
    n = math.sqrt(z[0] * z[0] + z[1] * z[1] + z[2] * z[2])
    if n < 1e-9:
        return True
    vx, vy, vz = sun_direction(az, el, north_offset)
    return (z[0] * vx + z[1] * vy + z[2] * vz) / n >= math.cos(math.radians(tol_deg))

def _is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False

def load_horizon(path, warnings=None):
    """Loads (azimuth, altitude) pairs, non-integer values allowed; returns
    the sorted point list, or None.

    If a list is passed as `warnings` it receives one human-readable entry per
    problem found, so the caller can tell the user instead of failing quietly:
      - ambiguous lines, i.e. the comma used both as column separator and as
        decimal mark ('180,5,10,2', and equally '180,10,2', which can be read
        as (180, 10.2) or as (180, 10) with a stray third column). They are
        still parsed with the comma as separator, exactly as before: only the
        silence is fixed, not the behaviour;
      - implausible altitudes (|alt| > 45 degrees), almost always swapped
        columns;
      - non-finite values, which are discarded rather than propagated (a NaN
        used to travel all the way into the visibility test, where every
        comparison silently returns False).

    When a file repeats an azimuth the HIGHEST altitude wins: a horizon
    profile is a skyline, so the ridge is the maximum, not whichever row
    happens to sort first."""
    pts = []
    if path and os.path.exists(bpy.path.abspath(path)):
        with open(bpy.path.abspath(path), encoding="utf-8-sig") as f:
            for line in f:
                # Column separator detection, per line: ';' wins, then
                # whitespace/tab, then ','. Commas are decimal marks only
                # when they are not the column separator.
                if ';' in line:
                    parts = line.replace(',', '.').split(';')
                elif line.strip() and len(line.split()) >= 2:
                    parts = line.replace(',', '.').split()
                else:
                    parts = line.split(',')
                    if (warnings is not None and len(parts) >= 3
                            and all(_is_number(p) for p in parts)):
                        warnings.append(f"ambiguous separator: {line.strip()}")
                try:
                    az, alt = float(parts[0]) % 360.0, float(parts[1])
                except (ValueError, IndexError):
                    continue
                if not (math.isfinite(az) and math.isfinite(alt)):
                    if warnings is not None:
                        warnings.append(f"non-finite value discarded: {line.strip()}")
                    continue
                if abs(alt) > 45.0 and warnings is not None:
                    warnings.append(f"implausible altitude {alt:g} deg: {line.strip()}")
                pts.append((az, alt))
        pts.sort()
        # One point per azimuth, keeping the highest: this also absorbs the
        # 360-degree row that duplicates azimuth 0 after the modulo.
        merged = []
        for az, alt in pts:
            if merged and abs(az - merged[-1][0]) <= 1e-9:
                if alt > merged[-1][1]:
                    merged[-1] = (az, alt)
            else:
                merged.append((az, alt))
        pts = merged
    return pts or None

def horizon_warning_text(warns):
    """One report line summarising what load_horizon() flagged. The list can
    now hold three different kinds of entry (ambiguous separator, non-finite
    value, implausible altitude), so the message quotes the first verbatim
    instead of miscounting them all as one kind."""
    head = warns[0]
    if len(warns) > 1:
        head += f"  (+{len(warns) - 1} more issue(s) in this profile)"
    return "Horizon CSV: " + head

_HZ_CACHE = {}   # abspath -> (mtime, size, points)

def load_horizon_cached(path):
    """load_horizon() for the panel's draw(), which runs on every UI redraw:
    re-reads the file only when its mtime or size changes, so the profile is
    parsed once, not tens of times per second. Read-only and never raises:
    on any error it returns None and the panel simply shows no horizon line.
    The operators keep calling load_horizon() directly - they run once per
    click, and they also need the `warnings` channel this wrapper drops."""
    try:
        if not path:
            return None
        ap = bpy.path.abspath(path)
        st = os.stat(ap)
        key = (st.st_mtime, st.st_size)
        hit = _HZ_CACHE.get(ap)
        if hit and hit[0] == key:
            return hit[1]
        pts = load_horizon(path)
        _HZ_CACHE[ap] = (key, pts)
        return pts
    except Exception:
        return None

def horizon_at(pts, az):
    """Horizon altitude at the given azimuth, by linear interpolation
    between the loaded points (with 360-degree wrap-around)."""
    if not pts:
        return 0.0
    az %= 360.0
    for i in range(len(pts)):
        a0, h0 = pts[i]
        a1, h1 = pts[(i + 1) % len(pts)]
        span = (a1 - a0) % 360.0 or 360.0
        d = (az - a0) % 360.0
        if d <= span:
            return h0 + (h1 - h0) * (d / span)
    return pts[0][1]

def make_or_update_clock(sun, props, rise, sset, f0, f1):
    # Find the clock by its bound sun (robust against clock renames).
    # Scene-local, like the compass lookups: a clock living in another
    # scene is not silently updated from here; each scene gets its own.
    scene_objs = bpy.context.scene.objects
    obj = next((o for o in scene_objs
                if o.type == 'FONT' and o.get("as_sun") == sun.name), None)
    if obj is None:
        # A clock bound to a sun that no longer resolves is almost always the
        # same lamp after a RENAME: re-bind it instead of deleting it. Until
        # 1.5.3 it was removed outright, which destroyed an object the user
        # had positioned in front of the camera - the very use the manual
        # recommends - and did so across every scene in the file. Adoption is
        # attempted only when it is unambiguous (exactly one dangling clock);
        # otherwise the clock is left alone for the user to deal with.
        dangling = [o for o in scene_objs
                    if o.type == 'FONT' and "as_sun" in o
                    and o["as_sun"] not in bpy.data.objects]
        if len(dangling) == 1:
            obj = dangling[0]
    if obj is None:
        name = f"Clock_{sun.name}"
        # always a fresh datablock: reusing one by name could bind this clock
        # to a curve already used by another object, and both would then show
        # the same text
        txt = bpy.data.curves.new(name, type='FONT')
        obj = bpy.data.objects.new(name, txt)
        link_to_active(obj)
        # spawns at the anchor point, vertically offset from existing clocks
        others = [o for o in scene_objs
                  if o.type == 'FONT' and "as_rise" in o and o is not obj]
        obj.location = anchor_loc(props) + mathutils.Vector((0, 0, 12 + 1.5 * len(others)))
        txt.size = 0.6
        txt.align_x = 'CENTER'
    era = "BC" if props.era == 'BC' else "AD"
    obj["as_sun"] = sun.name
    obj["as_rise"] = float(rise); obj["as_end"] = float(sset)
    obj["as_f0"] = int(f0); obj["as_f1"] = int(f1)
    obj["as_label"] = f"{EVENT_LABEL[props.event]} {props.year} {era}"
    obj["as_fmt"] = props.time_format
    invalidate_clock_cache()
    return obj

from bpy.app.handlers import persistent

_clock_names = None  # name cache: avoids scanning huge scenes on every frame

def invalidate_clock_cache():
    global _clock_names
    _clock_names = None

def clock_objects(scene):
    """Clock objects via a lazily-rebuilt name cache (names, not pointers:
    safe across undo). Falls back to a rescan when a name disappears."""
    global _clock_names
    if _clock_names is None:
        _clock_names = [o.name for o in scene.objects
                        if o.type == 'FONT' and "as_rise" in o]
    out = []
    for n in _clock_names:
        o = scene.objects.get(n)
        if o is None:
            invalidate_clock_cache()
            return clock_objects(scene)
        out.append(o)
    return out

@persistent
def archaeosun_load_reset(dummy):
    invalidate_clock_cache()

@persistent
def archaeosun_clock_handler(scene):
    for obj in clock_objects(scene):
        f0 = obj.get("as_f0", 1)
        if "as_f1" in obj.keys() and obj["as_f1"] > f0:
            frac = (scene.frame_current - f0) / (obj["as_f1"] - f0)
            t = obj["as_rise"] + frac * (obj["as_end"] - obj["as_rise"])
        else:  # clocks created by older versions
            t = obj["as_rise"] + (scene.frame_current - f0) * obj.get("as_step", 0.0)
        t = max(obj["as_rise"], min(obj["as_end"], t))
        body = f"{obj['as_label']}\n{fmt_h(t, obj.get('as_fmt', 'H24'))} (solar time)"
        if obj.data.body != body:  # skip needless datablock writes (renders, depsgraph)
            obj.data.body = body

# ---------------- PROPRIETA' UI -----------------------------

def _live_update(self, ctx):
    """Direct sun positioning for 'Live update'. Calling bpy.ops from a
    property update callback is a documented anti-pattern (context-fragile,
    and it spams the Info log on every drag pixel): this does the same work as
    the Update operator, without the operator.

    Attached to every field that changes where the sun IS - hour, year, era,
    event, latitude, north offset, refraction, and the lamp picker. Until
    1.6.0 only the hour carried it, so changing the year or the latitude moved
    the panel's numbers while leaving the lamp pointing at the previous epoch:
    the readout and the scene disagreed with nothing to say so. Fields that
    change only what is REPORTED (contact convention, horizon profile, time
    format, the structure azimuth) are deliberately left without it - they
    cannot move the lamp, so firing this would be pure cost."""
    p = ctx.scene.archaeosun
    if not p.live:
        return
    # Resolve an EXISTING lamp only: creating datablocks from a property
    # update callback (i.e. mid-redraw) can invalidate RNA iterators and
    # crash. If no Sun lamp exists yet, the field is inert until the
    # Update Sun button creates one - and the panel says so.
    sun = existing_sun(p, ctx.scene)
    if sun is None:
        return
    if sun.animation_data and sun.animation_data.action:
        return  # keyframed lamp: the animated pose would override this anyway
    T = get_T(p)
    df = get_day_frac(p, T)
    az, el = solar_position(p.latitude, df, p.hour, T, p.refraction)
    aim_sun(sun, az, el, p.north_offset, sun.rotation_euler.copy())

class ArchaeoSunProps(bpy.types.PropertyGroup):
    year: bpy.props.IntProperty(name="Year", default=1800, min=1, max=8000,
        description="Year (positive; choose BC or AD next to it). The obliquity uses the same Laskar series adopted by the SPA algorithm, whose declared validity is 2000 BC - 6000 AD; beyond that, accuracy degrades gradually up to the 8000 BC/AD limit of the series (+/-10,000 years from J2000)",
        update=_live_update)
    era: bpy.props.EnumProperty(name="Era", items=[
        ('BC', "BC", "Before Christ (astronomical convention: 1800 BC = year -1799)"),
        ('AD', "AD", "Anno Domini")], default='BC', update=_live_update)
    event: bpy.props.EnumProperty(name="Day", items=[
        (e[0], e[1], e[2]) for e in EVENTS], default='SPRING',
        description="Sample day, defined astronomically (no calendar ambiguity)",
        update=_live_update)
    latitude: bpy.props.FloatProperty(name="Latitude", default=0.0,
        min=-89.9, max=89.9, precision=6, description="Decimal degrees, north positive",
        update=_live_update)
    hour: bpy.props.FloatProperty(name="Solar hour", default=12.0, min=0.0, max=24.0,
        precision=2, description="Local apparent solar time: 12 = sun due south",
        update=_live_update)
    north_offset: bpy.props.FloatProperty(name="North offset", default=0.0,
        min=-180.0, max=180.0,
        description="Rotation of true north with respect to the scene +Y axis (degrees)",
        update=_live_update)
    refraction: bpy.props.BoolProperty(name="Atmospheric refraction", default=True,
        description="Apply Saemundsson refraction to the elevation shown in the panel and written to the CSV. It does NOT reach sunrise/sunset or the compass: those always solve on the refracted depression, because a rise/set time without refraction is not a quantity anyone wants",
        update=_live_update)
    time_format: bpy.props.EnumProperty(name="Time format", items=[
        ('H24', "24 h", "24-hour clock (scientific standard)"),
        ('AMPM', "AM/PM", "12-hour clock")], default='H24')
    live: bpy.props.BoolProperty(name="Live update", default=True,
        description="Move the Sun lamp as soon as any field above changes, instead of waiting for the Update Sun button. On by default since 1.6.0: with it off, the panel readout and the lamp in your scene can disagree without saying so. Turn it off on very heavy scenes, or when you want the lamp to stay put while you read the numbers - the panel then warns you that the two have drifted apart")
    step_min: bpy.props.IntProperty(name="Animation step (min)", default=10, min=1, max=120,
        description="Temporal resolution of the samples (how often the sun position is computed)")
    compass_size: bpy.props.FloatProperty(name="Compass radius (m)", default=12.0, min=1.0, max=500.0,
        description="Radius of the orientation rose created by 'Create compass'")
    duration_s: bpy.props.IntProperty(name="Video length (s)", default=30, min=0, max=3600,
        description="How long the sunrise-to-sunset animation should last at the scene frame rate. 0 = one frame per sample (fastest)")
    horizon_csv: bpy.props.StringProperty(name="Horizon CSV", subtype='FILE_PATH',
        description="Site horizon profile: 'azimuth;altitude' in degrees, where the azimuth is TRUE (geographic, clockwise from true north) - the frame a DEM extraction produces. Do NOT rotate it by the North offset: the profile stays in the true frame, and the offset is applied only at the end, when the sun and the compass are placed in the scene. Used for the visibility flag, and - with the switch below - for sunrise/sunset and the compass azimuths")
    make_clock: bpy.props.BoolProperty(name="Create clock (time in timelapse)", default=True,
        description="With 'Animate the day', creates a 3D text showing the solar time on every frame: place it in front of the camera for videos")
    use_horizon_events: bpy.props.BoolProperty(name="Rise/set on local horizon", default=True,
        description="When a Horizon CSV is loaded, solve sunrise/sunset and the compass azimuths on the site's own skyline instead of an ideal level horizon, as archaeoastronomical best practice requires (Ruggles 2015). Turn it off to reproduce the pre-1.6.0 numbers exactly")
    contact: bpy.props.EnumProperty(name="Rise/set contact", items=[
        ('UPPER', "Upper limb", "First gleam at rise, last gleam at set: the upper edge of the disc touches the horizon. The classic convention and the default. On a level horizon this puts the Sun's centre at -0.895 deg of true altitude - not the textbook -0.833, which assumes 34' of refraction from the standard tables where ArchaeoSun's Saemundsson model gives 37.7'"),
        ('CENTRE', "Centre", "The centre of the disc on the horizon line"),
        ('LOWER', "Full disc", "The whole disc clear of the horizon")],
        default='UPPER',
        description="Which part of the solar disc defines rise and set. The choice is worth about 0.3 deg of azimuth at mid-latitudes: whichever you pick, state it when you publish")
    structure_azimuth: bpy.props.FloatProperty(name="Structure azimuth", default=90.0,
        min=0.0, max=360.0, precision=3,
        description="True azimuth of a wall, doorway or building axis. The panel reports the declination it indicates - the quantity that makes an orientation comparable across sites and epochs - using the local horizon altitude when a profile is loaded")
    sun_object: bpy.props.PointerProperty(type=bpy.types.Object, name="Sun lamp",
        poll=lambda self, obj: obj.type == 'LIGHT' and obj.data.type == 'SUN',
        description="Which Sun lamp to drive: use the eyedropper or the menu. Empty = first Sun in the scene (or a new one). Multiple suns = multiple comparable days. An explicitly picked lamp is honoured wherever it lives; only the automatic fallback is scene-local",
        update=_live_update)

# ---------------- OPERATORI ---------------------------------

class ARCHAEOSUN_OT_update(bpy.types.Operator):
    bl_idname = "archaeosun.update"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Update Sun"
    bl_description = "Positions the Sun lamp for the chosen year, day and hour"

    def execute(self, context):
        p = context.scene.archaeosun
        T = get_T(p)
        df = get_day_frac(p, T)
        az, el = solar_position(p.latitude, df, p.hour, T, p.refraction)
        sun = get_sun(p)
        aim_sun(sun, az, el, p.north_offset, sun.rotation_euler.copy())
        if sun.animation_data and sun.animation_data.action:
            self.report({'WARNING'},
                f"[{sun.name}] the lamp has keyframes: on frame change the animated pose will take over")
            return {'FINISHED'}
        hz_warn = []
        hz = load_horizon(p.horizon_csv, hz_warn)
        if hz_warn:
            self.report({'WARNING'}, horizon_warning_text(hz_warn))
        note = ""
        if el < 0:
            note = "  [below the astronomical horizon]"
        elif hz and el < horizon_at(hz, az):
            note = "  [below the local site horizon]"
        self.report({'INFO'},
            f"[{sun.name}] Az {az:.1f}  El {el:.1f}  (obliquity {obliquity_laskar(T):.2f}){note}")
        return {'FINISHED'}

class ARCHAEOSUN_OT_animate(bpy.types.Operator):
    bl_idname = "archaeosun.animate"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Animate the Day"
    bl_description = "Creates sunrise-to-sunset keyframes for the chosen day"

    def execute(self, context):
        p = context.scene.archaeosun
        T = get_T(p)
        df = get_day_frac(p, T)
        # Ideal horizon on purpose: the animation spans the whole astronomical
        # day, because the lamp keeps lighting the scene even once the Sun is
        # behind a ridge. The contact convention is honoured. Which instants
        # the terrain actually hides is in the CSV 'visible' column and in the
        # compass.
        rise, sset = sunrise_sunset(p.latitude, df, T, None, get_contact(p))
        if rise is None:
            self.report({'ERROR'}, "Polar night: no sunrise")
            return {'CANCELLED'}
        sun = get_sun(p)
        # remove previous rotation/energy keyframes: avoids stale keys
        # beyond the last frame and evaluation conflicts
        remove_fcurves(sun, "rotation_euler")
        remove_fcurves(sun.data, "energy")
        scene = context.scene
        fps = scene.render.fps / scene.render.fps_base
        times, frames = plan_frames(rise, sset, p.step_min, p.duration_s, fps)
        if times is None:
            if sset - rise < 1e-9:
                self.report({'WARNING'}, "Degenerate day (sunrise equals sunset): nothing to animate")
            else:
                self.report({'WARNING'},
                    f"Day ({fmt_h(rise, p.time_format)}-{fmt_h(sset, p.time_format)}) is shorter than one animation step: reduce 'Animation step (min)' or set a Video length > 0")
            return {'CANCELLED'}
        n = len(times)
        if p.duration_s > 0 and frames[-1] > int(round(fps * p.duration_s)):
            self.report({'WARNING'},
                f"{n} samples need {frames[-1]} frames: the animation will last "
                f"{frames[-1] / fps:.1f}s instead of the requested {p.duration_s}s "
                f"- raise 'Video length' or coarsen 'Animation step'")
        scene.frame_start = 1
        prev = None
        # No scene.frame_set() in this loop: keyframe_insert(frame=...) does
        # not need it, and each call forced a full depsgraph evaluation (one
        # per sample - seconds of frozen UI on photogrammetric scenes) which,
        # from the second sample on, re-evaluated the animation just inserted
        # and wrote back over rotation_euler. Removing it is both faster and
        # more deterministic.
        for t_i, f_i in zip(times, frames):
            az, el = solar_position(p.latitude, df, t_i, T, p.refraction)
            prev = aim_sun(sun, az, el, p.north_offset, prev)
            sun.keyframe_insert("rotation_euler", frame=f_i)
            sun.data.energy = max(0.5, el / 60.0 * 12.0)
            sun.data.keyframe_insert("energy", frame=f_i)
        # constant-speed motion between samples (no Bezier easing)
        set_linear_interpolation(sun, "rotation_euler")
        set_linear_interpolation(sun.data, "energy")
        scene.frame_end = frames[-1]
        scene.frame_set(1)
        if p.make_clock:
            # times[-1] is the sunset in the video-length branch, and the last
            # actual sample in the one-frame-per-sample branch: in both cases it
            # is the instant the last frame really shows.
            make_or_update_clock(sun, p, rise, times[-1], 1, frames[-1])
            archaeosun_clock_handler(scene)
        secs = frames[-1] / fps
        end_lbl = "sunset" if times[-1] >= sset - 1e-9 else "last sample"
        self.report({'INFO'},
            f"[{sun.name}] {n} keyframes over {frames[-1]} frames (~{secs:.0f}s at {fps:.0f} fps): sunrise {fmt_h(rise, p.time_format)} -> {end_lbl} {fmt_h(times[-1], p.time_format)}")
        return {'FINISHED'}

class ARCHAEOSUN_OT_export(bpy.types.Operator):
    bl_idname = "archaeosun.export"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Export CSV"
    bl_description = "Saves the day table (azimuth/elevation) next to the .blend file"

    def execute(self, context):
        p = context.scene.archaeosun
        T = get_T(p)
        df = get_day_frac(p, T)
        rise, sset = sunrise_sunset(p.latitude, df, T, None, get_contact(p))
        if rise is None:
            self.report({'ERROR'}, "Polar night: nothing to export")
            return {'CANCELLED'}
        hz_warn = []
        hz = load_horizon(p.horizon_csv, hz_warn)
        if hz_warn:
            self.report({'WARNING'}, horizon_warning_text(hz_warn))
        era = "BC" if p.era == 'BC' else "AD"
        out = os.path.join(os.path.dirname(bpy.data.filepath) or os.path.expanduser("~"),
                           f"archaeosun_{p.year}{era}_{p.event.lower()}.csv")
        ts = []
        t = rise
        while t <= sset + 1e-9:
            ts.append(t)
            t += p.step_min / 60.0
        if ts[-1] < sset - 1e-9:
            ts.append(sset)  # include the sunset instant as the final row
        try:
            with open(out, "w", encoding="utf-8") as f:
                # elevation is APPARENT (Saemundsson refraction, when enabled); the
                # visibility flag compares it with the horizon profile, which is
                # expected in apparent altitudes too (curvature+refraction corrected
                # DEM extraction, the standard workflow).
                f.write("solar_hour;hh_mm;azimuth;elevation;visible_above_local_horizon\n")
                for t in ts:
                    az, el = solar_position(p.latitude, df, t, T, p.refraction)
                    vis = "" if hz is None else (
                        "yes" if el > horizon_at(hz, az) else "no")
                    hh = int(t); mm = int(round((t - hh) * 60))
                    if mm == 60: hh += 1; mm = 0
                    f.write(f"{t:.3f};{hh:02d}:{mm:02d};{az:.2f};{el:.2f};{vis}\n")
        except OSError as e:
            self.report({'ERROR'}, f"Cannot write {out}: {e}")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Saved: {out}")
        return {'FINISHED'}

def event_azimuths(lat, T, horizon=None, contact='UPPER'):
    """Sunrise/sunset azimuths (deg, true north) for the astronomical events
    at the given latitude and epoch.

    With horizon=None these are the ideal-horizon azimuths 1.5.x drew. With a
    profile they are solved on the site's own skyline (see sunrise_sunset).
    The two equinoxes share one entry, SPRING: in this model the declination
    is exactly 0 on both, so their azimuths coincide by construction."""
    out = {}
    for key, lon in (('WINTER', 270.0), ('SPRING', 0.0), ('SUMMER', 90.0)):
        df = day_fraction_of_event(lon, T)
        rise, sset = sunrise_sunset(lat, df, T, None, contact)
        if rise is None or (rise == 0.0 and sset == 24.0):
            continue  # polar night or polar day: no rise/set azimuths exist
        if horizon:
            rise, sset = sunrise_sunset(lat, df, T, horizon, contact)
        az_r, _ = solar_position(lat, df, rise, T, refraction=True)
        az_s, _ = solar_position(lat, df, sset, T, refraction=True)
        out[key] = (az_r, az_s)
    return out

def _compass_text(name, body, loc, size, root):
    txt = bpy.data.curves.new(name, type='FONT')
    txt.body = body; txt.size = size
    txt.align_x = 'CENTER'; txt.align_y = 'CENTER'
    o = bpy.data.objects.new(name, txt)
    link_to_active(o)
    o.parent = root; o.location = loc
    return o

def _compass_mesh(name, verts, edges, color, root):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    o = bpy.data.objects.new(name, me)
    link_to_active(o)
    o.parent = root
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    me.materials.append(mat)
    o.color = color
    return o

def remove_object_with_data(obj):
    """Removes an object AND its datablocks (mesh/curve and materials),
    preventing orphan-data accumulation across repeated regenerations."""
    data = obj.data if obj.type in {'MESH', 'FONT'} else None
    mats = list(data.materials) if data and hasattr(data, "materials") else []
    bpy.data.objects.remove(obj, do_unlink=True)
    if data and data.users == 0:
        if isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)
        elif isinstance(data, bpy.types.Curve):
            bpy.data.curves.remove(data)
    for m in mats:
        if m and m.users == 0:
            bpy.data.materials.remove(m)

def bearing_of_object(obj):
    """Clockwise bearing (deg, from scene +Y, top view) of the object's +Y axis,
    read from the world matrix (robust to parenting and rotation modes)."""
    my = obj.matrix_world.col[1]
    if my.x * my.x + my.y * my.y < 1e-12:
        return 0.0  # +Y pointing straight up/down: bearing undefined in top view
    return math.degrees(math.atan2(my.x, my.y))  # atan2 is already in (-180, 180]

CALIB_NAME = "ArchaeoSun_North_Calibration"

class ARCHAEOSUN_OT_calibrate_north(bpy.types.Operator):
    bl_idname = "archaeosun.calibrate_north"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Calibrate North"
    bl_description = ("Two-click north calibration: first click creates a red "
                      "arrow - rotate it (R, Z) in top view until it lies along "
                      "the north arrow of your plan; second click confirms, "
                      "fills the North offset and removes the arrow")

    def execute(self, context):
        p = context.scene.archaeosun
        arrow = bpy.data.objects.get(CALIB_NAME)
        if arrow is None:
            # step 1: create a clearly visible flat arrow pointing +Y
            L = max(p.compass_size, 4.0)
            verts = [(-0.06*L, 0, 0.03), (0.06*L, 0, 0.03),
                     (0.06*L, 0.62*L, 0.03), (0.18*L, 0.62*L, 0.03),
                     (0.0, 1.0*L, 0.03), (-0.18*L, 0.62*L, 0.03),
                     (-0.06*L, 0.62*L, 0.03)]
            faces = [(0, 1, 2, 6), (3, 4, 5, 6, 2)]
            me = bpy.data.meshes.new(CALIB_NAME)
            me.from_pydata(verts, [], faces)
            arrow = bpy.data.objects.new(CALIB_NAME, me)
            link_to_active(arrow)
            arrow.location = anchor_loc(p)
            mat = bpy.data.materials.new(CALIB_NAME)
            mat.diffuse_color = (0.9, 0.1, 0.1, 1)
            me.materials.append(mat)
            arrow.color = (0.9, 0.1, 0.1, 1)
            for o in context.selected_objects:
                o.select_set(False)
            arrow.select_set(True)
            context.view_layer.objects.active = arrow
            self.report({'INFO'},
                "Rotate the red arrow onto your plan's north (top view, R then Z), then click again to confirm")
            return {'FINISHED'}
        # step 2: confirm, set the offset, clean up
        b = bearing_of_object(arrow)
        my = arrow.matrix_world.col[1]
        if my.length > 0 and abs(my.z) > 0.7 * my.length:
            self.report({'WARNING'}, "The arrow is steeply tilted out of the top view: the north reading may be unreliable")
        p.north_offset = b
        remove_object_with_data(arrow)
        if any(o.get("as_compass_root") for o in context.scene.objects):
            # undo=False: without it this nested call would push a second undo
            # step, and a single Ctrl+Z would leave a half-state (offset
            # restored but compass regenerated, or vice versa).
            bpy.ops.archaeosun.compass('EXEC_DEFAULT', False)
            self.report({'INFO'},
                f"North offset set to {b:.2f}; compass regenerated")
        else:
            self.report({'INFO'},
                f"North offset set to {b:.2f}. Verify with Create Compass")
        return {'FINISHED'}

class ARCHAEOSUN_OT_north_from_object(bpy.types.Operator):
    bl_idname = "archaeosun.north_from_object"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Set North from Active Object"
    bl_description = ("Practical north calibration: rotate any object (e.g. an "
                      "Empty arrow) in top view until its +Y axis lies along the "
                      "north arrow of your reference plan, then click here: the "
                      "North offset is computed and filled in automatically")

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({'ERROR'}, "No active object: align an Empty's +Y to your plan's north arrow first")
            return {'CANCELLED'}
        bearing = bearing_of_object(obj)
        my = obj.matrix_world.col[1]
        if my.length > 0 and abs(my.z) > 0.7 * my.length:
            self.report({'WARNING'}, f"'{obj.name}' +Y is steeply tilted out of the top view: the north reading may be unreliable")
        context.scene.archaeosun.north_offset = bearing
        self.report({'INFO'},
            f"North offset set to {bearing:.2f} (from '{obj.name}' +Y axis). Verify with Create Compass")
        return {'FINISHED'}

class ARCHAEOSUN_OT_compass(bpy.types.Operator):
    bl_idname = "archaeosun.compass"
    bl_options = {'REGISTER', 'UNDO'}
    bl_label = "Create Compass"
    bl_description = ("Creates a true-north orientation rose with the epoch's "
                      "solstitial and equinoctial sunrise/sunset azimuths "
                      "(geographic north only: magnetic declination is not "
                      "reliably reconstructable for remote epochs)")

    def execute(self, context):
        p = context.scene.archaeosun
        T = get_T(p)
        # remove a previous compass: collect the roots FIRST, then delete
        # (deleting while iterating a snapshot leaves freed references in
        # the list and raises "StructRNA has been removed")
        roots = [o for o in context.scene.objects if o.get("as_compass_root")]
        for old_root in roots:
            for ch in list(old_root.children_recursive):
                remove_object_with_data(ch)
            bpy.data.objects.remove(old_root, do_unlink=True)
        R = p.compass_size
        off = p.north_offset
        z = 0.02
        root = bpy.data.objects.new("ArchaeoSun_Compass", None)
        root["as_compass_root"] = True
        root["as_offset"] = float(p.north_offset)
        root["as_lat"] = float(p.latitude)
        root["as_year"] = int(p.year)
        root["as_era"] = p.era
        link_to_active(root)
        root.location = anchor_loc(p)

        def pt(az_true, r):
            # same bridge the lamp uses: one function, one application
            a = math.radians(scene_bearing(az_true, off))
            return (r * math.sin(a), r * math.cos(a), z)

        # ring + ticks (every 15 deg, longer at cardinals)
        verts = []; edges = []
        NSEG = 128
        for i in range(NSEG):
            a = 2 * math.pi * i / NSEG
            verts.append((R * math.sin(a), R * math.cos(a), z))
        edges += [(i, (i + 1) % NSEG) for i in range(NSEG)]
        for az in range(0, 360, 15):
            r_in = R * (0.92 if az % 90 else 0.84)
            i0 = len(verts)
            verts += [pt(az, r_in), pt(az, R)]
            edges.append((i0, i0 + 1))
        _compass_mesh("Compass_ring", verts, edges, (0.35, 0.35, 0.35, 1), root)

        # cardinal labels (true directions, rotated with the offset)
        for az, lab in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            _compass_text(f"Compass_{lab}", lab, pt(az, R * 1.10), R * 0.10, root)

        # solar azimuths of the epoch
        colors = {'WINTER': (0.15, 0.35, 0.9, 1),
                  'SPRING': (0.4, 0.65, 0.4, 1),
                  'SUMMER': (0.95, 0.55, 0.1, 1)}
        names = {'WINTER': "winter solstice", 'SPRING': "equinoxes",
                 'SUMMER': "summer solstice"}
        hz_warn = []
        hz_all = load_horizon(p.horizon_csv, hz_warn)
        if hz_warn:
            self.report({'WARNING'}, horizon_warning_text(hz_warn))
        hz = event_horizon(p, hz_all)
        contact = get_contact(p)
        ideal = event_azimuths(p.latitude, T, None, contact)
        local = event_azimuths(p.latitude, T, hz, contact) if hz else ideal
        # When a profile is in play the compass carries BOTH readings: the
        # solid rays are the site's real ones, the faint rays the ideal-horizon
        # ones the tool drew before 1.6.0. Their separation is the effect of
        # the terrain, which is exactly what an orientation study needs to see.
        if hz:
            for key, (az_r, az_s) in ideal.items():
                v = []; e = []
                for az in (az_r, az_s):
                    i0 = len(v)
                    v += [(0, 0, z), pt(az, R * 0.85)]
                    e.append((i0, i0 + 1))
                faint = tuple(0.45 + 0.4 * c for c in colors[key][:3]) + (1,)
                _compass_mesh(f"Compass_{names[key]}_ideal_horizon",
                              v, e, faint, root)
        for key, (az_r, az_s) in local.items():
            v = []; e = []
            for az in (az_r, az_s):
                i0 = len(v)
                v += [(0, 0, z), pt(az, R)]
                e.append((i0, i0 + 1))
            _compass_mesh(f"Compass_{names[key]}", v, e, colors[key], root)
            for az, tag in ((az_r, "rise"), (az_s, "set")):
                _compass_text(f"Compass_{names[key]}_{tag}",
                              f"{az:.1f}", pt(az, R * 1.22), R * 0.055, root)
        root["as_horizon"] = bool(hz)
        root["as_contact"] = p.contact
        if hz and local:
            worst = max(abs(local[k][i] - ideal[k][i])
                        for k in local for i in (0, 1))
            self.report({'INFO'},
                f"Compass created on the LOCAL horizon (lat {p.latitude:.4f}, "
                f"{p.contact.lower()} contact): up to {worst:.2f} deg away from the "
                f"ideal-horizon rays, drawn faint for comparison")
        elif hz:
            # CRASH FIX: above latitude 89.10 not even the equinox has a
            # sunrise (the sun skims the horizon without crossing it), so
            # event_azimuths() returns {} and the max() over it raised
            # "ValueError: max() arg is an empty sequence" - a Python traceback
            # in the console instead of a compass. The ring and the cardinal
            # points are still drawn and are still meaningful: only the event
            # rays are missing, because there are no events to draw.
            self.report({'WARNING'},
                f"Compass created with ring and cardinal points only: at latitude "
                f"{p.latitude:.4f} no equinox or solstice has a sunrise or a sunset")
        else:
            self.report({'INFO'},
                f"Compass created on an IDEAL level horizon (lat {p.latitude:.4f}, "
                f"{p.contact.lower()} contact)"
                + ("" if not hz_all else " - load switch 'Rise/set on local horizon' to use the profile"))
        return {'FINISHED'}

# ---------------- PANNELLO ----------------------------------

class ARCHAEOSUN_PT_panel(bpy.types.Panel):
    bl_label = "ArchaeoSun"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "ArchaeoSun"

    def draw(self, context):
        p = context.scene.archaeosun
        col = self.layout.column(align=True)
        col.prop(p, "sun_object")
        col.separator()
        row = col.row(align=True)
        row.prop(p, "year"); row.prop(p, "era", text="")
        col.prop(p, "event")
        col.prop(p, "latitude")
        col.prop(p, "hour", slider=True)
        row = col.row(align=True)
        row.prop(p, "north_offset")
        row.operator("archaeosun.north_from_object", text="", icon='EMPTY_ARROWS')
        croot = next((o for o in context.scene.objects if o.get("as_compass_root")), None)
        if croot is not None and (
                abs(croot.get("as_offset", 0.0) - p.north_offset) > 0.01
                or abs(croot.get("as_lat", 0.0) - p.latitude) > 1e-6
                or croot.get("as_year") != p.year
                or croot.get("as_era") != p.era
                or croot.get("as_contact", 'UPPER') != p.contact
                or bool(croot.get("as_horizon", False))
                != bool(event_horizon(p, load_horizon_cached(p.horizon_csv)))):
            warn = col.row()
            warn.alert = True
            warn.label(text="Compass outdated: click Create Compass", icon='ERROR')
        calib_exists = bpy.data.objects.get(CALIB_NAME) is not None
        col.operator("archaeosun.calibrate_north",
                     text="Confirm North (arrow placed)" if calib_exists else "Calibrate North",
                     icon='CHECKMARK' if calib_exists else 'ORIENTATION_CURSOR')
        col.prop(p, "refraction")
        col.prop(p, "time_format")
        col.prop(p, "live")
        col.separator()
        # info box
        T = get_T(p)
        df = get_day_frac(p, T)
        az, el = solar_position(p.latitude, df, p.hour, T, p.refraction)
        hz_all = load_horizon_cached(p.horizon_csv)
        hz = event_horizon(p, hz_all)
        contact = get_contact(p)
        rise, sset = sunrise_sunset(p.latitude, df, T, hz, contact)
        box = self.layout.box()
        box.label(text=f"Epoch obliquity: {obliquity_laskar(T):.2f} deg")
        box.label(text=f"Sun: az {az:.1f}  el {el:.1f}")
        # Panel-vs-scene guard. Everything in this box is RECOMPUTED on every
        # redraw; the lamp only moves when something actually aims it. Before
        # 1.6.0 the two could disagree in silence - change the year and the
        # numbers jumped to the new epoch while the lamp kept pointing at the
        # old one, with nothing on screen to say which of the two a render was
        # about to use. Reported by a user during pre-publication testing.
        lamp = existing_sun(p, context.scene)
        if lamp is None:
            box.label(text="No Sun lamp yet: click Update Sun", icon='INFO')
        elif lamp.animation_data and lamp.animation_data.action:
            # A keyframed lamp is driven by the timeline, not by this panel:
            # aiming it here would be undone at the next frame evaluation, so
            # _live_update() deliberately stands back and says so instead.
            warn = box.row(); warn.alert = True
            warn.label(text=f"Lamp animated: timeline drives it (frame {context.scene.frame_current})",
                       icon='ERROR')
        elif not sun_is_aimed_at(lamp, az, el, p.north_offset):
            warn = box.row(); warn.alert = True
            warn.label(text="Lamp not updated: click Update Sun", icon='ERROR')
        # local horizon (only when a profile is loaded): the visibility verdict
        # was previously an INFO report from Update Sun, which vanishes after a
        # second - here it is permanent, and it also shows the profile height.
        if hz_all:
            ha = horizon_at(hz_all, az)
            box.label(text=f"Local horizon: {ha:.1f} deg  ->  "
                           f"{'below' if el < ha else 'above'}")
        if rise is not None:
            box.label(text=f"Sunrise {fmt_h(rise, p.time_format)}  Sunset {fmt_h(sset, p.time_format)}"
                           f" ({'local' if hz else 'ideal'} horizon, solar time)")
        # Indicated declination: azimuth + horizon altitude -> declination is
        # the triad archaeoastronomical best practice asks for (Ruggles 2015,
        # p. 375). Without it an azimuth cannot be compared between sites.
        dbox = self.layout.box()
        dbox.prop(p, "structure_azimuth")
        s_alt = horizon_at(hz_all, p.structure_azimuth) if hz_all else 0.0
        # true altitude of the Sun's centre when it meets the horizon at that
        # azimuth: refraction evaluated there, not assumed to be its horizon value
        s_dec = declination_from_azimuth(p.latitude, p.structure_azimuth,
                                         event_true_altitude(s_alt, contact))
        dbox.label(text=f"Horizon altitude: {s_alt:.2f} deg"
                        + ("" if hz_all else "  (no profile: assumed level)"))
        dbox.label(text=f"Indicated declination: {s_dec:+.2f} deg")
        eps = obliquity_laskar(T)
        best, bdiff = None, 999.0
        for lbl, target in (("summer solstice", eps), ("equinox", 0.0),
                            ("winter solstice", -eps)):
            if abs(s_dec - target) < bdiff:
                best, bdiff = lbl, abs(s_dec - target)
        dbox.label(text=f"Nearest solar target: {best} ({bdiff:+.2f} deg)",
                   icon='CHECKMARK' if bdiff < 1.0 else 'BLANK1')
        col = self.layout.column(align=True)
        col.operator("archaeosun.update", icon='LIGHT_SUN')
        col.prop(p, "step_min")
        col.prop(p, "duration_s")
        col.prop(p, "make_clock")
        col.operator("archaeosun.animate", icon='RENDER_ANIMATION')
        col.separator()
        col.prop(p, "compass_size")
        col.operator("archaeosun.compass", icon='MESH_CIRCLE')
        col.separator()
        col.prop(p, "horizon_csv")
        sub = col.column(align=True)
        sub.enabled = bool(hz_all)
        sub.prop(p, "use_horizon_events")
        col.prop(p, "contact")
        col.operator("archaeosun.export", icon='EXPORT')

# ---------------- REGISTRAZIONE -----------------------------

classes = (ArchaeoSunProps, ARCHAEOSUN_OT_update, ARCHAEOSUN_OT_animate,
           ARCHAEOSUN_OT_export, ARCHAEOSUN_OT_north_from_object,
           ARCHAEOSUN_OT_calibrate_north, ARCHAEOSUN_OT_compass,
           ARCHAEOSUN_PT_panel)

def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.archaeosun = bpy.props.PointerProperty(type=ArchaeoSunProps)
    for h in list(bpy.app.handlers.frame_change_post):
        if getattr(h, "__name__", "") == "archaeosun_clock_handler":
            bpy.app.handlers.frame_change_post.remove(h)
    bpy.app.handlers.frame_change_post.append(archaeosun_clock_handler)
    for h in list(bpy.app.handlers.load_post):
        if getattr(h, "__name__", "") == "archaeosun_load_reset":
            bpy.app.handlers.load_post.remove(h)
    bpy.app.handlers.load_post.append(archaeosun_load_reset)

def unregister():
    for h in list(bpy.app.handlers.frame_change_post):
        if getattr(h, "__name__", "") == "archaeosun_clock_handler":
            bpy.app.handlers.frame_change_post.remove(h)
    for h in list(bpy.app.handlers.load_post):
        if getattr(h, "__name__", "") == "archaeosun_load_reset":
            bpy.app.handlers.load_post.remove(h)
    del bpy.types.Scene.archaeosun
    for c in reversed(classes):
        bpy.utils.unregister_class(c)

if __name__ == "__main__":
    try:
        unregister()   # allow re-running from the text editor
    except Exception:
        pass
    register()

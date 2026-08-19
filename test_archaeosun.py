# -*- coding: utf-8 -*-
"""Test battery for the ArchaeoSun computational core.

Runs with plain Python 3 - no Blender required:

    python test_archaeosun.py

The astronomical core and plan_frames() are pure functions; this script
extracts them from archaeosun.py via the ast module (module-level function
definitions only), so the code under test is the code that ships, not a
copy. A minimal bpy stub is injected only for load_horizon's use of
bpy.path.abspath.

Sections:
  1. Obliquity (Laskar 1986) at reference epochs.
  2. Event-day round-trip: day_fraction_of_event <-> sun_lambda_at.
  3. Sunrise/sunset azimuths against the independent closed form
     cos A = (sin d - sin h sin phi) / (cos h cos phi).
  4. Equinox noon elevation = 90 - |latitude| (exact identity).
  5. Season lengths at J2000 against modern values (tests the solar
     perigee phase: with the Earth-perihelion value they come out
     rotated by two seasons).
  6. Polar edge cases (polar night -> (None, None), polar day -> (0, 24)).
  7. plan_frames(): monotonicity, first frame = 1, and clock/sun
     synchronization bounds in both duration modes.
  8. Horizon parser: real-world DEM formats (separator/decimal variants,
     header, BOM, CRLF, garbage), interpolation wrap-around, dedupe.
  9. 1.5.3 additions: apparent-elevation continuity/monotonicity through
     the horizon (sub-horizon refraction fade), and the ambiguous-CSV
     warning channel (comma as both separator and decimal mark).
"""

import ast
import math
import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "archaeosun.py")


def load_core():
    src = open(SOURCE, encoding="utf-8").read()
    bpy_stub = types.ModuleType("bpy")
    bpy_stub.path = types.SimpleNamespace(abspath=lambda p: p)
    env = {"math": math, "os": os, "bpy": bpy_stub}
    for node in ast.parse(src).body:
        # Module-level constants too (SEMIDIAMETER, CONTACT_LIMB, EVENTS...):
        # functions reference them, and extracting only the defs used to leave
        # them undefined. Assignments that need Blender (`classes`) simply
        # fail and are skipped.
        if isinstance(node, (ast.FunctionDef, ast.Assign)):
            if isinstance(node, ast.FunctionDef):
                node.decorator_list = []
            try:
                exec(compile(ast.Module(body=[node], type_ignores=[]),
                             SOURCE, "exec"), env)
            except Exception:
                if isinstance(node, ast.FunctionDef):
                    raise
    return env


FAILURES = []


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name}" + (f"  ({detail})" if detail else ""))
    if not cond:
        FAILURES.append(name)


def main():
    g = load_core()
    LAT = 41.354613          # Posta Rivolta
    T1800BC = (-1799 - 2000) / 100.0

    # --- 1. Obliquity -----------------------------------------------------
    check("obliquity J2000 = 23.4393",
          abs(g["obliquity_laskar"](0.0) - 23.43929) < 5e-4)
    check("obliquity 1800 BC = 23.903",
          abs(g["obliquity_laskar"](T1800BC) - 23.903) < 5e-3)

    # --- 2. Event round-trip ---------------------------------------------
    worst = 0.0
    for T in (0.0, T1800BC, -100.0, 60.0):
        for ev in (0, 90, 180, 270):
            lam = g["sun_lambda_at"](g["day_fraction_of_event"](ev, T), T)
            worst = max(worst, abs(((lam - ev + 180) % 360) - 180))
    check("event round-trip exact", worst < 1e-9, f"max {worst:.1e} deg")

    # --- 3. Rise/set azimuth vs closed form -------------------------------
    # h0 is no longer the textbook -0.833: refraction is evaluated at the
    # actual altitude, so the level-horizon value comes from the model itself.
    h0 = g["event_true_altitude"](0.0, 'UPPER')
    worst = 0.0
    for T in (0.0, T1800BC):
        eps = math.radians(g["obliquity_laskar"](T))
        for ev in (90, 270):
            df = g["day_fraction_of_event"](ev, T)
            lam = math.radians(g["sun_lambda_at"](df, T))
            delta = math.asin(math.sin(eps) * math.sin(lam))
            for lat in (LAT, 0.0, 60.0, -LAT):
                rise, sset = g["sunrise_sunset"](lat, df, T)
                if rise is None:
                    continue
                az, _ = g["solar_position"](lat, df, rise, T, False)
                phi = math.radians(lat)
                cosA = ((math.sin(delta) - math.sin(math.radians(h0)) * math.sin(phi))
                        / (math.cos(math.radians(h0)) * math.cos(phi)))
                A = math.degrees(math.acos(max(-1.0, min(1.0, cosA))))
                worst = max(worst, abs(az - A))
    check("sunrise azimuth vs closed form", worst < 1e-9, f"max {worst:.1e} deg")

    # --- 4. Equinox noon elevation ----------------------------------------
    worst = 0.0
    for lat in (0.0, 20.0, LAT, 60.0, -LAT):
        df = g["day_fraction_of_event"](0, T1800BC)
        _, el = g["solar_position"](lat, df, 12.0, T1800BC, False)
        worst = max(worst, abs(el - (90.0 - abs(lat))))
    check("equinox noon elevation = 90 - |lat|", worst < 1e-9,
          f"max {worst:.1e} deg")

    # --- 5. Season lengths at J2000 ---------------------------------------
    # M is the mean anomaly, so a fraction of 360 deg of M is a fraction of
    # the ANOMALISTIC year (365.2596 d), not of the tropical year: using the
    # tropical value here was a ~6-minute-per-season imprecision (harmless,
    # within tolerance, but conceptually wrong; fixed in 1.5.3).
    Y = 365.2596
    fr = {e: g["day_fraction_of_event"](e, 0.0) for e in (0, 90, 180, 270)}
    seasons = [((fr[90] - fr[0]) % 1) * Y, ((fr[180] - fr[90]) % 1) * Y,
               ((fr[270] - fr[180]) % 1) * Y, ((fr[0] - fr[270]) % 1) * Y]
    expected = (92.76, 93.65, 89.84, 88.99)  # spring/summer/autumn/winter
    check("season lengths J2000 (perigee phase)",
          all(abs(a - b) < 0.05 for a, b in zip(seasons, expected)),
          "/".join(f"{x:.2f}" for x in seasons))

    # --- 6. Polar cases -----------------------------------------------------
    df_w = g["day_fraction_of_event"](270, 0.0)
    df_s = g["day_fraction_of_event"](90, 0.0)
    check("polar night -> (None, None)",
          g["sunrise_sunset"](70.0, df_w, 0.0) == (None, None))
    check("polar day -> (0, 24)",
          g["sunrise_sunset"](70.0, df_s, 0.0) == (0.0, 24.0))

    # --- 7. plan_frames -----------------------------------------------------
    pf = g["plan_frames"]
    worst0, worstv_rel = 0.0, 0.0
    for rise, sset in ((5.933, 18.067), (7.45, 16.55), (0.0, 24.0), (11.9, 12.3)):
        for step_min in (5, 10, 30, 60, 120):
            for dur in (0, 30):
                times, frames = pf(rise, sset, step_min, dur, 24.0)
                if times is None:
                    check("plan_frames degenerate only when day < step",
                          abs(sset - rise) < step_min / 60 + 1e-9)
                    continue
                okm = frames[0] == 1 and all(b > a for a, b in
                                             zip(frames, frames[1:]))
                if not okm:
                    check(f"plan_frames monotonic (step {step_min}, dur {dur})",
                          False)
                f0, f1, end = 1, frames[-1], times[-1]
                if f1 > f0:
                    d = max(abs((rise + (f - f0) / (f1 - f0) * (end - rise)) - t)
                            * 60 for t, f in zip(times, frames))
                    if dur == 0:
                        worst0 = max(worst0, d)
                    else:
                        # the intrinsic quantization bound is HALF A FRAME,
                        # whose value in minutes depends on the day length:
                        # normalize before comparing across configurations
                        half_frame = 0.5 * (end - rise) * 60.0 / (f1 - f0)
                        worstv_rel = max(worstv_rel, d / half_frame)
                if dur > 0:
                    check_needed = abs(times[-1] - sset) < 1e-9
                    if not check_needed:
                        check("plan_frames video mode ends on sunset", False)
    check("plan_frames clock sync, one-frame-per-sample mode",
          worst0 < 1e-6, f"max {worst0:.6f} min")
    check("plan_frames clock sync, video mode within half-frame quantization",
          worstv_rel <= 1.0 + 1e-9, f"max {worstv_rel:.3f} half-frames")
    check("plan_frames degenerate day -> (None, None)",
          pf(12.0, 12.0, 10, 30, 24.0) == (None, None))

    # --- 8. Horizon parser ---------------------------------------------------
    lh, ha = g["load_horizon"], g["horizon_at"]

    def parse(text):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                         encoding="utf-8") as f:
            f.write(text)
            name = f.name
        try:
            return lh(name)
        finally:
            os.unlink(name)

    cases = {
        "semicolon + dot":        "0;5.2\n90;1.0\n",
        "semicolon + comma dec":  "0;5,2\n90;1,0\n",
        "comma sep + dot dec":    "0,5.2\n90,1.0\n",      # QGIS/pandas export
        "whitespace":             "0 5.2\n90 1.0\n",
        "tab":                    "0\t5.2\n90\t1.0\n",
        "header line":            "azimuth_deg,horizon_alt_deg\n0,5.2\n90,1.0\n",
        "CRLF":                   "0;5.2\r\n90;1.0\r\n",
    }
    for label, text in cases.items():
        pts = parse(text)
        check(f"horizon parser: {label}",
              pts is not None and abs(pts[0][1] - 5.2) < 1e-9
              and abs(dict(pts)[90.0] - 1.0) < 1e-9)
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     encoding="utf-8-sig") as f:
        f.write("0;5.2\n90;1.0\n")
        bomname = f.name
    pts = lh(bomname)
    os.unlink(bomname)
    check("horizon parser: UTF-8 BOM", pts is not None and len(pts) == 2)
    check("horizon parser: garbage-only file -> None",
          parse("hello\nworld\n") is None)
    # a 360-degree row duplicates azimuth 0 after the modulo: without the
    # dedupe this collapsed the interpolation (bug fixed in 1.5.1)
    pts = parse("0;10\n10;10\n180;0\n350;10\n360;10\n")
    check("horizon: 360-row dedupe", len(pts) == 4
          and abs(pts[0][0]) < 1e-9)
    check("horizon: wrap-around interpolation",
          abs(ha(pts, 0) - 10.0) < 1e-9 and abs(ha(pts, 355) - 10.0) < 1e-9
          and abs(ha(pts, 5) - 10.0) < 1e-9)
    check("horizon: empty profile -> 0.0", ha(None, 123.0) == 0.0)

    # --- 9. 1.5.3 additions --------------------------------------------------
    # 9a. Apparent elevation must be continuous and monotonic through the
    # horizon: at the equator on the equinox the true elevation is a linear
    # function of the hour, so sweeping the hour sweeps the true elevation
    # through [-6, +2] deg across sunset. Before 1.5.3 the refraction cutoff
    # at -1 deg produced a ~0.65 deg jump in the exported apparent elevation.
    df0 = g["day_fraction_of_event"](0, 0.0)
    prev_el, max_jump, mono_ok = None, 0.0, True
    h = 12.0 + (90.0 - 2.0) / 15.0          # true el = +2
    h_end = 12.0 + (90.0 + 6.0) / 15.0      # true el = -6
    while h <= h_end:
        _, el = g["solar_position"](0.0, df0, h, 0.0, True)
        if prev_el is not None:
            if el > prev_el + 1e-9:
                mono_ok = False
            max_jump = max(max_jump, prev_el - el)
        prev_el = el
        h += 0.001                          # 0.015 deg steps in true elevation
    check("refraction: apparent elevation monotonic through horizon", mono_ok)
    check("refraction: no jump at the -1 deg cutoff (fade to -5)",
          max_jump < 0.02, f"max step {max_jump:.4f} deg")
    # 9b. Ambiguous horizon lines (comma as separator AND decimal mark) are
    # parsed unchanged but reported through the warnings channel.
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     encoding="utf-8") as f:
        f.write("180,5,10,2\n270,0,3,4\n90;1.0\n")
        ambname = f.name
    warns = []
    pts = lh(ambname, warns)
    os.unlink(ambname)
    check("horizon: ambiguous comma lines still parsed as before",
          pts is not None and (180.0, 5.0) in pts and (90.0, 1.0) in pts)
    check("horizon: ambiguous comma lines reported in warnings",
          len(warns) == 2, f"{len(warns)} warning(s)")
    warns2 = []
    parse("0;5.2\n90;1.0\n")  # unambiguous formats must not warn
    lhpts = None
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     encoding="utf-8") as f:
        f.write("0;5.2\n90;1,0\n0 5.2\n")
        okname = f.name
    lhpts = lh(okname, warns2)
    os.unlink(okname)
    check("horizon: unambiguous formats produce no warnings",
          lhpts is not None and warns2 == [])

    # --- 10. Golden master ---------------------------------------------------
    # Regression net: freezes every number the add-on shows the user over the
    # whole validity envelope. See make_golden.py.
    try:
        sys.path.insert(0, HERE)
        import make_golden
        gm = os.path.join(HERE, "golden_master.csv")
        if os.path.exists(gm):
            check("golden master byte-identical",
                  open(gm, encoding="utf-8").read() == make_golden.generate(),
                  "run 'python make_golden.py' to regenerate on purpose")
        else:
            check("golden master present", False, "run 'python make_golden.py'")
    except ImportError:
        check("make_golden.py importable", False)

    # --- 11. Compass output (event_azimuths) ---------------------------------
    # The compass is the add-on's only properly archaeoastronomical output and
    # was previously untested.
    ea = g["event_azimuths"]
    h0 = g["event_true_altitude"](0.0, 'UPPER')
    worst = 0.0
    for T in (0.0, T1800BC):
        eps = math.radians(g["obliquity_laskar"](T))
        for lat in (LAT, -LAT, 0.0, 60.0):
            phi = math.radians(lat)
            for key, dec in (('SUMMER', eps), ('SPRING', 0.0), ('WINTER', -eps)):
                got = ea(lat, T).get(key)
                if got is None:
                    continue
                cosA = ((math.sin(dec) - math.sin(math.radians(h0)) * math.sin(phi))
                        / (math.cos(math.radians(h0)) * math.cos(phi)))
                A = math.degrees(math.acos(max(-1.0, min(1.0, cosA))))
                worst = max(worst, abs(got[0] - A), abs(got[1] - (360.0 - A)))
    check("event_azimuths vs closed form (rise and set)", worst < 1e-9,
          f"max {worst:.1e} deg")
    check("event_azimuths: polar day/night events are omitted",
          set(ea(80.0, 0.0)) == {'SPRING'})
    # Above 89.10 deg not even the equinox crosses the horizon, so the result
    # is EMPTY - the case that used to crash Create Compass with
    # "ValueError: max() arg is an empty sequence" when a profile was loaded.
    # The Latitude field reaches 89.9, so this is inside the reachable range.
    check("event_azimuths: empty above the last latitude with any rise/set",
          ea(89.0, 0.0) and not ea(89.2, 0.0) and not ea(-89.9, 0.0),
          "89.0 has the equinox, 89.2 and -89.9 have nothing")

    # --- 12. Horizon parser: data validation ---------------------------------
    # Silent acceptance of unusable values was the main robustness gap of 1.5.3.
    pts = parse("0;nan\n90;inf\n180;1.0\n270;2.0\n")
    check("horizon: non-finite values rejected",
          pts is not None and all(math.isfinite(p[1]) for p in pts),
          f"{pts}")
    warns = []
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     encoding="utf-8") as f:
        f.write("0;95\n180;-95\n90;1.0\n")
        nm = f.name
    lh(nm, warns)
    os.unlink(nm)
    check("horizon: implausible altitudes reported", len(warns) >= 2,
          f"{len(warns)} warning(s)")
    # A skyline has one altitude per azimuth: when a file repeats an azimuth,
    # the ridge is the MAXIMUM, not whichever row happens to sort first.
    pts = parse("10;1.0\n10;9.0\n200;0.0\n")
    check("horizon: duplicate azimuth keeps the highest",
          pts is not None and dict(pts).get(10.0) == 9.0, f"{pts}")
    # Three comma-separated fields are just as ambiguous as four.
    for text, n_exp in (("180,5,10\n90;1.0\n", 1), ("180,10,2\n90;1.0\n", 1)):
        warns = []
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                         encoding="utf-8") as f:
            f.write(text)
            nm = f.name
        lh(nm, warns)
        os.unlink(nm)
        check(f"horizon: 3-field comma line warned ({text.splitlines()[0]})",
              len(warns) == n_exp, f"{len(warns)} warning(s)")

    # --- 13. plan_frames: the requested video length is an upper bound --------
    over = []
    for rise, sset in ((5.9, 18.1), (0.0, 24.0), (4.0, 20.0)):
        for step_min in (1, 5, 10, 30):
            for dur in (1, 2, 5, 30, 120):
                for fps in (24.0, 25.0, 30.0, 60.0):
                    t, fr = pf(rise, sset, step_min, dur, fps)
                    if t is None:
                        continue
                    budget = max(int(round(fps * dur)), len(t))
                    if fr[-1] > budget:
                        over.append((rise, sset, step_min, dur, fps, fr[-1], budget))
    check("plan_frames never exceeds the frame budget", not over,
          f"{len(over)} overrun(s)")

    # --- 14. fmt_h never emits a malformed field -----------------------------
    bad = [t for t in (-1.0, -0.5, -0.001, 0.0, 12.0, 23.999, 24.0, 25.5)
           if "-" in g["fmt_h"](t) or "-" in g["fmt_h"](t, 'AMPM')]
    check("fmt_h: no negative minute field", not bad, f"{bad}")

    # --- 15. Azimuth -> declination (Ruggles 2015, p. 375) -------------------
    if "declination_from_azimuth" in g:
        dfa = g["declination_from_azimuth"]
        worst = 0.0
        for T in (0.0, T1800BC):
            eps = g["obliquity_laskar"](T)
            for lat in (LAT, -LAT, 25.0, 60.0):
                for key, dec in (('SUMMER', eps), ('SPRING', 0.0), ('WINTER', -eps)):
                    got = ea(lat, T).get(key)
                    if got is None:
                        continue
                    # the compass azimuths are those of the Sun's CENTRE at
                    # the true altitude event_true_altitude() defines for a
                    # level horizon: feed that back in and the declination of
                    # the event must come out exactly
                    for az in got:
                        worst = max(worst, abs(dfa(lat, az, g["event_true_altitude"](0.0, 'UPPER')) - dec))
        check("declination_from_azimuth inverts event_azimuths", worst < 1e-9,
              f"max {worst:.1e} deg")
        # Known identity: on a flat horizon, due east indicates declination 0
        # at any latitude (the -0.833 depression is supplied by the caller).
        check("declination: due east on a level horizon -> dec 0",
              all(abs(dfa(la, 90.0, 0.0)) < 1e-12 for la in (0.0, 41.0, -60.0)))
    else:
        check("declination_from_azimuth implemented", False,
              "required by Ruggles 2015 best practice")

    # --- 16. Horizon-aware sunrise/sunset ------------------------------------
    ss = g["sunrise_sunset"]
    try:
        ss(LAT, 0.5, 0.0, None)
        has_hz = True
    except TypeError:
        has_hz = False
    if not has_hz:
        check("sunrise_sunset accepts a horizon profile", False,
              "compass ignores the loaded DEM profile")
    else:
        df_s = g["day_fraction_of_event"](90, T1800BC)
        base = ss(LAT, df_s, T1800BC)
        check("sunrise_sunset: horizon=None is bit-identical to 1.5.3",
              ss(LAT, df_s, T1800BC, None) == base)
        flat = [(a, 0.0) for a in (0.0, 90.0, 180.0, 270.0)]
        r0, s0 = base
        r1, s1 = ss(LAT, df_s, T1800BC, flat)
        check("sunrise_sunset: a flat 0 deg profile reproduces the ideal horizon",
              abs(r1 - r0) * 15 < 0.10 and abs(s1 - s0) * 15 < 0.10,
              f"drift {abs(r1 - r0) * 60:.2f}/{abs(s1 - s0) * 60:.2f} min")
        # A western ridge must delay nothing and anticipate sunset.
        ridge = [(0.0, 0.0), (180.0, 0.0), (240.0, 3.4), (300.0, 3.4), (350.0, 0.0)]
        r2, s2 = ss(LAT, df_s, T1800BC, ridge)
        az_flat, _ = g["solar_position"](LAT, df_s, s0, T1800BC, True)
        az_ridge, _ = g["solar_position"](LAT, df_s, s2, T1800BC, True)
        check("sunrise_sunset: a 3.4 deg western ridge moves the set azimuth > 1 deg",
              abs(az_ridge - az_flat) > 1.0,
              f"{az_flat:.2f} -> {az_ridge:.2f} ({az_ridge - az_flat:+.2f} deg)")
        check("event_azimuths accepts the same profile",
              ea(LAT, T1800BC, ridge)['SUMMER'][1] != ea(LAT, T1800BC)['SUMMER'][1])

    # --- 17. The two reference frames -----------------------------------------
    # scene_bearing() is the ONLY place the north offset is applied, and both
    # the lamp (aim_sun) and the compass geometry go through it. Everything
    # astronomical stays in the true frame; changing the offset must rotate
    # the scene and nothing else. Verified here on the pure function; the
    # end-to-end check lives in the manual Blender checklist.
    sb = g["scene_bearing"]
    check("scene_bearing: offset 0 is the identity",
          all(abs(sb(a, 0.0) - a) < 1e-12 for a in (0.0, 57.3, 180.0, 359.9)))
    check("scene_bearing: wraps into [0, 360)",
          all(0.0 <= sb(a, o) < 360.0
              for a in (0.0, 123.4, 359.9) for o in (-180.0, -137.5, 66.0, 180.0)))
    check("scene_bearing: additive and reversible",
          all(abs(((sb(sb(a, o), -o) - a) + 180) % 360 - 180) < 1e-9
              for a in (0.0, 56.451, 300.099) for o in (66.0, -137.5, 180.0)))
    # A rotation of the frame cannot change a true azimuth: the compass labels
    # and the rise/set instants must be independent of the offset by
    # construction, because none of them ever sees it.
    import inspect
    srcs = {n: inspect.getsource(g[n]) for n in
            ("sunrise_sunset", "event_azimuths", "solar_position",
             "declination_from_azimuth", "horizon_at", "_solve_on_horizon")}
    check("no astronomical function references the north offset",
          not any("north_offset" in v or "scene_bearing" in v for v in srcs.values()),
          "offset leaked into the true frame" )

    # --- 18. Refraction is evaluated at the actual altitude ------------------
    # Until 1.6.0-rc the rise/set depression was a constant -0.833, i.e. 34' of
    # refraction whatever the horizon altitude. Refraction falls off fast:
    # holding it at its horizon value gave an elevated skyline up to 0.35 deg
    # too much depression, ~0.4 deg of azimuth - the same order as the horizon
    # correction it was meant to serve.
    eta, rf = g["event_true_altitude"], g["refraction_saemundsson"]
    r0, r2, r34 = (rf(eta(h, 'UPPER')) * 60 for h in (0.0, 2.0, 3.4))
    check("refraction decreases with horizon altitude",
          r0 > r2 > r34 and r0 > 35.0 and r34 < 16.0,
          f"{r0:.1f}' / {r2:.1f}' / {r34:.1f}' at h = 0 / 2 / 3.4 deg")
    check("refraction inversion is exact",
          all(abs((lambda ht: ht + rf(ht))(g["true_altitude_from_apparent"](ha)) - ha) < 1e-9
              for ha in (-0.5, 0.0, 0.5, 2.0, 5.0, 30.0)))
    # Contact conventions are one semidiameter apart in APPARENT altitude, at
    # any horizon height - that part is geometry and must not drift.
    check("contact conventions stay one semidiameter apart",
          all(abs((eta(h, 'LOWER') + rf(eta(h, 'LOWER')))
                  - (eta(h, 'UPPER') + rf(eta(h, 'UPPER'))) - 32.0 / 60.0) < 1e-9
              for h in (0.0, 1.0, 3.4, 10.0)))
    # One refraction model in the whole add-on: the altitude solar_position()
    # reports at the declared sunrise must be the horizon it was solved for.
    df_e = g["day_fraction_of_event"](0, T1800BC)
    r, _ = g["sunrise_sunset"](LAT, df_e, T1800BC)
    _, el_app = g["solar_position"](LAT, df_e, r, T1800BC, True)
    check("apparent elevation at sunrise = level horizon - semidiameter",
          abs(el_app - (-16.0 / 60.0)) < 1e-6, f"{el_app:+.5f} deg")

    # --- 19. The local-horizon visibility verdict shown in the panel ----------
    # The panel prints "Local horizon: <alt> deg -> above|below" from exactly
    # this comparison: apparent solar elevation against the profile altitude at
    # the Sun's current azimuth. It is the only thing that tells the user the
    # lamp is still lighting a scene the real Sun had already left, so it is
    # asserted here rather than left to a manual check inside Blender.
    def verdict(lat, day_frac, epoch, hz_pts, hour):
        """The panel's readout, rebuilt from the shipped pure functions."""
        az, el = g["solar_position"](lat, day_frac, hour, epoch, True)
        alt = g["horizon_at"](hz_pts, az)
        return alt, ('below' if el < alt else 'above')

    # A 3.4 deg ridge covering the western sky, as at the case-study site.
    ridge = [(0.0, 0.0), (180.0, 0.0), (240.0, 3.4), (300.0, 3.4), (350.0, 0.0)]
    df_s = g["day_fraction_of_event"](90, T1800BC)
    set_i = g["sunrise_sunset"](LAT, df_s, T1800BC)[1]           # ideal horizon
    set_r = g["sunrise_sunset"](LAT, df_s, T1800BC, ridge)[1]    # real skyline
    check("visibility: the Sun is hidden before the astronomical sunset",
          set_r < set_i - 1e-6
          and verdict(LAT, df_s, T1800BC, ridge, set_i)[1] == 'below'
          and verdict(LAT, df_s, T1800BC, ridge, set_r - 0.25)[1] == 'above',
          f"hidden at {set_r:.3f}, astronomical sunset {set_i:.3f} "
          f"({(set_i - set_r) * 60:.0f} min of lamp with no Sun)")
    # Over a simple ridge the verdict must flip exactly once, and the flip must
    # land on the horizon-solved sunset: the same comparison feeds the CSV
    # 'visible_above_local_horizon' column, so a regression here silently
    # corrupts the export too.
    flips, prev, t = 0, verdict(LAT, df_s, T1800BC, ridge, 12.0)[1], 12.0
    t_flip = None
    while t <= set_i:
        now = verdict(LAT, df_s, T1800BC, ridge, t)[1]
        if now != prev:
            flips += 1
            t_flip = t
            prev = now
        t += 1.0 / 60.0
    check("visibility: the verdict flips exactly once, at the real sunset",
          flips == 1 and t_flip is not None and abs(t_flip - set_r) < 1.5 / 60.0,
          f"{flips} transition(s)"
          + (f" at {t_flip:.3f} vs solved {set_r:.3f}" if t_flip else ""))

    # --- 20. sun_direction(): the aim the panel warning has to reproduce ------
    # aim_sun() and sun_is_aimed_at() must clamp identically or the panel would
    # warn every time the sun is below the horizon. Both now go through this
    # one function, which is why it returns a plain tuple: so it can be tested
    # here, outside Blender, without mathutils.
    sd = g["sun_direction"]
    def norm(v):
        return math.sqrt(sum(c * c for c in v))
    check("sun_direction: always a unit vector",
          all(abs(norm(sd(a, e, o)) - 1.0) < 1e-12
              for a in (0.0, 57.3, 180.0, 359.9)
              for e in (-30.0, 0.0, 12.5, 89.9, 90.0, 120.0)
              for o in (0.0, -137.5, 66.0)))
    # Scene convention: +Y is north, +X is east, +Z is up (offset 0).
    check("sun_direction: north/east/up convention",
          all(abs(a - b) < 1e-12 for a, b in zip(sd(0.0, 0.0, 0.0), (0, 1, 0)))
          and all(abs(a - b) < 1e-12 for a, b in zip(sd(90.0, 0.0, 0.0), (1, 0, 0)))
          and abs(sd(0.0, 89.9, 0.0)[2] - math.sin(math.radians(89.9))) < 1e-12)
    # The clamps: below the horizon the lamp stays AT the horizon, and the
    # zenith is capped at 89.9 - so a sun at -5 and one at -30 give the same
    # vector, and 90 gives the same as 89.9.
    check("sun_direction: elevation clamped to [0, 89.9]",
          sd(120.0, -5.0, 0.0) == sd(120.0, -30.0, 0.0) == sd(120.0, 0.0, 0.0)
          and sd(120.0, 90.0, 0.0) == sd(120.0, 120.0, 0.0) == sd(120.0, 89.9, 0.0))
    # The north offset must reach the lamp through scene_bearing() and nowhere
    # else: rotating the frame by o is the same as asking for azimuth az+o.
    check("sun_direction: the offset enters only as a bearing rotation",
          all(all(abs(a - b) < 1e-12 for a, b in
                  zip(sd(az, el, o), sd((az + o) % 360.0, el, 0.0)))
              for az in (0.0, 123.4, 300.1) for el in (0.0, 35.0)
              for o in (-137.5, 66.0, 180.0)))

    # --- summary -------------------------------------------------------------
    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
        sys.exit(1)
    print("All tests passed.")
    sys.exit(0)


if __name__ == "__main__":
    main()

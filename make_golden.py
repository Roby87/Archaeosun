# -*- coding: utf-8 -*-
"""Golden-master generator for the ArchaeoSun computational core.

    python make_golden.py            # regenerate golden_master.csv
    python make_golden.py --check    # compare against the committed file

The golden master freezes the numbers ArchaeoSun actually SHOWS THE USER -
azimuth, elevation, sunrise, sunset and the six compass azimuths - over a
grid that spans the whole declared validity envelope. Its purpose is not to
prove that those numbers are right (that is what test_archaeosun.py does),
but to prove that a change intended for one part of the code did not quietly
move another part.

Discipline: any refactor, bug fix or cleanup that is not meant to change the
output must leave this file byte-identical. When a change IS meant to move
numbers, regenerate the file in the SAME commit and say so in the message,
so that the diff shows exactly which values moved and by how much.

Functions are extracted from archaeosun.py with the ast module (module-level
function definitions only), exactly as the test battery does: the code under
test is the code that ships, not a copy.
"""

import ast
import hashlib
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "archaeosun.py")
GOLDEN = os.path.join(HERE, "golden_master.csv")

# Grid: 6 epochs across the full UI range, 4 events, 9 latitudes from pole to
# pole (including the author's case study and its southern mirror), refraction
# on and off. The readable rows use a 2-hour step, which keeps the file
# diff-able; a SHA-256 of a 15-minute sweep over the same grid is stored in the
# header, so a change too small to land on a printed row is still caught.
YEARS = (-7999, -2999, -1799, 1, 2000, 8000)   # astronomical numbering
EVENTS = (0.0, 90.0, 180.0, 270.0)             # true solar longitude
LATS = (-89.0, -60.0, -41.354613, -23.5, 0.0, 23.5, 41.354613, 60.0, 89.0)
HOURS = tuple(i * 2.0 for i in range(13))
DENSE_HOURS = tuple(i * 0.25 for i in range(97))
FMT = "{:.9f}"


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


def num(x):
    """Deterministic textual form: no -0.0, no locale, no exponent drift."""
    if x is None:
        return ""
    v = float(FMT.format(x))
    if v == 0.0:
        v = 0.0
    return FMT.format(v)


def dense_digest(g):
    """SHA-256 over a 15-minute sweep of the same grid: catches a drift too
    small to show up on the printed 2-hour rows."""
    h = hashlib.sha256()
    for year in YEARS:
        T = g["julian_centuries_from_year"](year)
        for lon in EVENTS:
            df = g["day_fraction_of_event"](lon, T)
            for lat in LATS:
                for refr in (True, False):
                    for t in DENSE_HOURS:
                        az, el = g["solar_position"](lat, df, t, T, refr)
                        h.update((num(az) + "|" + num(el) + "\n").encode())
    return h.hexdigest()


def generate():
    g = load_core()
    out = []
    out.append("# ArchaeoSun golden master - regenerate with: python make_golden.py")
    out.append(f"# dense-sweep-sha256 {dense_digest(g)}")
    out.append("# section;year;event_lon;latitude;hour;refraction;a;b")

    for year in YEARS:
        T = g["julian_centuries_from_year"](year)
        out.append(";".join(["obliquity", str(year), "", "", "", "",
                             num(g["obliquity_laskar"](T)), ""]))
        e, varpi = g["orbital_elements"](T)
        out.append(";".join(["elements", str(year), "", "", "", "",
                             num(e), num(varpi)]))
        for lon in EVENTS:
            df = g["day_fraction_of_event"](lon, T)
            out.append(";".join(["day_fraction", str(year), num(lon), "", "", "",
                                 num(df), ""]))
            for lat in LATS:
                rise, sset = g["sunrise_sunset"](lat, df, T)
                out.append(";".join(["riseset", str(year), num(lon), num(lat),
                                     "", "", num(rise), num(sset)]))
                for refr in (True, False):
                    for h in HOURS:
                        az, el = g["solar_position"](lat, df, h, T, refr)
                        out.append(";".join(["sunpos", str(year), num(lon),
                                             num(lat), num(h),
                                             "1" if refr else "0",
                                             num(az), num(el)]))
        for lat in LATS:
            for key, (az_r, az_s) in sorted(g["event_azimuths"](lat, T).items()):
                out.append(";".join(["compass", str(year), key, num(lat), "", "",
                                     num(az_r), num(az_s)]))
    return "\n".join(out) + "\n"


def main():
    text = generate()
    if "--check" in sys.argv:
        if not os.path.exists(GOLDEN):
            print("golden_master.csv missing - run without --check first")
            sys.exit(2)
        old = open(GOLDEN, encoding="utf-8").read()
        if old == text:
            print(f"golden master OK ({len(text.splitlines())} lines, byte-identical)")
            sys.exit(0)
        oldl, newl = old.splitlines(), text.splitlines()
        diff = [(i, a, b) for i, (a, b) in enumerate(zip(oldl, newl), 1) if a != b]
        print(f"GOLDEN MASTER CHANGED: {len(diff)} line(s) differ "
              f"({len(oldl)} -> {len(newl)} lines)")
        for i, a, b in diff[:20]:
            print(f"  line {i}\n    was: {a}\n    now: {b}")
        if len(diff) > 20:
            print(f"  ... and {len(diff) - 20} more")
        sys.exit(1)
    open(GOLDEN, "w", encoding="utf-8", newline="\n").write(text)
    print(f"written {GOLDEN} ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()

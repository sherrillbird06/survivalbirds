"""Numbers for the v2 log house test piece.

From build_town.py's House (the job-1 house's layout, unchanged): floor g0 1.6, storey 10.4,
window opening 3.6 x 6.2 with its sill 2.6 above the floor, roof pitch 0.62 rad; the terrace unit's
front windows sit at 0.25 / 0.75 of its 17-stud front (first one 4.25 from the corner).
From the Tomsk photo (report table): about 12 courses per storey, round logs, boarded corners,
cream carved surrounds, a deep eave. Everything else marked "own".
"""

import math

G0 = 1.6
STOREY = 10.4
# Owner's call 2026-12-17 (review round 2: the glass read squat at 1:1.8; photo 1:2.3): the test
# piece's opening is 3.0 x 6.6 (1:2.2), not the job-1 house plan's 3.6 x 6.2.
WIN_W, WIN_H = 3.0, 6.6
SX, SZ = WIN_W / 3.6, WIN_H / 6.2  # the surround and frames were drawn for 3.6 x 6.2
SILL_ABOVE_FLOOR = 2.6
WIN_X = 4.25  # opening centre from the corner along the front
WIN_Z0 = G0 + SILL_ABOVE_FLOOR  # 4.2
WIN_Z1 = WIN_Z0 + WIN_H  # 10.4
PITCH = 0.62  # rad (35.5 deg)

FRONT_LEN = 9.0  # x 0..9 (the test piece's front wall)
SIDE_LEN = 8.0  # y 0..8 (the side, gable wall)

PLINTH_TOP = 0.6
BEAM_TOP_FRONT = 1.5
BEAM_TOP_SIDE = 1.92  # the side wall's courses sit half a pitch higher (corner joint)
LOG_TOP = 16.5  # one storey plus the courses to lift the eave over the window's crown (report)
D_BOTTOM, D_TOP = 1.10, 0.95  # log diameters, bottom courses thickest (USFS); photo: ~12/storey

EAVE_OVER = 2.8  # eave overhang (owner's call 2026-12-17: deeper; photo: deep cornice on brackets)
EAVE_SOFFIT_Z = 15.3  # 1.3 over the taller surround's crown (14.02), room for the brackets
CORNICE_H = 1.1  # the pierced cornice board on the eave edge, soffit to roof edge
VERGE_OVER = 1.85  # gable overhang from the side log face (clears the corner casing)
ZR0 = EAVE_SOFFIT_Z + CORNICE_H + math.tan(0.62) * EAVE_OVER  # roof at the front wall face (y = 0)
TAN = math.tan(PITCH)
SEAM_STEP = 2.0  # standing seams (sheet 1.8-2.1)
SHEET_LEN = 5.0  # roof iron sheet length up the slope (1.42 m)

CASING_OUT = 0.32  # corner boards' front, out from the log face
CASING_W = 1.35  # each casing face reaches this far along its wall from the log face line

SURROUND_SCALE = 0.93  # photo studs -> game studs (carving_svg.SCALE)


def roof_z(y):
    """Top of the roof iron above a point y (front wall face y = 0, house inside y > 0)."""
    return ZR0 + TAN * y

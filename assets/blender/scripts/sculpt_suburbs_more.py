"""Five more plans for the Suburbs' log houses (O1), so that no two neighbours on a lane are the same house. They are put
together from the parts sculpt_suburbs_house.py and build_suburbs_house.py bake, so they wear the first houses' sheets.

    blender -b --factory-startup --python assets/blender/scripts/sculpt_suburbs_more.py -- pieces | scene <name>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_house as B
import sculpt_suburbs_house as S
from suburbs_lib import GROUPS, SCENES, group, main

PARTS = dict(GROUPS)  # the sculpted groups; the plain ones were cleared, so their parts are named again below
GROUPS.clear()
SCENES.clear()

# name, width, depth, seed, window trim, each window's state, roof sheets lost, the porch's side (Blender's x runs the other way)
HOUSES = [
    ("D", 20, 32, 13, 1, ("shut", "whole", "whole", "broken", "whole", "whole", "shut"), ((-1, 5),), -1),
    ("E", 27, 36, 17, 2, ("whole", "whole", "broken", "whole", "boarded", "whole", "whole"), (), 1),
    ("F", 24, 33, 21, 0, ("boarded", "boarded", "whole", "whole", "broken", "shut", "whole"), ((1, 2), (1, 3)), 1),
    ("G", 21, 35, 26, 2, ("whole", "shut", "shut", "whole", "whole", "broken", "whole"), (), -1),
    ("H", 26, 34, 31, 1, ("broken", "whole", "whole", "shut", "whole", "whole", "boarded"), ((-1, 1),), -1),
]


def only(house, *ends):
    def build(atlas):
        for plan in HOUSES:
            yield from house(atlas, *plan, ends)

    return build


group("Izba2_Logs", PARTS["Izba_Logs"], only(S.house, "Walls"))
group("Izba2_Trim", PARTS["Izba_Trim"], only(S.house, "Trim"))
group("Izba2_Cover", PARTS["Izba_Cover"], only(S.house, "Roof", "Base"))
group("House2_Logs", B.TIMBERS, only(B.house, "Walls", "Inside"))
group("House2_Cover", B.COVER, only(B.house, "Base"))

ALL = {f"Izba2{sheet[4:]}": ends for sheet, ends in S.ALL.items()}
ROWS = lambda n, x=0: [(sheet, f"Izba_{n}_{end}", (x, 0, 0), 0) for sheet, ends in ALL.items() for end in ends]  # noqa: E731
SCENES["izba_more"] = ([*ROWS("D"), *ROWS("E", 42), *ROWS("F", 84)], (30, -78, 12), (42, 0, 8), 28)
SCENES["izba_more2"] = ([*ROWS("G"), *ROWS("H", 42)], (6, -62, 9), (20, 0, 8), 28)

if __name__ == "__main__":
    main()

"""The weapon holds the clips start and end on, from Config/WeaponHolds and Config/Weapons, with the
UpperTorso turn Util/Pose applies at each (captured from the game's Pose module in Studio,
2026-11-19, standing still, look level). `python clip_holds.py` inside Blender checks the port of the
solver against the joint transforms captured at the same time."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim_lib import Hold, cf, deg, from_components, rot, rx, ry, solve_left_point, solve_right  # noqa: E402

# Root and Waist transforms (stance offsets and the shoulder turn) from Util/Pose
CAPTURED = {
    "R4Carbine": {
        False: {"Root": [0, -0.07, 0, 1, -0, 0, 0, 0.9999, 0.0122, -0, -0.0122, 0.9999],
                "Waist": [0, 0, 0, 0.5736, -0, -0.8192, 0, 1, -0, 0.8192, 0, 0.5736],
                "RightShoulder": [0, 0, 0, 0.3952, 0.3585, 0.8457, 0.0758, 0.9048, -0.419, -0.9155, 0.2297, 0.3304],
                "RightElbow": [0, 0, 0, 0.8397, -0.1132, 0.5311, 0.5431, 0.175, -0.8213, -0, 0.978, 0.2084],
                "RightWrist": [0, 0, 0, 0.8295, 0.0551, -0.5557, 0.1023, 0.9633, 0.2483, 0.549, -0.2628, 0.7934],
                "LeftShoulder": [0, 0, 0, 0.8545, -0.438, -0.2792, -0.0195, 0.5102, -0.8599, 0.5191, 0.7402, 0.4274],
                "LeftElbow": [0, 0, 0, 0.8399, 0.4275, -0.3345, -0.5428, 0.6615, -0.5176, 0, 0.6162, 0.7876]},
        True: {"Root": [0, -0.12, 0, 1, -0, 0, 0, 0.9998, 0.0209, -0, -0.0209, 0.9998],
               "Waist": [0, 0, 0, 0.5736, -0, -0.8192, 0, 1, -0, 0.8192, 0, 0.5736],
               "RightShoulder": [0, 0, 0, 0.1421, 0.5022, 0.853, 0.0614, 0.8556, -0.5139, -0.9879, 0.1254, 0.0908],
               "RightElbow": [0, 0, 0, 0.8397, -0.0486, 0.5409, 0.5431, 0.0751, -0.8363, -0, 0.996, 0.0895],
               "RightWrist": [0, 0, 0, 0.8486, -0.1264, -0.5137, 0.3839, 0.8153, 0.4336, 0.364, -0.5651, 0.7404],
               "LeftShoulder": [0, 0, 0, 0.9615, -0.1821, -0.2059, -0.0224, 0.6947, -0.719, 0.2739, 0.6959, 0.6638],
               "LeftElbow": [0, 0, 0, 0.8399, 0.1075, -0.532, -0.5428, 0.1663, -0.8233, 0, 0.9802, 0.198]},
    },
    "P9Sidearm": {
        False: {"Root": [0, -0.07, 0, 1, -0, 0, 0, 0.9999, 0.0122, -0, -0.0122, 0.9999],
                "Waist": [0, 0, 0, 0.9703, -0, -0.2419, 0, 1, -0, 0.2419, 0, 0.9703],
                "RightShoulder": [0, 0, 0, 0.4415, 0.543, 0.7144, -0.0654, 0.8135, -0.5779, -0.8949, 0.2084, 0.3946],
                "RightElbow": [0, 0, 0, 0.8397, -0.2495, 0.4823, 0.5431, 0.3858, -0.7458, -0, 0.8882, 0.4595],
                "RightWrist": [0, 0, 0, 0.8002, -0.463, -0.3812, 0.5537, 0.8145, 0.1732, 0.2303, -0.3497, 0.9081],
                "LeftShoulder": [0, 0, 0, 0.3947, -0.6563, -0.643, 0.1389, 0.7344, -0.6643, 0.9083, 0.1729, 0.381],
                "LeftElbow": [0, 0, 0, 0.8399, 0.3034, -0.45, -0.5428, 0.4695, -0.6964, 0, 0.8291, 0.5591]},
        True: {"Root": [0, -0.12, 0, 1, -0, 0, 0, 0.9998, 0.0209, -0, -0.0209, 0.9998],
               "Waist": [0, 0, 0, 0.9976, -0, -0.0698, 0, 1, -0, 0.0698, 0, 0.9976],
               "RightShoulder": [0, 0, 0, 0.3584, 0.7744, 0.5214, 0.0546, 0.5401, -0.8398, -0.932, 0.3294, 0.1513],
               "RightElbow": [0, 0, 0, 0.8397, -0.444, 0.3127, 0.5431, 0.6865, -0.4835, 0, 0.5758, 0.8176],
               "RightWrist": [0, 0, 0, 0.7618, -0.5589, -0.3275, 0.6204, 0.7749, 0.1208, 0.1863, -0.2953, 0.9371],
               "LeftShoulder": [0, 0, 0, 0.4726, -0.607, -0.6388, -0.0658, 0.6986, -0.7125, 0.8788, 0.3788, 0.2902],
               "LeftElbow": [0, 0, 0, 0.8399, 0.3172, -0.4404, -0.5428, 0.4908, -0.6816, 0, 0.8115, 0.5844]},
    },
}


def ut_rotation(weapon_id, aiming):
    c = CAPTURED[weapon_id][aiming]
    return rot(from_components(c["Root"])) @ rot(from_components(c["Waist"]))


RIFLE = Hold(
    hip_grip=cf(0.95, 0.24, -0.75), aim_grip=cf(0.55, 0.42, -0.8), yaw_hip=55, yaw_aim=55,
    support=(0, 0.08, -1.12), tool_grip=cf(0, -0.1, 0.05),
    waist_root_rotation={a: ut_rotation("R4Carbine", a) for a in (False, True)},
)
PISTOL = Hold(
    hip_grip=cf(0.45, 0.12, -1.35), aim_grip=cf(0.1, 0.34, -1.6), yaw_hip=14, yaw_aim=4,
    support=(-0.08, -0.12, 0.1), tool_grip=cf(0, -0.05, 0),
    waist_root_rotation={a: ut_rotation("P9Sidearm", a) for a in (False, True)},
)
HOLDS = {"R4Carbine": RIFLE, "P9Sidearm": PISTOL}


def base_pose(weapon_id, aiming):
    """The joint transforms of the hold, from the ported solver."""
    from mathutils import Vector
    hold = HOLDS[weapon_id]
    weapon = hold.weapon(aiming)
    t = solve_right(weapon, hold, aiming)
    t.update(solve_left_point(weapon @ Vector(hold.support), hold, aiming))
    return t, weapon


def check():
    worst = 0.0
    for wid in HOLDS:
        for aiming in (False, True):
            t, _ = base_pose(wid, aiming)
            for j in ("RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow"):
                want = from_components(CAPTURED[wid][aiming][j]).to_3x3()
                got = t[j].to_3x3()
                err = max(abs(want[r][c] - got[r][c]) for r in range(3) for c in range(3))
                worst = max(worst, err)
                if err > 0.01:
                    print("MISMATCH", wid, aiming, j, round(err, 4))
    print("PORT CHECK worst element error", round(worst, 5))


if __name__ == "__main__":
    check()


# The knife is held like a pistol (Config/Weapons class "Pistol", grip CFrame.new(0, -0.05, 0)); at
# rest Util/Pose raises the free left arm as a loose fist: shoulder Angles(0, -28, 0) * pitch 52,
# elbow pitch 92 (captured from the game's Pose module, 2026-11-19).
HOLDS["Knife"] = PISTOL
CAPTURED["Knife"] = CAPTURED["P9Sidearm"]
KNIFE_LEFT_REST = {
    "LeftShoulder": ry(math.radians(-28)) @ rx(math.radians(52)),
    "LeftElbow": rx(math.radians(92)),
    "LeftWrist": rot(cf()),
}

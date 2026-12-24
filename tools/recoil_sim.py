"""Simulates a weapon's recoil, spread and bloom as WeaponController/CameraController apply them,
and reports how many rounds land on a chest-sized target (2 x 1.6 studs) at a range.

    python tools/recoil_sim.py

Edit WEAPONS below to try values; mirror the result into src/shared/Config/Weapons.luau.
Each weapon is scored on the situations it's for (SCENARIOS): aimed or from the hip, at a
range, firing as fast as it allows ("mash"), paced ("paced", one round every `pace` seconds),
in 5-round bursts that re-aim between ("burst5") or a whole magazine ("spray"), with and without
the player pulling down half the climb.
"""
import math, random, statistics

DT = 1 / 240
SPRING_F, SPRING_D = 24, 0.8
RECOVERY = 4.5  # Config/Camera RECOIL_RECOVERY (7 before G1, the Tarkov weight pass)

# The G1 numbers (SHEET: GUNPLAY (TARKOV WEIGHT)): automatics climb x1.3, every first shot x1.2,
# slower recovery, plus the breath sway while aimed (`breath`, degrees, rested).
WEAPONS = {
    "R4": dict(rpm=750, mag=30, ads=0.7, pitch=0.52, yaw=0.2, climb=0.06, climbMax=2.4, drift=0.25,
               first=0.6, reset=0.28, keep=0.45, spread_ads=0.22, spread_hip=2.6, perShot=0.1,
               maxBloom=1.4, recovery=6, breath=0.08),
    "P9": dict(rpm=400, mag=12, ads=0.75, pitch=1.3, yaw=0.45, climb=0.05, climbMax=1.3, drift=0,
               first=1.2, reset=0.22, keep=0.25, spread_ads=0.32, spread_hip=1.0, perShot=0.55,
               maxBloom=2.0, recovery=8, breath=0.1),
    "K91": dict(rpm=46, mag=5, ads=0.55, pitch=4.5, yaw=0.8, climb=0, climbMax=1, drift=0,
                first=1.2, reset=0.3, keep=0.2, spread_ads=0.02, spread_hip=4.5, perShot=0,
                maxBloom=0, recovery=10, breath=0.12),
}
# Before G1, for the comparison table.
BEFORE = {
    "R4": dict(WEAPONS["R4"], pitch=0.4, first=0.5, breath=0, recovery_cam=7),
    "P9": dict(WEAPONS["P9"], first=1, breath=0, recovery_cam=7),
    "K91": dict(WEAPONS["K91"], first=1, breath=0, recovery_cam=7),
}

# (pattern, aimed, distance, pace)
SCENARIOS = {
    "R4": [("paced", True, 30, 0.35), ("burst5", True, 30, 0), ("spray", True, 30, 0), ("spray", True, 25, 0)],
    "P9": [("paced", False, 12, 0.35), ("mash", False, 12, 0), ("paced", True, 25, 0.35),
           ("mash", True, 25, 0), ("paced", True, 50, 0.4)],
    "K91": [("paced", True, 100, 1.4), ("paced", True, 200, 1.4), ("mash", True, 100, 0), ("paced", False, 20, 1.4),
            ("mash", True, 25, 0)],
}

def run(w, pattern, comp, rng, distance=30, aimed=True, pace=0.35, impacts=None):
    interval = 60 / w["rpm"]
    resets = set()
    if pattern == "paced":
        times = [i * max(pace, interval) for i in range(w["mag"])]
        resets = set(range(1, len(times)))  # paced, aimed fire: the player re-acquires each shot
    elif pattern == "burst5":
        times = []
        t = 0
        for b in range(4):
            for i in range(5):
                times.append(t + i * interval)
            t += 5 * interval + 0.5
        resets = set(range(5, len(times), 5))  # the player re-centres between bursts
    else:  # mash / spray: as fast as it fires
        times = [i * interval for i in range(w["mag"])]
    ads = w["ads"] if aimed else 1
    recovery = w.get("recovery_cam", RECOVERY)
    sway_amp = w.get("breath", 0) if aimed else 0
    sway_phase = rng.random() * 2 * math.pi
    base_spread = w["spread_ads"] if aimed else w["spread_hip"]
    perm = [0.0, 0.0]  # pitch, yaw degrees kept in the aim
    target = [0.0, 0.0]  # transient target the spring chases
    pos = [0.0, 0.0]; vel = [0.0, 0.0]
    bloom = 0.0
    chain = 0; last = -1e9; side = 1
    hits = 0
    t = 0.0; i = 0
    end = times[-1] + 0.01
    while t <= end:
        for k in range(2):
            acc = SPRING_F ** 2 * (target[k] - pos[k]) - 2 * SPRING_D * SPRING_F * vel[k]
            vel[k] += acc * DT; pos[k] += vel[k] * DT
            target[k] *= math.exp(-recovery * DT)
        bloom = max(0.0, bloom - w["recovery"] * DT)
        if comp > 0:
            perm[0] -= min(perm[0], comp * perm[0] * 6 * DT)
        while i < len(times) and times[i] <= t:
            if i in resets:
                perm = [0.0, 0.0]
            spread = base_spread + bloom
            r = math.sqrt(rng.random()) * spread; th = rng.random() * 2 * math.pi
            a = t * 2 * math.pi / 4 + sway_phase  # Util/GunFeel.breath, rested
            ap = perm[0] + pos[0] + r * math.sin(th) + sway_amp * 0.5 * math.sin(2 * a)
            ay = perm[1] + pos[1] + r * math.cos(th) + sway_amp * math.sin(a)
            y = math.tan(math.radians(ap)) * distance
            x = math.tan(math.radians(ay)) * distance
            if impacts is not None:
                impacts.append((x, y))
            if abs(y) <= 0.8 and abs(x) <= 1.0:
                hits += 1
            bloom = min(w["maxBloom"], bloom + w["perShot"])
            if t - last > w["reset"]:
                chain = 0
                if rng.random() < 0.5: side = -side
            chain += 1; last = t
            if rng.random() < 0.12: side = -side
            climb = min(w["climbMax"], 1 + w["climb"] * (chain - 1))
            first = w["first"] if chain == 1 else 1
            scale = ads * climb * first
            kp = w["pitch"] * scale
            ky = (rng.uniform(-1, 1) * w["yaw"] + w["drift"] * side) * scale
            perm[0] += kp * w["keep"]; perm[1] += ky * w["keep"]
            target[0] += kp * (1 - w["keep"]); target[1] += ky * (1 - w["keep"])
            i += 1
        t += DT
    return hits / len(times)

def score(name, w, runs=100, seed=1):
    rng = random.Random(seed)
    out = {}
    for pattern, aimed, distance, pace in SCENARIOS[name]:
        for comp in (0, 0.5):
            key = f"{pattern} {'ADS' if aimed else 'hip'} {distance}st pull {comp}"
            out[key] = sum(run(w, pattern, comp, rng, distance, aimed, pace) for _ in range(runs)) / runs
    return out

def group(points):
    """The numbers a test range measures: climb, sideways SD and range (studs), chest hits."""
    xs = [x for x, _ in points]; ys = [y for _, y in points]
    return dict(climb=max(ys) - min(ys), sd=statistics.pstdev(xs), range=max(xs) - min(xs),
                chest=sum(abs(y) <= 0.8 and abs(x) <= 1.0 for x, y in points))

def spray_group(name, distance=25, runs=400, seed=1):
    """A whole magazine held down with no pull: (5th percentile, median, 95th) of each number."""
    rng = random.Random(seed)
    results = []
    for _ in range(runs):
        points = []
        run(WEAPONS[name], "spray", 0, rng, distance, impacts=points)
        results.append(group(points))
    def spread(key):
        values = sorted(result[key] for result in results)
        return tuple(values[int(len(values) * q)] for q in (0.05, 0.5, 0.95))
    return {key: spread(key) for key in results[0]}

def main():
    print(f"{'gun':4s} {'scenario':32s} {'before':>7s} {'G1':>7s}")
    for name, w in WEAPONS.items():
        old = score(name, BEFORE[name])
        for key, v in score(name, w).items():
            print(f"{name:4s} {key:32s} {old[key]*100:6.1f}% {v*100:6.1f}%")
    print("\nR4, 30 rounds held at 25 studs, no pull (5% / median / 95% of 400 magazines)")
    for key, (low, middle, high) in spray_group("R4").items():
        print(f"  {key:6s} {low:6.2f} {middle:6.2f} {high:6.2f}")

if __name__ == "__main__":
    main()

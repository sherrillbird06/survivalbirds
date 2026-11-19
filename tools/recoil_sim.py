"""Simulates a weapon's recoil, spread and bloom as WeaponController/CameraController apply them,
and reports how many rounds land on a chest-sized target (2 x 1.6 studs) at a range.

    python tools/recoil_sim.py

Edit WEAPONS below to try values; mirror the result into src/shared/Config/Weapons.luau.
Patterns: "taps" (one round every 0.35 s), "burst5" (5 rounds, 0.5 s pause), "spray" (a whole
magazine), each with no compensation and with the player pulling down half the climb.
"""
import math, random

DT = 1 / 240
SPRING_F, SPRING_D, RECOVERY = 24, 0.8, 7

WEAPONS = {
    "R4": dict(rpm=750, mag=30, ads=0.7, pitch=0.4, yaw=0.2, climb=0.06, climbMax=2.4, drift=0.25,
               first=0.5, reset=0.28, keep=0.45, spread_ads=0.22, perShot=0.1, maxBloom=1.4, recovery=6),
}

def run(w, pattern, comp, rng, distance=30):
    interval = 60 / w["rpm"]
    if pattern == "taps":
        times = [i * 0.35 for i in range(10)]
    elif pattern == "burst5":
        times = []
        t = 0
        for b in range(4):
            for i in range(5):
                times.append(t + i * interval)
            t += 5 * interval + 0.5
        resets = set(range(5, len(times), 5))  # the player re-centres between bursts
    else:
        times = [i * interval for i in range(w["mag"])]
        resets = set()
    if pattern == "taps":
        resets = set()
    perm = [0.0, 0.0]  # pitch, yaw degrees kept in the aim
    target = [0.0, 0.0]  # transient target the spring chases
    pos = [0.0, 0.0]; vel = [0.0, 0.0]
    bloom = 0.0
    chain = 0; last = -1e9; side = 1
    hits = 0
    t = 0.0; i = 0
    end = times[-1] + 0.01
    while t <= end:
        # spring toward target, target decays
        for k in range(2):
            acc = SPRING_F ** 2 * (target[k] - pos[k]) - 2 * SPRING_D * SPRING_F * vel[k]
            vel[k] += acc * DT; pos[k] += vel[k] * DT
            target[k] *= math.exp(-RECOVERY * DT)
        bloom = max(0.0, bloom - w["recovery"] * DT)
        # the player pulls down a share of the kept climb, smoothly
        if comp > 0:
            pull = min(perm[0], comp * perm[0] * 6 * DT)
            perm[0] -= pull
        while i < len(times) and times[i] <= t:
            if i in resets:
                perm = [0.0, 0.0]
            # the shot leaves where the aim is now, plus spread
            spread = w["spread_ads"] + bloom
            r = math.sqrt(rng.random()) * spread; th = rng.random() * 2 * math.pi
            ap = perm[0] + pos[0] + r * math.sin(th)
            ay = perm[1] + pos[1] + r * math.cos(th)
            y = math.tan(math.radians(ap)) * distance
            x = math.tan(math.radians(ay)) * distance
            if abs(y) <= 0.8 and abs(x) <= 1.0:
                hits += 1
            # recoil
            bloom = min(w["maxBloom"], bloom + w["perShot"])
            if t - last > w["reset"]:
                chain = 0
                if rng.random() < 0.5: side = -side
            chain += 1; last = t
            if rng.random() < 0.12: side = -side
            climb = min(w["climbMax"], 1 + w["climb"] * (chain - 1))
            first = w["first"] if chain == 1 else 1
            scale = w["ads"] * climb * first
            kp = w["pitch"] * scale
            ky = (rng.uniform(-1, 1) * w["yaw"] + w["drift"] * side) * scale
            perm[0] += kp * w["keep"]; perm[1] += ky * w["keep"]
            target[0] += kp * (1 - w["keep"]); target[1] += ky * (1 - w["keep"])
            i += 1
        t += DT
    return hits / len(times)

def main():
    rng = random.Random(1)
    for name, w in WEAPONS.items():
        for pattern in ("taps", "burst5", "spray"):
            for comp in (0, 0.5):
                avg = sum(run(w, pattern, comp, rng) for _ in range(200)) / 200
                print(f"{name} {pattern:6s} pull-down {comp:.1f}: {avg*100:5.1f}% on target at 30 studs")

main()

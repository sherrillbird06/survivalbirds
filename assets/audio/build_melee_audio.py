"""Synthesizes the melee sounds (Config/Audio MELEE) into assets/audio/melee, 16-bit mono WAV.

    python assets/audio/build_melee_audio.py

Three variants each of the knife's, the scrap machete's and the pipe club's whoosh, and of their
hits on a body, a head, wood, concrete and metal. All noise and oscillators, as build_audio.py,
whose tools it uses; it doesn't touch that script's files.
"""

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import build_audio as ba
from build_audio import at, band, decay, fit, noise, one_pole, room, t_of, tone

ba.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "melee")

# seconds, where the air noise sits (Hz, start -> peak), how sharply it swells, a low body to it
SWING = {
    "Knife": dict(seconds=0.17, low=2200, high=6500, body=0.0),
    "ScrapMachete": dict(seconds=0.27, low=1100, high=4200, body=0.12),
    "PipeClub": dict(seconds=0.46, low=170, high=720, body=0.75),
}


def swept(seconds, low, high):
    """Air noise whose band climbs to `high` as the blade passes, then falls away."""
    n = int(seconds * ba.RATE)
    slow, mid, fast = (band(noise(seconds), low * k, low * k * 1.8) for k in (1.0, (high / low) ** 0.5, high / low / 1.6))
    x = np.linspace(0, 1, n)
    rise = np.exp(-((x - 0.58) / 0.2) ** 2)
    out = np.zeros(n)
    for layer, centre in ((slow, 0.35), (mid, 0.5), (fast, 0.6)):
        out += layer / (np.abs(layer).max() + 1e-9) * np.exp(-((x - centre) / 0.19) ** 2)
    return out * (0.35 + rise)


def swing(weapon, vary):
    p = SWING[weapon]
    seconds = p["seconds"] * vary
    out = swept(seconds, p["low"] / vary, p["high"] / vary)
    if p["body"]:
        t = t_of(seconds)
        x = t / seconds
        pitch = (82 if weapon == "PipeClub" else 190) / vary * (1 + 0.35 * np.exp(-((x - 0.55) / 0.2) ** 2))
        out += np.sin(2 * np.pi * np.cumsum(pitch) / ba.RATE) * np.exp(-((x - 0.55) / 0.2) ** 2) * p["body"]
    return out


def ring(freqs, tau, seconds, vary):
    return sum(tone(seconds, f * vary, tau / (1 + i * 0.45), i * 1.3) / (1 + i * 0.7) for i, f in enumerate(freqs))


def tick(cut, tau, seconds=0.05):
    return one_pole(noise(seconds), cut, high=True) * decay(seconds, tau, 0.0002)


def thud(hz, tau, vary, seconds=0.3):
    t = t_of(seconds)
    pitch = hz * vary * (1 + 0.9 * np.exp(-t / 0.015))
    return np.sin(2 * np.pi * np.cumsum(pitch) / ba.RATE) * np.exp(-t / tau)


def wet(seconds, low, high, tau, attack):
    return band(noise(seconds), low, high) * decay(seconds, tau, attack)


def crunch(count, spread, low, high):
    """Small breaks one after another: bone."""
    out = np.zeros(int((spread + 0.06) * ba.RATE))
    for _ in range(count):
        start = int(ba.rng.uniform(0, spread) * ba.RATE)
        snap = band(noise(0.03), low, high) * decay(0.03, 0.004, 0.0002) * ba.rng.uniform(0.4, 1)
        out[start : start + len(snap)] += snap
    return out


def flesh(weapon, vary):
    if weapon == "Knife":  # a stab: a small punch, then wet
        return fit(thud(170, 0.016, vary, 0.12) * 0.8, tick(2500, 0.003) * 0.5, at(wet(0.13, 1500, 5000, 0.028, 0.006) * 1.5, 0.012))
    if weapon == "ScrapMachete":  # a slice drawn through, a short thud under it
        return fit(wet(0.24, 900, 5200, 0.06, 0.018) * 2.0, thud(120, 0.03, vary, 0.2) * 0.9, at(wet(0.12, 500, 1800, 0.03, 0.008), 0.05))
    return fit(thud(62, 0.075, vary, 0.4) * 1.5, one_pole(noise(0.2), 420) * decay(0.2, 0.035) * 2.2, at(crunch(7, 0.07, 500, 2200) * 0.5, 0.015))


def head(weapon, vary):
    if weapon == "Knife":
        return fit(flesh(weapon, vary) * 0.7, ring((2900, 4300), 0.008, 0.08, vary) * 0.9)
    if weapon == "ScrapMachete":
        return fit(flesh(weapon, vary) * 0.7, ring((1350, 2150), 0.016, 0.12, vary) * 0.9, crunch(4, 0.03, 1200, 4500) * 0.6)
    return fit(flesh(weapon, vary) * 0.8, ring((520, 910), 0.022, 0.16, vary) * 0.6, crunch(16, 0.1, 700, 3400) * 1.4)


def wood(weapon, vary):
    if weapon == "Knife":
        return fit(tick(2200, 0.003) * 0.6, ring((980, 1720), 0.012, 0.1, vary))
    if weapon == "ScrapMachete":  # it bites and stays
        return fit(tick(1500, 0.004) * 0.9, ring((430, 860, 1500), 0.022, 0.18, vary), at(crunch(6, 0.05, 900, 3800) * 0.6, 0.008))
    return fit(ring((165, 335, 610), 0.05, 0.35, vary) * 1.2, one_pole(noise(0.12), 700) * decay(0.12, 0.02) * 1.2)


def hard(weapon, vary):  # concrete
    if weapon == "Knife":
        return fit(tick(3500, 0.003), ring((4100, 6300), 0.02, 0.12, vary) * 0.35)
    if weapon == "ScrapMachete":  # a scrape, and the blade rings a little
        return fit(tick(2000, 0.005), at(wet(0.2, 2400, 7500, 0.06, 0.012) * 1.1, 0.006), ring((1650, 2980, 4700), 0.08, 0.4, vary) * 0.45)
    return fit(one_pole(noise(0.15), 900) * decay(0.15, 0.025) * 1.8, ring((310, 790, 1340), 0.07, 0.4, vary) * 0.7, at(crunch(8, 0.08, 1000, 4000) * 0.3, 0.02))


def metal(weapon, vary):  # metal on metal
    if weapon == "Knife":  # a light clink
        return fit(tick(4500, 0.002) * 0.6, ring((3300, 5200, 7900), 0.045, 0.25, vary))
    if weapon == "ScrapMachete":  # a clang with a clear ring, gone in about half a second
        return fit(tick(2500, 0.004) * 0.8, ring((1180, 2060, 3270, 4800), 0.14, 0.7, vary))
    return fit(one_pole(noise(0.08), 1200) * decay(0.08, 0.012), ring((235, 610, 1130, 1790), 0.21, 1.0, vary) * 1.2)


KINDS = {"Swing": swing, "Flesh": flesh, "Head": head, "Wood": wood, "Hard": hard, "Metal": metal}
VARY = (1.0, 0.94, 1.07)


def build(job):
    seed, weapon, kind, index = job
    ba.rng = np.random.default_rng(seed)
    signal = KINDS[kind](weapon, VARY[index])
    if kind != "Swing":
        signal = room(signal, tail=0.2, amount=0.08)
    ba.save(f"{weapon}_{kind}{index + 1}", signal, peak=0.8)


if __name__ == "__main__":
    jobs = [(3100 + n, weapon, kind, index) for n, (weapon, kind, index) in enumerate(
        (w, k, i) for w in SWING for k in KINDS for i in range(3))]
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(build, jobs))

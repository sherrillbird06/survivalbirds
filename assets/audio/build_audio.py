"""Synthesizes the game's combat sounds into assets/audio/, as 16-bit mono WAV.

    python assets/audio/build_audio.py

All of it is generated here from noise and oscillators, so the game owns it outright.
No samples go in. Requires numpy.
"""

import os
import wave

import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
RATE = 44100
rng = np.random.default_rng(1947)
# Cut from the game. Still generated in memory, so the random sequence, and with it every
# file already uploaded, comes out the same.
CUT = {"Hit_Flesh1", "Hit_Flesh2", "Pain1", "Pain2", "Pain3", "Hurt_Player"}


def t_of(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def noise(seconds):
    return rng.standard_normal(int(seconds * RATE))


def one_pole(signal, cutoff, high=False):
    a = np.exp(-2 * np.pi * cutoff / RATE)
    out = np.empty_like(signal)
    y = 0.0
    for i, x in enumerate(signal):
        y = (1 - a) * x + a * y
        out[i] = y
    return signal - out if high else out


def band(signal, low, high):
    return one_pole(one_pole(signal, low, high=True), high)


def decay(seconds, tau, attack=0.0005):
    t = t_of(seconds)
    return np.minimum(1, t / attack) * np.exp(-t / tau)


def tone(seconds, freq, tau, phase=0.0):
    t = t_of(seconds)
    return np.sin(2 * np.pi * freq * t + phase) * np.exp(-t / tau)


def fit(*parts):
    length = max(len(p) for p in parts)
    out = np.zeros(length)
    for p in parts:
        out[: len(p)] += p
    return out


def at(signal, start):
    return np.concatenate([np.zeros(int(start * RATE)), signal])


def room(signal, tail=0.5, amount=0.22, cutoff=2200):
    """A short, dark slap of space, so a shot sits outdoors between buildings."""
    length = len(signal) + int(max(tail, 0.22) * RATE)
    wet = np.zeros(length)
    for delay, gain in ((0.031, 0.8), (0.057, 0.55), (0.093, 0.42), (0.141, 0.28), (0.207, 0.18)):
        d = int(delay * RATE)
        wet[d : d + len(signal)] += signal * gain
    wet = one_pole(wet, cutoff)
    diffuse = one_pole(noise(length / RATE), cutoff) * np.exp(-np.arange(length) / RATE / (tail * 0.4))
    wet += diffuse * np.abs(signal).max() * 0.05
    out = wet * amount
    out[: len(signal)] += signal
    return out


def save(name, signal, peak=0.92):
    if name in CUT:
        return
    os.makedirs(OUT, exist_ok=True)
    fade = min(len(signal), int(0.01 * RATE))
    signal = signal.copy()
    signal[-fade:] *= np.linspace(1, 0, fade)
    signal = np.tanh(signal / (np.abs(signal).max() + 1e-9) * 1.25)
    signal = signal / np.abs(signal).max() * peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes((signal * 32767).astype(np.int16).tobytes())
    print(name, f"{len(signal) / RATE:.2f}s")


def gunshot(name, crack_tau, body_tau, body_cut, thump_hz, thump_tau, thump_gain, tail):
    crack = one_pole(noise(0.08), 1500, high=True) * decay(0.08, crack_tau, 0.0002) * 0.55
    body = one_pole(noise(0.5), body_cut) * decay(0.5, body_tau, 0.0004) * 1.6
    t = t_of(0.5)
    falling = np.sin(2 * np.pi * np.cumsum(thump_hz * (1 + 1.4 * np.exp(-t / 0.02))) / RATE)
    thump = falling * np.exp(-t / thump_tau) * thump_gain
    save(name, room(fit(crack, body, thump), tail=tail, amount=0.34))


def click(length, cut, tau, low=None):
    sound = one_pole(noise(length), cut, high=True) * decay(length, tau, 0.0002)
    return band(noise(length), low, cut) * decay(length, tau, 0.0002) + sound * 0.4 if low else sound


def metal_ping(freqs, tau, seconds=0.25, gain=1.0):
    out = np.zeros(int(seconds * RATE))
    for i, f in enumerate(freqs):
        out += tone(seconds, f, tau / (1 + i * 0.5), rng.uniform(0, 6)) / (1 + i * 0.6)
    return out * gain


def grunt(name, f0, f1, seconds, formants, breath=0.2):
    """A short voiced sound: a falling glottal buzz through vowel resonances."""
    t = t_of(seconds)
    freq = np.linspace(f0, f1, len(t)) * (1 + 0.012 * np.sin(2 * np.pi * 27 * t))
    phase = np.cumsum(freq) / RATE
    buzz = 2 * (phase % 1) - 1
    buzz = buzz + band(noise(seconds), 400, 4000) * breath
    out = np.zeros(len(t))
    for formant, width, gain in formants:
        r = np.exp(-np.pi * width / RATE)
        c = 2 * r * np.cos(2 * np.pi * formant / RATE)
        y1 = y2 = 0.0
        filtered = np.empty(len(t))
        for i, x in enumerate(buzz):
            y = x + c * y1 - r * r * y2
            filtered[i] = y
            y2, y1 = y1, y
        out += filtered / np.abs(filtered).max() * gain
    env = np.minimum(1, t / 0.03) * np.minimum(1, (seconds - t) / 0.09) ** 1.2
    save(name, room(out * env, tail=0.2, amount=0.1), peak=0.75)


def main():
    gunshot("Rifle_Fire", 0.004, 0.028, 2600, 74, 0.05, 1.5, 0.75)
    gunshot("Pistol_Fire", 0.003, 0.018, 3800, 118, 0.028, 0.8, 0.5)

    save("Mag_Out", fit(click(0.05, 3000, 0.004, 900), at(metal_ping([1900, 3100], 0.012, 0.08), 0.012), at(click(0.08, 1500, 0.012, 300) * 0.6, 0.07)))
    save("Mag_In", fit(click(0.05, 2500, 0.005, 500), at(metal_ping([2300, 3700], 0.012, 0.08, 0.8), 0.09), at(click(0.05, 3500, 0.003, 1000), 0.1)))
    save("Bolt_Rack", fit(click(0.06, 3200, 0.006, 800), at(click(0.05, 1800, 0.01, 400) * 0.4, 0.03), at(click(0.06, 2600, 0.004, 800) * 1.2, 0.15), at(metal_ping([1600, 2700], 0.018, 0.1), 0.15)))
    save("Dry_Click", click(0.05, 4000, 0.003, 1500))
    save("Draw", fit(band(noise(0.22), 800, 5000) * decay(0.22, 0.07, 0.03) * 0.35, at(click(0.05, 2500, 0.005, 700), 0.15)))

    def impact(name, parts):
        save(name, room(fit(*parts), tail=0.2, amount=0.1), peak=0.8)

    for k in range(2):
        impact(f"Hit_Concrete{k + 1}", [
            one_pole(noise(0.05), 2000, high=True) * decay(0.05, 0.005, 0.0002),
            one_pole(noise(0.2), 1400) * decay(0.2, 0.03) * 1.2,
            at(band(noise(0.25), 1500, 6000) * decay(0.25, 0.07, 0.01) * 0.25, 0.02),
        ])
        impact(f"Hit_Metal{k + 1}", [
            one_pole(noise(0.03), 3000, high=True) * decay(0.03, 0.002, 0.0001) * 0.7,
            metal_ping(rng.uniform(1.0, 1.15) * np.array([1180, 2750, 4130, 5620]), 0.09, 0.5),
        ])
        impact(f"Hit_Wood{k + 1}", [
            one_pole(noise(0.03), 1800, high=True) * decay(0.03, 0.003, 0.0001) * 0.6,
            tone(0.15, rng.uniform(280, 340), 0.02) + tone(0.15, rng.uniform(690, 760), 0.012) * 0.6,
        ])
        impact(f"Hit_Dirt{k + 1}", [
            one_pole(noise(0.15), 700) * decay(0.15, 0.022) * 1.4,
            at(band(noise(0.2), 900, 4000) * decay(0.2, 0.05, 0.008) * 0.2, 0.012),
        ])
        impact(f"Hit_Flesh{k + 1}", [
            tone(0.14, rng.uniform(95, 120), 0.024) * 1.2,
            one_pole(noise(0.12), 1100) * decay(0.12, 0.018) * 0.8,
            at(band(noise(0.12), 1200, 4500) * decay(0.12, 0.022, 0.004) * 0.18, 0.014),
        ])

    save("Hitmarker", one_pole(tone(0.05, 2400, 0.009) + tone(0.05, 3500, 0.006) * 0.4, 500, high=True), peak=0.6)

    save("Glass_Crack", fit(click(0.04, 5000, 0.003, 2200), at(click(0.03, 6000, 0.002, 2500) * 0.6, 0.025), at(click(0.03, 5000, 0.002, 2200) * 0.35, 0.06), at(metal_ping([4300, 6100], 0.02, 0.08, 0.3), 0.005)))

    length = 1.3
    shatter = one_pole(noise(0.1), 2000, high=True) * decay(0.1, 0.012, 0.0002)
    out = np.zeros(int(length * RATE))
    out[: len(shatter)] += shatter
    for _ in range(90):
        when = rng.exponential(0.2)
        if when > length - 0.15:
            continue
        freq = rng.uniform(2600, 9000)
        ping = tone(0.1, freq, rng.uniform(0.006, 0.03), rng.uniform(0, 6)) * rng.uniform(0.15, 0.9) * np.exp(-when * 2.2)
        start = int(when * RATE)
        out[start : start + len(ping)] += ping
    out += band(noise(length), 2500, 9000) * np.exp(-t_of(length) / 0.25) * 0.5
    save("Glass_Shatter", room(out, tail=0.3, amount=0.14), peak=0.85)

    for k, base in enumerate((1, 1.1, 0.92)):
        save(f"Step_Hard{k + 1}", fit(one_pole(noise(0.09), 900) * decay(0.09, 0.012, 0.001), tone(0.09, 95 * base, 0.014) * 0.9, at(band(noise(0.07), 2000, 7000) * decay(0.07, 0.012, 0.003) * 0.13, 0.012)), peak=0.55)
        save(f"Step_Soft{k + 1}", fit(one_pole(noise(0.16), 550) * decay(0.16, 0.024, 0.005) * 0.9, at(band(noise(0.16), 1200, 6000) * decay(0.16, 0.04, 0.02) * 0.3, 0.01)), peak=0.5)

    grunt("Pain1", 165, 118, 0.26, ((620, 110, 1.0), (1150, 150, 0.45), (2500, 220, 0.14)))
    grunt("Pain2", 150, 100, 0.2, ((500, 100, 1.0), (1000, 130, 0.5), (2400, 200, 0.14)), 0.3)
    grunt("Pain3", 195, 130, 0.32, ((720, 120, 1.0), (1250, 150, 0.4), (2700, 240, 0.14)), 0.25)
    grunt("Death1", 150, 72, 0.72, ((560, 110, 1.0), (980, 140, 0.45), (2400, 220, 0.12)), 0.32)
    grunt("Death2", 175, 80, 0.56, ((680, 130, 1.0), (1100, 160, 0.4), (2600, 240, 0.12)), 0.28)
    grunt("Hurt_Player", 140, 96, 0.2, ((540, 110, 1.0), (1040, 140, 0.45), (2400, 220, 0.12)), 0.35)


if __name__ == "__main__":
    main()

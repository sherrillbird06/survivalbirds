"""Builds the layered gun sounds (Config/Audio GUNS) into assets/export/audio, 16-bit mono 48 kHz.

    python assets/audio/build_gun_audio.py

K-91: the shots and the bolt are a real Mosin Nagant (source/oga_gunshots/mosin.wav; its credit is in
Config/Audio), cut, cleaned and shaped here. That recording stops at 9 kHz and has almost nothing
under 150 Hz, so the snap, the air and the sub are made here from noise and oscillators, and so are
the casings. Every layer of a shot is written at the level it plays at, so the game plays them all at
one volume and they sum as they were mixed. Offsets between layers are baked in as silence: a script
can't place sounds closer than a frame apart. The bolt's four hits land on the K91Rifle clips' own
frames (assets/animations/K91Rifle_*.json). Requires numpy.
"""

import os
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "export", "audio"))
RATE = 48000
rng = np.random.default_rng(7624)


def load(path):
    with wave.open(path) as handle:
        data = np.frombuffer(handle.readframes(handle.getnframes()), np.int16).astype(float) / 32768
        assert handle.getframerate() == RATE
        return data.reshape(-1, handle.getnchannels()).mean(1)


def save(folder, name, signal, peak=None):
    """Writes it, at `peak` or (a shot's layers) at the level it already has."""
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    signal = fade(signal, 0.0, 0.01)
    if peak:
        signal = signal / np.abs(signal).max() * peak
    assert np.abs(signal).max() < 1, name
    with wave.open(os.path.join(OUT, folder, name + ".wav"), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(np.round(signal * 32767).astype(np.int16).tobytes())
    return signal


def n_of(seconds):
    return int(round(seconds * RATE))


def t_of(seconds):
    return np.arange(n_of(seconds)) / RATE


def noise(seconds):
    return rng.standard_normal(n_of(seconds))


def butter(signal, cutoff, order=2, high=False):
    """A causal Butterworth filter (no ringing ahead of the shot), done in one FFT."""
    size = len(signal) + n_of(0.25)
    s = 1j * np.maximum(np.fft.rfftfreq(size, 1 / RATE), 1e-3) / cutoff
    if high:
        s = 1 / s
    response = np.ones(len(s), complex)
    for k in range(order):
        response /= s - np.exp(1j * np.pi * (2 * k + order + 1) / (2 * order))
    return np.fft.irfft(np.fft.rfft(signal, size) * response, size)[: len(signal)]


def band(signal, low, high, order=2):
    return butter(butter(signal, low, order, high=True), high, order)


def shelf(signal, cutoff, db, high=False):
    """Lifts (or cuts) everything under the cutoff, or over it."""
    return signal + butter(signal, cutoff, 1, high=high) * (10 ** (db / 20) - 1)


def decay(seconds, tau, attack=0.0003):
    t = t_of(seconds)
    return np.minimum(1, t / attack) * np.exp(-t / tau)


def fade(signal, into, out):
    signal = signal.copy()
    a, b = n_of(into), n_of(out)
    if a:
        signal[:a] *= np.linspace(0, 1, a)
    if b:
        signal[-b:] *= np.linspace(1, 0, b) ** 2
    return signal


def fit(*parts):
    out = np.zeros(max(len(p) for p in parts))
    for p in parts:
        out[: len(p)] += p
    return out


def at(signal, start):
    return np.concatenate([np.zeros(n_of(start)), signal])


def unit(signal):
    return signal / (np.abs(signal).max() + 1e-12)


def drive(signal, amount):
    """Soft saturation: thickens it and holds the peak."""
    return np.tanh(unit(signal) * amount) / np.tanh(amount)


def pitched(signal, speed):
    """Slower and lower (speed under 1), like a tape."""
    return np.interp(np.arange(0, len(signal) - 1, speed), np.arange(len(signal)), signal)


def clean(signal, floor):
    """Takes the recording's steady background (its spectrum `floor`) out, block by block."""
    size, hop = 1024, 256
    window = np.hanning(size)
    padded = np.concatenate([np.zeros(size), signal, np.zeros(size)])
    out, weight = np.zeros(len(padded)), np.zeros(len(padded))
    for start in range(0, len(padded) - size, hop):
        spectrum = np.fft.rfft(padded[start : start + size] * window)
        level = np.abs(spectrum)
        kept = np.maximum(1 - (1.8 * floor / (level + 1e-9)) ** 2, 0.03)
        out[start : start + size] += np.fft.irfft(spectrum * kept, size) * window
        weight[start : start + size] += window**2
    return (out / np.maximum(weight, 1e-3))[size : size + len(signal)]


def floor_of(signal):
    size = 1024
    blocks = [np.abs(np.fft.rfft(signal[i : i + size] * np.hanning(size))) for i in range(0, len(signal) - size, 512)]
    return np.mean(blocks, 0)


def modes(freqs, taus, seconds):
    t = t_of(seconds)
    return sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / tau) / (1 + 0.6 * i) for i, (f, tau) in enumerate(zip(freqs, taus)))


def thump(seconds, top, bottom, slide, tau, attack=0.002):
    """A falling low note: weight."""
    t = t_of(seconds)
    note = bottom + (top - bottom) * np.exp(-t / slide)
    return np.sin(2 * np.pi * np.cumsum(note) / RATE) * decay(seconds, tau, attack)


# ---- K-91 (Mosin) -------------------------------------------------------------------------------

SHOTS = (0.43, 3.56, 5.98, 8.84, 12.18)  # about where each shot is in the recording
# each bolt cycle in it: where its lift, pull, push and lock-down are
CYCLES = (
    ((4.65, 4.75), (4.85, 5.00), (5.21, 5.32), (5.33, 5.41)),
    ((7.21, 7.33), (7.47, 7.63), (7.79, 7.92), (7.95, 8.04)),
    ((10.25, 10.36), (10.49, 10.66), (11.17, 11.32), (11.35, 11.44)),
)
# a shot's layers, in seconds from the file's start: the striker falls first
MECH_AT, SNAP_AT, BODY_AT, SUB_AT = 0.0, 0.008, 0.010, 0.011
# and how loud each peaks
MECH, SNAP, BODY, SUB, TAIL = 0.14, 0.33, 0.57, 0.375, 0.19


def onset(signal, near):
    """The sample a shot starts on: its first jump past a third of its peak."""
    start = n_of(near - 0.05)
    window = np.abs(signal[start : start + n_of(0.25)])
    return start + int(np.argmax(window > window.max() * 0.33))


def k91():
    raw = load(os.path.join(HERE, "source", "oga_gunshots", "mosin.wav"))
    floor = floor_of(raw[n_of(5.50) : n_of(5.70)])
    tape = clean(raw, floor)
    starts = [onset(tape, near) for near in SHOTS]
    takes = [tape[max(0, s - n_of(0.0008)) : s + n_of(1.5)] for s in starts]
    layers = {"Mech": [], "Snap": [], "Body": [], "Sub": [], "Tail": [], "Mid": [], "Far": []}

    for i in range(4):  # the report: the real shot, leaned down in pitch and weighted low
        shot = pitched(takes[i], (0.90, 0.93, 0.88, 0.915)[i])[: n_of(0.62)]
        shot = shelf(shelf(shot, 420, 7), 2600, -3, high=True)
        # held dense for its first 70 ms (Tarkov's Mosin holds about that), then let go
        punch = 0.5 + 0.5 * np.exp(-((np.arange(len(shot)) / RATE / 0.07) ** 4))
        shot = butter(shot, 45, 2, high=True) * punch * decay(len(shot) / RATE, 0.15)
        chest = band(noise(0.3), 90, 420) * decay(0.3, 0.04, 0.001)
        body = drive(fit(unit(shot), unit(chest) * 0.45), 1.5)
        layers["Body"].append(at(unit(body) * BODY, BODY_AT))

    for i in range(3):
        # the snap: the shot's first few milliseconds, crushed, with the air the recorder missed
        crack = butter(takes[(i + 2) % 5][: n_of(0.05)], 2200, 2, high=True)
        air = butter(noise(0.05), 6500, 2, high=True) * decay(0.05, 0.0035 + 0.0006 * i)
        snap = drive(fit(unit(crack) * decay(len(crack) / RATE, 0.007), unit(air) * 0.7), 2.2)
        layers["Snap"].append(at(unit(butter(snap, 1800, 2, high=True)) * SNAP, SNAP_AT))

        # the action: the striker's fall, then the bolt and stock jumping under the recoil
        a, b = CYCLES[i][3]
        rattle = pitched(band(tape[n_of(a) : n_of(b)], 700, 8000), 0.9)
        strike = modes(np.array([1750, 2900, 4650]) * (1, 0.95, 1.06)[i], (0.012, 0.008, 0.005), 0.06) * decay(0.06, 0.02)
        mech = fit(unit(strike), at(unit(fade(rattle, 0.003, 0.02)) * 0.75, 0.055 + 0.008 * i))
        layers["Mech"].append(at(unit(mech) * MECH, MECH_AT))

        # the sub: felt more than heard, and gone inside 150 ms
        low = thump(0.15, (150, 142, 160)[i], (56, 52, 60)[i], 0.022, 0.042)
        layers["Sub"].append(at(unit(fade(band(low, 38, 130), 0, 0.04)) * SUB, SUB_AT))

        # the open air after it: the recording's own roll, risen out from under the body
        roll = pitched(takes[(i + 1) % 5], 0.86)
        roll = shelf(butter(roll, 2600, 2), 300, 6)
        t = np.arange(len(roll)) / RATE
        roll *= np.clip((t - 0.09) / 0.12, 0, 1) * np.exp(-t / 0.75)
        level = np.sqrt(np.convolve(roll**2, np.ones(2400) / 2400, "same"))
        roll = roll / (level + 0.12 * level.max()) * np.exp(-t / 0.42)  # evens it, then a smooth decay
        layers["Tail"].append(fade(unit(roll) * TAIL, 0, 0.35))

        # 100-500 studs off: the top is gone, the edge is off it, and the roll is most of it
        take = pitched(takes[(i + 3) % 5], 0.88)
        mid = butter(shelf(take, 350, 7), 1700, 2)
        mid = fit(drive(mid * decay(len(mid) / RATE, 0.22, 0.004), 1.6), at(unit(roll) * 0.42, 0.03))
        layers["Mid"].append(fade(unit(mid) * 0.72, 0, 0.4))

        # past 500: only the boom, folding back off the land twice
        boom = butter(shelf(take, 250, 8), 420, 3) * decay(len(take) / RATE, 0.3, 0.018)
        boom = fit(unit(boom), unit(thump(0.5, 95, 62, 0.05, 0.16, 0.015)) * 0.55)
        far = fit(boom, at(butter(boom, 260, 2) * 0.55, (0.31, 0.36, 0.27)[i]), at(butter(boom, 190, 2) * 0.38, (0.74, 0.83, 0.68)[i]))
        layers["Far"].append(fade(unit(far) * 0.72, 0, 0.5))

    for layer, variants in layers.items():
        for i, signal in enumerate(variants):
            layers[layer][i] = save("K91", f"K91_{layer}{i + 1}", signal)

    # The bolt. Each hit is laid so its loudest instant is where the clip puts it.
    def hit(cycle, part, weight, hz):
        a, b = CYCLES[cycle][part]
        cut = shelf(pitched(tape[n_of(a) : n_of(b)], 0.92), 900, 4)
        envelope = np.sqrt(np.convolve(butter(cut, 2500, 2, high=True) ** 2, np.ones(96) / 96, "same"))
        ring = butter(noise(len(cut) / RATE)[: len(cut)], 8000, 2, high=True)
        cut = unit(cut) + ring[: len(cut)] * unit(envelope)[: len(ring)] * 0.05  # the top the recorder missed
        peak = int(np.argmax(np.abs(cut)))
        cut = fade(cut, 0.006, 0.03)
        body = unit(thump(0.09, hz * 1.5, hz, 0.012, 0.022, 0.001)) * weight  # steel against steel, in wood
        out = fit(cut, at(body, max(0, peak / RATE - 0.001)))
        return out, peak / RATE

    def lay(pieces, seconds):
        out = np.zeros(n_of(seconds))
        for (signal, peak), when, gain in pieces:
            start = n_of(when - peak)
            if start < 0:
                signal, start = fade(signal[-start:], 0.002, 0), 0
            end = min(len(out), start + len(signal))
            out[start:end] += signal[: end - start] * gain
        return out

    for i in range(3):
        lift, pull = hit(i, 0, 0.25, 240), hit(i, 1, 0.6, 165)
        push, lock = hit(i, 2, 0.55, 185), hit(i, 3, 0.4, 230)
        # after BoltCycle (0.35 s into Fire): handle up 0.45, back 0.57, home 0.70, down 0.80
        cycle = lay([(lift, 0.10, 0.6), (pull, 0.22, 0.95), (push, 0.35, 1), (lock, 0.45, 0.75)], 0.62)
        save("K91", f"K91_BoltCycle{i + 1}", drive(cycle, 1.3), 0.8)
        # after BoltOpen (0.42 s into Reload): handle up 0.43, back 0.60
        save("K91", f"K91_BoltOpen{i + 1}", drive(lay([(lift, 0.02, 0.6), (pull, 0.18, 1)], 0.36), 1.3), 0.75)
        # after BoltClose (2.90 s): home 2.93, down 3.07
        save("K91", f"K91_BoltClose{i + 1}", drive(lay([(push, 0.03, 1), (lock, 0.17, 0.8)], 0.33), 1.3), 0.8)
        # rounds thumbed down off the clip: they rasp past each other and seat with a knock
        j = (i + 1) % 3
        a, b = CYCLES[j][1]
        rasp = fade(pitched(band(tape[n_of(a) : n_of(b)], 900, 7000), 0.85), 0.02, 0.05)
        seat = fit(hit(j, 3, 0.7, 150)[0], modes((2100, 3400, 5200), (0.02, 0.014, 0.01), 0.1) * 0.12)
        save("K91", f"K91_Insert{i + 1}", fit(unit(rasp) * 0.45, at(unit(seat), 0.10 + 0.012 * i)), 0.65)
        # the striker falling on nothing: a hard click and the spring behind it
        a, b = CYCLES[i][3]
        click = fit(
            unit(modes(np.array([1500, 2600, 4300]) * (1, 1.05, 0.96)[i], (0.010, 0.008, 0.005), 0.12)),
            unit(butter(noise(0.02), 3000, 2, high=True) * decay(0.02, 0.0015)) * 0.6,
            unit(thump(0.08, 300, 210, 0.01, 0.012, 0.0005)) * 0.5,
            at(unit(modes((3100, 4700), (0.03, 0.02), 0.1)) * 0.08, 0.006),
        )
        save("K91", f"K91_Dry{i + 1}", click, 0.6)
    return layers


# ---- Casings --------------------------------------------------------------------------------------

# a long rimmed rifle case by what it lands on: its ring (Hz, s), how much rings, the floor's own knock
FLOORS = {
    "Concrete": dict(ring=(2650, 4480, 7150, 9900), tau=0.050, rings=1.0, knock=0.25, hz=420, bounces=4, peak=0.55),
    "Metal": dict(ring=(2650, 4480, 7150, 9900), tau=0.065, rings=0.8, knock=0.8, hz=610, bounces=4, peak=0.60),
    "Wood": dict(ring=(2550, 4300, 6900), tau=0.022, rings=0.5, knock=1.0, hz=310, bounces=3, peak=0.45),
    "Dirt": dict(ring=(2450, 4100), tau=0.007, rings=0.12, knock=1.0, hz=150, bounces=1, peak=0.28),
}


def casings():
    for floor, p in FLOORS.items():
        for i in range(3):
            out = np.zeros(n_of(0.75))
            when, gap, gain = 0.0, rng.uniform(0.13, 0.17), 1.0
            for _ in range(p["bounces"]):
                bend = rng.uniform(0.95, 1.05)  # it lands on another edge each time
                ring = modes(np.array(p["ring"]) * bend, p["tau"] / np.arange(1, len(p["ring"]) + 1) ** 0.6, 0.3) * p["rings"]
                if floor == "Metal":  # the plate answers
                    ring = fit(ring, modes((610, 1130, 1870), (0.09, 0.06, 0.04), 0.3) * 0.5)
                tick = butter(noise(0.01), 3500, 2, high=True) * decay(0.01, 0.0012) * 0.25 * p["rings"]
                knock = unit(thump(0.1, p["hz"] * 1.6, p["hz"], 0.006, 0.014, 0.0005)) * p["knock"]
                piece = fit(ring, tick, knock)
                if floor == "Dirt":
                    piece = fit(piece, band(noise(0.12), 500, 2800) * decay(0.12, 0.02, 0.003) * 0.4)
                start = n_of(when)
                end = min(len(out), start + len(piece))
                out[start:end] += piece[: end - start] * gain
                when, gap, gain = when + gap, gap * rng.uniform(0.5, 0.65), gain * rng.uniform(0.4, 0.55)
            save("Casings", f"RifleCase_{floor}{i + 1}", out, p["peak"])


if __name__ == "__main__":
    layers = k91()
    casings()
    # every mix of variants must stay under full scale
    worst = 0.0
    for m in layers["Mech"]:
        for s in layers["Snap"]:
            for b in layers["Body"]:
                for u in layers["Sub"]:
                    for r in layers["Tail"]:
                        worst = max(worst, np.abs(fit(m, s, b, u, r)).max())
    print(f"loudest sum of the K-91's layers: {worst:.2f}")
    assert worst < 1

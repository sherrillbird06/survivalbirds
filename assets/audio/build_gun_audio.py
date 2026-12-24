"""Builds the layered gun sounds (Config/Audio GUNS) into assets/export/audio, 16-bit mono 48 kHz.

    python assets/audio/build_gun_audio.py

K-91: the shots and the bolt are a real Mosin Nagant (source/oga_gunshots/mosin.wav; its credit is in
Config/Audio), cut, cleaned and shaped here. That recording stops at 9 kHz and has almost nothing
under 150 Hz, so the snap, the air and the sub are made here from noise and oscillators, and so are
the casings. Every layer of a shot is written at the level it plays at, so the game plays them all at
one volume and they sum as they were mixed. Offsets between layers are baked in as silence: a script
can't place sounds closer than a frame apart. The bolt's four hits land on the K91Rifle clips' own
frames (assets/animations/K91Rifle_*.json).

P9: a real .380 Bersa (a small blowback pistol, the nearest free recording to a Makarov's 9x18), and
a real Makarov's slide and magazine. R-4: a real AK-74 shot over real AK-47 ones, and a real AK's
bolt. The two scrap guns are those shots rung through a length of pipe. Every recording's page and
licence is in docs/references/G2-gunsound/sources.md. Requires numpy.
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


# Not used by the game any more (owner, 2026-12-24): don't import these. Still built because every later
# sound draws from the same random stream, so taking this out would change them.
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


# ---- P9, R-4 and the scrap guns: self-loaders ------------------------------------------------------

LIBRARY = os.path.join(HERE, "source", "free_firearm_library")
FREESOUND = os.path.join(HERE, "source", "freesound")


def cut(tape, a, b):
    return tape[n_of(a) : n_of(b)]


def shots(path, nears, seconds):
    tape = load(path)
    return [tape[max(0, onset(tape, near) - n_of(0.0008)) :][: n_of(seconds)] for near in nears]


def struck(signal, start):
    """Laid so its loudest instant is `start` seconds in."""
    peak = int(np.argmax(np.abs(signal)))
    lead = n_of(start) - peak
    return at(signal, lead / RATE) if lead >= 0 else fade(signal[-lead:], 0.001, 0)


def steel(signal, low, hz, weight, speed=1.0):
    """A handling click with the weight a close microphone leaves out."""
    signal = shelf(pitched(signal, speed), 1000, low)
    signal = fade(unit(signal), 0.002, 0.02)
    peak = int(np.argmax(np.abs(signal))) / RATE
    return unit(fit(signal, at(unit(thump(0.08, hz * 1.5, hz, 0.01, 0.018, 0.001)) * weight, max(0, peak - 0.001))))


def piped(signal, hz, tau, amount):
    """Rung through a length of pipe `hz` long (its own note and the odd ones over it)."""
    ring = modes(np.array([1, 2.02, 2.97, 4.1]) * hz, tau / np.arange(1, 5) ** 0.5, tau * 5)
    size = len(signal) + len(ring)
    wet = np.fft.irfft(np.fft.rfft(signal, size) * np.fft.rfft(ring, size), size)[: len(signal)]
    return unit(signal) + unit(wet) * amount


def report(take, speed, low, high, chest, hold, tau, push, length, floor=55):
    """A shot's body: leaned, weighted, held dense for `hold` seconds and let go over `tau`."""
    shot = pitched(take, speed)[: n_of(length)]
    shot = shelf(shelf(shot, 400, low), 2600, high, high=True)
    t = np.arange(len(shot)) / RATE
    shot = butter(shot, floor, 2, high=True) * (0.5 + 0.5 * np.exp(-((t / hold) ** 4))) * np.exp(-t / tau)
    weight = band(noise(0.2), chest, chest * 4) * decay(0.2, 0.028, 0.001)
    return drive(fit(unit(shot), unit(weight) * 0.35), push)


def snap_of(take, low, tau, air, push):
    """The first few milliseconds, crushed, with the air over them."""
    crack = butter(take[: n_of(0.05)], low, 2, high=True) * decay(0.05, tau)
    hiss = butter(noise(0.05), 6500, 2, high=True) * decay(0.05, tau * 0.55)
    return unit(butter(drive(fit(unit(crack), unit(hiss) * air), push), low * 0.8, 2, high=True))


def open_air(take, speed, cutoff, tau):
    """The recording's own roll, risen out from under the body."""
    roll = shelf(butter(pitched(take, speed), cutoff, 2), 300, 5)
    t = np.arange(len(roll)) / RATE
    roll *= np.clip((t - 0.08) / 0.1, 0, 1)
    level = np.sqrt(np.convolve(roll**2, np.ones(2400) / 2400, "same"))
    return fade(unit(roll / (level + 0.12 * level.max()) * np.exp(-t / tau)), 0, 0.3)


def far_versions(folder, takes, speed, weight, tau):
    """What reaches you 100-500 studs off, and past 500 (as the K-91's)."""
    mids, fars = [], []
    for i in range(3):
        take = pitched(takes[i % len(takes)], speed * (1, 0.95, 1.04)[i])
        roll = open_air(takes[(i + 1) % len(takes)], speed * 0.9, 1800, tau)
        mid = butter(shelf(take, 350, weight), 1900, 2) * decay(len(take) / RATE, tau * 0.45, 0.004)
        mids.append(fade(unit(fit(drive(mid, 1.6), at(roll * 0.38, 0.03))) * 0.68, 0, 0.35))
        boom = butter(shelf(take, 250, weight + 2), 460, 3) * decay(len(take) / RATE, tau * 0.6, 0.014)
        boom = fit(unit(boom), unit(thump(0.4, 120, 78, 0.04, 0.11, 0.012)) * 0.4)
        echo = at(butter(boom, 280, 2) * 0.5, (0.29, 0.34, 0.25)[i])
        fars.append(fade(unit(fit(boom, echo)) * 0.66, 0, 0.4))
    for i in range(3):
        save(folder, f"{folder}_Mid{i + 1}", mids[i])
        save(folder, f"{folder}_Far{i + 1}", fars[i])


def keep(folder, layers):
    for layer, variants in layers.items():
        for i, signal in enumerate(variants):
            variants[i] = save(folder, f"{folder}_{layer}{i + 1}", signal)
    return layers


def dry(folder, hz, weight):
    """The hammer falling on nothing."""
    for i in range(3):
        bend = (1, 1.05, 0.96)[i]
        click = fit(
            unit(modes(np.array([1, 1.71, 2.86]) * hz * bend, (0.009, 0.007, 0.004), 0.1)),
            unit(butter(noise(0.02), 3000, 2, high=True) * decay(0.02, 0.0013)) * 0.6,
            unit(thump(0.08, 420 * weight, 260 * weight, 0.01, 0.011, 0.0005)) * 0.5,
        )
        save(folder, f"{folder}_Dry{i + 1}", click, 0.55)


# How loud each layer of a gun peaks: the K-91 stays the loudest, and the P9's action leads its shot
P9_LEVELS = dict(Mech=0.24, Snap=0.36, Body=0.60, Sub=0.08, Tail=0.11)
# (the R-4 leaves room for its own next shots: they pile up on full auto)
R4_LEVELS = dict(Mech=0.13, Snap=0.31, Body=0.45, Sub=0.13, Tail=0.13)


def p9():
    near = shots(os.path.join(LIBRARY, "bersa_380_near.wav"), (0.13, 2.13), 1.8)
    middle = shots(os.path.join(LIBRARY, "bersa_380_mid.wav"), (0.13, 2.13), 1.8)
    takes = [near[0], middle[0], near[1], middle[1]]
    hand = load(os.path.join(FREESOUND, "711328_keshafilm_makarov.wav"))
    slams = [cut(hand, 1.68, 1.88), cut(hand, 2.47, 2.62), cut(hand, 3.05, 3.2), cut(hand, 0.97, 1.12)]
    clicks = [cut(hand, 3.61, 3.70), cut(hand, 3.875, 3.96), cut(hand, 0.045, 0.12)]
    seats = [cut(hand, 1.245, 1.47), cut(hand, 2.75, 2.93), cut(hand, 2.16, 2.32)]
    level = P9_LEVELS

    layers = {"Mech": [], "Snap": [], "Body": [], "Sub": [], "Tail": []}
    for i in range(4):
        # a short hard bark, not a boom: nothing added under 150 Hz
        body = report(takes[i], (1.07, 1.04, 1.10, 1.055)[i], 0, 4, 260, 0.035, 0.065, 2.0, 0.34, 170)
        layers["Body"].append(at(unit(body) * level["Body"], BODY_AT))
    for i in range(3):
        snap = snap_of(near[i % 2], 2300 + 150 * i, 0.008, 0.6, 2.2)
        layers["Snap"].append(at(snap * level["Snap"], SNAP_AT))
        # the slide: slapped back ahead of the report, home 45 ms on
        back = steel(clicks[i], 5, 330, 0.4)
        home = steel(cut(slams[i], 0, 0.1), 5, 280, 0.45)
        mech = fit(struck(back, 0.004), struck(home, 0.045 + 0.003 * i) * 0.8)[: n_of(0.12)]
        layers["Mech"].append(at(unit(fade(mech, 0, 0.03)) * level["Mech"], MECH_AT))
        low = thump(0.1, (185, 175, 196)[i], (84, 80, 88)[i], 0.016, 0.026)
        layers["Sub"].append(at(unit(fade(band(low, 60, 170), 0, 0.03)) * level["Sub"], SUB_AT))
        layers["Tail"].append(open_air(takes[(i + 1) % 4], 0.95, 3000, 0.28) * level["Tail"])
    keep("P9", layers)
    far_versions("P9", takes, 0.96, 5, 0.34)

    for i in range(3):
        # magazine out: the heel catch, then it slides clear. In: it slides up, seats, and is slapped home
        out = steel(seats[i], 5, 240, 0.35, 0.96)
        save("P9", f"P9_MagOut{i + 1}", drive(fit(struck(steel(clicks[(i + 1) % 3], 4, 300, 0.3), 0.01) * 0.7, at(out, 0.03) * 0.8), 1.2), 0.6)
        into = fit(struck(steel(seats[(i + 1) % 3], 6, 210, 0.6, 0.94), 0.02) * 0.9, struck(steel(clicks[i], 8, 170, 0.8, 0.85), 0.14) * 0.75)
        save("P9", f"P9_MagIn{i + 1}", drive(into, 1.25), 0.7)
        # clearing a jam: the slide hits its stop, and is let go 0.11 s later
        rack = fit(struck(steel(clicks[i], 5, 300, 0.4), 0.012), struck(steel(slams[i], 6, 230, 0.6), 0.122))
        save("P9", f"P9_Rack{i + 1}", drive(rack, 1.25), 0.75)
    for i in range(2):
        # the slide locked open on the last round: one hard stop and the catch ringing, nothing home after it
        catch = unit(modes(np.array([2350, 3900, 6100]) * (1, 1.04)[i], (0.05, 0.035, 0.02), 0.25))
        lock = fit(struck(steel(clicks[i], 6, 260, 0.55, 0.97), 0.004), at(catch * 0.16, 0.004))
        save("P9", f"P9_SlideLock{i + 1}", at(drive(lock, 1.3), 0.03), 0.7)
        save("P9", f"P9_SlideHome{i + 1}", drive(struck(steel(slams[i + 2], 6, 220, 0.65), 0.012), 1.25), 0.75)
    dry("P9", 1900, 1.1)
    return layers, takes


def r4():
    real = shots(os.path.join(FREESOUND, "157900_duesto_ak74.wav"), (0.05,), 0.58)[0]
    near = shots(os.path.join(LIBRARY, "ak47_near.wav"), (0.13, 1.33, 2.53, 3.73), 1.05)
    middle = shots(os.path.join(LIBRARY, "ak47_mid.wav"), (0.13, 2.13), 1.8)
    rack = load(os.path.join(FREESOUND, "543597_dwightsabeast_ak47_rack.wav"))
    pull, home = cut(rack, 0.185, 0.45), cut(rack, 0.46, 0.68)
    level = R4_LEVELS

    layers = {"Mech": [], "Snap": [], "Body": [], "Sub": [], "Tail": []}
    bodies = []
    for i in range(4):
        # the 5.45's own report on top; the 7.62 under it, sped up, is only what makes each one differ
        speed = (1.0, 1.035, 0.97, 1.015)[i]
        top = unit(pitched(real, speed))
        under = unit(shelf(pitched(near[i], 1.12), 260, -5))
        bodies.append(fit(top, under[: len(top)] * 0.55))
        body = report(bodies[i], 1.03, 3, 5, 190, 0.05, 0.075, 2.1, 0.38, 80)
        layers["Body"].append(at(unit(body) * level["Body"], BODY_AT))
    for i in range(3):
        snap = snap_of(fit(real, unit(near[i]) * 0.5), 1900 + 150 * i, 0.010, 0.75, 2.4)
        layers["Snap"].append(at(snap * level["Snap"], SNAP_AT))
        # the carrier: back into the trunnion, and home before the next round (80 ms at 750 a minute)
        back = steel(cut(pull, 0.02, 0.1), 6, 210, 0.5, (0.97, 1.0, 1.03)[i])
        shut = steel(cut(home, 0.02, 0.12), 6, 240, 0.4, (1.0, 1.04, 0.97)[i])
        mech = fit(struck(back, 0.005), struck(shut, 0.06 + 0.003 * i) * 0.75)[: n_of(0.13)]
        layers["Mech"].append(at(unit(fade(mech, 0, 0.03)) * level["Mech"], MECH_AT))
        low = thump(0.12, (165, 156, 174)[i], (68, 64, 72)[i], 0.018, 0.03)
        layers["Sub"].append(at(unit(fade(band(low, 45, 150), 0, 0.035)) * level["Sub"], SUB_AT))
        layers["Tail"].append(open_air(middle[i % 2], (0.98, 0.98, 0.92)[i], 2800, 0.34) * level["Tail"])
    keep("R4", layers)
    far_versions("R4", middle, 0.98, 6, 0.42)

    # no free recording of an AK magazine: the Makarov's, slowed to a bigger one, with more weight
    hand = load(os.path.join(FREESOUND, "711328_keshafilm_makarov.wav"))
    seats = [cut(hand, 1.245, 1.47), cut(hand, 2.75, 2.93), cut(hand, 2.16, 2.32)]
    for i in range(3):
        out = fit(struck(steel(cut(pull, 0.02, 0.09), 6, 200, 0.4, 0.95 + 0.04 * i), 0.01) * 0.6, at(steel(seats[i], 8, 160, 0.5, 0.7), 0.04) * 0.85)
        save("R4", f"R4_MagOut{i + 1}", drive(out, 1.25), 0.65)
        # rocked in on its front lug, the catch snaps over, and it's slapped 0.15 s on
        into = fit(struck(steel(seats[(i + 1) % 3], 8, 150, 0.8, 0.68), 0.02), struck(steel(cut(home, 0.03, 0.12), 9, 140, 0.9, 0.72 + 0.03 * i), 0.17) * 0.7)
        save("R4", f"R4_MagIn{i + 1}", drive(into, 1.3), 0.75)
        # clearing a jam: the handle back to its stop, and let go 0.18 s later
        bolt = fit(struck(steel(pull, 5, 190, 0.5, (0.97, 1.0, 1.03)[i]), 0.02), struck(steel(home, 6, 180, 0.65, (1.0, 0.96, 1.03)[i]), 0.20))
        save("R4", f"R4_Rack{i + 1}", drive(bolt, 1.25), 0.8)
    dry("R4", 1500, 0.85)
    return layers, bodies


def scrap(folder, takes, level, hz, clank, speed):
    """Pipe and folded sheet: the same rounds, a ringing barrel, gas past the breech, loose parts.
    Only what's heard close is its own; the sub, the open air and the far versions are its parent's."""
    layers = {"Mech": [], "Snap": [], "Body": []}
    for i in range(4):
        rung = piped(takes[i][: n_of(0.5)], hz * (1, 1.03, 0.97, 1.015)[i], 0.03, 0.75)
        body = report(rung, speed, 1, -2, 220, 0.04, 0.07, 2.3, 0.38, 100)
        layers["Body"].append(at(unit(body) * level["Body"], BODY_AT))
    for i in range(3):
        leak = unit(band(noise(0.09), 2800, 9000) * decay(0.09, 0.016 + 0.003 * i, 0.001))
        snap = fit(snap_of(takes[i], 1700, 0.007, 0.4, 3), leak * 0.4)
        layers["Snap"].append(at(unit(snap) * level["Snap"], SNAP_AT))
        rattle = np.zeros(n_of(0.16))
        for k, (when, gain) in enumerate(((0.0, 1), (0.026, 0.55), (0.049, 0.7), (0.083, 0.4), (0.108, 0.22))):
            bend = rng.uniform(0.9, 1.1)
            sheet = modes(np.array([1, 1.63, 2.41, 3.77]) * clank * bend, (0.016, 0.012, 0.009, 0.006), 0.07)
            tick = butter(noise(0.01), 2500, 2, high=True) * decay(0.01, 0.001)
            piece = unit(fit(unit(sheet), unit(tick) * 0.5)) * gain
            start = n_of(when + (rng.uniform(0, 0.006) if k else 0))
            end = min(len(rattle), start + len(piece))
            rattle[start:end] += piece[: end - start]
        layers["Mech"].append(at(unit(fade(rattle, 0, 0.03)) * level["Mech"], MECH_AT))
    return keep(folder, layers)


def low_round():
    """The last two rounds: the magazine's spring and follower, heard now there's so little on them."""
    for i in range(3):
        bend = (1, 1.07, 0.94)[i]
        tick = fit(
            unit(modes(np.array([3150, 5200, 7900]) * bend, (0.022, 0.014, 0.008), 0.12)),
            unit(butter(noise(0.01), 4000, 2, high=True) * decay(0.01, 0.0008)) * 0.6,
            at(unit(modes(np.array([2700, 4600]) * bend, (0.03, 0.018), 0.12)) * 0.35, 0.017),
        )
        save("Shared", f"LowRound{i + 1}", at(tick, 0.055), 0.4)  # out from under the shot


def loudest(layers):
    """The loudest any mix of a shot's variants comes to."""
    mixes = [np.zeros(1)]
    for variants in layers.values():
        mixes = [fit(mix, v) for mix in mixes for v in variants]
    return max(np.abs(mix).max() for mix in mixes)


if __name__ == "__main__":
    guns = {"K91": k91()}
    casings()
    for unheard in ("Mid", "Far"):
        del guns["K91"][unheard]
    guns["P9"], pistol = p9()
    guns["R4"], carbine = r4()
    own = scrap("ScrapPistol", pistol, dict(P9_LEVELS, Mech=0.2, Body=0.56), 1150, 1450, 0.93)
    guns["ScrapPistol"] = dict(guns["P9"], **own)
    own = scrap("ScrapCarbine", carbine, dict(R4_LEVELS, Mech=0.15, Body=0.41), 520, 1050, 0.94)
    guns["ScrapCarbine"] = dict(guns["R4"], **own)
    low_round()
    # every mix of variants must stay under full scale
    for name, layers in guns.items():
        peak = loudest(layers)
        print(f"loudest sum of the {name}'s layers: {peak:.2f}")
        assert peak < 1

"""Synthesizes Arcade Doom's sound effects (stdlib only) into sounds/arcade/.
Run: python make_sounds.py. Output is 16-bit mono 44.1 kHz WAV.
"""
import os, math, struct, wave, random

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds", "arcade")

# Fixed seed makes rebuilds byte-identical. The run shares one stream, so a
# patch's bytes depend on its position in PATCHES: append new patches only.
random.seed(0xA2CADE)


# Primitives
def silence(dur):
    return [0.0] * int(RATE * dur)


def osc(freq, dur, kind="square", duty=0.5, detune=0.0):
    n = int(RATE * dur)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        f = freq * (1.0 + detune * i / max(1, n))
        ph += f / RATE
        p = ph % 1.0
        if kind == "square":
            v = 1.0 if p < duty else -1.0
        elif kind == "saw":
            v = 2.0 * p - 1.0
        elif kind == "tri":
            v = 4.0 * abs(p - 0.5) - 1.0
        elif kind == "sine":
            v = math.sin(2.0 * math.pi * p)
        else:
            v = random.uniform(-1.0, 1.0)
        out[i] = v
    return out


def sweep(f0, f1, dur, kind="square", duty=0.5):
    """Pitch glide, linear in frequency."""
    n = int(RATE * dur)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * (i / max(1, n))
        ph += f / RATE
        p = ph % 1.0
        if kind == "square":
            v = 1.0 if p < duty else -1.0
        elif kind == "saw":
            v = 2.0 * p - 1.0
        elif kind == "sine":
            v = math.sin(2.0 * math.pi * p)
        else:
            v = random.uniform(-1.0, 1.0)
        out[i] = v
    return out


def noise(dur):
    return [random.uniform(-1.0, 1.0) for _ in range(int(RATE * dur))]


def env(buf, a=0.002, d=0.05, s=0.6, r=0.08):
    """ADSR; a, d, r in seconds, s is a level."""
    n = len(buf)
    ai, di, ri = int(RATE * a), int(RATE * d), int(RATE * r)
    out = [0.0] * n
    for i in range(n):
        if i < ai:
            g = i / max(1, ai)
        elif i < ai + di:
            g = 1.0 - (1.0 - s) * ((i - ai) / max(1, di))
        elif i > n - ri:
            g = s * max(0.0, (n - i) / max(1, ri))
        else:
            g = s
        out[i] = buf[i] * g
    return out


def decay(buf, power=3.0):
    """Power-curve fall for percussive hits."""
    n = len(buf)
    return [buf[i] * ((1.0 - i / n) ** power) for i in range(n)]


def lowpass(buf, alpha=0.25):
    out, prev = [0.0] * len(buf), 0.0
    for i, v in enumerate(buf):
        prev += alpha * (v - prev)
        out[i] = prev
    return out


def mix(*bufs):
    n = max(len(b) for b in bufs)
    out = [0.0] * n
    for b in bufs:
        for i, v in enumerate(b):
            out[i] += v
    return out


def cat(*bufs):
    out = []
    for b in bufs:
        out.extend(b)
    return out


def gain(buf, g):
    return [v * g for v in buf]


def echo(buf, delay=0.07, feedback=0.35, taps=3):
    out = list(buf) + [0.0] * int(RATE * delay * taps)
    d = int(RATE * delay)
    for t in range(1, taps + 1):
        g = feedback ** t
        for i, v in enumerate(buf):
            j = i + d * t
            if j < len(out):
                out[j] += v * g
    return out


def arp(freqs, step, kind="square", duty=0.5, a=0.001, r=0.012):
    """Note run, one enveloped note per frequency."""
    parts = []
    for f in freqs:
        parts.append(env(osc(f, step, kind, duty), a=a, d=step * 0.3, s=0.7, r=r))
    return cat(*parts)


def normalize(buf, peak=0.72):
    m = max(abs(v) for v in buf) or 1.0
    return [v * peak / m for v in buf]


def write(name, buf):
    buf = normalize(buf)
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in buf))
    return path, len(buf) / RATE


# Patches
def s_hit():
    """Hitmarker tick; kept short because it plays on every landed shot."""
    return env(osc(1760, 0.035, "square", 0.25), a=0.001, d=0.01, s=0.3, r=0.02)


def s_perfect():
    return echo(arp([784, 1047, 1319, 1976], 0.045, duty=0.35),
                delay=0.06, feedback=0.3, taps=2)


def s_backstab():
    body = arp([880, 587, 392], 0.05, kind="saw", duty=0.5)
    tick = gain(decay(lowpass(noise(0.05), 0.5), 4.0), 0.5)
    return mix(body, tick)


def s_overkill():
    low = env(osc(110, 0.38, "square", 0.5, detune=-0.25), a=0.001, d=0.2, s=0.35, r=0.12)
    low2 = env(osc(165, 0.38, "saw", detune=-0.2), a=0.001, d=0.2, s=0.25, r=0.12)
    blast = gain(decay(lowpass(noise(0.3), 0.18), 2.2), 0.8)
    top = arp([659, 523, 392], 0.055, kind="square", duty=0.3)
    return mix(low, low2, blast, gain(top, 0.5))


def s_airshot():
    air = gain(decay(lowpass(noise(0.3), 0.12), 1.2), 0.9)
    gliss = env(sweep(440, 1568, 0.3, "square", 0.3), a=0.01, d=0.1, s=0.5, r=0.1)
    return mix(air, gain(gliss, 0.7))


def s_pointblank():
    body = env(sweep(220, 70, 0.17, "sine"), a=0.001, d=0.06, s=0.4, r=0.07)
    snap = gain(decay(noise(0.05), 3.0), 0.45)
    return mix(gain(body, 1.0), snap)


def s_longshot():
    ping = env(osc(1319, 0.07, "sine"), a=0.002, d=0.03, s=0.5, r=0.04)
    return echo(ping, delay=0.11, feedback=0.5, taps=4)


def s_scoped():
    """Rising sine then a strike; quieter than s_longshot, which often plays with it."""
    glass = env(sweep(880, 1760, 0.06, "sine"), a=0.004, d=0.02, s=0.4, r=0.03)
    strike = env(osc(2349, 0.05, "sine"), a=0.001, d=0.02, s=0.3, r=0.03)
    return cat(gain(glass, 0.7), gain(strike, 0.9))


def s_sighted():
    """Lower, quieter variant of s_scoped's rising tone."""
    glass = env(sweep(659, 988, 0.05, "sine"), a=0.004, d=0.02, s=0.4, r=0.03)
    return gain(glass, 0.6)


def s_revenge():
    one = env(osc(196, 0.09, "saw"), a=0.001, d=0.04, s=0.5, r=0.04)
    two = env(osc(147, 0.14, "saw"), a=0.001, d=0.06, s=0.5, r=0.07)
    return cat(gain(one, 0.9), silence(0.02), two)


def s_kick():
    """Boot impact."""
    body = env(sweep(180, 55, 0.2, "sine"), a=0.001, d=0.07, s=0.45, r=0.09)
    snap = gain(decay(lowpass(noise(0.07), 0.4), 2.6), 0.6)
    return mix(gain(body, 1.0), snap)


def s_knife():
    slice_ = env(sweep(2300, 900, 0.09, "saw"), a=0.001, d=0.03, s=0.35, r=0.05)
    edge = gain(decay(noise(0.05), 4.0), 0.3)
    return mix(gain(slice_, 0.85), edge)


def s_parry():
    """Parry deflect."""
    ping = env(osc(2093, 0.11, "square", 0.2), a=0.001, d=0.03, s=0.25, r=0.06)
    ring = env(osc(3136, 0.09, "sine", detune=0.15), a=0.001, d=0.02, s=0.2, r=0.05)
    clank = gain(decay(lowpass(noise(0.05), 0.65), 5.0), 0.55)
    tail = gain(sweep(1568, 2637, 0.09, "square", 0.25), 0.35)
    return echo(mix(ping, gain(ring, 0.6), clank, tail),
                delay=0.045, feedback=0.25, taps=2)


def s_returned():
    """Returned shot."""
    ring = gain(decay(lowpass(noise(0.03), 0.6), 4.5), 0.7)
    chime = mix(gain(decay(osc(1245, 0.2, "sine"), 2.4), 0.8),
                gain(decay(osc(2093, 0.2, "sine"), 3.2), 0.35))
    rebound = arp([1047, 1568, 2093], 0.05, kind="square", duty=0.3)
    return echo(mix(ring, chime, gain(rebound, 0.6)),
                delay=0.05, feedback=0.28, taps=2)


def s_parrykill():
    """Parry kill."""
    rise = arp([1047, 1568], 0.045, kind="square", duty=0.3)
    body = env(sweep(260, 90, 0.18, "sine"), a=0.001, d=0.06, s=0.5, r=0.08)
    ring = gain(decay(lowpass(noise(0.03), 0.6), 4.5), 0.5)
    return mix(ring, gain(rise, 0.65), gain(body, 0.85))


def s_soulpunt():
    """Lost soul kicked back."""
    whoop = env(sweep(420, 1180, 0.16, "sine"), a=0.012, d=0.05, s=0.6, r=0.1)
    air = gain(decay(lowpass(noise(0.1), 0.12), 1.6), 0.3)
    return echo(mix(gain(whoop, 0.9), air), delay=0.08, feedback=0.4, taps=3)


def s_stagger():
    """A boss staggers: a low struck-bell drop under a rising two-note call."""
    bell = mix(gain(decay(osc(98, 0.6, "sine"), 1.6), 0.9),
               gain(decay(osc(147, 0.6, "sine"), 2.2), 0.5))
    hit = gain(decay(lowpass(noise(0.05), 0.3), 5.0), 0.6)
    call = arp([784, 1175], 0.06, kind="square", duty=0.3)
    return echo(mix(bell, hit, gain(call, 0.5)), delay=0.07, feedback=0.3, taps=2)


def s_jammed():
    """A boss's gun jams: three sputters and a dull clunk."""
    sputter = cat(gain(decay(lowpass(noise(0.04), 0.2), 6.0), 0.7), silence(0.03),
                  gain(decay(lowpass(noise(0.04), 0.2), 6.0), 0.55), silence(0.03),
                  gain(decay(lowpass(noise(0.05), 0.15), 5.0), 0.45))
    clunk = env(sweep(180, 70, 0.14, "square", 0.4), a=0.001, d=0.05, s=0.4, r=0.06)
    return cat(sputter, gain(clunk, 0.8))


def s_meteor():
    """A meteor: a falling whistle into a deep boom."""
    whistle = env(sweep(1600, 500, 0.16, "sine"), a=0.01, d=0.05, s=0.7, r=0.03)
    boom = mix(gain(decay(lowpass(noise(0.35), 0.08), 2.2), 0.9),
               gain(decay(osc(60, 0.35, "sine"), 2.5), 0.8))
    return cat(gain(whistle, 0.5), boom)


def s_thrown():
    whoosh = gain(decay(lowpass(noise(0.14), 0.1), 1.0), 0.55)
    thunk = env(osc(130, 0.1, "sine"), a=0.001, d=0.04, s=0.5, r=0.05)
    return cat(whoosh, gain(thunk, 0.9))


def s_style():
    """Variety reward: four quick rising notes, distinct from the three-note s_combo."""
    return echo(arp([659, 880, 1109, 1397], 0.035, duty=0.25),
                delay=0.06, feedback=0.3, taps=3)


def s_combo(step):
    """Chain tier-up; step 0-4 selects the base pitch, higher per tier."""
    base = [392, 523, 659, 784, 1047][step]
    notes = [base, base * 1.26, base * 1.5]
    return echo(arp(notes, 0.04, duty=0.3), delay=0.05, feedback=0.25, taps=2)


def s_combobreak():
    """Chain lost."""
    return env(sweep(523, 131, 0.26, "square", 0.5), a=0.003, d=0.1, s=0.45, r=0.1)


def s_rank():
    """End-of-map grade fanfare."""
    return echo(arp([523, 659, 784, 1047, 1319], 0.07, duty=0.4),
                delay=0.09, feedback=0.35, taps=3)


def s_ding():
    """Critical and backstab chime: a struck bell, inharmonic partials over a short click."""
    partials = [(1568, 1.0, 1.15), (1568 * 2.76, 0.45, 0.7), (1568 * 5.4, 0.2, 0.4), (1568 * 0.5, 0.3, 1.15)]
    bell = mix(*[gain(decay(osc(f, dur, "sine"), 3.0), g) for f, g, dur in partials])
    click = gain(decay(lowpass(noise(0.012), 0.6), 2.0), 0.35)
    return echo(mix(bell, click), delay=0.11, feedback=0.22, taps=2)


def s_headshot():
    """Headshot: a sharp crack, a falling metallic ping and a low thump."""
    crack = gain(decay(lowpass(noise(0.07), 0.55), 3.5), 0.9)
    ping = gain(decay(sweep(2400, 1900, 0.42, "sine"), 2.6), 0.55)
    thump = gain(decay(osc(85, 0.16, "sine"), 2.0), 0.8)
    return echo(mix(crack, ping, thump), delay=0.08, feedback=0.25, taps=2)


# Order is fixed by the shared RNG stream; append only.
PATCHES = [
    ("arcade_hit",        s_hit),
    ("arcade_perfect",    s_perfect),
    ("arcade_backstab",   s_backstab),
    ("arcade_overkill",   s_overkill),
    ("arcade_airshot",    s_airshot),
    ("arcade_pointblank", s_pointblank),
    ("arcade_longshot",   s_longshot),
    ("arcade_scoped",     s_scoped),
    ("arcade_sighted",    s_sighted),
    ("arcade_revenge",    s_revenge),
    ("arcade_kick",       s_kick),
    ("arcade_parry",      s_parry),
    ("arcade_knife",      s_knife),
    ("arcade_thrown",     s_thrown),
    ("arcade_style",      s_style),
    ("arcade_combobreak", s_combobreak),
    ("arcade_rank",       s_rank),

    ("arcade_returned",   s_returned),
    ("arcade_parrykill",  s_parrykill),
    ("arcade_soulpunt",   s_soulpunt),
    ("arcade_stagger",    s_stagger),
    ("arcade_jammed",     s_jammed),
    ("arcade_meteor",     s_meteor),

    ("arcade_ding",       s_ding),
    ("arcade_headshot",   s_headshot),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0.0

    for name, fn in PATCHES:
        p, dur = write(name, fn())
        print("%-22s %5.2fs" % (name, dur))
        total += dur

    for i in range(5):
        p, dur = write("arcade_combo%d" % (i + 1), s_combo(i))
        print("%-22s %5.2fs" % ("arcade_combo%d" % (i + 1), dur))
        total += dur

    print("%d sounds, %.2fs total, written to %s"
          % (len(PATCHES) + 5, total, os.path.normpath(OUT)))


if __name__ == "__main__":
    main()

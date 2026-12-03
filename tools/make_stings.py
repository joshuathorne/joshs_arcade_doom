"""
Conditions the player-supplied comic-card stings into the arcade sound set.

These three are the only recordings in the 1.3 audio set - everything else is
synthesised by make_sounds.py - so they arrive at whatever level and trim the
source had, and that turned out to be the reason nobody could hear them.

MEASURED, before conditioning:

    batman-sting-1.mp3   1.19s  peak 0.981  rms 0.0859 (-21.3 dBFS)
    batman-sting-2.mp3   1.10s  peak 0.924  rms 0.0877 (-21.1 dBFS)
    batman-sting-3.mp3   0.78s  peak 0.962  rms 0.0982 (-20.2 dBFS)

against the generated set, which make_sounds.py normalises to peak 0.72:

    arcade_kick.wav      0.20s  peak 0.720  rms 0.2035 (-13.8 dBFS)
    arcade_overkill.wav  0.38s  peak 0.720  rms 0.1889 (-14.5 dBFS)

Same peak, 7 dB less RMS. Peak normalisation is the wrong measure for a brass
stab: one transient sample hits full scale and the body sits far below it, so
the file looks loud and plays quiet. Under Project Brutality's own punch audio
and Ravik's sound pack it was simply gone.

Three fixes, in order:

  1. Trim. 45-85 ms of leading silence meant the sting landed two or three tics
     after the punch, which reads as unrelated rather than late. Stings 1 and 2
     also carried ~0.4 s of trailing silence, which dragged whole-file RMS down
     and bought nothing.
  2. Normalise on RMS, not peak - that is the measure that matches how loud
     two sounds actually seem. The level is set by PB's punch, which plays in
     the same tic; see TARGET_RMS.
  3. Soft-limit, then peak-normalise. Straight gain cannot fix these: the
     transient is already at -0.2 dBFS while the body sits 20 dB below it, so
     any gain that lifts the body clips the stab. tanh is the standard answer -
     it squashes the peak smoothly and lets the body come up, which is exactly
     what a brass stab can take and a chiptune blip cannot.

Output is 16-bit mono 44.1 kHz WAV, like the rest of the set. WAV also drops a
codec dependency: the port ships sndfile.dll and no mpg123.dll, and MP3 sound
effects happening to decode on this build is not something to rely on.

The mp3s stay here under tools/, which pack.py prunes, so only the conditioned
WAVs ship.

Run from E:\\M.Doom:
    PYTHONPATH=E:/tmp/pylibs python Addons/CUSTOM/joshs_arcade_doom/tools/make_stings.py
"""
import math
import os
import struct
import wave

import miniaudio

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sounds as ms  # noqa: E402  - one synthesiser, borrowed

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "stings-src")
OUT = os.path.normpath(os.path.join(HERE, "..", "sounds", "comic"))
ZS = os.path.normpath(os.path.join(HERE, "..", "csh_classes",
                                   "comic_stings.txt"))

RATE = 44100

# Pre-tanh drive. Set against what the sting actually plays OVER, which is
# PB's punch impact (player/cyborg/fist -> plspnch1-5.ogg) in the same tic:
# loudest 100 ms -1.1 to -2.7 dBFS, peaks +6 to +7 dBFS in the float OGG.
# The old 0.195 matched the generated set and left the sting at -9 to -11,
# 8-10 dB under the punch, and A_StartSound cannot make up the difference
# because volume caps at 1.0 (s_sound.cpp:438). 0.65 lands every sting at
# -5.2 to -5.7.
TARGET_RMS = 0.65
PEAK_CEIL = 0.95

# Anything below this is silence for trimming purposes.
GATE = 0.02
# Kept in front of the first real sample, so the attack is not clipped off.
PREROLL = 0.005

SOURCES = [
    "batman-sting-1.mp3",
    "batman-sting-2.mp3",
    "batman-sting-3.mp3",
]

# ------------------------------------------------------------------- weights
#
# Each source makes TWO stings, and which one plays is decided by the punch
# rather than by chance: an ordinary jab gets the light one, a berserk smash or
# a charged fist gets the heavy one. Variation that means something beats
# variation that is only noise - the player can hear that the big punch was
# big.
#
# LIGHT is the stab and little else: trimmed to the attack, so it is out of the
# way before the next jab lands.
#
# HEAVY keeps the whole decay and puts a low thud under the front of it. The
# thud is synthesised here with make_sounds.py's own primitives rather than a
# second copy of them, for the same reason make_comic.py imports the callout
# renderer - one generator per kind of thing.
LIGHT_LEN = 0.34        # seconds of the stab to keep
LIGHT_FADE = 0.06       # fade at the end of that, so it does not cut square
# How loud the low layer sits under the stab. Scales with TARGET_RMS: the thud
# must keep the heavy at 15-18% of its energy under 200 Hz, or the driven stab
# swamps it and the heavy weight stops sounding heavy.
HEAVY_THUD = 1.2


def rms(buf):
    if not buf:
        return 0.0
    return math.sqrt(sum(v * v for v in buf) / len(buf))


def dbfs(v):
    return 20.0 * math.log10(max(v, 1e-9))


def condition(path):
    d = miniaudio.decode_file(path, nchannels=1, sample_rate=RATE)
    buf = [s / 32768.0 for s in d.samples]
    before = (len(buf) / RATE, max(abs(v) for v in buf), rms(buf))

    first = next((i for i, v in enumerate(buf) if abs(v) > GATE), 0)
    last = next((i for i in range(len(buf) - 1, -1, -1) if abs(buf[i]) > GATE),
                len(buf) - 1)

    start = max(0, first - int(PREROLL * RATE))
    # A little tail past the last audible sample, so the decay is not cut square.
    end = min(len(buf), last + int(0.02 * RATE))
    buf = buf[start:end]

    # Drive toward the target RMS, then soft-clip. The tanh curve is close to
    # linear below about half scale, so the body is lifted cleanly and only
    # the transient is rounded off.
    gain = TARGET_RMS / max(rms(buf), 1e-9)
    buf = [math.tanh(v * gain) for v in buf]

    # And back down to a fixed peak, so these sit with the generated set rather
    # than above it.
    peak = max(abs(v) for v in buf)
    buf = [v * (PEAK_CEIL / max(peak, 1e-9)) for v in buf]
    after = (len(buf) / RATE, max(abs(v) for v in buf), rms(buf))

    return buf, before, after, gain


def normalise(buf):
    """Back to the fixed peak after a treatment has changed the level."""
    peak = max((abs(v) for v in buf), default=0.0)
    return [v * (PEAK_CEIL / max(peak, 1e-9)) for v in buf]


def make_light(buf):
    """The stab and little else - out of the way before the next jab lands."""
    n = min(len(buf), int(LIGHT_LEN * RATE))
    out = buf[:n]

    f = int(LIGHT_FADE * RATE)
    for i in range(max(0, n - f), n):
        out[i] *= (n - i) / max(1, f)

    return normalise(out)


def make_heavy(buf):
    """The whole stab with a low thud under the front of it.

    The thud is make_sounds.py's own sweep/env, not a second implementation -
    the mod has one synthesiser and this borrows it.
    """
    thud = ms.env(ms.sweep(170, 48, 0.20, "sine"),
                  a=0.001, d=0.06, s=0.35, r=0.09)
    thud = ms.gain(thud, HEAVY_THUD)

    out = list(buf)
    for i, v in enumerate(thud):
        if i < len(out):
            out[i] += v

    # tanh again, because the layer can push the front past full scale and a
    # hard clip on a bass transient is the one thing that would sound broken.
    return normalise([math.tanh(v) for v in out])


def write(buf, name):
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in buf))
    return path


def write_table():
    """Emit the ZScript sting table.

    The pick happens in ZScript rather than through SNDINFO's $random,
    because $random is uniform and therefore repeats - and a brass stab
    landing twice in a row reads as a bug. CSH_Comic picks from the ones it
    did NOT just play, which needs the count here rather than in SNDINFO.

    A switch, not a static const array: ZScript will not read one of those
    from inside a static function.
    """
    lines = [
        "// GENERATED by tools/make_stings.py - do not edit.",
        "//",
        "// The comic-word stings, in two weights. Which weight plays is",
        "// decided by the punch - jab or berserk smash - and WHICH of the",
        "// three is picked avoiding the last one, in CSH_ScoreHandler.",
        "//",
        "// SNDINFO still names the lumps; this is what the code picks from,",
        "// so a sting can never be chosen that was not conditioned.",
        "",
        "class CSH_ComicStings",
        "{",
        "	const COUNT = %d;" % len(SOURCES),
        "",
        "	// 0 = light (an ordinary fist), 1 = heavy (berserk or charged).",
        "	clearscope static Sound At(int weight, int i)",
        "	{",
        "		switch(weight * COUNT + i)",
        "		{",
    ]
    for w, tag in enumerate(("light", "heavy")):
        for i in range(len(SOURCES)):
            lines.append('			case %d: return "csh/punch%s%d";'
                         % (w * len(SOURCES) + i, tag, i + 1))
    lines += [
        "		}",
        '		return "";',
        "	}",
        "}",
        "",
    ]

    with open(ZS, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    return len(lines)


def main():
    os.makedirs(OUT, exist_ok=True)

    print("%-16s %-26s %-26s" % ("", "source", "conditioned"))
    made = 0

    for i, src in enumerate(SOURCES):
        buf, b, a, gain = condition(os.path.join(SRC, src))
        print("%-16s %5.2fs peak %.2f rms %5.1f dB   "
              "%5.2fs peak %.2f rms %5.1f dB   x%.2f"
              % (src, b[0], b[1], dbfs(b[2]), a[0], a[1], dbfs(a[2]), gain))

        for tag, treat in (("light", make_light), ("heavy", make_heavy)):
            out = treat(buf)
            name = "csh_punch%s%d" % (tag, i + 1)
            write(out, name)
            made += 1
            print("    %-24s %5.2fs peak %.2f rms %5.1f dB"
                  % (name, len(out) / RATE,
                     max(abs(v) for v in out), dbfs(rms(out))))

    n = write_table()
    print("\n%d stings written to %s" % (made, OUT))
    print("%d lines written to %s" % (n, ZS))


if __name__ == "__main__":
    main()

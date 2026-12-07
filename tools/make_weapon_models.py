"""Render PB weapon pickup models (and PB_UpgradeItem models) to angle sheets for the ARMORY card.
Run: python tools/make_weapon_models.py [project_brutality*.pk3]  (default: newest under Mods/).
Needs Pillow in E:/tmp/pylibs. Skins are 256x1 palette strips, so each triangle is one flat colour.
"""
# Pre-rendered: ZScript has no model draw (engine ui/menu/playerdisplay.zs is 2D); camera textures render only at GS_LEVEL/GS_TITLELEVEL.
import glob
import math
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, "E:/tmp/pylibs")

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT_ART = os.path.join(ROOT, "graphics", "cshmodel")
OUT_TAB = os.path.join(ROOT, "csh_weapon_models.txt")

# 24 angles at 15 degrees; 192 px cells, 6 columns: a 1152x768 sheet each.
FRAMES = 24
COLS = 6
CELL = 192

# Supersample factor before the LANCZOS reduce; 2 leaves seams on the
# minigun barrels, 4 doubles the time for no visible gain.
SS = 3

# Depth from turn() counts away from the viewer: +PITCH puts the camera above
# the model, and a light in front has a negative depth component.
PITCH = 20.0                 # degrees the camera sits above the model
LIGHT = (-0.5, 0.6, -0.62)   # front-left and above, in the camera's frame
AMBIENT = 0.42

# Per-sheet gain puts the 98th percentile of opaque luminance at EXPOSE_TO.
# PB palette means vary (axe 101.7, shotgun 62.5); measured 0.0% of pixels
# over 250 on every weapon.
EXPOSE_TO = 190.0
EXPOSE_RANGE = (0.8, 2.2)

MD3 = b"IDP3"


def pb_pk3(argv):
    if len(argv) > 1:
        return argv[1]

    pat = os.path.join(ROOT, "..", "..", "..", "Mods", "Project Brutality",
                       "project_brutality*.pk3")
    found = sorted(glob.glob(pat), key=os.path.getmtime)

    if not found:
        raise SystemExit("no project_brutality*.pk3 under Mods/ - pass one")

    return found[-1]


# PB's `Player.WeaponSlot` lines, the same list CSH_Armoury reads at run time.
def roster(z):
    out = []

    for n in z.namelist():
        if not n.lower().endswith(("zsplayer.zsc", "zsplayer.zs")):
            continue

        t = z.read(n).decode("latin-1")

        for m in re.finditer(r"Player\.WeaponSlot\s+(\d+)\s*,([^;]*);", t,
                             re.I):
            for name in re.findall(r'"([^"]+)"', m.group(2)):
                out.append((int(m.group(1)), name))

    return out


# PB_UpgradeItem class names; make_equipment.py joins each to its weapon.
UPGRADE = re.compile(
    r'(?im)^\s*(?:class|actor)\s+(\w+)\s*:\s*PB_UpgradeItem\b')


def upgrades(z):
    out = []

    for n in z.namelist():
        if not n.lower().endswith((".zs", ".zsc", ".zc", ".dec", ".txt")):
            continue

        try:
            t = z.read(n).decode("latin-1")
        except Exception:
            continue

        if "PB_UpgradeItem" in t:
            out += UPGRADE.findall(t)

    return out


# `Model <Class> { Path ... Model 0 <md3> SKIN 0 <png> scale x y z }`.
BLOCK = re.compile(r"^[ \t]*Model[ \t]+([A-Za-z0-9_]+)[ \t]*\r?\n[ \t]*\{"
                   r"(.*?)^[ \t]*\}", re.M | re.S | re.I)


def models(z):
    out = {}

    for n in z.namelist():
        if not os.path.basename(n).lower().startswith("modeldef"):
            continue

        # Skip the Chex filter's duplicate blocks.
        if "chex" in n.lower():
            continue

        t = z.read(n).decode("latin-1")

        for m in BLOCK.finditer(t):
            body = m.group(2)

            path = re.search(r'Path\s+"([^"]+)"', body, re.I)
            mdl = re.search(r'Model\s+\d+\s+"([^"]+)"', body, re.I)
            skin = re.search(r'Skin\s+\d+\s+"([^"]+)"', body, re.I)
            scl = re.search(r"Scale\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", body,
                            re.I)
            off = re.search(r"AngleOffset\s+(-?[\d.]+)", body, re.I)

            if not (path and mdl and skin):
                continue

            out[m.group(1)] = dict(
                path=path.group(1).replace("\\", "/"),
                model=mdl.group(1),
                skin=skin.group(1),
                scale=(float(scl.group(1)), float(scl.group(2)),
                       float(scl.group(3))) if scl else (1.0, 1.0, 1.0),
                yaw=float(off.group(1)) if off else 0.0)

    return out


def lump(z, path, name):
    """Read a pk3 member by path, case-insensitively."""
    want = ("%s/%s" % (path, name)).lower()

    for n in z.namelist():
        if n.lower() == want:
            return z.read(n)

    return None


def read_md3(data):
    if data[:4] != MD3:
        raise ValueError("not an md3: %r" % data[:4])

    nsurf = struct.unpack("<i", data[84:88])[0]
    ofs_surf = struct.unpack("<i", data[100:104])[0]

    surfaces = []
    o = ofs_surf

    for _ in range(nsurf):
        nverts, ntris = struct.unpack("<2i", data[o + 80:o + 88])
        ofs_tri, _, ofs_st, ofs_xyz, ofs_end = struct.unpack(
            "<5i", data[o + 88:o + 108])

        tris = struct.unpack("<%di" % (ntris * 3),
                             data[o + ofs_tri:o + ofs_tri + ntris * 12])
        st = struct.unpack("<%df" % (nverts * 2),
                           data[o + ofs_st:o + ofs_st + nverts * 8])

        # Frame 0 only; for the 16-frame thrown axes it is the rest pose.
        raw = struct.unpack("<%dh" % (nverts * 4),
                            data[o + ofs_xyz:o + ofs_xyz + nverts * 8])

        verts = []
        norms = []

        for i in range(nverts):
            x, y, z, n = raw[i * 4:i * 4 + 4]
            verts.append((x / 64.0, y / 64.0, z / 64.0))

            # Packed normal: latitude and longitude bytes.
            lat = ((n >> 8) & 0xFF) * (2.0 * math.pi / 255.0)
            lng = (n & 0xFF) * (2.0 * math.pi / 255.0)

            norms.append((math.cos(lat) * math.sin(lng),
                          math.sin(lat) * math.sin(lng),
                          math.cos(lng)))

        surfaces.append(dict(tris=tris, st=st, verts=verts, norms=norms))
        o += ofs_end

    return surfaces


def palette(data):
    import io as _io

    im = Image.open(_io.BytesIO(data)).convert("RGBA")
    px = im.load()

    return [px[i, 0] for i in range(im.size[0])], im.size[0]


def turn(x, y, z, cy, sy, cp, sp):
    """Rotate by camera yaw and pitch; returns (screenX, up, depth away from viewer)."""
    rx = x * cy - y * sy
    ry = x * sy + y * cy

    return rx, z * cp + ry * sp, ry * cp - z * sp


def project(surfaces, yaw_deg, zscale):
    """Every triangle in screen space, with its depth, colour and normal."""
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    cp, sp = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))

    out = []

    for s in surfaces:
        rot = []

        for (x, y, z) in s["verts"]:
            rot.append(turn(x, y, z * zscale, cy, sy, cp, sp))

        # Normals are rotated without zscale; scaling them skews the lighting.
        nrm = [turn(nx, ny, nz, cy, sy, cp, sp)
               for (nx, ny, nz) in s["norms"]]

        T = s["tris"]
        ST = s["st"]

        for i in range(0, len(T), 3):
            a, b, c = T[i], T[i + 1], T[i + 2]

            # Triangle normal is the sum of its vertex normals.
            nx = nrm[a][0] + nrm[b][0] + nrm[c][0]
            ny = nrm[a][1] + nrm[b][1] + nrm[c][1]
            nz = nrm[a][2] + nrm[b][2] + nrm[c][2]

            # Colour from one vertex's palette index; averaging indices on a
            # palette strip yields an unrelated colour.
            out.append((rot[a], rot[b], rot[c], ST[a * 2], (nx, ny, nz)))

    return out


def bounds(tris):
    xs = []
    ys = []

    for a, b, c, _u, _n in tris:
        for p in (a, b, c):
            xs.append(p[0])
            ys.append(p[1])

    return min(xs), max(xs), min(ys), max(ys)


# Painter sort, Pillow fills; vs a z-buffer, artifacts on 2 of 24 axe frames (haft only).
def draw(tris, pal, palw, scale, ox, oy):
    lx, ly, lz = LIGHT
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    shade = 1.0 - AMBIENT
    big = CELL * SS
    order = []

    for a, b, c, u, n in tris:
        # No backface cull: PB model winding is inconsistent and culling drops
        # front faces (minigun). The painter sort hides back faces.
        nx, ny, nz = n
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0

        # Half-Lambert: dot product mapped to 0..1, keeping a gradient on the
        # side facing away from the light.
        lam = 0.5 + 0.5 * (nx * lx + ny * ly + nz * lz) / nl
        k = AMBIENT + shade * lam

        idx = min(palw - 1, max(0, int(u * palw)))
        r, g, bl, al = pal[idx]

        order.append(((a[2] + b[2] + c[2]) / 3.0,
                      (a[0] * scale + ox, oy - a[1] * scale,
                       b[0] * scale + ox, oy - b[1] * scale,
                       c[0] * scale + ox, oy - c[1] * scale),
                      (int(r * k), int(g * k), int(bl * k), al)))

    order.sort(key=lambda t: t[0], reverse=True)

    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Outline in the fill colour closes hairline seams between shared edges.
    for _, poly, col in order:
        d.polygon(poly, fill=col, outline=col)

    # Downsample from SS for antialiasing.
    return im.resize((CELL, CELL), Image.LANCZOS)


def sheet(surfaces, pal, palw, zscale, yaw0):
    """Render FRAMES angles fitted to their union bounds, so the weapon does not pulse."""
    posed = [project(surfaces, yaw0 + i * (360.0 / FRAMES), zscale)
             for i in range(FRAMES)]

    x0 = y0 = 1e9
    x1 = y1 = -1e9

    for t in posed:
        a, b, c, d_ = bounds(t)
        x0, x1 = min(x0, a), max(x1, b)
        y0, y1 = min(y0, c), max(y1, d_)

    # Supersampled pixels; draw() reduces.
    big = CELL * SS
    span = max(x1 - x0, y1 - y0) or 1.0
    scale = (big - 8 * SS) / span
    ox = big / 2 - (x0 + x1) / 2 * scale
    oy = big / 2 + (y0 + y1) / 2 * scale

    rows = (FRAMES + COLS - 1) // COLS
    out = Image.new("RGBA", (CELL * COLS, CELL * rows), (0, 0, 0, 0))

    for i, t in enumerate(posed):
        out.paste(draw(t, pal, palw, scale, ox, oy),
                  (CELL * (i % COLS), CELL * (i // COLS)))

    return out, rows


def expose(img):
    """Scale RGB so the 98th percentile lands on EXPOSE_TO; returns (image, gain)."""
    mask = img.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    hist = img.convert("RGB").convert("L").histogram(mask)

    opaque = sum(hist)
    if opaque == 0:
        return img, 1.0

    want = opaque * 0.98
    acc = 0
    p98 = 255

    for v, c in enumerate(hist):
        acc += c

        if acc >= want:
            p98 = v
            break

    lo, hi = EXPOSE_RANGE
    gain = max(lo, min(hi, EXPOSE_TO / max(1, p98)))

    r, g, b, a = img.split()
    lift = lambda ch: ch.point(lambda v: min(255, int(v * gain)))

    return Image.merge("RGBA", (lift(r), lift(g), lift(b), a)), gain


def main(argv):
    pk3 = pb_pk3(argv)
    z = zipfile.ZipFile(pk3)

    have = models(z)
    want = roster(z)

    if not want:
        raise SystemExit("no Player.WeaponSlot lines in %s" % pk3)

    # Upgrades get slot 0; the slot is only printed.
    want += [(0, u) for u in upgrades(z) if u not in dict(
        (c, s) for s, c in want)]

    os.makedirs(OUT_ART, exist_ok=True)

    rows_out = []
    missing = []

    for slot, cls in want:
        rec = have.get(cls)

        if not rec:
            missing.append(cls)
            continue

        md3 = lump(z, rec["path"], rec["model"])
        skin = lump(z, rec["path"], rec["skin"])

        if not md3 or not skin:
            missing.append(cls + " (named a file it does not ship)")
            continue

        surfaces = read_md3(md3)
        pal, palw = palette(skin)

        img, rows = sheet(surfaces, pal, palw, rec["scale"][2], rec["yaw"])
        img, gain = expose(img)

        # Prefixed: a texture named after a class name would resolve wherever
        # that class name appears as a string (tools/audit_art_names.py).
        name = "csh_mdl_" + cls.lower() + ".png"

        # Quantised: minigun 284 KB -> 45 KB, no visible loss. FASTOCTREE
        # keeps transparency.
        img.quantize(colors=255,
                     method=Image.FASTOCTREE).save(
                         os.path.join(OUT_ART, name), optimize=True)

        rel = "Graphics/cshmodel/" + name
        rows_out.append("%s|%s|%d|%d|%d" % (cls, rel, FRAMES, COLS, CELL))

        print("  %-20s slot %d  %-16s %4d KB  exposure x%.2f"
              % (cls, slot, rec["model"],
                 os.path.getsize(os.path.join(OUT_ART, name)) // 1024, gain))

    with open(OUT_TAB, "w", newline="\n") as f:
        f.write("// GENERATED by tools/make_weapon_models.py - DO NOT EDIT.\n")
        f.write("//\n")
        # csh_classes/report.txt reads the first `src|` line. Header lines use
        # `//` because csh_classes/weapons.txt:816 skips only `//`.
        f.write("// src|%s\n" % os.path.basename(pk3))
        f.write("//\n")
        f.write("// One angle sheet per weapon that PB gives a pickup model.\n")
        f.write("// The ARMORY card draws one cell and steps it on the page\n")
        f.write("// clock; a weapon with no row here keeps its flat sprite.\n")
        f.write("//\n")
        f.write("// CLASS|SHEET|FRAMES|COLS|CELL\n")

        for r in rows_out:
            f.write(r + "\n")

    print()
    print("  %d sheets, %d of the roster with no model: %s"
          % (len(rows_out), len(missing), ", ".join(missing)))
    print("  wrote %s" % os.path.relpath(OUT_TAB, ROOT))

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

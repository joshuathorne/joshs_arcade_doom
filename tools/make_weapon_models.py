"""
Render PB's weapon PICKUP MODELS to angle sheets the ARMORY card can spin.

A BUILD STEP BECAUSE A MENU CANNOT DRAW A MODEL. There is no ZScript call
that renders one - the whole model surface is A_ChangeModel, SetModelFlag,
ClearModelFlag and ResetModelFlags, all of which change which model an actor
WEARS. The engine's own rotating display, the player setup screen, is 2D
sprite rotations and nothing more (ui/menu/playerdisplay.zs).

The in-world routes are worse rather than impossible: a camera texture
renders only inside RenderView, which runs at GS_LEVEL and GS_TITLELEVEL
only, so it freezes at an intermission (gamestate is GS_CUTSCENE there) and
has no level to draw at the title screen. The device opens in all three.

So the model is rendered HERE, once, into a grid of angles, and the card
draws one cell of it. That works in every context, costs one DrawTexture,
and ships as our own art.

WHAT MAKES THIS CHEAP, and it is specific to how PB authored these:

  the skins are 256x1 PALETTE STRIPS - measured on all of them - so a
  vertex's `u` is a palette index and `v` is always 0.5. There is no texture
  to sample: every triangle is one flat colour. That is the whole reason a
  pure-Python renderer is fast enough.
  the pickup models are SINGLE FRAME md3 v15, so no interpolation.
  MODELDEF blocks are keyed by the WEAPON CLASS NAME, so the roster needs no
  sprite indirection: `Model PB_Minigun { ... }`.

PAINTER'S ALGORITHM, not a z-buffer. Triangles are sorted back to front and
filled with Pillow, which does the rasterising in C; a per-pixel z-buffer in
Python is minutes per frame rather than seconds. The cost is minor artifacts
where a thin part is edge-on. Measured against a real z-buffer on the axe:
visible on 2 frames of 24, and only at the haft.

THE BOUNDING BOX IS THE UNION OF EVERY ANGLE. Fitting each frame to its own
bounds makes the weapon pulse as it spins - the same lesson
make_weapon_crops.py already carries.

THE UPGRADED VARIANTS ARE RENDERED TOO. PB_MinigunUpgrade (the tri-barrel),
PB_AutoshotgunUpgrade, PB_HDMRUpgrade and PB_SGMagazine are the same weapon
after its upgrade, and PB_ChainsawPickup and PB_M1PlasmaPickup are pickups
for weapons the rack already lists - six more blocks, keyed by their own
class name.

This note used to say the weapon link was "only DERIVABLE for two of them"
and that half a mapping was not a rule. That was wrong, and it is what kept
the upgrades off the card: every PB_UpgradeItem names its weapon outright in
its own Pickup state, so the join is parsed rather than guessed. It is
make_equipment.py that does the joining, into @upgrades; here the class name
is enough, because the ARMORY looks a sheet up by class either way.

    python tools/make_weapon_models.py [path/to/project_brutality*.pk3]

With no argument it finds the newest staging pk3 under Mods/.
Needs Pillow:  pip install --target E:/tmp/pylibs pillow
"""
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

# The grid. 24 angles is 15 degrees a step, which reads as a turn rather than
# as a flicker; 192 is the cell size the ARMORY card draws at on a 1080p
# screen with room to spare. Together: a 1152x768 sheet per weapon, and about
# 3 MB for the roster.
FRAMES = 24
COLS = 6
CELL = 192

# Supersample. Every frame is drawn at CELL * SS and reduced with LANCZOS,
# which is what removes the hairline between two triangles sharing an edge
# and the stair-stepping on every silhouette. 3 is the knee: 2 still shows
# seams on the minigun's barrels, 4 costs twice as long for no visible gain.
SS = 3

# The camera, and the light that rides with it.
#
# turn() answers (screenX, up, depth) and the painter sort draws the LARGEST
# depth first, so depth counts AWAY from the viewer. That fixes both signs
# here: +PITCH lifts the camera above the model, and a light in front of it
# carries a negative depth component.
#
# THE FIRST BUILD HAD BOTH BACKWARDS, and the sheets it shipped are the
# receipt. The camera sat under the weapon - asked of turn() itself, the
# model's bottom came out at depth -0.342 against its top at +0.342 - and the
# light lay behind and below, so every face on screen was one turned away
# from it. Opaque-pixel mean luminance over the 17 sheets was 23.7 of 255,
# median 19.6, with 94.1% of it under 64. Fixing the two signs alone took the
# minigun from 21.2 to 44.0 and the shotgun from 23.0 to 38.6.
PITCH = 20.0                 # degrees the camera sits above the model
LIGHT = (-0.5, 0.6, -0.62)   # front-left and above, in the camera's frame
AMBIENT = 0.42

# EXPOSURE, settled per weapon. PB paints these at very different levels -
# the axe's palette means 101.7 against the shotgun's 62.5 - so one
# multiplier either leaves the dark ones dark or flattens the bright ones:
# at a global 1.5 the shotgun reached a mean of 57.9 while the axe lost the
# gradient down its haft. Each sheet is scaled instead so its 98th percentile
# of opaque luminance lands on the same place, which sets the level and keeps
# the palette's own relationships inside one weapon.
#
# THE 98TH, rather than the mean or the median: driven to one value it needs
# the narrowest band of gains across the roster - 1.30 wide against 1.61 for
# the mean and 1.68 for the median - and it clips nothing, measured at 0.0%
# of pixels over 250 on every weapon.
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


# --------------------------------------------------------------- the roster
#
# PB's own `Player.WeaponSlot` lines, which is the same list CSH_Armoury
# reads at run time off the pawn. Parsed rather than copied so the two cannot
# drift.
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


# The upgrades, by class name only. What each one upgrades is make_equipment's
# job; a sheet is keyed by class, so all this needs is the roster.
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


# -------------------------------------------------------------- the models
#
# `Model <Class> { Path ... Model 0 <md3> SKIN 0 <png> scale x y z }`.
BLOCK = re.compile(r"^[ \t]*Model[ \t]+([A-Za-z0-9_]+)[ \t]*\r?\n[ \t]*\{"
                   r"(.*?)^[ \t]*\}", re.M | re.S | re.I)


def models(z):
    out = {}

    for n in z.namelist():
        if not os.path.basename(n).lower().startswith("modeldef"):
            continue

        # The chex filter is another game's copy of the same blocks.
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
    """A member by path, case-insensitively - MODELDEF spells these freely."""
    want = ("%s/%s" % (path, name)).lower()

    for n in z.namelist():
        if n.lower() == want:
            return z.read(n)

    return None


# ----------------------------------------------------------------- the md3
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

        # Frame 0. A pickup model has one; the thrown axes have sixteen and
        # the first is the one at rest.
        raw = struct.unpack("<%dh" % (nverts * 4),
                            data[o + ofs_xyz:o + ofs_xyz + nverts * 8])

        verts = []
        norms = []

        for i in range(nverts):
            x, y, z, n = raw[i * 4:i * 4 + 4]
            verts.append((x / 64.0, y / 64.0, z / 64.0))

            # The packed normal: a latitude and a longitude byte, each a
            # 256th of a turn. Thrown away by the first pass, which is why
            # every triangle shaded as its own plate.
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


# -------------------------------------------------------------- the render
def turn(x, y, z, cy, sy, cp, sp):
    """One vector through the same yaw and pitch the camera uses.

    Answers (screenX, up, depth), depth counting away from the viewer. The
    pitch terms carry the sign that puts the camera above the model, so its
    top comes out nearer than its bottom and the far end of it rides higher
    up the frame.
    """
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

        # The SURFACE normals, turned with the model. Not scaled by zscale:
        # a normal is a direction, and scaling one bends the light.
        nrm = [turn(nx, ny, nz, cy, sy, cp, sp)
               for (nx, ny, nz) in s["norms"]]

        T = s["tris"]
        ST = s["st"]

        for i in range(0, len(T), 3):
            a, b, c = T[i], T[i + 1], T[i + 2]

            # The triangle's own normal, averaged from its three vertices -
            # so a curved surface shades as a curve rather than as plates.
            nx = nrm[a][0] + nrm[b][0] + nrm[c][0]
            ny = nrm[a][1] + nrm[b][1] + nrm[c][1]
            nz = nrm[a][2] + nrm[b][2] + nrm[c][2]

            # Its colour from ONE vertex's index, and that is not laziness.
            # The skin is a PALETTE STRIP, not a gradient: averaging index 10
            # with index 200 gives 105, which is an unrelated colour. Taking
            # a vertex's index takes a colour the model actually uses.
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


def draw(tris, pal, palw, scale, ox, oy):
    lx, ly, lz = LIGHT
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    shade = 1.0 - AMBIENT
    big = CELL * SS
    order = []

    for a, b, c, u, n in tris:
        # NO BACKFACE CULL. Culling on screen winding loses front faces on
        # any model whose winding is inconsistent, and these are: the first
        # pass dropped patches out of the middle of the minigun. The depth
        # sort covers what the cull would have removed, and costs only time.
        nx, ny, nz = n
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0

        # HALF-LAMBERT: the dot product WRAPPED into 0..1 rather than
        # clipped at 0. Clipping sends the entire half of the model facing
        # away to flat ambient, and on a palette this dark that is a black
        # blob with a lit edge. Wrapping keeps a gradient all the way round,
        # which is what makes a turn read as a turn.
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

    # OUTLINED IN ITS OWN COLOUR, which grows each triangle by half a pixel
    # and closes the hairline the rasteriser leaves between two that share an
    # edge. That hairline is what "stitched together" was.
    for _, poly, col in order:
        d.polygon(poly, fill=col, outline=col)

    # LANCZOS down from the supersample. This is the other half of the seam
    # fix and the whole of the antialiasing.
    return im.resize((CELL, CELL), Image.LANCZOS)


def sheet(surfaces, pal, palw, zscale, yaw0):
    """One weapon, FRAMES angles, fitted to the union of all of them."""
    posed = [project(surfaces, yaw0 + i * (360.0 / FRAMES), zscale)
             for i in range(FRAMES)]

    x0 = y0 = 1e9
    x1 = y1 = -1e9

    for t in posed:
        a, b, c, d_ = bounds(t)
        x0, x1 = min(x0, a), max(x1, b)
        y0, y1 = min(y0, c), max(y1, d_)

    # In SUPERSAMPLED pixels: draw() reduces at the end.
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
    """Scale one sheet so its highlights land on EXPOSE_TO. Answers the gain.

    Done to the FINISHED sheet, which is the same thing as scaling every
    triangle's shade: a colour is the palette entry times k, and the LANCZOS
    reduce is linear, so a gain applied after it clips less than the same
    gain applied before.

    Alpha is left alone - it is the cell's cutout, and lifting it would grow
    every silhouette by the antialiased edge.
    """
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

    # Slot 0: an upgrade is not in a slot of its own. The column is only
    # printed, and a pickup that sits in no slot is the honest thing to show.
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

        # PREFIXED, and not just the class name lowercased.
        #
        # A graphic called `pb_minigun.png` is a bare-name hazard: the engine
        # stores an 8-char shortName per entry and names textures from it, so
        # any string in this mod that happens to be the CLASS name would
        # resolve to this picture. tools/audit_art_names.py caught six of
        # those the moment the first run landed.
        name = "csh_mdl_" + cls.lower() + ".png"

        # QUANTISED, and it is nearly free here. The model is coloured from a
        # 256-entry palette and shaded from it, so a sheet holds few distinct
        # colours however smooth it looks: measured on the minigun, 284 KB of
        # RGBA becomes 45 KB with no visible loss. FASTOCTREE keeps the
        # transparency, which is what the cell is drawn with.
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
        # Provenance in the form csh_classes/report.txt scans for - the first
        # line containing `src|`. `//` rather than `#` because
        # csh_classes/weapons.txt:816 skips only `//`, so a `#` line here
        # would be read as a data row.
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

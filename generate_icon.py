#!/usr/bin/env python3
"""Generate Emerald Tools' mod menu icon: an emerald pickaxe and emerald spear crossed,
on deepslate, where emerald ore is found.

One of four sibling icons (Emerald Tools, Emerald Armor, Quartz Tools, Quartz Armor) that share
one recipe so they read as a set: tools are a pickaxe and the spear crossed at x7, armor is a
chestplate at x6 with the helmet over its shoulder at x5; emerald sits on darkened deepslate,
quartz on darkened netherrack. Each uses the mod's own item textures, with a one texel drop
shadow so the items hold against the rock.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow. Deterministic:
re-running produces identical bytes. Pixels are scaled nearest neighbour, never smoothed; the
ground comes out of the vanilla Minecraft jar.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_ID = "emerald-tools-justfatlard"
OUT = os.path.join(HERE, "src/main/resources/assets", MOD_ID, "icon.png")

MATERIAL = "emerald"
GROUND = "block/deepslate.png"
GROUND_SHADE = 0.55
SHADOW = 0.45

CLEAR = (0, 0, 0, 0)
_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))




def mod_texture(name):
    """One of this mod's own item textures, so the icon shows what it adds."""
    path = os.path.join(HERE, "src/main/resources/assets", MOD_ID, "textures/item", name)
    with open(path, "rb") as f:
        return decode_png(f.read())


def shade(px, factor):
    return (min(255, int(px[0] * factor)), min(255, int(px[1] * factor)),
            min(255, int(px[2] * factor)), px[3])


def mirror(sprite):
    return [row[::-1] for row in sprite]


def crop(sprite):
    """Trim the clear border so sprites stack on what they actually draw."""
    rows = [y for y, row in enumerate(sprite) if any(px[3] for px in row)]
    cols = [x for x in range(len(sprite[0])) if any(row[x][3] for row in sprite)]
    return [row[cols[0]:cols[-1] + 1] for row in sprite[rows[0]:rows[-1] + 1]]


def ground():
    """The rock the gem is mined from, darkened to a backdrop: one block face at x8."""
    tile = vanilla(GROUND)
    return [[shade(tile[y // 8][x // 8], GROUND_SHADE) for x in range(128)] for y in range(128)]


def stamp(canvas, placed):
    """placed: (sprite, scale, left, top). Every sprite's shadow goes down first, a texel
    down and right, so a later sprite is never shadowed by an earlier one; then the sprites."""
    for sprite, n, left, top in placed:
        for y, row in enumerate(sprite):
            for x, px in enumerate(row):
                if px[3]:
                    for dy in range(n):
                        for dx in range(n):
                            cy, cx = top + (y + 1) * n + dy, left + (x + 1) * n + dx
                            if 0 <= cy < 128 and 0 <= cx < 128:
                                canvas[cy][cx] = shade(canvas[cy][cx], SHADOW)
    for sprite, n, left, top in placed:
        for y, row in enumerate(sprite):
            for x, px in enumerate(row):
                if px[3]:
                    for dy in range(n):
                        for dx in range(n):
                            canvas[top + y * n + dy][left + x * n + dx] = px[:3] + (255,)


def build_icon():
    """A pickaxe and the mod's spear crossed at x7, the pickaxe flipped so its head arcs
    over the top left while the spearhead points top right, shafts crossing below: the
    workhorse tool and the newest one, as the set's badge."""
    canvas = ground()
    pick = mirror(mod_texture(MATERIAL + "_pickaxe.png"))
    spear = mod_texture(MATERIAL + "_spear.png")
    stamp(canvas, [(pick, 7, 8, 8), (spear, 7, 8, 8)])
    return canvas


if __name__ == "__main__":
    icon = build_icon()
    assert len(icon) == 128 and len(icon[0]) == 128, "mod menu icons are 128x128"
    write_png(OUT, icon)

#!/usr/bin/env python3
"""
Muchi Muchi Pork! Secret Matsuri (Cave CV1000) - patch build 104

Usage (GOD = your Xbox 360 Muchi Muchi Pork! Games-on-Demand package as a .zip or .7z, any name; required):
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip              -> writes matsuri_u4 next to the zip
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --zip        -> also writes mmporkmat.zip (the set with u4, u2 and u23 replaced)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --mra        -> also writes "Muchi Muchi Pork! Secret Matsuri.mra" (MiSTer)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip -o OUT       -> writes the patched matsuri_u4 to OUT
    python3 patch.py u4 --god GOD --pink pinkswts.zip                      -> a loose original u4 works too (no --zip)

The MATSURI ARRANGE FEVER counter digits are cut from the GOD package, and the extra bosses of MATSURI and MATSURI ARRANGE (code, pictures and voices) from
your Pink Sweets romset, pinkswts.zip (required); nothing of either game is stored here. The bosses' pictures go into
u2 and their voices into u23, so MATSURI and MATSURI ARRANGE need matsuri_u2 and matsuri_u23 from --zip as well.

The original u4 must have CRC32 d06cfa42; the result is checked to be a8438e69.
Only the Python standard library is used.
"""
import argparse, base64, os, sys, zipfile, zlib

ORIG_CRC = 0xD06CFA42
PATCHED_CRC = 0xA8438E69
U2_PATCHED_CRC = 0xBE1E683D
U23_CRC, U24_CRC = 0x4A4B36DF, 0xCE83D07B
U23_PATCHED_CRC = 0x2474A2F0
U4_SIZE = 0x200000
OUT_NAME = "matsuri_u4"
SET_NAME = "mmporkmat.zip"
MRA_NAME = "Muchi Muchi Pork! Secret Matsuri.mra"

# Patch blocks: (offset in the u4 file as stored in the MAME set, bytes)
PATCHES = [
    (0x1C4, base64.b64decode("H4AAAA==")),
    (0x1F0000, base64.b64decode(
    "BdEG0gbTFmACIhBD+48EcgTQK0AJAAkAH4AAAAQMAMAAALkLBAwowBnRM5IA4AIhEEL8jwRxENEt"
    "kgIhEEL8jwRxDtEO0g/TFmACIhBD+48Ecg3QC0AA5AbURmEYIQaJRmVGZhJiUDL3i/avYiEH0CtA"
    "CQAEDKzpfQwAcBCAAAB+DAAKAACAAn4MiAwGDNADBAwA+AACgCYB4APRAiED0QIhA9ArQAkASAys"
    "JE4MQKwGDHAQKNESYzNlKNIgYANiAcgDif9zEUMAiQDjI2ACyASJAXME4AczAIsE4zIhAOIl1jHX"
    "M2ACiAOJA4gBiQSIAosB4iHWLdcn0HIgHdAiIADiIRAzYASIKQIk0CIgAuAHMykCItAiIBnQYiAZ"
    "0GIgMDUCiQ/QC0Al5B7RE+IA4AIhEEL8jwRxCdoH0RJgAYgEiQWIBYkI0CtACQAH0CtACQAH0CtA"
    "CQAEDCT4SAw8H0gM/B4IDMCMBgwczwYMINcGDHDXBAwo+A4MuCcEDIjBBwxIhgcMGIgOCgAMFhAH"
    "BwBQAAACAQIBCAwwCwQMMPh+DPAJBAw0+A4MEDEEDLDBAAAAAAAAAAAE0RJgCCACiwPQK0AJAAsA"
    "AOAJAH4M8AkJDJBwQVVTYClABpEQMAGLK0UJAADgCwACJA0MAaAH5w/nhi+WL6YvIk9DaHNqQ1kS"
    "0AtACQCCYAggGomDUAggF4uYKQKLhVABcKkgBRgDYQhBDDEcMQrQDDEK0A/iIDoCiVBxUHEUcBgY"
    "CRgG0P5wCxgmT/Zq9mkLAPZoDQwgSQQMiMIEDGDCBAxcwiMHAAAEAAAABAAAAAAAAAAAAAAAAAAA"
    "AAMAAAADAAAAAAAAAAAAAAAAAAAAAQAAqPj4Dw8AAAEAEKj4+A8PAAABACCo+PgPDwAAAQAwqPj4"
    "Dw8AAAEAQKj4+A8PAAABAFCo+PgPDwAAAQBgqPj4Dw8AAAEAcKj4+A8PAAABAICo+PgPDwAAAQCQ"
    "qPj4Dw8AAAEAoKj4+A8PAAABALCo+PgPDwAAAQDAqPj4Dw8AAAEA0Kj4+A8PAAABAOCo+PgPDwAA"
    "AQDwqPj4Dw8AAAEAALj4+A8PAAABABC4+PgPDwAAAQAguPj4Dw8AAAEAMLj4+A8PAAABAEC4+PgP"
    "DwAAAQBQuPj4Dw8AAAEAYLj4+A8PAAABAHC4+PgPDwAARVAC0T/JK0EFFAkACAyAchTREmMYxwNl"
    "E9IA5BPXMDQAiRPXIOAwNACLPuB7IAIiIOB7IAESI2YIdhDhVGB7IAImEEH6jwR2iHIBdENgBYjk"
    "iwjSAeACIgISBBIGEgsACBIJAAQMJPhIDDRFgIAAAICAAIBODDCtUkFBQ0VEICAgICAgICAgIEFI"
    "QVJBSEFSICAgICAgICAxVjAuKzEgICAgICAgICAgQU1TVFJVIEkgICAgICAgIEFNU1RSVSBJUkFB"
    "UkdOIEUI0AJgCCAAiQFxAXFo4AMxA4kRLATQK0AJAANhESwD0CtACQAEDCj4CQw0CAkMUAggyBeL"
    "DdIiYigiDYlCYhmTOCIDixmQTAIoIgWJE5BNAhKQJQQHoAHjE2AQyADjAokBoAHjAOMC0itCCQAE"
    "DCj4Bwy+hQAgDgISAgoCEtAJoAkAEtAGoAkAEdADoAkAEdAAoAkAC9ESYRghAYsrQAkAhi+WL6Yv"
    "Ik9DaFNpA2oLSgkAg2QLSpNlJk/2avZpCwD2aAkABAwo+AgM4PgIDAD8CAzA/AgMIP8e0iJiKCIM"
    "izJiKCIGix7UQGIoIgKLHdIrQgkAHNIrQgkAGNZiYAgg+IsV1mJgAIgKifOvCQAA4BrSAiIa0gAi"
    "GtIAIuqvCQAB4AImMmUKoAF1AuACJgHgEtICIhLSACIS0gAiAOUL1P/hCOcK1nImCtALQFIkCtAr"
    "QAkABAwo+AQMLPgEDDD4UQxMXAcM2GoHDPBqSAwcIEgMmPUHDLABBwz6ak4MPKxIDH8iUQzcbwzT"
    "MmM4IwaLDdMwYigiDosM0ytDCQAJ0zJjOCMHiwbTMmMB4iIzAokI0ytDCQAG0ytDCQAEDCj4BAws"
    "+AQMMPhRDExcCQzIZQkM4GUJDORlCwAJAITREVIA5ygiDYk44AcCGgOB0AwzMmAIIAWJEmAMYDFT"
    "ADMAiwHnfdYSYWFQeCcGiwggAokE4DKgARYLAAkACCAEiQSIAoliYhAyKIkcYnTTIeAxZSA1BIkQ"
    "QPqPDHMLAAkAFi82L2YvIk80hAxgDDBt0R0AbdQBJG3QC0AJACZP9mb2Y/ZhCCABiwsACQASJjUW"
    "AOESFhMWFBYB4AEWYVABiAmLYlEgcaqSIjECi6iRAuIhFh2gEhYCiAiLY1EBcRMWPOIiMRSLA+IS"
    "oCEWA4gGi2RRlJIiMQuJAXEJoBQWYlEh4iIxAokA4QsAERbgcRIWAeALAAYWSNZmUAggOYkA4AYW"
    "hi+WL6Yvti8iT2NoStERYAYvStIiYiEhglAA62+REDAEiQNrGEsMO0XRHDuFWTzalIRlkRwwASqR"
    "haGBYZCigWCQo4EA4KSBPtdA00HSRrAJAD3XDrAEeTrXC7AEefZgNdEBISZP9mv2avZpCwD2aAsA"
    "CQCTYzRkNGEcYTRlXGUwZmxmcuImMQaLKDGEUBYwAIsTYAw2I2E2kzw0U2AfyQggBYkLcB/iJjAB"
    "iy2TPDRjYB/JCCAFiRwwH+ImMAGLJJM8NEEqU2AYQGwwoYEakKKBC+AYQBwwo4Ed0x7SIk/0fzIv"
    "IR8A4AIfo2QN1RHQC0CzZgx/Jk8LAAkA4AD/AAAQ8PAfH8b6ABAACAAECQB+DCgMBQwc9wQMfMgE"
    "DLLIBAyYyAQMpMgEDFDIBgxgnAAAAAAHDLCaSwwOeUsMsHcEAgAACAEAABQBAAA+AAAAiAAAAIAA"
    "gICAAIDgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACEHIgcjByQHJQcm"
    "BycHtgAA4M8AAGD/AAAMFAAA4P8AADD/AAAYKAAA4H8AAGzvAABIKQAA4P8AACTvAABUtwAA4P8B"
    "AADXAQAkMAAA4L8BADzPAQAwMgAA4JcBAGC3AQBIOQAA4E8BmFSXAQBUuAAA4E8CoEiXAgBUUAAA"
    "4H8CAJC/AgAwUQAA4F8CoDyXAgBgUgAA4H8CgJCfAgA8uQAg4C8CyCSfAgBIYgAg4O8CABjvAgAM"
    "YwAg4I8CAHiHAgCEZQAg4HcCiIR/AgCcugAA4JcDAJz/AwAAagAA4JcDALT/AwAwvAAA4I8DAMCv"
    "AwB4vwAA4P8DAAzPAwBUuwAg4FcDqJDnAwBIwwAg4M8DAGC3AwBsxAAg4JcDAKinAwCQxQAg4E8D"
    "sHivAwCEvQAA4IcEAGDHBAAY4AAA4LcEACSXBABU9wAA4J8EADy3BAAw+AAA4J8EAEjfBAAMAwAg"
    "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"
    "mPgEDJz4BAyg+AQMAP2AIAAgQCAAgICAAAAggAAQcCAAgE4MuK2AgACAfQwAcAQM4NBIDMRXIk8H"
    "0AtACQAIIAaLBdESYRghAokE0QHiICEmTwsACQAHDMBsfgzwCU4MlKwJ0RJgCCAFiQjSImAKiAmJ"
    "AOACIYYvDOCWL2Nopi8E0StBBwULAADgBAz84UgMmPUNDMx/AAAAAAbREmAIIAOJBdIiYAqIAokE"
    "0CtACQALAADgCQAEDPzhSAyY9QgMwIwiTxbQC0AJAAggI4kU0RJhGCEfiRPRAeACIYYvli8S2AHp"
    "CHiBhJNwBOEWMASJENALQJNkAOAAKAF5COAAOfCLCtEA4AXpACEQSfyPBnH2afZoAeAmTwsACQAJ"
    "AAkMMCl+DPAJBAz84U4MVKxRDLlPBQzY/goMIN+YALQAAAAAAP8AEA7/Df///////wAAAAD/////"
    "/////wAAAAD//////////wAAAAD//////////wAAAAD//////////wsM8BKYALQAAAAAAP8AEA7/"
    "AP///////wAAAAD//////////wAAAAD//////////wAAAAD//////////wAAAAD//////////wsM"
    "8J+YALQAAAAAAAEAMCr/AP///////wAAAAD//////////wAAAAD//////////wAAAAD/////////"
    "/wAAAAD//////////wsMMNNUALQAAAAAAAEApB8zMv///////wMAMCojIiUk/////wUAIBz/Bf//"
    "/////wAAAAD//////////wAAAAD//////////wwMsByYALQAAAAAAAEAMCr/AP///////wEBIBz/"
    "Af///////wAAAAD//////////wAAAAD//////////wAAAAD//////////wwMsGdUALQAAAAAAAEA"
    "pB//Pv///////wMAMCr/MP///////wUAIBz/AP///////wAAAAD//////////wAAAAD/////////"
    "/wwMoLmYALQAAAAAAAEAEA7/OP///////wMAMCr/Gv///////wUAMCr/AP///////wIqMCr/Kv//"
    "/////wAAAAD//////////woMwPmYALQAAQAAAAEABQz/AP///////wAAAAD//////////wAAAAD/"
    "/////////wAAAAD//////////wAAAAD//////////wsMcC+YALQAAQAAgAEAEgz/AP///////wAA"
    "AAD//////////wAAAAD//////////wAAAAD//////////wAAAAD//////////wsMUEuYALQAAQAA"
    "AAEAUAr/AP///////wAAAAD//////////wAAAAD//////////wAAAAD//////////wAAAAD/////"
    "/////wsMUICYALcAAQAAAAEAHg//AP///////wAAAAD//////////wAAAAD//////////wAAAAD/"
    "/////////wAAAAD//////////wsMkGiYALQAAQAAAAEAJhb/AP///////wAAAAD//////////wAA"
    "AAD//////////wAAAAD//////////wAAAAD//////////34M4JGgALgAAgAAAAEBEA7/Af//////"
    "/wMBGBX/Af///////wAAAAD//////////wAAAAD//////////wAAAAD//////////38M+ItYALgA"
    "AgAAAAEApB//AP///////wMAIBz/AP///////wAAAAD//////////wAAAAD//////////wAAAAD/"
    "/////////3+MJDegALgAAgAAAAEAIBz/AP///////wMAMCr/AP///////wAAAAD//////////wAA"
    "AAD//////////wAAAAD//////////3+MVAygALgAAgAAAAEAEA7/AP///////wMAIBz/AP//////"
    "/wUAMCr/AP///////wAAAAD//////////wAAAAD//////////34MxFKgALgAAgAAAAEAGBX/AP//"
    "/////wMAIBz/AP///////wAAAAD//////////wAAAAD//////////wAAAAD//////////36MHM6g"
    "ALgAAgAAAAEAEA7/AP///////wMAIBz/AP///////wUAMCr/AP///////wAAAAD//////////wAA"
    "AAD//////////36M9PygALgAAgAAAAEEMCr/BP///////wMEEA7/BP///////wH+IBwBAP8C////"
    "/wP+MCoBAP8C/////wAAAAD//////////wAAAABIVFNJUCBPUkVKVENJIABTAAAAAAAAAAAAAAAA"
    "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")),
]


# MiSTer MRA (the matsuri_u4 CRC is filled in from PATCHED_CRC when written)
MRA_TEMPLATE = """<!--
  ikacore_CV1k MRA - Muchi Muchi Pork! Secret Matsuri (2026/12/30 B104).
  Converted from the community MRA (same set, zip names, CRCs and
  <about>) to the DDR3-direct delivery format, 2026-09-17.

  DELIVERY: the NAND and YMZ images do not stream over the ioctl/SPI
  lane.  Both roms carry an `address=` attribute, so Main_MiSTer
  assembles them and memcpys them straight into DDR3; the fabric sees
  only a download pulse for those two.  Only u4 streams, so the ioctl
  lane carries 4 MiB instead of the old 152 MiB.  Needs a Main_MiSTer
  that parses `address` (2021 or later).  Rationale and evidence:
  docs/mra_ddr3_direct_upload_plan.md.

  Rom order is deliberate - DDR3 first, index 0 LAST.  Index 0's download
  is what finally releases the CPU, so every image is in place before the
  core runs, and any spurious run in an inter-rom gap is wiped by the u4
  download's own reset hold.

    <rom index="1">  DDR3 0x34400000  u2  NAND dump incl. spare (132 MiB,
                                          exact size)
    <rom index="2">  DDR3 0x3C800000  u23 YMZ chip 0, zero-padded to the
                                          8 MiB slot
                     DDR3 0x3D000000  u24 YMZ chip 1, zero-padded to the
                                          8 MiB slot
    <rom index="0">  ioctl stream     u4  program NOR x2 (2 MiB file listed
                                          twice = the undecoded-A21 mirror
                                          the boot ROM expects)
-->
<misterromdescription>
    <about author="ika-musume" source="https://github.com/ika-musume/ikacore_CV1k"/>
    <name>Muchi Muchi Pork! Secret Matsuri (2026/12/30 B104)</name>
    <setname>mmporkmat</setname>
    <year>2026</year>
    <manufacturer>Cave</manufacturer>
    <category>Shooter</category>
    <rbf>ikacore_CV1k</rbf>

    <rom index="1" address="0x34400000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u2" crc="be1e683d"/>
    </rom>

    <rom index="2" address="0x3C800000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u23" crc="2474a2f0"/>
        <part repeat="0x400000">00</part>
        <part name="u24" crc="ce83d07b"/>
        <part repeat="0x400000">00</part>
    </rom>

    <nvram index="3" size="135680"/>

    <rom index="0" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u4" crc="a8438e69"/>
        <part name="matsuri_u4" crc="a8438e69"/>
    </rom>

    <buttons names="Rapid Shot,Lard Attack,Bombu,-,Start,Coin,Test,Service,Save State" default="A,B,X,-,Start,R,L,Select"/>
</misterromdescription>
"""


# --- god_glyphs: begin (copied into ../patch.py by update_patchers.py; Python standard library only) ---
# Builds the FEVER counter digits from the user's own Xbox 360 Muchi Muchi Pork! Games-on-Demand package
# (a .zip or .7z holding D51AAA66751AC42DD8A0 and D51AAA66751AC42DD8A0.data/DataNNNN, any folder, any name).
# Nothing of the game is stored in the patch: the digits are cut from the package at patch time.
#
# Steps: archive -> GOD data files (hash blocks skipped) -> XDVDFS disc image -> MPD100.bin (Cave archive,
# one stored entry: the graphics data) -> chunk 1610 (the 360 counter digits) -> decode (Cave LZSS + dictionary,
# the same format as the arcade NAND) -> 10 digits cut from fixed cells -> shrunk (integer area average,
# 1-bit transparency) -> big-endian ARGB1555 words, laid out as GLYPH_LAYOUT says, followed by a gold glow
# (halo) for each digit, drawn additively under it.
import struct, zipfile, lzma, re

GOD_ID = 'D51AAA66751AC42DD8A0'
GLYPH_SHEET = 1610
GLYPH_CELLS = {8: (2, 0), 9: (2, 64), 4: (82, 0), 5: (82, 64), 6: (82, 128), 7: (82, 192),
               0: (162, 0), 1: (162, 64), 2: (162, 128), 3: (162, 192)}
GLYPH_CW, GLYPH_CH = 76, 64                 # cell size in the sheet (native, rotated orientation)
GLYPH_SIZES = [(17, 14)]     # (w, h) of the counter digits (the layout allows more sizes; one is used)
GLYPH_STRIDE = 24     # each digit is stored (and uploaded) 24 px wide: the blitter upload width must be a multiple
                      # of 8 like all the game's own uploads (the MiSTer core froze on 17-23 px uploads)
GLYPH_FILE_OFF = 0x1F3800   # where the digits go in the u4 (right after the patch code's 14 KB)
GLOW_PAD = 3                # the glow reaches 3 px past the digit; glow images are (w+6) x (h+6),
GLOW_W, GLOW_H = GLYPH_SIZES[0][0] + 2 * GLOW_PAD, GLYPH_SIZES[0][1] + 2 * GLOW_PAD   # stored 24 px wide
# glow colour (5-bit R, G, B) by squared distance to the nearest digit pixel; further away = transparent
GLOW_LEVELS = {0: (20, 15, 3), 1: (18, 13, 3), 2: (15, 11, 2), 4: (11, 8, 2), 5: (9, 6, 1), 8: (6, 4, 1), 9: (4, 3, 1)}
BLK = 0x1000
PER_FILE = 203 * 204


def glyph_layout():
    """[(w, h, byte offset of digit 0)] per size; digit d of a size is at offset + d * GLYPH_STRIDE * h * 2
    (rows of GLYPH_STRIDE pixels, the columns past w transparent)."""
    out, off = [], 0
    for w, h in GLYPH_SIZES:
        out.append((w, h, off))
        off += 10 * GLYPH_STRIDE * h * 2
    return out, off


GLYPH_LAYOUT, GLOW_OFF = glyph_layout()        # glow images follow the digits: digit d at GLOW_OFF + d * 24 * GLOW_H * 2
GLYPH_BYTES = GLOW_OFF + 10 * GLYPH_STRIDE * GLOW_H * 2


def _glow(px, w, h):
    """Glow image (GLOW_W x GLOW_H, rows padded to GLYPH_STRIDE) around one digit (w x h pixels)."""
    pts = [(x, y) for y in range(h) for x in range(w) if px[y * w + x] & 0x8000]
    # only outside the digit: flood fill from the image border through non-digit pixels (holes stay dark)
    solid = set((x + GLOW_PAD, y + GLOW_PAD) for x, y in pts)
    outside, todo = set(), [(x, y) for x in range(GLOW_W) for y in (0, GLOW_H - 1)] +         [(x, y) for y in range(GLOW_H) for x in (0, GLOW_W - 1)]
    while todo:
        x, y = todo.pop()
        if (x, y) in outside or (x, y) in solid or not (0 <= x < GLOW_W and 0 <= y < GLOW_H):
            continue
        outside.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    out = []
    for y in range(GLOW_H):
        for x in range(GLYPH_STRIDE):
            v = 0
            if (x, y) in outside:
                cx, cy = x - GLOW_PAD, y - GLOW_PAD
                d = min(((cx - a) ** 2 + (cy - b) ** 2 for a, b in pts), default=99)
                c = GLOW_LEVELS.get(d)
                if c:
                    v = 0x8000 | (c[0] << 10) | (c[1] << 5) | c[2]
            out.append(v)
    return out


class _Stream:
    """Forward-only reader over one archive member, reopened when a read goes backwards."""
    def __init__(self, opener):
        self.opener = opener
        self.fh = None
        self.pos = 0

    def read_at(self, off, n):
        if self.fh is None or off < self.pos:
            self.fh = self.opener()
            self.pos = 0
        while self.pos < off:
            k = len(self.fh.read(min(off - self.pos, 1 << 20)))
            if not k:
                raise ValueError('a GOD data file is shorter than expected')
            self.pos += k
        data = self.fh.read(n)
        self.pos += len(data)
        if len(data) != n:
            raise ValueError('a GOD data file is shorter than expected')
        return data


def _data_re():
    return re.compile(r'(^|/)' + GOD_ID + r'\.data/Data(\d{4})$', re.I)


class _ZipSource:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        names = [n.replace('\\', '/') for n in self.z.namelist()]
        real = dict(zip(names, self.z.namelist()))
        rx = _data_re()
        self.has_pkg = any(n.split('/')[-1].upper() == GOD_ID for n in names)
        self.datas = sorted((n for n in names if rx.search(n)), key=lambda n: int(rx.search(n).group(2)))
        self.streams = [_Stream(lambda m=real[n]: self.z.open(m)) for n in self.datas]


# ---- 7z (only what is needed to stream the data files out of an LZMA / LZMA2 archive) ----
class _SevenZip:
    def __init__(self, path):
        self.f = open(path, 'rb')
        sh = self.f.read(32)
        if sh[:6] != b"7z\xbc\xaf\x27\x1c":
            raise ValueError('not a 7z file')
        nh_off, nh_size = struct.unpack_from('<QQ', sh, 12)
        self.f.seek(32 + nh_off)
        self.b = self.f.read(nh_size)
        self.p = 0
        t = self._byte()
        if t == 0x17:
            s = self._streams()
            fo = s['folders'][0]
            self.f.seek(32 + s['packpos'])
            packed = self.f.read(s['packsizes'][0])
            self.b = self._decode_folder(fo, packed, fo['sizes'][-1])
            self.p = 0
            t = self._byte()
        if t != 1:
            raise ValueError("this 7z's header can't be read")
        self.main = None
        self.files = []
        while True:
            t = self._byte()
            if t == 0:
                break
            if t == 2:
                while self._byte():
                    self.p += self._num()
            elif t == 3:
                self._streams()
            elif t == 4:
                self.main = self._streams()
            elif t == 5:
                self._files()
            else:
                self.p += self._num()

    def _byte(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def _num(self):
        first = self._byte()
        mask, v = 0x80, 0
        for i in range(8):
            if not first & mask:
                return v + ((first & (mask - 1)) << (8 * i))
            v |= self._byte() << (8 * i)
            mask >>= 1
        return v

    def _bits(self, n, all_check):
        if all_check and self._byte():
            return [True] * n
        out, cur = [], 0
        for i in range(n):
            if not i & 7:
                cur = self._byte()
            out.append(bool(cur & (0x80 >> (i & 7))))
        return out

    def _digests(self, n):
        d = self._bits(n, True)
        self.p += 4 * sum(d)
        return d

    def _streams(self):
        s = {'packpos': 0, 'packsizes': [], 'folders': [], 'subsizes': None}
        while True:
            t = self._byte()
            if t == 0:
                break
            if t == 6:
                s['packpos'] = self._num()
                n = self._num()
                while True:
                    k = self._byte()
                    if k == 0:
                        break
                    if k == 9:
                        s['packsizes'] = [self._num() for _ in range(n)]
                    elif k == 10:
                        self._digests(n)
                    else:
                        self.p += self._num()
            elif t == 7:
                if self._byte() != 11:
                    raise ValueError("this 7z's header can't be read")
                nf = self._num()
                if self._byte():
                    raise ValueError("this 7z's header can't be read")
                for _ in range(nf):
                    coders, tin, tout = [], 0, 0
                    for _ in range(self._num()):
                        fl = self._byte()
                        cid = self.b[self.p:self.p + (fl & 15)].hex()
                        self.p += fl & 15
                        ni = no = 1
                        if fl & 0x10:
                            ni, no = self._num(), self._num()
                        pr = b''
                        if fl & 0x20:
                            k = self._num()
                            pr = self.b[self.p:self.p + k]
                            self.p += k
                        coders.append((cid, pr))
                        tin += ni
                        tout += no
                    for _ in range(tout - 1):
                        self._num()
                        self._num()
                    npk = tin - (tout - 1)
                    if npk > 1:
                        for _ in range(npk):
                            self._num()
                    s['folders'].append({'coders': coders, 'tout': tout, 'sizes': [], 'nsub': 1, 'crc': False})
                while True:
                    k = self._byte()
                    if k == 0:
                        break
                    if k == 12:
                        for fo in s['folders']:
                            fo['sizes'] = [self._num() for _ in range(fo['tout'])]
                    elif k == 10:
                        for fo, d in zip(s['folders'], self._digests(nf)):
                            fo['crc'] = d
                    else:
                        self.p += self._num()
            elif t == 8:
                k = self._byte()
                if k == 13:
                    for fo in s['folders']:
                        fo['nsub'] = self._num()
                    k = self._byte()
                subs = []
                for fo in s['folders']:
                    if not fo['nsub']:
                        continue
                    tot, acc = fo['sizes'][-1], 0
                    for _ in range(fo['nsub'] - 1):
                        v = self._num() if k == 9 else 0
                        subs.append(v)
                        acc += v
                    subs.append(tot - acc)
                if k == 9:
                    k = self._byte()
                while k:
                    if k == 10:
                        self._digests(sum(0 if (fo['nsub'] == 1 and fo['crc']) else fo['nsub'] for fo in s['folders']))
                    else:
                        self.p += self._num()
                    k = self._byte()
                s['subsizes'] = subs
            else:
                raise ValueError("this 7z's header can't be read")
        if s['subsizes'] is None:
            s['subsizes'] = [fo['sizes'][-1] for fo in s['folders']]
        return s

    def _files(self):
        n = self._num()
        empty = [False] * n
        names = []
        while True:
            t = self._byte()
            if t == 0:
                break
            size = self._num()
            end = self.p + size
            if t == 14:
                empty = self._bits(n, False)
            elif t == 17:
                self._byte()
                raw = self.b[self.p:end]
                names = raw.decode('utf-16-le').split('\0')[:n]
            self.p = end
        self.files = [(names[i].replace('\\', '/') if i < len(names) else '', empty[i]) for i in range(n)]

    @staticmethod
    def _filters(coders):
        out = []
        for cid, pr in reversed(coders):
            if cid == '21':
                out.append({'id': lzma.FILTER_LZMA2, 'dict_size': _lzma2_dict(pr[0])})
            elif cid == '030101':
                d = pr[0]
                out.append({'id': lzma.FILTER_LZMA1, 'lc': d % 9, 'lp': (d // 9) % 5, 'pb': d // 45,
                            'dict_size': struct.unpack_from('<I', pr, 1)[0]})
            elif cid == '00':
                continue
            else:
                raise ValueError("this 7z uses a compression the patcher can't read; re-pack it with LZMA or LZMA2")
        return out

    def _decode_folder(self, fo, packed, size):
        d = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=self._filters(fo['coders']))
        return d.decompress(packed, size)

    def opener(self, index):
        """Return a function that opens file `index` as a forward stream."""
        m = self.main
        # file -> (folder, offset in folder's output, size)
        fi = si = 0
        packpos = 32 + m['packpos']
        folder_pack = []
        for fo in m['folders']:
            folder_pack.append(packpos)
            packpos += m['packsizes'][len(folder_pack) - 1] if len(folder_pack) - 1 < len(m['packsizes']) else 0
        place, sub_left, off = {}, 0, 0
        for i, (name, isempty) in enumerate(self.files):
            if isempty:
                continue
            while sub_left == 0:
                sub_left = m['folders'][fi]['nsub']
                if sub_left == 0:
                    fi += 1
                else:
                    off = 0
                    cur_folder = fi
                    fi += 1
            place[i] = (cur_folder, off, m['subsizes'][si])
            off += m['subsizes'][si]
            si += 1
            sub_left -= 1
        folder, start, size = place[index]
        fo = m['folders'][folder]
        path, pk = self.f.name, folder_pack[folder]
        filters = self._filters(fo['coders'])

        class S:
            def __init__(s):
                s.fh = open(path, 'rb')
                s.fh.seek(pk)
                s.dec = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=filters)
                s.buf = b''
                s.skip = start
                s.left = size

            def _more(s):
                while not s.buf:
                    if s.dec.eof:
                        return False
                    chunk = s.fh.read(1 << 20) if s.dec.needs_input else b''
                    s.buf = s.dec.decompress(chunk, 1 << 22)
                    if not s.buf and s.dec.needs_input and not chunk:
                        return False
                return True

            def read(s, n):
                out = bytearray()
                while s.skip and s._more():
                    k = min(s.skip, len(s.buf))
                    s.buf = s.buf[k:]
                    s.skip -= k
                n = min(n, s.left)
                while len(out) < n and s._more():
                    k = min(n - len(out), len(s.buf))
                    out += s.buf[:k]
                    s.buf = s.buf[k:]
                s.left -= len(out)
                return bytes(out)
        return S


def _lzma2_dict(b):
    if b >= 40:
        return 0xFFFFFFFF
    return (2 | (b & 1)) << (b // 2 + 11)


class _SevenZipSource:
    def __init__(self, path):
        sz = _SevenZip(path)
        rx = _data_re()
        self.has_pkg = any(n.split('/')[-1].upper() == GOD_ID and not e for n, e in sz.files)
        idx = [(i, n) for i, (n, e) in enumerate(sz.files) if not e and rx.search(n)]
        idx.sort(key=lambda t: int(rx.search(t[1]).group(2)))
        self.datas = [n for _, n in idx]
        self.streams = [_Stream(sz.opener(i)) for i, _ in idx]


def open_god(path):
    with open(path, 'rb') as f:
        sig = f.read(6)
    if sig[:4] == b"7z\xbc\xaf":
        src = _SevenZipSource(path)
    elif sig[:2] == b'PK':
        src = _ZipSource(path)
    else:
        raise ValueError(path + " isn't a .zip or .7z file")
    missing = []
    if not src.has_pkg:
        missing.append(GOD_ID)
    if not src.datas:
        missing.append(GOD_ID + '.data/DataNNNN')
    if missing:
        raise ValueError('not found in ' + path + ': ' + ' and '.join(missing) +
                         '. Is it the Muchi Muchi Pork! Xbox 360 GOD package?')
    return src


class _Disc:
    def __init__(self, src):
        self.src = src

    def read(self, off, size):
        out = bytearray()
        while size > 0:
            block, inner = divmod(off, BLK)
            f, b = divmod(block, PER_FILE)
            group, k = divmod(b, 204)
            n = min(size, BLK - inner)
            out += self.src.streams[f].read_at((1 + group * 205 + 1 + k) * BLK + inner, n)
            off += n
            size -= n
        return bytes(out)

    def find(self, name):
        if self.read(0x10000, 20) != b'MICROSOFT*XBOX*MEDIA':
            raise ValueError("that GOD package doesn't hold an Xbox disc image")
        sec, size = struct.unpack('<II', self.read(0x10014, 8))
        data = self.read(sec * 0x800, size)
        stack = [0]
        while stack:
            o = stack.pop()
            if o * 4 + 14 > len(data):
                continue
            l, r, s, sz, attr, nl = struct.unpack_from('<HHIIBB', data, o * 4)
            if l == 0xFFFF:
                continue
            if data[o * 4 + 14:o * 4 + 14 + nl].decode('latin-1').lower() == name.lower() and not attr & 0x10:
                return s, sz
            if l:
                stack.append(l)
            if r:
                stack.append(r)
        raise ValueError(name + " wasn't found in the GOD package. Is it Muchi Muchi Pork!?")


def decode_chunk(c):
    """Muchi Muchi Pork! graphics chunk (arcade NAND / 360 MPD100.bin) -> list of 16-bit words."""
    out_bytes, tokens, ndict, bits, ecmd = struct.unpack_from('>IIHHI', c, 0)
    dic = struct.unpack_from('>%dH' % ndict, c, 16)
    cmd = 16 + 2 * ndict
    flg = cmd + ecmd
    lit = flg + (tokens + 7) // 8
    idx = bytearray()
    for t in range(tokens):
        if (c[flg + (t >> 3)] >> (7 - (t & 7))) & 1:
            v = (c[cmd] << 8) | c[cmd + 1]
            cmd += 2
            d = v >> 5
            for _ in range((v & 31) + 3):
                idx.append(idx[-d])
        else:
            idx.append(c[lit])
            lit += 1
    n = out_bytes // 2
    if bits == 0:
        return list(struct.unpack_from('>%dH' % n, bytes(idx), 0))
    px, acc, nb, mask = [], 0, 0, (1 << bits) - 1
    for b in idx:
        acc = ((acc << 8) | b) & 0xFFFFFFFF
        nb += 8
        while nb >= bits and len(px) < n:
            nb -= bits
            px.append(dic[(acc >> nb) & mask])
    return px


def god_sheet(path, index=GLYPH_SHEET):
    """(width, height, ARGB1555 pixels) of one graphics sheet from the GOD package."""
    disc = _Disc(open_god(path))
    sec, size = disc.find('MPD100.bin')
    base = sec * 0x800
    hdr = disc.read(base, 0x24 + 0x114)
    if struct.unpack_from('>I', hdr, 0)[0] != 0xC0090117:
        raise ValueError('MPD100.bin is not a Cave archive')
    flags, usize, csize, off = struct.unpack_from('>IIII', hdr, 0x24)
    if flags != 0:
        raise ValueError('MPD100.bin is in an unexpected format')
    rom = base + off
    count = struct.unpack('>I', disc.read(rom, 4))[0]
    if index >= count:
        raise ValueError('MPD100.bin has too few graphics')
    _, o, n, _ = struct.unpack('>IIII', disc.read(rom + 4 + index * 16, 16))
    px = decode_chunk(disc.read(rom + 4 + count * 16 + o, n))
    w, h = px[6] + 1, px[7] + 1
    return w, h, px[8:8 + w * h]


def _shrink(cell, cw, ch, w, h):
    """Integer area average: target pixel (x, y) covers source columns [x*cw//w, ((x+1)*cw+w-1)//w) and the
    same for rows; opaque when at least half of those source pixels are, colour = mean of the opaque ones."""
    out = []
    for y in range(h):
        y0, y1 = y * ch // h, ((y + 1) * ch + h - 1) // h
        for x in range(w):
            x0, x1 = x * cw // w, ((x + 1) * cw + w - 1) // w
            r = g = b = cnt = 0
            for yy in range(y0, y1):
                row = yy * cw
                for xx in range(x0, x1):
                    v = cell[row + xx]
                    if v & 0x8000:
                        r += (v >> 10) & 31
                        g += (v >> 5) & 31
                        b += v & 31
                        cnt += 1
            tot = (y1 - y0) * (x1 - x0)
            if cnt * 2 >= tot and cnt:
                out.append(0x8000 | ((r // cnt) << 10) | ((g // cnt) << 5) | (b // cnt))
            else:
                out.append(0)
    return out


def build_glyphs(god_path):
    """Bytes for the glyph area of the patched u4 (big-endian words, GLYPH_LAYOUT order)."""
    sw, sh, px = god_sheet(god_path)
    if (sw, sh) != (240, 256):
        raise ValueError('graphic %d of MPD100.bin is not the counter digits' % GLYPH_SHEET)
    cells = []
    for d in range(10):
        cx, cy = GLYPH_CELLS[d]
        cell = []
        for yy in range(cy, cy + GLYPH_CH):
            for xx in range(cx, cx + GLYPH_CW):
                v = px[yy * sw + xx]
                if v == 0x83E0:            # green filler in the sheet
                    v = 0
                cell.append(v)
        cells.append(cell)
    out = bytearray()
    small = []
    for w, h, _ in GLYPH_LAYOUT:
        for d in range(10):
            px = _shrink(cells[d], GLYPH_CW, GLYPH_CH, w, h)
            if len(small) < 10:
                small.append(px)
            for y in range(h):
                out += struct.pack('>%dH' % GLYPH_STRIDE, *(px[y * w:(y + 1) * w] + [0] * (GLYPH_STRIDE - w)))
    w0, h0 = GLYPH_SIZES[0]
    for d in range(10):
        out += struct.pack('>%dH' % (GLYPH_STRIDE * GLOW_H), *_glow(small[d], w0, h0))
    assert len(out) == GLYPH_BYTES
    return bytes(out)
# --- god_glyphs: end ---


# --- pink_sweets: begin (src/pink_sweets.py) ---
"""Everything taken from Pink Sweets (pinkswts.zip) for the MATSURI bosses. Copied into patch.py as is; index.html has
the same thing in JavaScript.

Nothing of Pink Sweets is stored in this repository. The patchers unpack the program from the user's own pinkswts_u4,
let the game's own start-up routines build their sprite tables in a small SH-3 interpreter, and then follow a recipe
(made by boss_port.py): copy these ranges, then change these bytes. The artwork is cut from pinkswts_u2, packed the way
Muchi Muchi Pork stores its picture sheets and written into the blank part of its u2.
"""
import struct, zipfile, zlib

PS_U4_CRC = 0x5D812C9E
PS_SHEET_LEN = 131092
PS_SHEETS = ([48381632 + 131092 * i for i in range(20)] + [121662060, 121793152, 121006600, 121268784]    # u2 offsets: stage 1 robot, its round portrait
             + [51003472 + 131092 * i for i in range(27)] + [120744416]     # stage 2 tank, the person in its portrait
             + [63850488 + 131092 * i for i in range(20)] + [120613324] + [54542956 + 131092 * i for i in range(22)] + [120875508]     # stage 3 bosses, each with its person
             + [48381632 + 131092 * (n - 0x170) for n in [*range(0x1cc, 0x1e6), 0xf5, 0xf6, *range(0x12f, 0x133), *range(0x1b5, 0x1cc),
               *range(0x1fa, 0x21a), 0xd0, *range(0x11f, 0x12f),     # stage 4 bosses (with the first one's missiles), stage 5 boss, its missiles and five-part enemy
               *range(0x118, 0x11e),     # the blast of the second stage 4 boss's bombs
               *range(0x5d, 0x64),     # the players' shield: its rose
               0xae, 0xaf, *range(0xb0, 0xb6), *range(0x49, 0x4e), 1, 0xc5]])   # the ring bullets (last), the shield's meter and its ball (five); before them what the bosses say, as text (Japanese AE-B1, English B2-B5), and their small portraits (on B1)
PS_SHEETS_CRC = 0xE349B1C9
PS_TABLE_ROUTINES = [0x0C0A4710, 0x0C0A6B40, 0x0C094700, 0x0C0B73B0, 0x0C0AA6A0, 0x0C0B31F0, 0x0C0C73D0, 0x0C0AE830, 0x0C0DBD70, 0x0C0DAE60, 0x0C0BB770, 0x0C0DA250, 0x0C09A030]    # build the sprite tables: robot, tank, portraits, stage 3 bosses
U2_SIZE = 0x8400000
U2_ORIG_CRC = 0x1EE961B8
FIRST_SHEET = 0x64C
TEXT_SHEETS = 15
TALK_SHEET = FIRST_SHEET + len(PS_SHEETS) - TEXT_SHEETS    # what the bosses say, and the shield's ball: the last 15 sheets become one per stage and two (picture memory is tight)
TALK_SHEETS = 7
BALL_SHEET = TALK_SHEET + 5     # 16 frames of the full ball; 16 of the growing one, with the meter between them (empty at column 56, full at 64)
ROSE_SHEET = TALK_SHEET - 7
# cut-outs: sheet (of the 8), row, column, rows, columns -> sheet (of the 5), row, column. Text: 12 columns (the screen is turned); portraits: 32
TALK_COPIES = [14, 0, 152, 256, 16, 2, 0, 168, 14, 0, 184, 128, 16, 2, 0, 184,     # the second stage 3 boss's ring bullets (16 frames) and plasma balls (8)
               7, 0, 244, 256, 12, 0, 0, 0, 2, 0, 4, 256, 12, 0, 0, 12, 2, 0, 16, 256, 12, 0, 0, 24, 6, 0, 52, 256, 12, 0, 0, 36,
               6, 0, 16, 256, 12, 0, 0, 48, 3, 0, 244, 256, 12, 0, 0, 60, 2, 0, 40, 240, 12, 0, 0, 72, 2, 0, 52, 240, 12, 0, 0, 84,
               6, 0, 4, 208, 12, 0, 0, 96, 6, 0, 40, 128, 12, 0, 0, 108, 3, 0, 0, 32, 32, 0, 0, 224, 5, 0, 124, 256, 12, 1, 0, 0,
               1, 0, 112, 256, 12, 1, 0, 12, 5, 0, 112, 256, 12, 1, 0, 24, 1, 0, 124, 216, 12, 1, 0, 36, 1, 0, 136, 208, 12, 1, 0, 48,
               5, 0, 136, 192, 12, 1, 0, 60, 1, 0, 160, 184, 12, 1, 0, 72, 1, 0, 172, 152, 12, 1, 0, 84, 5, 0, 160, 152, 12, 1, 0, 96,
               5, 0, 172, 80, 12, 1, 152, 84, 3, 128, 0, 32, 32, 1, 0, 224, 0, 0, 184, 256, 12, 2, 0, 0, 1, 0, 4, 240, 12, 2, 0, 12,
               5, 0, 4, 240, 12, 2, 0, 24, 4, 0, 184, 200, 12, 2, 0, 36, 0, 0, 208, 192, 12, 2, 0, 48, 0, 0, 244, 160, 12, 2, 0, 60,
               2, 0, 244, 160, 12, 2, 0, 72, 0, 0, 196, 152, 12, 2, 0, 84, 0, 0, 232, 152, 12, 2, 0, 96, 2, 0, 232, 152, 12, 2, 0, 108,
               5, 0, 40, 144, 12, 2, 0, 120, 1, 0, 40, 136, 12, 2, 0, 132, 4, 0, 208, 128, 12, 2, 0, 144, 4, 0, 244, 128, 12, 2, 128, 144,
               1, 0, 52, 128, 12, 2, 0, 156, 5, 0, 52, 120, 12, 2, 136, 132, 4, 0, 232, 96, 12, 2, 160, 60, 4, 0, 196, 80, 12, 2, 160, 72,
               6, 0, 232, 80, 12, 2, 152, 84, 6, 0, 244, 48, 12, 2, 200, 36, 3, 32, 0, 32, 32, 2, 0, 224, 3, 160, 0, 32, 32, 2, 32, 224,
               1, 0, 244, 256, 12, 3, 0, 0, 4, 0, 40, 256, 12, 3, 0, 12, 0, 0, 88, 256, 12, 3, 0, 24, 1, 0, 232, 256, 12, 3, 0, 36,
               0, 0, 4, 256, 12, 3, 0, 48, 4, 0, 88, 248, 12, 3, 0, 60, 0, 0, 100, 232, 12, 3, 0, 72, 0, 0, 40, 208, 12, 3, 0, 84,
               4, 0, 112, 208, 12, 3, 0, 96, 0, 0, 112, 184, 12, 3, 0, 108, 0, 0, 28, 176, 12, 3, 0, 120, 0, 0, 148, 176, 12, 3, 0, 132,
               0, 0, 136, 168, 12, 3, 0, 144, 5, 0, 244, 152, 12, 3, 0, 156, 4, 0, 136, 152, 12, 3, 0, 168, 4, 0, 4, 152, 12, 3, 0, 180,
               4, 0, 28, 144, 12, 3, 0, 192, 5, 0, 232, 128, 12, 3, 0, 204, 4, 0, 100, 88, 12, 3, 168, 144, 4, 0, 148, 80, 12, 3, 176, 120,
               3, 96, 0, 32, 32, 3, 0, 224, 3, 64, 0, 32, 32, 3, 32, 224, 2, 0, 112, 248, 12, 4, 0, 0, 2, 0, 172, 224, 12, 4, 0, 12,
               2, 0, 124, 200, 12, 4, 0, 24, 6, 0, 136, 184, 12, 4, 0, 36, 2, 0, 160, 184, 12, 4, 0, 48, 6, 0, 160, 160, 12, 4, 0, 60,
               6, 0, 172, 160, 12, 4, 0, 72, 2, 0, 136, 152, 12, 4, 0, 84, 6, 0, 124, 136, 12, 4, 0, 96, 6, 0, 112, 128, 12, 4, 0, 108,
               0, 0, 124, 48, 12, 3, 152, 156, 4, 0, 124, 64, 12, 3, 152, 180, 0, 104, 124, 72, 12, 3, 152, 168, 4, 136, 124, 48, 12, 3, 200, 156,
               2, 120, 148, 64, 12, 4, 0, 120, 6, 128, 148, 51, 12, 4, 0, 132, 2, 0, 148, 72, 12, 4, 0, 144, 6, 0, 148, 64, 12, 4, 0, 156,
               6, 64, 148, 64, 12, 4, 0, 168, 2, 72, 148, 48, 12, 4, 0, 180,
               3, 192, 0, 32, 32, 4, 0, 224,
               11, 0, 152, 56, 56, 5, 4, 4, 11, 56, 152, 56, 56, 5, 68, 4, 11, 112, 152, 56, 56, 5, 132, 4, 11, 168, 152, 56, 56, 5, 196, 4, 11, 0, 96, 56, 56, 5, 4, 68, 11, 56, 96, 56, 56, 5, 68, 68, 11, 112, 96, 56, 56, 5, 132, 68, 11, 168, 96, 56, 56, 5, 196, 68,
               11, 0, 40, 56, 56, 5, 4, 132, 11, 56, 40, 56, 56, 5, 68, 132, 11, 112, 40, 56, 56, 5, 132, 132, 11, 168, 40, 56, 56, 5, 196, 132, 12, 0, 200, 56, 56, 5, 4, 196, 12, 56, 200, 56, 56, 5, 68, 196, 12, 112, 200, 56, 56, 5, 132, 196, 12, 168, 200, 56, 56, 5, 196, 196,
               8, 48, 168, 16, 16, 6, 24, 24, 8, 72, 232, 24, 24, 6, 84, 20, 8, 96, 208, 24, 24, 6, 148, 20, 8, 168, 208, 24, 24, 6, 212, 20, 8, 192, 184, 24, 24, 6, 20, 84, 8, 224, 128, 32, 32, 6, 80, 80, 8, 64, 96, 32, 32, 6, 144, 80, 8, 160, 64, 32, 32, 6, 208, 80,
               8, 0, 32, 32, 32, 6, 16, 144, 9, 120, 216, 40, 40, 6, 76, 140, 9, 80, 136, 40, 40, 6, 140, 140, 9, 200, 136, 40, 40, 6, 204, 140, 9, 160, 56, 40, 40, 6, 12, 204, 10, 192, 208, 48, 48, 6, 72, 200, 10, 96, 160, 48, 48, 6, 136, 200, 10, 144, 64, 48, 48, 6, 200, 200,
               13, 232, 200, 8, 8, 6, 0, 56, 13, 64, 56, 8, 8, 6, 8, 56, 13, 64, 48, 8, 8, 6, 16, 56, 13, 64, 40, 8, 8, 6, 24, 56, 13, 64, 32, 8, 8, 6, 32, 56, 13, 64, 24, 8, 8, 6, 40, 56, 13, 64, 16, 8, 8, 6, 48, 56, 13, 64, 8, 8, 8, 6, 56, 56, 13, 64, 0, 8, 8, 6, 64, 56, 13, 232, 192, 8, 8, 6, 72, 56, 13, 232, 200, 8, 8, 6, 0, 64, 13, 128, 56, 8, 8, 6, 8, 64, 13, 128, 48, 8, 8, 6, 16, 64, 13, 128, 40, 8, 8, 6, 24, 64, 13, 128, 32, 8, 8, 6, 32, 64, 13, 128, 24, 8, 8, 6, 40, 64, 13, 128, 16, 8, 8, 6, 48, 64, 13, 128, 8, 8, 8, 6, 56, 64, 13, 128, 0, 8, 8, 6, 64, 64, 13, 232, 192, 8, 8, 6, 72, 64]
SHEET_COUNT = len(PS_SHEETS) - TEXT_SHEETS + TALK_SHEETS
U2_BLOCK = 0x21000
U2_FIRST_BLOCK = 499
BLOB_ROM = 0x100000     # where the finished boss code is kept in u4


def s8(v): return v-256 if v&0x80 else v
def s32(v): return v-0x100000000 if v&0x80000000 else v
class Sh3:
    """just enough of an SH-3 (big endian) to run plain game routines on a memory image at 0C000000"""
    M=0xffffffff
    def __init__(s,mem): s.m=mem; s.n=0
    def rd(s,a,k):
        a=(a&0x1fffffff)-0x0c000000
        if a<0 or a+k>len(s.m): raise ValueError('read outside memory %x'%(a+0x0c000000))
        return int.from_bytes(s.m[a:a+k],'big')
    def wr(s,a,k,v):
        a=(a&0x1fffffff)-0x0c000000
        if a<0 or a+k>len(s.m): raise ValueError('write outside memory %x'%(a+0x0c000000))
        s.m[a:a+k]=(v&(1<<8*k)-1).to_bytes(k,'big')
    def call(s,f,args=(),limit=20000000):
        R=s.R=[0]*16; R[15]=0x0c7ff000; R[4:4+len(args)]=args; s.pr=0xdead0000; s.T=0; s.mach=s.macl=0; pc=f; lim=s.n+limit
        while pc!=0xdead0000:
            t=s.step(pc,s.rd(pc,2)); s.n+=1
            if t is None: pc+=2
            else:
                if t[1]: s.step(pc+2,s.rd(pc+2,2)); s.n+=1
                pc=t[0]&s.M
            if s.n>lim: raise ValueError('routine does not end')
        return R[0]
    def step(s,pc,w):
        R=s.R; M=s.M; h=w>>12; n=w>>8&15; m=w>>4&15; d=w&15; b=w&255; rd,wr=s.rd,s.wr
        x=lambda v,k: v if k==4 else (v|(M^((1<<8*k)-1)) if v>>(8*k-1)&1 else v)
        if h==0xe: R[n]=s8(b)&M
        elif h==0x7: R[n]=R[n]+s8(b)&M
        elif h==0xd: R[n]=rd((pc&~3)+4+b*4,4)
        elif h==0x9: R[n]=x(rd(pc+4+b*2,2),2)
        elif h==0x5: R[n]=rd(R[m]+d*4,4)
        elif h==0x1: wr(R[n]+d*4,4,R[m])
        elif h==0xa: return pc+4+((w&0xfff)-((w&0x800)<<1))*2,1
        elif h==0xb: s.pr=pc+4; return pc+4+((w&0xfff)-((w&0x800)<<1))*2,1
        elif h==0x6:
            if d<3: R[n]=x(rd(R[m],1<<d),1<<d)
            elif d==3: R[n]=R[m]
            elif d<7:
                k=1<<d-4; v=x(rd(R[m],k),k); R[m]=R[m]+k&M; R[n]=v
            elif d==7: R[n]=~R[m]&M
            elif d==8: v=R[m]; R[n]=v&0xffff0000|(v&255)<<8|v>>8&255
            elif d==9: v=R[m]; R[n]=(v<<16|v>>16)&M
            elif d==10: v=-R[m]-s.T; R[n]=v&M; s.T=int(v<0)
            elif d==11: R[n]=-R[m]&M
            elif d==12: R[n]=R[m]&255
            elif d==13: R[n]=R[m]&0xffff
            elif d==14: R[n]=x(R[m]&255,1)
            else: R[n]=x(R[m]&0xffff,2)
        elif h==0x2:
            if d<3: wr(R[n],1<<d,R[m])
            elif 4<=d<7: k=1<<d-4; v=R[m]; R[n]=R[n]-k&M; wr(R[n],k,v)
            elif d==8: s.T=int(not R[n]&R[m])
            elif d==9: R[n]&=R[m]
            elif d==10: R[n]^=R[m]
            elif d==11: R[n]|=R[m]
            elif d==14: s.macl=(R[n]&0xffff)*(R[m]&0xffff)
            elif d==15: s.macl=s32(x(R[n]&0xffff,2))*s32(x(R[m]&0xffff,2))&M
            else: s.bad(pc,w)
        elif h==0x3:
            a,c=R[n],R[m]
            if d==0: s.T=int(a==c)
            elif d==2: s.T=int(a>=c)
            elif d==3: s.T=int(s32(a)>=s32(c))
            elif d==6: s.T=int(a>c)
            elif d==7: s.T=int(s32(a)>s32(c))
            elif d==8: R[n]=a-c&M
            elif d==10: v=a-c-s.T; R[n]=v&M; s.T=int(v<0)
            elif d==12: R[n]=a+c&M
            elif d==14: v=a+c+s.T; R[n]=v&M; s.T=int(v>M)
            elif d in(5,13):
                v=a*c if d==5 else s32(a)*s32(c); s.mach=v>>32&M; s.macl=v&M
            else: s.bad(pc,w)
        elif h==0x8:
            if n==0: wr(R[m]+d,1,R[0])
            elif n==1: wr(R[m]+d*2,2,R[0])
            elif n==4: R[0]=x(rd(R[m]+d,1),1)
            elif n==5: R[0]=x(rd(R[m]+d*2,2),2)
            elif n==8: s.T=int(R[0]==s8(b)&M)
            elif n in(9,11,13,15):
                if s.T==(1 if n in(9,13) else 0): return pc+4+s8(b)*2,int(n>=13)
            else: s.bad(pc,w)
        elif h==0xc:
            if n==7: R[0]=(pc&~3)+4+b*4
            elif n==8: s.T=int(not R[0]&b)
            elif n==9: R[0]&=b
            elif n==10: R[0]^=b
            elif n==11: R[0]|=b
            else: s.bad(pc,w)
        elif h==0:
            if d in(4,5,6): wr(R[n]+R[0]&M,1<<d-4,R[m])
            elif d in(12,13,14): k=1<<d-12; R[n]=x(rd(R[m]+R[0]&M,k),k)
            elif d==7: s.macl=R[n]*R[m]&M
            elif w==0x000b: return s.pr,1
            elif w==0x0009: pass
            elif w==0x0008: s.T=0
            elif w==0x0018: s.T=1
            elif b==0x23: return pc+4+R[n],1
            elif b==0x03: s.pr=pc+4; return pc+4+R[n],1
            elif b==0x0a: R[n]=s.mach
            elif b==0x1a: R[n]=s.macl
            elif b==0x2a: R[n]=s.pr
            elif b==0x29: R[n]=s.T
            else: s.bad(pc,w)
        elif h==0x4:
            v=R[n]
            if b==0x0b: s.pr=pc+4; return v,1
            elif b==0x2b: return v,1
            elif b==0x10: R[n]=v-1&M; s.T=int(R[n]==0)
            elif b==0x11: s.T=int(s32(v)>=0)
            elif b==0x15: s.T=int(s32(v)>0)
            elif b in(0x00,0x20): s.T=v>>31; R[n]=v<<1&M
            elif b==0x01: s.T=v&1; R[n]=v>>1
            elif b==0x21: s.T=v&1; R[n]=s32(v)>>1&M
            elif b==0x04: s.T=v>>31; R[n]=(v<<1|v>>31)&M
            elif b==0x05: s.T=v&1; R[n]=v>>1|(v&1)<<31
            elif b==0x24: t=v>>31; R[n]=(v<<1|s.T)&M; s.T=t
            elif b==0x25: t=v&1; R[n]=v>>1|s.T<<31; s.T=t
            elif b==0x08: R[n]=v<<2&M
            elif b==0x18: R[n]=v<<8&M
            elif b==0x28: R[n]=v<<16&M
            elif b==0x09: R[n]=v>>2
            elif b==0x19: R[n]=v>>8
            elif b==0x29: R[n]=v>>16
            elif b==0x22: R[n]=v-4&M; wr(R[n],4,s.pr)
            elif b==0x26: s.pr=rd(v,4); R[n]=v+4&M
            elif b==0x02: R[n]=v-4&M; wr(R[n],4,s.mach)
            elif b==0x12: R[n]=v-4&M; wr(R[n],4,s.macl)
            elif b==0x06: s.mach=rd(v,4); R[n]=v+4&M
            elif b==0x16: s.macl=rd(v,4); R[n]=v+4&M
            elif b==0x0a: s.mach=v
            elif b==0x1a: s.macl=v
            elif b==0x2a: s.pr=v
            elif d in(12,13):
                c=R[m]; k=c&31
                if not c&0x80000000: R[n]=v<<k&M
                elif k: R[n]=(s32(v) if d==12 else v)>>32-k&M
                else: R[n]=M if d==12 and v>>31 else 0
            else: s.bad(pc,w)
        else: s.bad(pc,w)
    def bad(s,pc,w): raise ValueError('instruction %04x at %x is not supported'%(w,pc))


def swap16(b):
    o = bytearray(len(b))
    o[0::2] = b[1::2]
    o[1::2] = b[0::2]
    return o


def unpack_program(rom):
    """Cave's program compression: at 51000 u32 size, u32 tokens, u32 offset of the literal stream; flag bytes at +12."""
    s = 0x51000
    size, n, off = struct.unpack_from('>3I', rom, s)
    f, q, out, v = s + 12, s + off, bytearray(), 0
    for i in range(n):
        if not i & 7:
            v = rom[f]
            f += 1
        if v & 0x80:
            w = rom[q] << 8 | rom[q + 1]
            q += 2
            p = len(out) - (w >> 5)
            for k in range((w & 31) + 3):
                out.append(out[p + k])
        else:
            out.append(rom[q])
            q += 1
        v <<= 1
    assert len(out) == size, 'the Pink Sweets program did not unpack'
    return out


def ps_image(u4):
    """Main RAM (0C000000-0C7FFFFF) as Pink Sweets has it after its tables are built."""
    if zlib.crc32(u4) != PS_U4_CRC:
        raise ValueError('not the pinkswts_u4 this patch needs')
    rom = swap16(u4)
    mem = bytearray(0x800000)
    mem[:0x51000] = rom[:0x51000]
    prog = unpack_program(rom)
    mem[0x51000:0x51000 + len(prog)] = prog
    for f in PS_TABLE_ROUTINES:
        Sh3(mem).call(f)
    return mem


def build_blob(mem, recipe):
    """recipe: u32 size, u16 copies, u16 changes; copies are u32 to, u32 from, u32 length; changes u32 to, u16 length, bytes."""
    size, nc, nf = struct.unpack_from('>IHH', recipe, 0)
    p, out = 8, bytearray(size)
    for _ in range(nc):
        to, a, n = struct.unpack_from('>3I', recipe, p)
        out[to:to + n] = mem[a:a + n]
        p += 12
    for _ in range(nf):
        to, n = struct.unpack_from('>IH', recipe, p)
        out[to:to + n] = recipe[p + 6:p + 6 + n]
        p += 6 + n
    return bytes(out)


def pack_sheet(b):
    """One picture sheet the way this game stores it (LZSS, 16-bit pixels)."""
    n, i, t = len(b), 0, 0
    flags, cmd, lit = bytearray(), bytearray(), bytearray()
    last, prev = {}, [-1] * n
    while i < n:
        best = dist = 0
        e = min(34, n - i)
        p = last.get(b[i:i + 3], -1) if i + 3 <= n else -1
        tries = 24
        while p >= 0 and tries and i - p <= 2047:
            if best == 0 or b[p + best] == b[i + best]:
                m = 3
                while m < e and b[p + m] == b[i + m]:
                    m += 1
                if m > best:
                    best, dist = m, i - p
                    if m == e:
                        break
            p = prev[p]
            tries -= 1
        if not t & 7:
            flags.append(0)
        if best:
            flags[-1] |= 0x80 >> (t & 7)
            w = dist << 5 | best - 3
            cmd.append(w >> 8)
            cmd.append(w & 255)
        else:
            lit.append(b[i])
            best = 1
        for k in range(i, min(i + best, n - 2)):
            key = b[k:k + 3]
            prev[k] = last.get(key, -1)
            last[key] = k
        i += best
        t += 1
    return struct.pack('>IIHHI', n, t, 0, 0, len(cmd)) + cmd + flags + lit


def cut_sheets(u2):
    s = [bytes(u2[o:o + PS_SHEET_LEN]) for o in PS_SHEETS]
    c = 0
    for x in s:
        c = zlib.crc32(x, c)
    if c != PS_SHEETS_CRC:
        raise ValueError('the Pink Sweets artwork is not the expected one')
    text, s = s[-TEXT_SHEETS:], s[:-TEXT_SHEETS]
    new = [bytearray(text[0][:16] + bytes(PS_SHEET_LEN - 20) + text[0][-4:]) for _ in range(TALK_SHEETS)]
    for i in range(0, len(TALK_COPIES), 8):
        a, y, x, h, w, b, v, u = TALK_COPIES[i:i + 8]
        for r in range(h):
            f, t = 16 + 512 * (y + r) + 2 * x, 16 + 512 * (v + r) + 2 * u
            new[b][t:t + 2 * w] = text[a][f:f + 2 * w]
    return s + [bytes(x) for x in new]


def read_pink(path):
    """pinkswts.zip -> (memory image, sheets)"""
    with zipfile.ZipFile(path) as z:
        u4 = [i for i in z.infolist() if i.CRC == PS_U4_CRC and i.file_size == 0x200000]
        if not u4:
            raise ValueError('it has no pinkswts_u4 with CRC %08x (is it the parent set, pinkswts?)' % PS_U4_CRC)
        mem = ps_image(z.read(u4[0]))
        for i in z.infolist():
            if i.file_size == U2_SIZE:
                try:
                    return mem, cut_sheets(z.read(i))
                except ValueError:
                    pass
    raise ValueError("its u2 doesn't hold the Pink Sweets boss pictures")


def patch_u2(u2, sheets):
    """Add the sheets to Muchi Muchi Pork's u2 (into blank blocks) and to its sheet table."""
    raw = bytearray(u2)
    assert struct.unpack_from('>I', raw, 4)[0] == FIRST_SHEET, 'unexpected sheet table'
    p = U2_FIRST_BLOCK * U2_BLOCK
    for i, s in enumerate(sheets):
        c = pack_sheet(s)
        assert raw[p:p + len(c)] == b'\xff' * len(c), 'u2 is not blank where the sheets go'
        struct.pack_into('>4I', raw, 0x840 + 16 * (FIRST_SHEET + i), p // U2_BLOCK, p % U2_BLOCK, len(c), 0x4000000)
        raw[p:p + len(c)] = c
        p += len(c)
    struct.pack_into('>I', raw, 4, FIRST_SHEET + len(sheets))
    return bytes(raw)


# Boss voices. The room for them comes from sounds nothing plays and from the timing lists of repeating tracks: the list
# only has to start the track, and the game starts it again by its own timer.
# The bosses' voices: (Pink Sweets sound, sound number here, milliseconds, volume). Four per boss: destroyed, changes phase,
# starts to fight, arrives (what they say when the time runs out had to make room for the attacks' lines). The numbers here belong to sounds that nothing in this game plays.
VOICES = [
    (0x6D, 0xB6, 7152, 0x3b), (0x6E, 0x14, 4320, 0x47), (0x6F, 0x28, 2936, 0x45), (0x70, 0x29, 3320, 0x46),     # stage 1
    (0x83, 0xB7, 5304, 0x35), (0x84, 0x30, 4080, 0x3d), (0x85, 0x32, 4088, 0x44), (0x86, 0x39, 3012, 0x3d),     # stage 2
    (0x77, 0xB8, 3760, 0x45), (0x78, 0x50, 3906, 0x61), (0x79, 0x51, 4344, 0x7f), (0x7A, 0x52, 5676, 0x5c),     # stage 3 first
    (0x72, 0xB9, 4704, 0x41), (0x73, 0x62, 5192, 0x55), (0x74, 0x63, 3228, 0x42), (0x75, 0x65, 2428, 0x41),     # stage 3 second
    (0x60, 0xBA, 6974, 0x5a), (0x61, 0x6A, 5334, 0x67), (0x62, 0xBC, 3782, 0x67), (0x63, 0xBF, 4560, 0x4a),     # stage 4 first
    (0x7C, 0xBB, 6224, 0x4c), (0x7D, 0xC3, 5048, 0x55), (0x7E, 0xC4, 4910, 0x64), (0x7F, 0xC5, 4092, 0x4e),     # stage 4 second
    (0x66, 0xBD, 7480, 0x35), (0x67, 0xE0, 3708, 0x6e), (0x69, 0xF7, 3960, 0x47), (0x6A, 0xF8, 5848, 0x65),     # stage 5
    (0x81, 0x03, 1666, 0x33),     # stage 4 second: her bomber attack, per bomb
    (0x82, 0x49, 1116, 0x42),     # stage 4 second: announces it
    (0x68, 0x2E, 1766, 0x49),     # stage 5: the big beam
    (0x6C, 0x01, 1866, 0x3a),     # stage 5: before the finishing blow
    (0x65, 0x00, 2466, 0x3a),     # stage 5: the bomber attack (the game never plays sound 0: 0C088CC0 returns)
]
# Music lists that may lose most of their waits (each is a part that repeats; the recording goes on repeating by itself):
# stage 1-4, stage 5's last part, stage boss, last boss, mid-boss, name entry and ending. NOT 1A (the next part follows it) or 12 (once).
SHORT_LISTS = [0x01, 0x03, 0x05, 0x06, 0x07, 0x09, 0x11, 0x14, 0x16, 0x18, 0x1B, 0x1C]
LIST_WAITS = 200
PS_SOUND_CRCS = (0x4B82D250, 0xE93F0627)    # Pink Sweets' u23 and u24


def _sound(u23, u24):
    d = bytearray(u23 + u24)
    d[0::2], d[1::2] = d[1::2], d[0::2]
    return d


def read_voices(path):
    """pinkswts.zip -> {sound number: (format bits, data)}"""
    with zipfile.ZipFile(path) as z:
        n = [next((i for i in z.infolist() if i.CRC == c and i.file_size == 0x400000), None) for c in PS_SOUND_CRCS]
        if None in n:
            raise ValueError('it has no u23 and u24 with CRC %08x and %08x (is it the parent set, pinkswts?)' % PS_SOUND_CRCS)
        d = _sound(z.read(n[0]), z.read(n[1]))
    t = struct.unpack_from('>256I', d, 0)
    ends = sorted({x & 0xFFFFFF for x in t} | {len(d)})
    out = {}
    for ps, *_ in VOICES:
        a = t[ps] & 0xFFFFFF
        out[ps] = (t[ps] & 0xFF000000, bytes(d[a:next(e for e in ends if e > a)]))
    return out


def patch_sound(u23, u24, voices):
    """Pack u23's sounds together without the unused ones and the music's waits, then add the voices. u24 stays as it is."""
    d = _sound(u23, u24)
    t = list(struct.unpack_from('>512I', d, 0))         # 256 sounds, 256 lists: flags, address
    ends = sorted({x & 0xFFFFFF for x in t}) + [len(d)]
    gone = {t[v[1]] & 0xFFFFFF for v in VOICES} - {x & 0xFFFFFF for i, x in enumerate(t) if i not in {v[1] for v in VOICES}}
    cut = {t[256 + n] & 0xFFFFFF for n in SHORT_LISTS}
    p, new, out = ends[0], {}, bytearray()
    for a, e in zip(ends, ends[1:]):
        if e > len(u23): break          # the first sound that reaches into u24
        b = bytes(d[a:e])
        if a in gone: continue
        if a in cut:
            q = b.index(b'\x0e') + 2 * LIST_WAITS       # the commands that start the track, then the waits
            assert not b[q:].strip(b'\x0e\0')[:1].strip(b'\x43') and b.rstrip(b'\0').endswith(b'\x43\0\x0f'), 'unexpected music list'
            b = b[:q] + b'\x0f\0'       # end without stopping the track
        new[a] = p + len(out); out += b
    for i, x in enumerate(t): t[i] = x & 0xFF000000 | new.get(x & 0xFFFFFF, x & 0xFFFFFF)
    for v in VOICES:
        flags, b = voices[v[0]]
        out += bytes(-(p + len(out)) % 4)
        t[v[1]] = flags | p + len(out); out += b
    assert p + len(out) <= a, 'no room for the voices'
    d[p:a] = out + b'\xff' * (a - p - len(out))
    struct.pack_into('>512I', d, 0, *t)
    d[0::2], d[1::2] = d[1::2], d[0::2]
    return bytes(d[:len(u23)]), bytes(d[len(u23):])
# --- pink_sweets: end ---


# How the bosses' code is put together from the user's own Pink Sweets (see build_blob)
BOSS_RECIPE = base64.b64decode(
    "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"
    "ADIloAAAVSAABLSAABKmcAAAAwAABLeAADVNIAAAK3AABOLwAGMQYAAACRAABOwAAA9ksAAABBAABPAQAA9pAAAAAJAABSCgAA9v"
    "4AAABiAABPCgABKseAAAADgABSbAADWFAAAAAbAABShwABCSYAAAAeAABTLoABEL0gAAABIABTL6ABEL5AAAABIABTMMABEL9gAA"
    "ABIABTMeABEMCAAAABIABTMwABEMGgAAABIABTNCABEMLAAAABIABTNUABEMPgAAABIABTNmABEMUAAAABIABTN4ABEMYgAAABIA"
    "BTOKABEMdAAAABIABTOcABEMhgAAABIABTOuABEMmAAAABIABTPAABEMqgAAABIABTPSABEMvAAAABIABTPkABEMzgAAABIABTP2"
    "ABEM4AAAABIABTQIAC+IFAAAAAoABTQSAC+IHgAAAAoABTQcABEOKAAAAAoABrrQAAYqgAAAADAABnIAAAanQAAAAiAABfOQAAa7"
    "wAAAAWAABq4gAAa+kAAAAgAABzZwAAbCkAAAAWAABrJwAAbIMAAAAQAABqNgAAbKMAAAACAABrsAAAbKkAAAADAABfTwAAbK4AAA"
    "AGAABreAAAbMUAAAAJAABrVgAAbX0AAAAMAABrgQAAbckAAAAJAABrswAAbgkAAAADAABrigAAbg8AAAAJAABrFgAAbicAAAARAA"
    "BijQAAeVEAAAAGAABqMQAAhUcAAAAFAABrbgAAhWcAAAAKAABrNwAAhXQAAAAQAABrRwAAhY4AAAAPAABqHQAAhaIAAAAUAABrow"
    "AAhxoAAAAFAABrqAAAhykAAAAFAABrkwAAhzUAAAAIAABxvQAAh0MAAABpAABzFgAAh64AAAAwAABzRgAAh+EAAAAhAABrmwAAiA"
    "YAAAAIAABhtgAAmZsAAAB7AABrYgAAmhoAAAAMAABsiwAAu3cAAAUyAABrAgAAyBAAAAAUAABzfQAAyEkAAAAGAAByyQAA2iUAAA"
    "BNAABiMQAA2uYAAABcAAByJgAA9GQAAAALAABawwADMC0AAARbAABfVQADUkYAAAIYAABikwABIH4AAAGuAABkQQADVf0AAAGMAA"
    "BlzQADCT0AAADkAABnQgADVNIAAACsQABn7wAGMQYAAACRAABogAADVX5AAAB+wABmsQAA9v4AAABiAABqOAABCPQAAABQAABhbQ"
    "ABFSgAAABIAABqiAAA9ksAAABBAABo/wABKmcAAAAwAABrtgAA9tYAAAAoAABr3gAA9z4AAAAiAABfHgAA9pAAAAAJAABfJwABBi"
    "wAAAAIAABfLwABKlcAAAAHAABfNgABDLgAAAABAAByP4ABEL0gAAABIAByQKABEL5AAAABIAByQcABEL9gAAABIAByQuABEMCAAA"
    "ABIAByRAABEMGgAAABIAByRSABEMLAAAABIAByRkABEMPgAAABIAByR2ABEMUAAAABIABySIABEMYgAAABIABySaABEMdAAAABIA"
    "BySsABEMhgAAABIAByS+ABEMmAAAABIAByTQABEMqgAAABIAByTiABEMvAAAABIAByT0ABEMzgAAABIAByUGABEM4AAAABIAByUY"
    "AC+IFAAAAAoAByUiAC+IHgAAAAoAByUsABEOKAAAAAoAAAAAAiigjQAJoBYACaBc5ACgWuQCoFjkBAAL4AGgRAAJ0XjgAAALEQLR"
    "dlASIAiJJgALAAmgTwAJ0XhgEiAIiQ1w/yECIAiLCS+GL5Yvpi+2TyJYEVkSWhOggwAJAAsACdFkYBIgCIkI0WNgECAIiQPRYmAS"
    "IAiJAOABAAsACdFhUhEiKIkO4DgCBwMa0GAzDGAyIAiJBmASYAxTMTMAiwEAC2AjAAvgANFWVBIkSIkJTyK/5AAJTyYgCIsD0VER"
    "AqALAAkACwAJ0U9gEgRNJEiLAwALAAmgAeUB5QAvhi+WL6Yvtk8iv7toQyAIiUm/xgAJIAiJC9FDYhI4IIkDJViLBaA+EYIlWIk7"
    "oAVpA7A/AAkgCIk1aQPROiGCEZGgIOoAL4Yvli+mL7ZPIr+YaEMgCIkmv6MACSAIiwOwKAAJIAiJHmkD0S/gABEBEQLqANEy4Agh"
    "AhGBEZIRo9sxoAQACdExIYIRkdstAAIvBsvwQA6wJWSTKqiJAbAhZKNg9kAOTyZr9mr2afZo9gAL4ABPImSM4AYEBwEa0BkxDOD+"
    "IQDQGkALAAkgCIkGYgNCCDIs0RgxLOL+ISBPJgALAAngOAQHAxrQEjMM4QATEhMTExQTGBMaExtmg0YZE2ZgjBMB0Q1hEkAIMQwT"
    "GWESIxJLK2WMDGQPCAxIHeAMS3esDFFNKQx+DEAMfgxMDAiJQAwF9xwMTqxUDAX43Ax+DDAMBgL4DAYDiAx+DCgAAAJMAMAMfgxQ"
    "RxRFKEYpAAA9MEQyPTkAAGFQf1FcUgAAVWJCY0FlAABname8Sr8AAFXDZMROxQAAbuBH92X4AABgQ0AIMAzRGzAc0RshAuBgBAcF"
    "GtAWNQxRUlJTU1RgFiMCQhCP+3MEU1YjOIkMUVfSEiIycgTkCGAyIgJgFiMCcgREEI/4cwRTVXUg4ghgViMCQhCP+3ME0wniCGBW"
    "IwJCEI/7cwQACwAJAAvgAAAJDH4ODAx+DFAMfgxMDH4NDAwOMNQAAAMwAPTRBmAS0QYwEosE0QYwEokBAAvgAdAEQCsACQAJDFFT"
    "OAx+EbwMfhP0DAdsoNEoYhLQIzICiQzRI2MSIziJCOAAIQJxBOIIYBYjAkIQj/tzBNEaYBIgCIkO0R1iEtUd5ABjUmAjMDjjAjA2"
    "iwd1YHQB4Ac0Aov00BhAKwAJ0BAyAosQ0xFgMCAIixTTEJcU5sBmbGAyIAiJAlAyiFWJCkYQj/czfFBRIQJPIr9VAAlPJgAL4AEA"
    "C+AAAMgACQx+CfAMfgoADH4NDAxRXDgMS3ycDFFTOAx+DgwMB3GgDBE4Vgx+EbyAEAoAAAAiVAx+FAAMDjvAAAAELAAcDH6SNAx+"
    "ZrAMfpnwDH6R4Ax+keYMfpJADH6SQAAABFAADAx+mlAMfpx4DH6YOAAABGwAGAwRIIYMfhH2gBCTUAAALvQMftwADA47wAAABIwA"
    "HAx/jEwMfzj0DH+UYAx/i/gMf4v+DH+MWAx/jFgAAASwAAwMf5TQDH+W+Ax/kqQAAATMADwMES1SDH4SfoARTyAAADTIDH5v8AwO"
    "O8AMDjugDH4QrIx/N4QMft4sDH8/sIx/NySMfzcqjH83kIx/N5AAAAUQAAwMf0AQDH9COIx/PfgAAAUsABgMfhLCDH4SyIASIkAA"
    "AEFQDH4UAAwOO6AAAAVMAByMfwzYDH55WAx/FfCMfwxUjH8MWox/DOSMfwzkAAAFcAAMDH8WQAx/GGiMfxQ4AAAFjAA8DBFMtAx+"
    "EvKAEyeAAABEYAx+FAAMDjvADA47YAx+ERQMflNEDH6NsAx+T+AMflLEDH5Sygx+U2AMflNgAAAF0AAMDH6KsAx+jNgMflmsAAAF"
    "7AAYDH4TPAx+E0KAFDkAAABczAx+FAAMDjtgAAAGDAAcjH7OvAx/EDAMfsyAjH7OHIx+ziKMfs7YjH7O2AAABjAADAx/DQAMfw8o"
    "jH7VnAAABkwAPAwRYe4MfhNygBWsMAAAYwAMfhQADA47wAwOO2AMfhGcjH792Ax/jeAMfvrQjH789Ix+/PqMfv4IjH7+CAAABpAA"
    "DAx/iuAMf40IjH8FjAAABqwDSAx+DPIMfnlYDH4QzAx+DPIMfgzyDH4M8gx+DPIAAAAABpUGlgaXBpgGmQaaBpsGnAadBp4Gnwag"
    "BqEGogajBqQGpQamBqcGqAapBqoOlQ6WDpgOnA6dDp4Onw6gDqEOog6jAAAAAAAJDH4M8gx/EDAMfhE0DH4M8gx+DPIMfgzyDH4M"
    "8gAAAAAG3wbgBuEG4g7fDuAO4Q7iBswGzQbOBs8G0AbRBtIG0wbUBtUG1gbXBtgG2QbaBtsG3AbdBt4OzA7ODs8O0A7RDtIO0w7U"
    "DtUO1g7XDtgO2Q7aDtsO3A7dBxQHFQcWBxcHGAcZAAAAAAx+DPIMf43gDH77Rgx+DPIMfgzyDH4M8gx+DPIAAAAAAAD/DABVAAD/"
    "OAAuAAD/CwAA/wQAKAAAAFUCAAAA/wsAAP8EADwAAP8WAAD/BQAAAAD/BgAA/wB//wAA/zcAAwAA/zcABgAA/zcADwAA/zcAKAAA"
    "/zcAKwAA/zcALAAA/zcALgAA/zcAMgAA/zcAMwAA/zcANgAA/zcAPgAA/zcAQQAA/zcAQwAA/wwAVQAA/zgALgAA/wsAAP8EAPAA"
    "AABVAwAAAP8LAAD/BAA8AAD/FgAA/wUAAAAA/wYAAP8Af/8AAP83ADsAAP83ACoAAP83ADYAAP83AEsAAP8MAAsAAP8MAFUAAP84"
    "AC4AAP8MAFQAAP8LAAD/BAA8AAAAVQIAAAD/CwAA/wt//wAA/wQAPAAAAFQCAAAA/wsAAP8EADwAAP8WAAD/BQAAAAD/BgAA/wB/"
    "/wAA/zcAKQAA/zcAKwAA/zcALAAA/zcAPQAA/wwACwAA/wwACgAA/wwAVQAA/zgALgAA/wwAUgAA/wsAAP8EAFoAAABVAgAAAP8L"
    "AAD/C3//AAD/BABaAAAAUgIAAAD/CwAA/wQAWgAA/xYAAP8RHCAAAP8FAAAAAP8GAAD/AH//AAD/NwAnAAD/NwApAAD/NwAyAAD/"
    "NwA1AAD/NwA5AAD/NwBOAAD/DABSAAD/CwAA/zcAVAAA/zcAFQAA/wwAVQAA/wwAAQAA/zgALgAA/yQAEwAA/yQAFgAA/wQAggAA"
    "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"
    "fmIgDH5iZAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKo"
    "AABcsQADfmrQAABcwQADfmrgAABc0QADfm1EAABc4QADfnCUAABc8QADfnEcAABdAQADfnLEAABdEQADfnNMAABdIQADfnjMAABd"
    "MQADfnlUAABdQQADfnncAABdUQADfnc0AABdYQADfne8AABdcQADfnhEAABdgQADfnsEAABdkQADfnzYAABfGQADfoKSAABfJQAD"
    "foZEAABfMQADfoaYAABfPQADfoc8AABfvQAPflMiDH5UXgx+gzAMfoPUAABg0QAHfmqsDH5VOAAAYOEAB35qvgx+VYwAAGNFAQd+"
    "avAMflW4DH5rAgx+VbgMfmsUDH5VuAx+ayYMflW4DH5rOAx+VbgMfmtKDH5VuAx+a1wMflW4DH5rbgx+VbgMfmuADH5VuAx+a5IM"
    "flW4DH5rpAx+VbgMfmu2DH5VuAx+a8gMflW4DH5r2gx+VbgMfmvsDH5VuAx+a/4MflW4DH5sEAx+VbgMfmwiDH5VuAx+bDQMflW4"
    "DH5sRgx+VbgMfmxYDH5VuAx+bGoMflW4DH5sfAx+VbgMfmyODH5VuAx+bKAMflW4DH5ssgx+VbgMfmzEDH5VuAx+bNYMflW4DH5s"
    "6Ax+VbgMfmz6DH5VuAx+bQwMflW4DH5tHgx+VbgMfm0wDH5VuAAAZpUAf35uVAx+VdwMfm5mDH5WIAx+bngMflZkDH5uigx+VqgM"
    "fm6cDH5W7Ax+bq4MflcwDH5uwAx+V3QMfm7SDH5XuAx+buQMflf8DH5u9gx+WEAMfm8IDH5YhAx+bxoMfljIDH5vLAx+WQwMfm8+"
    "DH5ZUAx+b1AMflmUDH5vYgx+WdgAAGcdAH9+b3QMflocDH5vhgx+WhwMfm+YDH5aHAx+b6oMflocDH5vvAx+WhwMfm/ODH5aHAx+"
    "b+AMflocDH5v8gx+WhwMfnAEDH5aHAx+cBYMflocDH5wKAx+WhwMfnA6DH5aHAx+cEwMflocDH5wXgx+WhwMfnBwDH5aHAx+cIIM"
    "flocAABoxQB/fnGkDH5aYAx+cbYMflqEDH5xyAx+WqgMfnHaDH5azAx+cewMflrwDH5x/gx+WxQMfnIQDH5bOAx+ciIMfltcDH5y"
    "NAx+W4AMfnJGDH5bpAx+clgMflvIDH5yagx+W+wMfnJ8DH5cEAx+co4Mflw0DH5yoAx+XFgMfnKyDH5cfAAAaU0Af35xpAx+WmBM"
    "fnG2DH5ahEx+ccgMflqoTH5x2gx+WsxMfnHsDH5a8Ex+cf4MflsUTH5yEAx+WzhMfnIiDH5bXEx+cjQMfluATH5yRgx+W6RMfnJY"
    "DH5byEx+cmoMflvsTH5yfAx+XBBMfnKODH5cNEx+cqAMflxYTH5ysgx+XHwAAG01AH9+c9QMflygDH5z5gx+XOQMfnP4DH5dKAx+"
    "dAoMfl1sDH50HAx+XbAMfnQuDH5d9Ax+dEAMfl44DH50Ugx+XnwMfnRkDH5efAx+dHYMfl44DH50iAx+XfQMfnSaDH5dsAx+dKwM"
    "fl1sDH50vgx+XSgMfnTQDH5c5Ax+dOIMflygAABtvQB/fnT0DH5coAx+dQYMfl7ADH51GAx+XwQMfnUqDH5fSAx+dTwMfl+MDH51"
    "Tgx+X9AMfnVgDH5gJAx+dXIMfmBoDH51hAx+YKwMfnWWDH5hAAx+dagMfmFkDH51ugx+YZgMfnXMDH5h3Ax+dd4MfmIgDH518Ax+"
    "YmQMfnYCDH5iqAAAbkUAf352FAx+YqgMfnYmDH5iqAx+djgMfmKoDH52Sgx+YqgMfnZcDH5iqAx+dm4MfmKoDH52gAx+YqgMfnaS"
    "DH5iqAx+dqQMfmKoDH52tgx+YqgMfnbIDH5iqAx+dtoMfmKoDH527Ax+YqgMfnb+DH5iqAx+dxAMfmKoDH53Igx+YqgAAG7NAH9+"
    "c9QMflygTH5z5gx+XORMfnP4DH5dKEx+dAoMfl1sTH50HAx+XbBMfnQuDH5d9Ex+dEAMfl44TH50Ugx+XnxMfnRkDH5efEx+dHYM"
    "fl44TH50iAx+XfRMfnSaDH5dsEx+dKwMfl1sTH50vgx+XShMfnTQDH5c5Ex+dOIMflygAABvVQB/fnT0DH5coEx+dQYMfl7ATH51"
    "GAx+XwRMfnUqDH5fSEx+dTwMfl+MTH51Tgx+X9BMfnVgDH5gJEx+dXIMfmBoTH51hAx+YKxMfnWWDH5hAEx+dagMfmFkTH51ugx+"
    "YZhMfnXMDH5h3Ex+dd4MfmIgTH518Ax+YmRMfnYCDH5iqAAAb90Af352FAx+YqhMfnYmDH5iqEx+djgMfmKoTH52Sgx+YqhMfnZc"
    "DH5iqEx+dm4MfmKoTH52gAx+YqhMfnaSDH5iqEx+dqQMfmKoTH52tgx+YqhMfnbIDH5iqEx+dtoMfmKoTH527Ax+YqhMfnb+DH5i"
    "qEx+dxAMfmKoTH53Igx+YqgAAHEFAH9+emQMflHwDH56bgx+UfAMfnp4DH5R8Ax+eoIMflHwDH56jAx+UfAMfnqWDH5R8Ax+eqAM"
    "flHwDH56qgx+UfAMfnq0DH5R8Ax+er4MflHwDH56yAx+UfAMfnrSDH5R8Ax+etwMflHwDH565gx+UfAMfnrwDH5R8Ax+evoMflHw"
    "AABy2QEHfnuMDH5R8Ax+e5YMflHwDH57oAx+UfAMfnuqDH5R8Ax+e7QMflHwDH57vgx+UfAMfnvIDH5R8Ax+e9IMflHwDH573Ax+"
    "UfAMfnvmDH5R8Ax+e/AMflHwDH57+gx+UfAMfnwEDH5R8Ax+fA4MflHwDH58GAx+UfAMfnwiDH5R8Ax+fCwMflHwDH58Ngx+UfAM"
    "fnxADH5R8Ax+fEoMflHwDH58VAx+UfAMfnxeDH5R8Ax+fGgMflHwDH58cgx+UfAMfnx8DH5R8Ax+fIYMflHwDH58kAx+UfAMfnya"
    "DH5R8Ax+fKQMflHwDH58rgx+UfAMfny4DH5R8Ax+fMIMflHwDH58zAx+UfAAAHgRAG9+IfAMfiIADH4iwAx+I1AMfiSgDH4mAAx+"
    "JxAMfidQDH4nkAx+J8AMfifwDH6RBAx+J3AMfigwDH4dcAx+kQQMfijwDH4psAx+KnAMfiawDH4m4Ax+JTAMfiJADH4j4Ax+JHAM"
    "fiKADH4jAAx+JkAAAH6xAB9+LUAMfmawDH5U5Ax+O+AMfjNwDH4xoAx+MaAMflTcAACHAQMTC+AAAAvgAZAKYUMBBwga0AQ4DJAF"
    "AQcJGtADAAs5DADMAMgMfXAADEt8nGCSKAJhg3FEYpNyRGAhIQHRC9IM4wJgEiICUBcSBlAYEgeQBjEMkAVDEI/0MgwACwAJAkwC"
    "uACoALAACQx+CQAMUQsoDH6LcFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CMGQxQjRkNUI4ZDlCPGQ9QihkJYYNxQGKTckBgEiIC"
    "hRJyBCIBkAoBjHHWYR5BEYkB0QZhEJADCRQACwAJAMQAwACaAJIAsACoAAkMUVwYAAsACdESoAEACdESL4Yvli+mTyJqQy8Wv4gA"
    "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"
    "BGAgyAKJEK+xAAmIAYsMYDBwECMAYAyVFTBSiwVgIOX9IFkiAK+iAAmvowAJUINwA+EPIBkYA9AHQAtko6+ZAAkBAAIEAMAACQxS"
    "tkgMU+3gDAgNUAwIDOBkU2Vj5kpn8lDxTyIvBtADQAsACX8ETyYACwAJDA0KoAAAAAAGTAZNBk4GTwZQBlEGUgZTBlQGVQZWBlcG"
    "WAZZBloGWwZcBl0GXgZfDkwOTQ5ODk8OUA5RDlIOUw5UDlUOVg5XDlgOWQ5aDlsOXA5dDl4OXwAAkFAABAx+mqAAAJBgAAQMfpsg"
    "AACQgAAEDH6bMAAAkKAAmAx+mzgMflHwDH6bSgx+UfAMfptcDH5R8Ax+m24MflHwDH6bgAx+UfAMfpuSDH5R8Ax+m6QMflHwDH6b"
    "tgx+UfAMfpvIDH5R8Ax+m9oMflHwDH6b7Ax+UfAMfpv+DH5R8Ax+nBAMflHwDH6cIgx+UfAMfpw0DH5R8Ax+nEYMflHwDH6cWAx+"
    "UfAMfpxiDH5R8Ax+nGwMflHwAACSWQABBAAAkmMAAQQAAJJtAAEDAACSeAAKBmAGYQZiBmMHIQAAk3UAA37jcAAAlK0AF31wAAx/"
    "hVAEAAAADH8wnAAIAAAMBpNwAACVjQAHfXAADAaTcAAAmuUAAxwzKAAAmxUAAn93AACbTQACf3cAAJvFAA99cAAMf4VQBAAAAAx/"
    "MJwAAJw5AAN/MNAAAJyZAAN/MNAAAJz5AAN/MNAAAJ2BAAN/MNAAAJ3ZAAt9cAAMf4KiDH7jcAAAnjEAB3+K0Ax9cAAAAJ7RAAt9"
    "cAAMf3fwDH+CkgAAnw0AA31wAAAAn0kAA31wAAAAn5UAA31wAAAAoDEAA31wAAAAoNEAA31wAAAAoeEAA31wAAAAojEAB3+K0Ax9"
    "cAAAAKJtAAd/itAMfXAAAACisQAHfXAADH+K0AAAou0AB3+K0Ax9cAAAAKNBAAt/itAMfXAADH+DDAAAo8UAE31wAAx/itAMf4LA"
    "DGQPQAx+4xAAAKRVABN9cAAMf4rQDH+KwAx+4xAMf4LAAACkjQAHf4rQDH+OCAAApREAD31wAAx/itAMf4LADH7jEAAApe0AD31w"
    "AAx/itAMf4LADH7jEAAApjUAB3+K0Ax9cAAAAKahAAt/itAMfXAADH7cAAAAptkAA31wAAAApwkAA31wAAAAp0EAB31wAAx/itAA"
    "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"
    "AAN/QyQAAPDFAAN/REwAAPDVAAN/RNQAAPDlAAN/UMQAAPD1AAN/UQwAAPEFAAN/TKwAAPEVAAN/TPQAAPElAAN/TXwAAPE1AAN/"
    "TgQAAPFFAAN/TowAAPFVAAN/TxQAAPFlAAN/T5wAAPF1AAN/cEAAAPGFAAN/cMgAAPGVAAN/dGwAAPGlAAN/dXwAAPG1AAN/dPQA"
    "APHFAAN/dkwAAPHVAAN/YIQAAPHlAAN/X/wAAPH1AAN/X3QAAPIFAAN/XuwAAPIVAAN/XmQAAPIlAAN/XdwAAPI1AAN/XVQAAPJF"
    "AAN/XMwAAPJVAAN/YQwAAPJlAAN/YZQAAPJ1AAN/YhwAAPKFAAN/YqQAAPKVAAN/YywAAPKlAAN/Y7QAAPK1AAN/ZDwAAPLFAAN/"
    "ZMQAAPLVAAN/ZUwAAPLlAAN/bcwAAPL1AAN/bUQAAPMFAAN/bLwAAPMVAAN/bDQAAPMlAAN/a6wAAPM1AAN/ayQAAPNFAAN/apwA"
    "APNVAAN/ahQAAPNlAAN/ZdQAAPN1AAN/ZlwAAPOFAAN/ZuQAAPOVAAN/Z2wAAPOlAAN/Z/QAAPO1AAN/aHwAAPPFAAN/aQQAAPPV"
    "AAN/aYwAAPPlAAN/UeQAAPP1AAN/d6QAAPhdAAd/QNgMfzKoAAD4bQAHf0DiDH8yvAAA+H0AB39A7Ax/MtAAAPiNAAd/QPYMfzLk"
    "AAD4nQAHf0EADH8y+AAA+U0Af39BXAx/MNAMf0FmDH8w0Ax/QXAMfzDQDH9Begx/MNAMf0GEDH8w0Ax/QY4MfzDQDH9BmAx/MNAM"
    "f0GiDH8w0Ax/QawMfzDQDH9Btgx/MNAMf0HADH8w0Ax/QcoMfzDQDH9B1Ax/MNAMf0HeDH8w0Ax/QegMfzDQDH9B8gx/MNAAAPp1"
    "AH9/QoQMfzDQDH9Cjgx/MNAMf0KYDH8w0Ax/QqIMfzDQDH9CrAx/MNAMf0K2DH8w0Ax/QsAMfzDQDH9Cygx/MNAMf0LUDH8w0Ax/"
    "Qt4MfzDQDH9C6Ax/MNAMf0LyDH8w0Ax/QvwMfzDQDH9DBgx/MNAMf0MQDH8w0Ax/QxoMfzDQAAD7nQB/f0OsDH8zDAx/Q7YMfzMM"
    "DH9DwAx/MwwMf0PKDH8zDAx/Q9QMfzMMDH9D3gx/MwwMf0PoDH8zDAx/Q/IMfzMMDH9D/Ax/MwwMf0QGDH8zDAx/RBAMfzMMDH9E"
    "Ggx/MwwMf0QkDH8zDAx/RC4MfzMMDH9EOAx/MwwMf0RCDH8zDAAA/CUAf39DrAx/MwxMf0O2DH8zDEx/Q8AMfzMMTH9Dygx/MwxM"
    "f0PUDH8zDEx/Q94MfzMMTH9D6Ax/MwxMf0PyDH8zDEx/Q/wMfzMMTH9EBgx/MwxMf0QQDH8zDEx/RBoMfzMMTH9EJAx/MwxMf0Qu"
    "DH8zDEx/RDgMfzMMTH9EQgx/MwwAAQP9AD9/RVwMfzDQDH9Fbgx/MNAMf0WADH8w0Ax/RZIMfzDQDH9FpAx/MNAMf0W2DH8w0Ax/"
    "RcgMfzDQDH9F2gx/MNAAAQRFAH9/RewMfzNIDH9F/gx/M0gMf0YQDH8zSAx/RiIMfzNIDH9GNAx/M0gMf0ZGDH8zSAx/RlgMfzNI"
    "DH9Gagx/M0gMf0Z8DH8zSAx/Ro4MfzNIDH9GoAx/M0gMf0ayDH8zSAx/RsQMfzNIDH9G1gx/M0gMf0boDH8zSAx/RvoMfzNIAAEE"
    "zQB/f0cMDH8zSAx/Rx4MfzNIDH9HMAx/M0gMf0dCDH8zSAx/R1QMfzNIDH9HZgx/M0gMf0d4DH8zSAx/R4oMfzNIDH9HnAx/M0gM"
    "f0euDH8zSAx/R8AMfzNIDH9H0gx/M0gMf0fkDH8zSAx/R/YMfzNIDH9ICAx/M0gMf0gaDH8zSAABBVUAf39ILAx/M0gMf0g+DH8z"
    "SAx/SFAMfzNIDH9IYgx/M0gMf0h0DH8zSAx/SIYMfzNIDH9ImAx/M0gMf0iqDH8zSAx/SLwMfzNIDH9Izgx/M0gMf0jgDH8zSAx/"
    "SPIMfzNIDH9JBAx/M0gMf0kWDH8zSAx/SSgMfzNIDH9JOgx/M0gAAQXdAH9/SUwMfzNIDH9JXgx/M0gMf0lwDH8zSAx/SYIMfzNI"
    "DH9JlAx/M0gMf0mmDH8zSAx/SbgMfzNIDH9Jygx/M0gMf0ncDH8zSAx/Se4MfzNIDH9KAAx/M0gMf0oSDH8zSAx/SiQMfzNIDH9K"
    "Ngx/M0gMf0pIDH8zSAx/SloMfzNIAAEGZQB/f0psDH8zSAx/Sn4MfzNIDH9KkAx/M0gMf0qiDH8zSAx/SrQMfzNIDH9Kxgx/M0gM"
    "f0rYDH8zSAx/SuoMfzNIDH9K/Ax/M0gMf0sODH8zSAx/SyAMfzNIDH9LMgx/M0gMf0tEDH8zSAx/S1YMfzNIDH9LaAx/M0gMf0t6"
    "DH8zSAABBu0Af39LjAx/M0gMf0ueDH8zSAx/S7AMfzNIDH9Lwgx/M0gMf0vUDH8zSAx/S+YMfzNIDH9L+Ax/M0gMf0wKDH8zSAx/"
    "TBwMfzNIDH9MLgx/M0gMf0xADH8zSAx/TFIMfzNIDH9MZAx/M0gMf0x2DH8zSAx/TIgMfzNIDH9Mmgx/M0gAAQgVAD9/UCQMfzDQ"
    "DH9QLgx/MNAMf1A4DH8w0Ax/UEIMfzDQDH9QTAx/MNAMf1BWDH8w0Ax/UGAMfzDQDH9Qagx/MNAAAQhdAD9/UHQMfzDQDH9Qfgx/"
    "MNAMf1CIDH8w0Ax/UJIMfzDQDH9QnAx/MNAMf1CmDH8w0Ax/ULAMfzDQDH9Qugx/MNAAAQk1AD9/UVQMfzM0DH9RZgx/MzQMf1F4"
    "DH8zNAx/UYoMfzM0DH9RnAx/MzQMf1GuDH8zNAx/UcAMfzM0DH9R0gx/MzQAARQdAH9/UiwMfzMgDH9SNgx/MyAMf1JADH8zIAx/"
    "UkoMfzMgDH9SVAx/MyAMf1JeDH8zIAx/UmgMfzMgDH9Scgx/MyAMf1J8DH8zIAx/UoYMfzMgDH9SkAx/MyAMf1KaDH8zIAx/UqQM"
    "fzMgDH9Srgx/MyAMf1K4DH8zIAx/UsIMfzMgAAEUpQB/f1LMDH8zIAx/UtYMfzMgDH9S4Ax/MyAMf1LqDH8zIAx/UvQMfzMgDH9S"
    "/gx/MyAMf1MIDH8zIAx/UxIMfzMgDH9THAx/MyAMf1MmDH8zIAx/UzAMfzMgDH9TOgx/MyAMf1NEDH8zIAx/U04MfzMgDH9TWAx/"
    "MyAMf1NiDH8zIAABFS0Af39TbAx/MyAMf1N2DH8zIAx/U4AMfzMgDH9Tigx/MyAMf1OUDH8zIAx/U54MfzMgDH9TqAx/MyAMf1Oy"
    "DH8zIAx/U7wMfzMgDH9Txgx/MyAMf1PQDH8zIAx/U9oMfzMgDH9T5Ax/MyAMf1PuDH8zIAx/U/gMfzMgDH9UAgx/MyAAARW1AH9/"
    "VAwMfzMgDH9UFgx/MyAMf1QgDH8zIAx/VCoMfzMgDH9UNAx/MyAMf1Q+DH8zIAx/VEgMfzMgDH9UUgx/MyAMf1RcDH8zIAx/VGYM"
    "fzMgDH9UcAx/MyAMf1R6DH8zIAx/VIQMfzMgDH9Ujgx/MyAMf1SYDH8zIAx/VKIMfzMgAAEWPQB/f1SsDH8zIAx/VLYMfzMgDH9U"
    "wAx/MyAMf1TKDH8zIAx/VNQMfzMgDH9U3gx/MyAMf1ToDH8zIAx/VPIMfzMgDH9U/Ax/MyAMf1UGDH8zIAx/VRAMfzMgDH9VGgx/"
    "MyAMf1UkDH8zIAx/VS4MfzMgDH9VOAx/MyAMf1VCDH8zIAABFsUAf39VTAx/MyAMf1VWDH8zIAx/VWAMfzMgDH9Vagx/MyAMf1V0"
    "DH8zIAx/VX4MfzMgDH9ViAx/MyAMf1WSDH8zIAx/VZwMfzMgDH9Vpgx/MyAMf1WwDH8zIAx/VboMfzMgDH9VxAx/MyAMf1XODH8z"
    "IAx/VdgMfzMgDH9V4gx/MyAAARdNAH9/VewMfzMgDH9V9gx/MyAMf1YADH8zIAx/VgoMfzMgDH9WFAx/MyAMf1YeDH8zIAx/VigM"
    "fzMgDH9WMgx/MyAMf1Y8DH8zIAx/VkYMfzMgDH9WUAx/MyAMf1ZaDH8zIAx/VmQMfzMgDH9Wbgx/MyAMf1Z4DH8zIAx/VoIMfzMg"
    "AAEX1QB/f1aMDH8zIAx/VpYMfzMgDH9WoAx/MyAMf1aqDH8zIAx/VrQMfzMgDH9Wvgx/MyAMf1bIDH8zIAx/VtIMfzMgDH9W3Ax/"
    "MyAMf1bmDH8zIAx/VvAMfzMgDH9W+gx/MyAMf1cEDH8zIAx/Vw4MfzMgDH9XGAx/MyAMf1ciDH8zIAABGF0Af39XLAx/MyAMf1c2"
    "DH8zIAx/V0AMfzMgDH9XSgx/MyAMf1dUDH8zIAx/V14MfzMgDH9XaAx/MyAMf1dyDH8zIAx/V3wMfzMgDH9Xhgx/MyAMf1eQDH8z"
    "IAx/V5oMfzMgDH9XpAx/MyAMf1euDH8zIAx/V7gMfzMgDH9Xwgx/MyAAARjlAH9/V8wMfzMgDH9X1gx/MyAMf1fgDH8zIAx/V+oM"
    "fzMgDH9X9Ax/MyAMf1f+DH8zIAx/WAgMfzMgDH9YEgx/MyAMf1gcDH8zIAx/WCYMfzMgDH9YMAx/MyAMf1g6DH8zIAx/WEQMfzMg"
    "DH9YTgx/MyAMf1hYDH8zIAx/WGIMfzMgAAEZbQB/f1hsDH8zIAx/WHYMfzMgDH9YgAx/MyAMf1iKDH8zIAx/WJQMfzMgDH9Yngx/"
    "MyAMf1ioDH8zIAx/WLIMfzMgDH9YvAx/MyAMf1jGDH8zIAx/WNAMfzMgDH9Y2gx/MyAMf1jkDH8zIAx/WO4MfzMgDH9Y+Ax/MyAM"
    "f1kCDH8zIAABGfUAf39ZDAx/MyAMf1kWDH8zIAx/WSAMfzMgDH9ZKgx/MyAMf1k0DH8zIAx/WT4MfzMgDH9ZSAx/MyAMf1lSDH8z"
    "IAx/WVwMfzMgDH9ZZgx/MyAMf1lwDH8zIAx/WXoMfzMgDH9ZhAx/MyAMf1mODH8zIAx/WZgMfzMgDH9Zogx/MyAAARp9AH9/WawM"
    "fzMgDH9Ztgx/MyAMf1nADH8zIAx/WcoMfzMgDH9Z1Ax/MyAMf1neDH8zIAx/WegMfzMgDH9Z8gx/MyAMf1n8DH8zIAx/WgYMfzMg"
    "DH9aEAx/MyAMf1oaDH8zIAx/WiQMfzMgDH9aLgx/MyAMf1o4DH8zIAx/WkIMfzMgAAEbBQB/f1pMDH8zIAx/WlYMfzMgDH9aYAx/"
    "MyAMf1pqDH8zIAx/WnQMfzMgDH9afgx/MyAMf1qIDH8zIAx/WpIMfzMgDH9anAx/MyAMf1qmDH8zIAx/WrAMfzMgDH9augx/MyAM"
    "f1rEDH8zIAx/Ws4MfzMgDH9a2Ax/MyAMf1riDH8zIAABG40Af39a7Ax/MyAMf1r2DH8zIAx/WwAMfzMgDH9bCgx/MyAMf1sUDH8z"
    "IAx/Wx4MfzMgDH9bKAx/MyAMf1syDH8zIAx/WzwMfzMgDH9bRgx/MyAMf1tQDH8zIAx/W1oMfzMgDH9bZAx/MyAMf1tuDH8zIAx/"
    "W3gMfzMgDH9bggx/MyAAARwVAH9/W4wMfzMgDH9blgx/MyAMf1ugDH8zIAx/W6oMfzMgDH9btAx/MyAMf1u+DH8zIAx/W8gMfzMg"
    "DH9b0gx/MyAMf1vcDH8zIAx/W+YMfzMgDH9b8Ax/MyAMf1v6DH8zIAx/XAQMfzMgDH9cDgx/MyAMf1wYDH8zIAx/XCIMfzMgAAEc"
    "nQB/f1wsDH8zIAx/XDYMfzMgDH9cQAx/MyAMf1xKDH8zIAx/XFQMfzMgDH9cXgx/MyAMf1xoDH8zIAx/XHIMfzMgDH9cfAx/MyAM"
    "f1yGDH8zIAx/XJAMfzMgDH9cmgx/MyAMf1ykDH8zIAx/XK4MfzMgDH9cuAx/MyAMf1zCDH8zIAABHSUAf39SLAx/MyBMf1I2DH8z"
    "IEx/UkAMfzMgTH9SSgx/MyBMf1JUDH8zIEx/Ul4MfzMgTH9SaAx/MyBMf1JyDH8zIEx/UnwMfzMgTH9Shgx/MyBMf1KQDH8zIEx/"
    "UpoMfzMgTH9SpAx/MyBMf1KuDH8zIEx/UrgMfzMgTH9Swgx/MyAAAR2tAH9/UswMfzMgTH9S1gx/MyBMf1LgDH8zIEx/UuoMfzMg"
    "TH9S9Ax/MyBMf1L+DH8zIEx/UwgMfzMgTH9TEgx/MyBMf1McDH8zIEx/UyYMfzMgTH9TMAx/MyBMf1M6DH8zIEx/U0QMfzMgTH9T"
    "Tgx/MyBMf1NYDH8zIEx/U2IMfzMgAAEeNQB/f1NsDH8zIEx/U3YMfzMgTH9TgAx/MyBMf1OKDH8zIEx/U5QMfzMgTH9Tngx/MyBM"
    "f1OoDH8zIEx/U7IMfzMgTH9TvAx/MyBMf1PGDH8zIEx/U9AMfzMgTH9T2gx/MyBMf1PkDH8zIEx/U+4MfzMgTH9T+Ax/MyBMf1QC"
    "DH8zIAABHr0Af39UDAx/MyBMf1QWDH8zIEx/VCAMfzMgTH9UKgx/MyBMf1Q0DH8zIEx/VD4MfzMgTH9USAx/MyBMf1RSDH8zIEx/"
    "VFwMfzMgTH9UZgx/MyBMf1RwDH8zIEx/VHoMfzMgTH9UhAx/MyBMf1SODH8zIEx/VJgMfzMgTH9Uogx/MyAAAR9FAH9/VKwMfzMg"
    "TH9Utgx/MyBMf1TADH8zIEx/VMoMfzMgTH9U1Ax/MyBMf1TeDH8zIEx/VOgMfzMgTH9U8gx/MyBMf1T8DH8zIEx/VQYMfzMgTH9V"
    "EAx/MyBMf1UaDH8zIEx/VSQMfzMgTH9VLgx/MyBMf1U4DH8zIEx/VUIMfzMgAAEfzQB/f1VMDH8zIEx/VVYMfzMgTH9VYAx/MyBM"
    "f1VqDH8zIEx/VXQMfzMgTH9Vfgx/MyBMf1WIDH8zIEx/VZIMfzMgTH9VnAx/MyBMf1WmDH8zIEx/VbAMfzMgTH9Vugx/MyBMf1XE"
    "DH8zIEx/Vc4MfzMgTH9V2Ax/MyBMf1XiDH8zIAABIFUAf39V7Ax/MyBMf1X2DH8zIEx/VgAMfzMgTH9WCgx/MyBMf1YUDH8zIEx/"
    "Vh4MfzMgTH9WKAx/MyBMf1YyDH8zIEx/VjwMfzMgTH9WRgx/MyBMf1ZQDH8zIEx/VloMfzMgTH9WZAx/MyBMf1ZuDH8zIEx/VngM"
    "fzMgTH9Wggx/MyAAASDdAH9/VowMfzMgTH9Wlgx/MyBMf1agDH8zIEx/VqoMfzMgTH9WtAx/MyBMf1a+DH8zIEx/VsgMfzMgTH9W"
    "0gx/MyBMf1bcDH8zIEx/VuYMfzMgTH9W8Ax/MyBMf1b6DH8zIEx/VwQMfzMgTH9XDgx/MyBMf1cYDH8zIEx/VyIMfzMgAAEhZQB/"
    "f1csDH8zIEx/VzYMfzMgTH9XQAx/MyBMf1dKDH8zIEx/V1QMfzMgTH9XXgx/MyBMf1doDH8zIEx/V3IMfzMgTH9XfAx/MyBMf1eG"
    "DH8zIEx/V5AMfzMgTH9Xmgx/MyBMf1ekDH8zIEx/V64MfzMgTH9XuAx/MyBMf1fCDH8zIAABIe0Af39XzAx/MyBMf1fWDH8zIEx/"
    "V+AMfzMgTH9X6gx/MyBMf1f0DH8zIEx/V/4MfzMgTH9YCAx/MyBMf1gSDH8zIEx/WBwMfzMgTH9YJgx/MyBMf1gwDH8zIEx/WDoM"
    "fzMgTH9YRAx/MyBMf1hODH8zIEx/WFgMfzMgTH9YYgx/MyAAASJ1AH9/WGwMfzMgTH9Ydgx/MyBMf1iADH8zIEx/WIoMfzMgTH9Y"
    "lAx/MyBMf1ieDH8zIEx/WKgMfzMgTH9Ysgx/MyBMf1i8DH8zIEx/WMYMfzMgTH9Y0Ax/MyBMf1jaDH8zIEx/WOQMfzMgTH9Y7gx/"
    "MyBMf1j4DH8zIEx/WQIMfzMgAAEi/QB/f1kMDH8zIEx/WRYMfzMgTH9ZIAx/MyBMf1kqDH8zIEx/WTQMfzMgTH9ZPgx/MyBMf1lI"
    "DH8zIEx/WVIMfzMgTH9ZXAx/MyBMf1lmDH8zIEx/WXAMfzMgTH9Zegx/MyBMf1mEDH8zIEx/WY4MfzMgTH9ZmAx/MyBMf1miDH8z"
    "IAABI4UAf39ZrAx/MyBMf1m2DH8zIEx/WcAMfzMgTH9Zygx/MyBMf1nUDH8zIEx/Wd4MfzMgTH9Z6Ax/MyBMf1nyDH8zIEx/WfwM"
    "fzMgTH9aBgx/MyBMf1oQDH8zIEx/WhoMfzMgTH9aJAx/MyBMf1ouDH8zIEx/WjgMfzMgTH9aQgx/MyAAASQNAH9/WkwMfzMgTH9a"
    "Vgx/MyBMf1pgDH8zIEx/WmoMfzMgTH9adAx/MyBMf1p+DH8zIEx/WogMfzMgTH9akgx/MyBMf1qcDH8zIEx/WqYMfzMgTH9asAx/"
    "MyBMf1q6DH8zIEx/WsQMfzMgTH9azgx/MyBMf1rYDH8zIEx/WuIMfzMgAAEklQB/f1rsDH8zIEx/WvYMfzMgTH9bAAx/MyBMf1sK"
    "DH8zIEx/WxQMfzMgTH9bHgx/MyBMf1soDH8zIEx/WzIMfzMgTH9bPAx/MyBMf1tGDH8zIEx/W1AMfzMgTH9bWgx/MyBMf1tkDH8z"
    "IEx/W24MfzMgTH9beAx/MyBMf1uCDH8zIAABJR0Af39bjAx/MyBMf1uWDH8zIEx/W6AMfzMgTH9bqgx/MyBMf1u0DH8zIEx/W74M"
    "fzMgTH9byAx/MyBMf1vSDH8zIEx/W9wMfzMgTH9b5gx/MyBMf1vwDH8zIEx/W/oMfzMgTH9cBAx/MyBMf1wODH8zIEx/XBgMfzMg"
    "TH9cIgx/MyAAASeRAH9/blQMfzDQDH9uXgx/MNAMf25oDH8w0Ax/bnIMfzDQDH9ufAx/MNAMf26GDH8w0Ax/bpAMfzDQDH9umgx/"
    "MNAMf26kDH8w0Ax/bq4MfzDQDH9uuAx/MNAMf27CDH8w0Ax/bswMfzDQDH9u1gx/MNAMf27gDH8w0Ax/buoMfzDQAAEoGQH/f270"
    "DH8w0Ax/bv4MfzDQDH9vCAx/MNAMf28SDH8w0Ax/bxwMfzDQDH9vJgx/MNAMf28wDH8w0Ax/bzoMfzDQDH9vRAx/MNAMf29ODH8w"
    "0Ax/b1gMfzDQDH9vYgx/MNAMf29sDH8w0Ax/b3YMfzDQDH9vgAx/MNAMf2+KDH8w0Ax/b5QMfzDQDH9vngx/MNAMf2+oDH8w0Ax/"
    "b7IMfzDQDH9vvAx/MNAMf2/GDH8w0Ax/b9AMfzDQDH9v2gx/MNAMf2/kDH8w0Ax/b+4MfzDQDH9v+Ax/MNAMf3ACDH8w0Ax/cAwM"
    "fzDQDH9wFgx/MNAMf3AgDH8w0Ax/cCoMfzDQDH9wNAx/MNBMf3AqDH8w0Ex/cCAMfzDQTH9wFgx/MNBMf3AMDH8w0Ex/cAIMfzDQ"
    "TH9v+Ax/MNBMf2/uDH8w0Ex/b+QMfzDQTH9v2gx/MNBMf2/QDH8w0Ex/b8YMfzDQTH9vvAx/MNBMf2+yDH8w0Ex/b6gMfzDQTH9v"
    "ngx/MNBMf2+UDH8w0Ex/b4oMfzDQTH9vgAx/MNBMf292DH8w0Ex/b2wMfzDQTH9vYgx/MNBMf29YDH8w0Ex/b04MfzDQTH9vRAx/"
    "MNBMf286DH8w0Ex/bzAMfzDQTH9vJgx/MNBMf28cDH8w0Ex/bxIMfzDQTH9vCAx/MNBMf27+DH8w0AABK70Af39y0Ax/MNBMf3La"
    "DH8w0Ex/cuQMfzDQTH9y7gx/MNBMf3L4DH8w0Ex/cwIMfzDQTH9zDAx/MNBMf3MWDH8w0Ex/cyAMfzDQTH9zKgx/MNBMf3M0DH8w"
    "0Ex/cz4MfzDQTH9zSAx/MNBMf3NSDH8w0Ex/c1wMfzDQTH9zZgx/MNAAASxFAH9/ctAMfzDQDH9y2gx/MNAMf3LkDH8w0Ax/cu4M"
    "fzDQDH9y+Ax/MNAMf3MCDH8w0Ax/cwwMfzDQDH9zFgx/MNAMf3MgDH8w0Ax/cyoMfzDQDH9zNAx/MNAMf3M+DH8w0Ax/c0gMfzDQ"
    "DH9zUgx/MNAMf3NcDH8w0Ax/c2YMfzDQAAEszQDHf3NwDH8w0Ex/c3oMfzDQTH9zhAx/MNBMf3OODH8w0Ex/c5gMfzDQTH9zogx/"
    "MNBMf3OsDH8w0Ex/c7YMfzDQTH9zwAx/MNBMf3PKDH8w0Ex/c9QMfzDQTH9z3gx/MNBMf3PoDH8w0Ex/c/IMfzDQTH9z/Ax/MNBM"
    "f3QGDH8w0Ex/dBAMfzDQTH90Ggx/MNBMf3QkDH8w0Ex/dC4MfzDQTH90OAx/MNBMf3RCDH8w0Ex/dEwMfzDQTH90Vgx/MNBMf3Rg"
    "DH8w0AABLZ0Ax39zcAx/MNAMf3N6DH8w0Ax/c4QMfzDQDH9zjgx/MNAMf3OYDH8w0Ax/c6IMfzDQDH9zrAx/MNAMf3O2DH8w0Ax/"
    "c8AMfzDQDH9zygx/MNAMf3PUDH8w0Ax/c94MfzDQDH9z6Ax/MNAMf3PyDH8w0Ax/c/wMfzDQDH90Bgx/MNAMf3QQDH8w0Ax/dBoM"
    "fzDQDH90JAx/MNAMf3QuDH8w0Ax/dDgMfzDQDH90Qgx/MNAMf3RMDH8w0Ax/dFYMfzDQDH90YAx/MNAAAS5tAH9/M1wMfzDQDH8z"
    "fgx/MNAMfzOgDH8w0Ax/M8IMfzDQDH8z5Ax/MNAMfzQGDH8w0Ax/NCgMfzDQDH80Sgx/MNAMfzRsDH8w0Ax/NI4MfzDQDH80sAx/"
    "MNAMfzTSDH8w0Ax/NPQMfzDQDH81Fgx/MNAMfzU4DH8w0Ax/NVoMfzDQAAEu9QAHfzV8DH8w0AABMyEAb37qoAx+6rAMfutwDH7s"
    "AAx+7VAMfu6wDH7vwAx+8AAMfvBADH7wcAx+8KAMf4rkDH7wIAx+8OAMfuagDH+K5Ax+8aAMfvJgDH7zIAx+72AMfu+QDH7t4Ax+"
    "6vAMfuyQDH7tIAx+6zAMfuuwDH7u8AABOcEAG3718Ax/OPQMfzJEDH8IQAx+/mAMfvxQDH78UAABQjEDTwvgAAAL4AGQCmFDAQcI"
    "GtAEOAyQBQEHCRrQAwALOQwAzADIDH1wAAxLfJxgkigCYYNxRGKTckRgISEBkBUBnJAUCBTRC9IM4wJgEiICUBcSBlAYEgeQBjEM"
    "kAVDEI/0MgwACwAJAkwCuACoALAACQx+CQAMUQsoDH+FUFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CMGQxQjRkNUI4ZDlCPGQ9Q"
    "ihkJYYNxQGKTckBgEiIChRJyBCIBkBIBjHEAYR5BEYkB0QphEJALCRSQCgGNkAkJFZAIAYyQBwkUAAsACQDEAMAAmgCSALAAqAAJ"
    "DFFcGNEGYBLSBhIDYyNzXBMDcVBgEHJMIgBzTAALIwAMS3m0DH+CwNESoAEACdESL4Yvli+mTyJqQy8Wv2wACb98AAm/3gAJ0AlA"
    "CwAJYfZBC2Sjv5oACbBSAAlPJmr2afYAC2j2ALAMfgkADH8IQAx+ChgMfwhADH7+YNABQCsACQAJDH718C+GL5Yvpi+2TyLQE0AL"
    "5FUgCIkZ0RTgVCEB0RRgEdEUIQHQEEALAAm/qAAJ0BFACwAJIAiJCLAfAAnRCOAAIQLRByECoAHgAeAATyZr9mr2afYAC2j2AAkM"
    "BsBADFEJDAx/jjAMfvXwDH+CsAxIUZYMf4KiDH78UC+GL5Yvpi+2TyLRG2oSKqiJI+AAIQLbGWSyvv1ksuBVGQJQghkDUIMZBNAV"
    "QAtkstAUQAtkspAYAY2QFAkWkBUBjZARCRaQEZERCRWQEOEBCBS/G3sEShCL3k8ma/Zq9mn2AAto9gCAAIQAkACSAQAAywCwDH4J"
    "AAx/jjQMf444DAgsAAwILUBPIi9Gv7gACWTy0BNACwAJZPYgCIkZ0RHSEWMWIjFyAtYMYGJwASYCQAgwbCAykA8DBwMa0AszDOUz"
    "4AAjAkUQj/xzBEQQi+jgAU8mAAsACQDMAAkMf440DAghYAxMJOwMf4UCDH1wAJAQBAcBGtAIMQxSEkIIQghQFDIMcUSFJyEBUCER"
    "AVAiAAsRAgDMAAkMfXAA4E40AIsK0Q5gEiAIixPgASECTyKwcWTiTybkTtEHYBQgCIkINACNAmAUr/gACWQD0C1AKwAJAAsACQAJ"
    "DH+O2Ax/jjAAAUYkA3IMCIzALkxOcS1LTDwsSklBAAAvhi+WTyK9/AAJ4AwvBtAOLwbgdC8GVYtWjOcA0ApAC+QAfwxPJmn2AAto"
    "9k8iL0bQBEALAAm/42T2TyYACwAJAAkMfv5gDA2/oAwQLyDQAUArdP4ACQwGwOAvhi+WL6Yvti/GL9Yv5k8iXfhc+WhDaVNqY2tz"
    "bsUv1mSDZZNmo9AkQAtns38EIAiJN9EiYRIvFmDFQBhgDy8GYMVAGGAPLwbQHVXxQAtksy8G0BxV8UALZLNh9jEIQQgvFtAXZdNA"
    "C2SzYfYwHFLyEg7QFFXxQAtksy8G0BBV8UALZLNh9jEMQQgvFtANZdNAC2SzYfYwHFLyEg9/DE4Qi71PJm72bfZs9mv2avZp9mj2"
    "AAvgAQAJDA1D0Axj/PgMBpJQDAaR8NNJoHUACdNJoHIACdNLoG8ACdNIoGwACdNHoGkACdMvoGYACS9GL1YvZi92TyLQD0AL5AhP"
    "Jmf2ZvZl9mT2IAiLAQALAAlPIlDzLwZQ8y8GUPMvBi92Z2NmU2VD0ARAC+QIfxBPJgALAAkACQwNn+AMDUyQL4Yvli+mL7Yvxi/W"
    "TyJoQ2lTamNrc1z3bcVmxTasZm9kg2WTZ7PQEUALAAlNEIv0TyZt9mz2a/Zq9mn2aPYAC+ABL4Yvli9GTyLQCUALAAlU8b0LAAng"
    "ACgCKQJPJmT2afYAC2j2AAkMDTNADA1KwAwIVODTFaABAAnTENAIMFzRCDAWiQrRCGESYGMwGNEHMBzRBzAWiQFDKwAJAAvgAP+A"
    "AAAAwAAADFPt4P/4AAAA4AAADA0qQAwNK0AMDUTwDA00sAwNPlAMf49ADA1D0E8iL4Yvli+mL7bQKtQrQAsACdEr4AEhAtAqQAvk"
    "ANAqQAvkLiAIiT3QKEAL5AQgCIk42yfZJ+oEZLbheAQXCBrQJzgMYJYoAuAuGAFglhgCYJYYA9AjQAsACdAdYAJhg3FkIQJglhgL"
    "GA1glhgMGA5glhgPYYNxQOAHIQBxCBgZ4AAhAhEB4H9xECEAcQZgliEBShCL0NEI4AEhANAO1A9ACwAJa/Zq9mn2aPZPJgAL4AEA"
    "CQwIb9AMUVw4QAAAAAxRCQwMBf7YDAbCIAwIDjAMTCTsDH+SNAx+CgAAADW3DFK2SAwIDDDAAAAAAAAAAQAAAAEA8AAAAKAAAUmf"
    "AAlAwAAAAAAAAAEAAUm2AA7//wAAAADAAAAAAAAAAwABSdAACQIHAAAAAAAAwAABSfQBtE8iL4Yvli+makPheAQXCBrQXDgMUIKI"
    "AYtSUIOIAYtP0BJACwAJUI0YC9FXYBJAKUAYQBhRjjAcGAxhg3F0YBBig3JIiACJE4gBiR+IAokYiAOJHmAicPAiAhIBIAiLJtEB"
    "IQCgKQAJDFFcOAx+CgRgInAQIgISAZOAMDCJFKAWAAmEEcgBiQ+gEQAJ4wGgAQAJ4wKEE3ABgBOIHosH4ACAE4QRIDuAEWAQcAEh"
    "AGr2afZo9k8mAAsACeAAr/coAtAyQAtko0ARi/fheAAXCRrQLDkMUJsYC1CcGAxhg3FIYpNySGAiIQJQIREBcSxyLWODcz5QgiAI"
    "iTaIAYsbYBAgCIsIYCDIAYnRkDhjg3M8IwGvyQAJYDBgDOUQMFaLBHDwIwCAMa/CAAlgIOX+IFkiAK/CAAlgECAIiwRgIMgCiRCv"
    "sQAJiAGLDGAwcBAjAGAMlRUwUosFYCDl/SBZIgCvogAJr6MACVCDcAPhDyAZGAPQB0ALZKOvmQAJAQACBADAAAkMUrZIDFPt4AwI"
    "DVAMCAzgZFNlY+ZKZ/JQ8U8iLwbQA0ALAAl/BE8mAAsACQwNCqAAAUuwAGIGZAZlBmYGZwZoBmkGagZrBmwGbQZuBm8GcAZxBnIG"
    "cwZ0BnUGdgZ3BngGeQZ6BnsGfAZ9Bn4WZxZoFmkWahZrFmwWbRZuDmQOcQ5yDnMOdA51DnYOdw54DnkOeg57DnwOfQABTCAABAx/"
    "lSAAAUwwAAQMf5WgAAFMUAAEDH+VsAABTHAAmAx/lbgMfzDQDH+Vygx/MNAMf5XcDH8w0Ax/le4MfzDQDH+WAAx/MNAMf5YSDH8w"
    "0Ax/liQMfzDQDH+WNgx/MNAMf5ZIDH8w0Ax/lloMfzDQDH+WbAx/MNAMf5Z+DH8w0Ax/lpAMfzDQDH+Wogx/MNAMf5a0DH8w0Ax/"
    "lsYMfzDQDH+W2Ax/MNAMf5biDH8w0Ax/luwMfzDQAAFOKQABBAABTjMAAQQAAU49AAEDAAFOSAAKBmAGYQZiBn8HIgABT0QABIx+"
    "dcAAAVB9ABd9cAAMfzCQBAAAAAx+zPwACAAADAaTcAABUV0AB31wAAwGk3AAAVUVAAMcMygAAVVFAAN/IugAAVV9AAN/IugAAVX1"
    "AA99cAAMfzCQBAAAAAx+zPwAAVZpAAN+zTAAAVbJAAN+zTAAAVdRAAN+zTAAAVfdAAN+zTAAAVhhAAN+zTAAAVi5AAt9cAAMfy3S"
    "jH51wAABWREAB382EAx9cAAAAVmxAAt9cAAMfyggDH8twgABWe0AA31wAAABWikAA31wAAABWnUAA31wAAABWxEAA31wAAABW7EA"
    "A31wAAABXMEAA31wAAABXT0ADw3O/gx/JwAMfXAADH82EAABXZEAA31wAAABXeEAB382EAx9cAAAAV4dAAd/NhAMfXAAAAFeYQAH"
    "fXAADH82EAABXp0AB382EAx9cAAAAV7xAAt/NhAMfXAADH8uPAABX3UAE31wAAx/NhAMfy3wDGQPQIx+daAAAWAFABN9cAAMfzYQ"
    "DH82AIx+daAMfy3wAAFgPQAHfzYQjH85KAABYMEAD31wAAx/NhAMfy3wjH51oAABYZ0AD31wAAx/NhAMfy3wjH51oAABYeUAB382"
    "EAx9cAAAAWJRAAt/NhAMfXAAjH5v8AABYokAA31wAAABYrkAA31wAAABYvEAB31wAAx/NhAAAWMdAAN9cAAAAWM1AANT7hUAAWNl"
    "AAN9cAAAAWOVAAN9cAAAAWPRAAt/NhAMfXBYDFFcOAABZIkAF382EIx+dcAMfXAAjH52IIx+dfAMDX/AAAFlSQAXfzYQjH51wAx9"
    "cACMfnYgjH518AwNgsAAAWYJABd/NhCMfnXADH1wAIx+diCMfnXwDA2CkAABZskAF382EIx+dcAMfXAAjH52IIx+dfAMDYKQAAFn"
    "SAAIjH5v8Ax9cAAAAWg5ABd9cAAMBpNwjH51oAABAACMfsxEjH5xcAABaKEAB31wAAwOEyAAAWjlAAN9cAAAAWklAAN9cAAAAWs0"
    "AFSMfnJADH7mjIx+d6AMfufADH7PvAx+8SCMfnbgDH70lAx/E2QMfxP0DH8UhAx+2EQMfvZUDH725Ax+z9AMfyGwjH50QIx+d0AM"
    "ftm0DH8iUAx+6NAAAW5oAICMfnbgDH7qgAx+6NAMftp8jH5yQAx+60gMftrMDH7t1AAZAAAMfu3AAAEAAAx+2tUMfuz4DH73LAx+"
    "z/QMfvjwjH54MAx++EwMftr9DH75eAx++ggMftAIDH79aAx+3IWMfnRADH7/AIx+d0AMftyeDH7/oAx/ACgMftC8DH8D0AABcY0A"
    "M38EWAx/AUgMfwTgDH8CaAx+0vyMfnbgDH7czgx/BwAMfwOIjH50QAx/BygAFQAADH8KfAABccgABIx+diAAAXHcAGCMfnXwjH54"
    "sAx/CHQMft0fjH5yQAx/DyAMftMwDH8SBAx/EowMfxBADH8TFAx+3ZgMfxFgDH7WcAx/FaSMfndADH7dnQx/FkQMfxbMDH7YWAx/"
    "GLgMfxlADH7duwx/F2wAAXOhADN/G0iMfndADH7dzwx/G5iMfnJADH8b4Ix+duAMfx9ADH7YbAx+3g4MfyDYDH8haAx+2IAAAXWB"
    "AD9/LeCMfzYkjH84lAx/MDIMfXAA4LCBBIx+efABgAAAjH55QIx/OPwABAAADH7hMMAAAQCMfzqUDFPuFAxT7hUAAXYFAAN9cAAA"
    "AXewACyMfn4gjH88rAx+5NgMfgocDA2CwAx9cAAMDX/AjH57UIx/PB4MDYKQjH88HgABePAAIIx/OJQMfuUUDH8wMgx9cADAAAEA"
    "jH558Ix/OPyMfzkoAAF6fQAffXAADH7lRIx/OJQMfzAywAABAIx+efCMfzj8jH85KAABe8gAJIx/OJQMfuWkDH8wMgx9cADAAAAA"
    "jH558Ix/OPwMfXBgjH85KAABfC0AA31wAAABfYEAG31wAIx+diCMfnXwDH4KEIx/NiDf////DH4KDAABf2UAH31wAIx+b/AMfuWw"
    "jH6HsAAA//+MfoggjH6JgAx+CggAAX/UAAiMfzYgDH1wAAABgVUAF31wAIx+b/AMfuW0AAE//4x+iYAMfgoUAAGBxQAPU+4VDFPu"
    "FIx/NiSMfzYgAAGDiQAbfXAAjH52IIx+dfAAA///jH6HsAAA//+MfoggAAGD8AAIjH6JwAx9cAAAAYQ5AAN9cAAAAYW1ADN9cACM"
    "fn2gjH6JgIx/NiCMfnXAjH52IIx+b/CMfnXwDH7lvP/6AAAMDYFgjH85KIx+nMAAAYcwAAiMfntQDH1wAAABh0AACIx+iYCMfnqQ"
    "AAGIdQAPfXAAjH6JIIx+mLCMfpaQAAGKBAAIjH57UAx9cAAAAYoUAAyMfomAjH56kIx/OSgAAYrIAAiMfntQDH1wAAABit0AC37m"
    "PAx+5kyMfnrAAAGMtAAIjH578Ax9cAAAAYzIACiMfnZQjH5wIIx+epCMfokgDH7lxIx+diCMfnXwAAkAAAx+zYiMfztuAAGOnAAM"
    "jH6JgIx+e1AMfXAAAAGOsAAIjH56kIx/OSgAAZB4AAiMfntQDH1wAAABkIgAJIx+dlCMfnAgjH6JIIx+diAAFAAAjH518AADAACM"
    "fztojH6JgAABkewAEIx+iYCMfnrADH1wAIx+e1AAAZIEAASMfnqQAAGSEAAEjH85KAABk9wACIx+e1AMfXAAAAGT7AAMjH56kIx+"
    "iSCMfnYgAAGUAAAMjH518AADAAAMDSpAAAGVcAAIjH57UAx9cAAAAZWIAASMfnqQAAGXKQAbfXAAjH85KIx+b/CMfokgjH6Z4L//"
    "//+MfomAAAGXUAAEjH58kAABmGgAFIx+iYAMfXAAjH58kIx+orCMfntQAAGZzAAgjH52UIx+cCCMfnsAjH6JIAx9cAAMfuXAjH52"
    "IIx+dfAAAZn5AAcKU4CMfomAAAGbaAAIjH57UAx9cAAAAZt4AAyMfnqQjH85KIx+iYAAAZ08AAiMfntQDH1wAAABneQABIx+epAA"
    "AZ9ZABd9cACMfokgjH6bcAABgACMfomAjH57UAABoSAACIx+e1AMfXAAAAGinAAIjH57UAx9cAAAAaKsAByMfomAjH56wIx/OSiM"
    "fm/wDH7mXP/6AAAMDYFgAAGjrAAIjH57UAx9cAAAAaO8AASMfnsAAAGlXQAbfXAAjH52UIx+cCCMfokgDA1ggIx+iYCMfnrAAAGn"
    "KAAIjH57UAx9cAAAAac4ABCMfomAjH56kIx+fJAMfuYMAAGo1AAEjH51oAABqOEAB31wAIx+fJAAAapEAAyMfnyQDH1wAIx+daAA"
    "AapZAANT7eAAAapwAAiMfnYgjH518AABqzwAGIx+e1AMfXAAjH52IIx+dfAABAAAjH56kAABt+kAB37YpAx+zWQAAbgJAAd+2MQM"
    "fs90AAG4KQAHftjkDH7PiAABuG0AE37ZKAx+2QQAAAAATH7ZKAx+2QQAAbjNABN+2YgMftlUAAAAAEx+2YgMftlUAAG9XQADfti4"
    "AAG9bQADftjYAAG9fQADfuqAAAG9jQADfuz4AAG9nQADftj4AAG9rQADfvSUAAG9vQADfvTUAAG9zQADfvUUAAG93QADfvVUAAG9"
    "7QADfvWUAAG9/QADfvXUAAG+DQADfvYUAAG+HQADfufAAAG+LQADfvbkAAG+PQADfvjwAAG+TQADfvl4AAG+XQADfv1oAAG+bQAD"
    "fv3wAAG+fQADfv54AAG+jQADfv+gAAG+nQADfwPQAAG+rQADfwRYAAG+vQADfwTgAAG+zQADfwVoAAG+3QADfwXwAAG+7QADfwZ4"
    "AAG+/QADfwcAAAG/DQADfwh0AAG/HQADfxIEAAG/LQADfxKMAAG/PQADfxMUAAG/TQADfxSEAAG/XQADfxUUAAG/bQADfxTMAAG/"
    "fQADfxVcAAG/jQADfxZEAAG/nQADftk8AAG/rQADftlIAAG/vQADftmcAAG/zQADftmoAAG/3QADfxi4AAG/7QADfxlAAAG//QAD"
    "fxuYAAHADQADfx9AAAHAHQADfx/IAAHALQADfyBQAAHAPQADfyFoAAHATQADfyJQAAHG8QEHfuaMDH7PvAx+5p4Mfs+8DH7msAx+"
    "z7wMfubCDH7PvAx+5tQMfs+8DH7m5gx+z7wMfub4DH7PvAx+5woMfs+8DH7nHAx+z7wMfucuDH7PvAx+50AMfs+8DH7nUgx+z7wM"
    "fudkDH7PvAx+53YMfs+8DH7niAx+z7wMfueaDH7PvAx+56wMfs+8TH7nmgx+z7xMfueIDH7PvEx+53YMfs+8TH7nZAx+z7xMfudS"
    "DH7PvEx+50AMfs+8TH7nLgx+z7xMfuccDH7PvEx+5woMfs+8TH7m+Ax+z7xMfubmDH7PvEx+5tQMfs+8TH7mwgx+z7xMfuawDH7P"
    "vEx+5p4Mfs+8TH7mjAx+z7wAAcmxAL9+6NAMfs0wDH7o4gx+zTAMfuj0DH7NMAx+6QYMfs0wDH7pGAx+zTAMfukqDH7NMAx+6TwM"
    "fs0wDH7pTgx+zTAMfulgDH7NMAx+6XIMfs0wDH7phAx+zTAMfumWDH7NMAx+6agMfs0wDH7pugx+zTAMfunMDH7NMAx+6d4Mfs0w"
    "DH7p8Ax+zTAMfuoCDH7NMAx+6hQMfs0wDH7qJgx+zTAMfuo4DH7NMAx+6koMfs0wDH7qXAx+zTAMfupuDH7NMAABzCkAt37rSAx+"
    "7cAMfutaDH7t5Ax+62wMfu4IDH7rfgx+7iwMfuuQDH7uUAx+66IMfu50DH7rtAx+7pgMfuvGDH7uvAx+69gMfu7gDH7r6gx+7wQM"
    "fuv8DH7vKAx+7A4Mfu9MDH7sIAx+73AMfuwyDH7vlAx+7EQMfu+4DH7sVgx+79wMfuxoDH7wAAx+7HoMfvAkDH7sjAx+8EgMfuye"
    "DH7wbAx+7LAMfvCQDH7swgx+8LQMfuzUDH7w2AAB08UAN37xIAx+zTAMfvEyDH7NMAx+8UQMfs0wDH7xVgx+zTAMfvFoDH7NMAx+"
    "8XoMfs0wDH7xjAx+zTAAAdQFADd+8Z4Mfs0wDH7xsAx+zTAMfvHCDH7NMAx+8dQMfs0wDH7x5gx+zTAMfvH4DH7NMAx+8goMfs0w"
    "AAHURQA3fvIcDH7NMAx+8i4Mfs0wDH7yQAx+zTAMfvJSDH7NMAx+8mQMfs0wDH7ydgx+zTAMfvKIDH7NMAAB1IUAN37ymgx+zTAM"
    "fvKsDH7NMAx+8r4Mfs0wDH7y0Ax+zTAMfvLiDH7NMAx+8vQMfs0wDH7zBgx+zTAAAdTFADd+8xgMfs0wDH7zKgx+zTAMfvM8DH7N"
    "MAx+804Mfs0wDH7zYAx+zTAMfvNyDH7NMAx+84QMfs0wAAHVBQA3fvOWDH7NMAx+86gMfs0wDH7zugx+zTAMfvPMDH7NMAx+894M"
    "fs0wDH7z8Ax+zTAMfvQCDH7NMAAB1UUAN370FAx+zTAMfvQmDH7NMAx+9DgMfs0wDH70Sgx+zTAMfvRcDH7NMAx+9G4Mfs0wDH70"
    "gAx+zTAAAdYVAD9+9lQMfs/QDH72Zgx+z9AMfvZ4DH7P0Ax+9ooMfs/QDH72nAx+z9AMfvauDH7P0Ax+9sAMfs/QDH720gx+z9AA"
    "AdghAH9+9ywMfs/0DH73Pgx+z/QMfvdQDH7P9Ax+92IMfs/0DH73dAx+z/QMfveGDH7P9Ax+95gMfs/0DH73qgx+z/QMfve8DH7P"
    "9Ax+984Mfs/0DH734Ax+z/QMfvfyDH7P9Ax++AQMfs/0DH74Fgx+z/QMfvgoDH7P9Ax++DoMfs/0AAHYqQCHfvhMDH7P9Ax++F4M"
    "fs/0DH74cAx+z/QMfviCDH7P9Ax++JQMfs/0DH74pgx+z/QMfvi4DH7P9Ax++MoMfs/0DH743Ax+z/RMfvjKDH7P9Ex++LgMfs/0"
    "TH74pgx+z/RMfviUDH7P9Ex++IIMfs/0TH74cAx+z/RMfvheDH7P9Ex++EwMfs/0AAHcmQB/fvoIDH7QCAx++hoMftAIDH76LAx+"
    "0AgMfvo+DH7QCAx++lAMftAIDH76Ygx+0AgMfvp0DH7QCAx++oYMftAIDH76mAx+0AgMfvqqDH7QCAx++rwMftAIDH76zgx+0AgM"
    "fvrgDH7QCAx++vIMftAIDH77BAx+0AgMfvsWDH7QCAAB3SEAf377KAx+0EQMfvs6DH7QRAx++0wMftBEDH77Xgx+0EQMfvtwDH7Q"
    "RAx++4IMftBEDH77lAx+0EQMfvumDH7QRAx++7gMftBEDH77ygx+0EQMfvvcDH7QRAx+++4MftBEDH78AAx+0EQMfvwSDH7QRAx+"
    "/CQMftBEDH78Ngx+0EQAAd2pAH9+/EgMftCADH78Wgx+0IAMfvxsDH7QgAx+/H4MftCADH78kAx+0IAMfvyiDH7QgAx+/LQMftCA"
    "DH78xgx+0IAMfvzYDH7QgAx+/OoMftCADH78/Ax+0IAMfv0ODH7QgAx+/SAMftCADH79Mgx+0IAMfv1EDH7QgAx+/VYMftCAAAHe"
    "0QB/fv8ADH7NMAx+/woMfs0wDH7/FAx+zTAMfv8eDH7NMAx+/ygMfs0wDH7/Mgx+zTAMfv88DH7NMAx+/0YMfs0wDH7/UAx+zTAM"
    "fv9aDH7NMAx+/2QMfs0wDH7/bgx+zTAMfv94DH7NMAx+/4IMfs0wDH7/jAx+zTAMfv+WDH7NMAAB4wEAf38AKAx+0LwMfwA6DH7Q"
    "vAx/AEwMftC8DH8AXgx+0LwMfwBwDH7QvAx/AIIMftC8DH8AlAx+0LwMfwCmDH7QvAx/ALgMftC8DH8Aygx+0LwMfwDcDH7QvAx/"
    "AO4MftC8DH8BAAx+0LwMfwESDH7QvAx/ASQMftC8DH8BNgx+0LwAAeOJAH9/AUgMftC8DH8BWgx+0OAMfwFsDH7RBAx/AX4MftEo"
    "DH8BkAx+0UwMfwGiDH7RcAx/AbQMftGUDH8Bxgx+0bgMfwHYDH7R3Ax/AeoMftIADH8B/Ax+0iQMfwIODH7SSAx/AiAMftJsDH8C"
    "Mgx+0pAMfwJEDH7StAx/AlYMftLYAAHkEQB/fwJoDH7S/Ax/AnoMftL8DH8CjAx+0vwMfwKeDH7S/Ax/ArAMftL8DH8Cwgx+0vwM"
    "fwLUDH7S/Ax/AuYMftL8DH8C+Ax+0vwMfwMKDH7S/Ax/AxwMftL8DH8DLgx+0vwMfwNADH7S/Ax/A1IMftL8DH8DZAx+0vwMfwN2"
    "DH7S/AAB5JkAf38AKAx+0LxMfwA6DH7QvEx/AEwMftC8TH8AXgx+0LxMfwBwDH7QvEx/AIIMftC8TH8AlAx+0LxMfwCmDH7QvEx/"
    "ALgMftC8TH8Aygx+0LxMfwDcDH7QvEx/AO4MftC8TH8BAAx+0LxMfwESDH7QvEx/ASQMftC8TH8BNgx+0LwAAeUhAH9/AUgMftC8"
    "TH8BWgx+0OBMfwFsDH7RBEx/AX4MftEoTH8BkAx+0UxMfwGiDH7RcEx/AbQMftGUTH8Bxgx+0bhMfwHYDH7R3Ex/AeoMftIATH8B"
    "/Ax+0iRMfwIODH7SSEx/AiAMftJsTH8CMgx+0pBMfwJEDH7StEx/AlYMftLYAAHlqQB/fwJoDH7S/Ex/AnoMftL8TH8CjAx+0vxM"
    "fwKeDH7S/Ex/ArAMftL8TH8Cwgx+0vxMfwLUDH7S/Ex/AuYMftL8TH8C+Ax+0vxMfwMKDH7S/Ex/AxwMftL8TH8DLgx+0vxMfwNA"
    "DH7S/Ex/A1IMftL8TH8DZAx+0vxMfwN2DH7S/AAB5jEAH38DiAx+0vwMfwOaDH7S/Ax/A6wMftL8DH8Dvgx+0vwAAeelAf9/BygM"
    "fwp8DH8HMgx/CqAMfwc8DH8KxAx/B0YMfwroDH8HUAx/CwwMfwdaDH8LMAx/B2QMfwtUDH8Hbgx/C3gMfwd4DH8LnAx/B4IMfwvA"
    "DH8HjAx/C+QMfweWDH8MCAx/B6AMfwwsDH8Hqgx/DFAMfwe0DH8MdAx/B74MfwyYDH8HyAx/DLwMfwfSDH8M4Ax/B9wMfw0EDH8H"
    "5gx/DSgMfwfwDH8NTAx/B/oMfw1wDH8IBAx/DZQMfwgODH8NuAx/CBgMfw3cDH8IIgx/DgAMfwgsDH8OJAx/CDYMfw5IDH8IQAx/"
    "DmwMfwhKDH8OkAx/CFQMfw60DH8IXgx/DtgMfwhoDH8O/Ex/CF4Mfw7YTH8IVAx/DrRMfwhKDH8OkEx/CEAMfw5sTH8INgx/DkhM"
    "fwgsDH8OJEx/CCIMfw4ATH8IGAx/DdxMfwgODH8NuEx/CAQMfw2UTH8H+gx/DXBMfwfwDH8NTEx/B+YMfw0oTH8H3Ax/DQRMfwfS"
    "DH8M4Ex/B8gMfwy8TH8Hvgx/DJhMfwe0DH8MdEx/B6oMfwxQTH8HoAx/DCxMfweWDH8MCEx/B4wMfwvkTH8Hggx/C8BMfwd4DH8L"
    "nEx/B24Mfwt4TH8HZAx/C1RMfwdaDH8LMEx/B1AMfwsMTH8HRgx/CuhMfwc8DH8KxEx/BzIMfwqgAAHxNQB/fw8gDH7TMAx/DzIM"
    "ftMwDH8PRAx+0zAMfw9WDH7TMAx/D2gMftMwDH8Pegx+0zAMfw+MDH7TMAx/D54MftMwDH8PsAx+0zAMfw/CDH7TMAx/D9QMftMw"
    "DH8P5gx+0zAMfw/4DH7TMAx/EAoMftMwDH8QHAx+0zAMfxAuDH7TMAAB8b0Af38QQAx+0zAMfxBSDH7TZAx/EGQMftOYDH8Qdgx+"
    "08wMfxCIDH7UAAx/EJoMftQ0DH8QrAx+1GgMfxC+DH7UnAx/ENAMftTQDH8Q4gx+1QQMfxD0DH7VOAx/EQYMftVsDH8RGAx+1aAM"
    "fxEqDH7V1Ax/ETwMftYIDH8RTgx+1jwAAfJFAEd/EWAMftZwDH8Rcgx+1qQMfxGEDH7W2Ax/EZYMftcMDH8RqAx+10AMfxG6DH7X"
    "dAx/EcwMfteoDH8R3gx+19wMfxHwDH7YEAAB87UAP38TZAx+2EQMfxN2DH7YRAx/E4gMfthEDH8Tmgx+2EQMfxOsDH7YRAx/E74M"
    "fthEDH8T0Ax+2EQMfxPiDH7YRAAB8/0AP38T9Ax+2EQMfxQGDH7YRAx/FBgMfthEDH8UKgx+2EQMfxQ8DH7YRAx/FE4MfthEDH8U"
    "YAx+2EQMfxRyDH7YRAAB9EUAP38TZAx+2ERMfxN2DH7YREx/E4gMfthETH8Tmgx+2ERMfxOsDH7YREx/E74MfthETH8T0Ax+2ERM"
    "fxPiDH7YRAAB9I0AP38T9Ax+2ERMfxQGDH7YREx/FBgMfthETH8UKgx+2ERMfxQ8DH7YREx/FE4MfthETH8UYAx+2ERMfxRyDH7Y"
    "RAAB9XUAf38VpAx+zTAMfxWuDH7NMAx/FbgMfs0wDH8Vwgx+zTAMfxXMDH7NMAx/FdYMfs0wDH8V4Ax+zTAMfxXqDH7NMAx/FfQM"
    "fs0wDH8V/gx+zTAMfxYIDH7NMAx/FhIMfs0wDH8WHAx+zTAMfxYmDH7NMAx/FjAMfs0wDH8WOgx+zTAAAffpAH9/FswMfthYDH8W"
    "1gx+2FgMfxbgDH7YWAx/FuoMfthYDH8W9Ax+2FgMfxb+DH7YWAx/FwgMfthYDH8XEgx+2FgMfxccDH7YWAx/FyYMfthYDH8XMAx+"
    "2FgMfxc6DH7YWAx/F0QMfthYDH8XTgx+2FgMfxdYDH7YWAx/F2IMfthYAAH4cQH/fxdsDH7YWAx/F3YMfthYDH8XgAx+2FgMfxeK"
    "DH7YWAx/F5QMfthYDH8Xngx+2FgMfxeoDH7YWAx/F7IMfthYDH8XvAx+2FgMfxfGDH7YWAx/F9AMfthYDH8X2gx+2FgMfxfkDH7Y"
    "WAx/F+4MfthYDH8X+Ax+2FgMfxgCDH7YWAx/GAwMfthYDH8YFgx+2FgMfxggDH7YWAx/GCoMfthYDH8YNAx+2FgMfxg+DH7YWAx/"
    "GEgMfthYDH8YUgx+2FgMfxhcDH7YWAx/GGYMfthYDH8YcAx+2FgMfxh6DH7YWAx/GIQMfthYDH8Yjgx+2FgMfxiYDH7YWAx/GKIM"
    "fthYDH8YrAx+2FhMfxiiDH7YWEx/GJgMfthYTH8Yjgx+2FhMfxiEDH7YWEx/GHoMfthYTH8YcAx+2FhMfxhmDH7YWEx/GFwMfthY"
    "TH8YUgx+2FhMfxhIDH7YWEx/GD4MfthYTH8YNAx+2FhMfxgqDH7YWEx/GCAMfthYTH8YFgx+2FhMfxgMDH7YWEx/GAIMfthYTH8X"
    "+Ax+2FhMfxfuDH7YWEx/F+QMfthYTH8X2gx+2FhMfxfQDH7YWEx/F8YMfthYTH8XvAx+2FhMfxeyDH7YWEx/F6gMfthYTH8Xngx+"
    "2FhMfxeUDH7YWEx/F4oMfthYTH8XgAx+2FhMfxd2DH7YWAAB+skAP38bSAx+zTAMfxtSDH7NMAx/G1wMfs0wDH8bZgx+zTAMfxtw"
    "DH7NMAx/G3oMfs0wDH8bhAx+zTAMfxuODH7NMAAB/nEAf38b4Ax+2GwMfxvyDH7YbAx/HAQMfthsDH8cFgx+2GwMfxwoDH7YbAx/"
    "HDoMfthsDH8cTAx+2GwMfxxeDH7YbAx/HHAMfthsDH8cggx+2GwMfxyUDH7YbAx/HKYMfthsDH8cuAx+2GwMfxzKDH7YbAx/HNwM"
    "fthsDH8c7gx+2GwAAf75AH9/HQAMfthsDH8dEgx+2GwMfx0kDH7YbAx/HTYMfthsDH8dSAx+2GwMfx1aDH7YbAx/HWwMfthsDH8d"
    "fgx+2GwMfx2QDH7YbAx/HaIMfthsDH8dtAx+2GwMfx3GDH7YbAx/HdgMfthsDH8d6gx+2GwMfx38DH7YbAx/Hg4MfthsAAH/gQB/"
    "fx4gDH7YbAx/HjIMfthsDH8eRAx+2GwMfx5WDH7YbAx/HmgMfthsDH8eegx+2GwMfx6MDH7YbAx/Hp4MfthsDH8esAx+2GwMfx7C"
    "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"
    "AACMfhoAAAJ77AAYjH4gkAx9cACMfi6AjH4hIIx+IGAMfXA+AAJ8PAAEjH5usAACgfEAf37VUAx+c5gMftVaDH5zmAx+1WQMfnOY"
    "DH7Vbgx+c5gMftV4DH5zmAx+1YIMfnOYDH7VjAx+c5gMftWWDH5zmEx+1ZYMfnOYTH7VjAx+c5hMftWCDH5zmEx+1XgMfnOYTH7V"
    "bgx+c5hMftVkDH5zmEx+1VoMfnOYTH7VUAx+c5gAAoeZAAN+hKAAAoepAAN+hVAAAoe5AAN+hvgAAofJAAN+idwAAofZAAN+iCwA"
    "AofpAAN+jmwAAof5AAN+ltwAAogJAAN+nXAAAogZAAN+s8AAAogpAAN+t8gAAog5AAN+u9AAAohJAAN+v9gAAohZAAN+x0AAAohp"
    "AAN+yMgAAoh5AAN+ymQAAoiJAAN+ynQAAoiZAAN+yoQAAoipAAN+ypQAAoi5AAN+kEAAAojJAAN+irQAAojZAAN+i5wAAojpAAN+"
    "jMQAAoj5AAN+yrgAAokJAAN+ysgAAokZAAN+ytgAAokpAAN+yugAAok5AAN+zWQAAolJAAN+zZQAAolZAAN+zcQAAolpAAN+zuQA"
    "Aol5AAN+0AQAAomJAAN+ziQAAomZAAN+z0QAAompAAN+0EwAAom5AAN+zoQAAonJAAN+z6QAAonZAAN+0JQAAonpAAN+1zgAAon5"
    "AAN+14AAAooJAAN+1aAAAooZAAN+18gAAoopAAN+1igAAoo5AAN+2dAAAopJAAN+1rAAAopZAAN+c7AAAoppAAN+3CAAAop5AAN+"
    "3KgAApLhAAd+hIwMfnM8AAKTkQB/foSwDH5wQAx+hLoMfnBADH6ExAx+cEAMfoTODH5wQAx+hNgMfnBADH6E4gx+cEAMfoTsDH5w"
    "QAx+hPYMfnBADH6FAAx+cEAMfoUKDH5wQAx+hRQMfnBADH6FHgx+cEAMfoUoDH5wQAx+hTIMfnBADH6FPAx+cEAMfoVGDH5wQAAC"
    "lTkAf36F2Ax+c2AMfoXqDH5zYAx+hfwMfnNgDH6GDgx+c2AMfoYgDH5zYAx+hjIMfnNgDH6GRAx+c2AMfoZWDH5zYAx+hmgMfnNg"
    "DH6Gegx+c2AMfoaMDH5zYAx+hp4MfnNgDH6GsAx+c2AMfobCDH5zYAx+htQMfnNgDH6G5gx+c2AAApZtAQd+h4AMfnOEDH6Higx+"
    "c4QMfoeUDH5zhAx+h54MfnOEDH6HqAx+c4QMfoeyDH5zhAx+h7wMfnOEDH6Hxgx+c4QMfofQDH5zhAx+h9oMfnOEDH6H5Ax+c4QM"
    "fofuDH5zhAx+h/gMfnOEDH6IAgx+c4QMfogMDH5zhAx+iBYMfnOEDH6IIAx+c4RMfogWDH5zhEx+iAwMfnOETH6IAgx+c4RMfof4"
    "DH5zhEx+h+4MfnOETH6H5Ax+c4RMfofaDH5zhEx+h9AMfnOETH6Hxgx+c4RMfoe8DH5zhEx+h7IMfnOETH6HqAx+c4RMfoeeDH5z"
    "hEx+h5QMfnOETH6Higx+c4RMfoeADH5zhAACmB0Af36JPAx+cEAMfolGDH5wQAx+iVAMfnBADH6JWgx+cEAMfolkDH5wQAx+iW4M"
    "fnBADH6JeAx+cEAMfomCDH5wQAx+iYwMfnBADH6Jlgx+cEAMfomgDH5wQAx+iaoMfnBADH6JtAx+cEAMfom+DH5wQAx+icgMfnBA"
    "DH6J0gx+cEAAApj1AD9+imQMfnBADH6Kbgx+cEAMfop4DH5wQAx+ioIMfnBADH6KjAx+cEAMfoqWDH5wQAx+iqAMfnBADH6Kqgx+"
    "cEAAApndAH9+ivwMfnBADH6LBgx+cEAMfosQDH5wQAx+ixoMfnBADH6LJAx+cEAMfosuDH5wQAx+izgMfnBADH6LQgx+cEAMfotM"
    "DH5wQAx+i1YMfnBADH6LYAx+cEAMfotqDH5wQAx+i3QMfnBADH6Lfgx+cEAMfouIDH5wQAx+i5IMfnBAAAKbBQB/fowkDH5wQAx+"
    "jC4MfnBADH6MOAx+cEAMfoxCDH5wQAx+jEwMfnBADH6MVgx+cEAMfoxgDH5wQAx+jGoMfnBADH6MdAx+cEAMfox+DH5wQAx+jIgM"
    "fnBADH6Mkgx+cEAMfoycDH5wQAx+jKYMfnBADH6MsAx+cEAMfoy6DH5wQAACnK0Af36NTAx+cEAMfo1eDH5wQAx+jXAMfnBADH6N"
    "ggx+cEAMfo2UDH5wQAx+jaYMfnBADH6NuAx+cEAMfo3KDH5wQAx+jdwMfnBADH6N7gx+cEAMfo4ADH5wQAx+jhIMfnBADH6OJAx+"
    "cEAMfo42DH5wQAx+jkgMfnBADH6OWgx+cEAAAp6BAf9+jvQMfu94DH6O/gx+75wMfo8IDH7vwAx+jxIMfu/kDH6PHAx+8AgMfo8m"
    "DH7wLAx+jzAMfvBQDH6POgx+8HQMfo9EDH7wmAx+j04MfvC8DH6PWAx+8OAMfo9iDH7xBAx+j2wMfvEoDH6Pdgx+8UwMfo+ADH7x"
    "cAx+j4oMfvGUDH6PlAx+8bgMfo+eDH7x3Ax+j6gMfvIADH6Psgx+8iQMfo+8DH7ySAx+j8YMfvJsDH6P0Ax+8pAMfo/aDH7ytAx+"
    "j+QMfvLYDH6P7gx+8vwMfo/4DH7zIAx+kAIMfvNEDH6QDAx+82gMfpAWDH7zjAx+kCAMfvOwDH6QKgx+89QMfpA0DH7z+Ex+kCoM"
    "fvPUTH6QIAx+87BMfpAWDH7zjEx+kAwMfvNoTH6QAgx+80RMfo/4DH7zIEx+j+4MfvL8TH6P5Ax+8thMfo/aDH7ytEx+j9AMfvKQ"
    "TH6Pxgx+8mxMfo+8DH7ySEx+j7IMfvIkTH6PqAx+8gBMfo+eDH7x3Ex+j5QMfvG4TH6Pigx+8ZRMfo+ADH7xcEx+j3YMfvFMTH6P"
    "bAx+8ShMfo9iDH7xBEx+j1gMfvDgTH6PTgx+8LxMfo9EDH7wmEx+jzoMfvB0TH6PMAx+8FBMfo8mDH7wLEx+jxwMfvAITH6PEgx+"
    "7+RMfo8IDH7vwEx+jv4Mfu+cAAKlHQP/fpJIDH5wQAx+kloMfnBADH6SbAx+cEAMfpJ+DH5wQAx+kpAMfnBADH6Sogx+cEAMfpK0"
    "DH5wQAx+ksYMfnBADH6S2Ax+cEAMfpLqDH5wQAx+kvwMfnBADH6TDgx+cEAMfpMgDH5wQAx+kzIMfnBADH6TRAx+cEAMfpNWDH5w"
    "QAx+k2gMfnBADH6Tegx+cEAMfpOMDH5wQAx+k54MfnBADH6TsAx+cEAMfpPCDH5wQAx+k9QMfnBADH6T5gx+cEAMfpP4DH5wQAx+"
    "lAoMfnBADH6UHAx+cEAMfpQuDH5wQAx+lEAMfnBADH6UUgx+cEAMfpRkDH5wQAx+lHYMfnBADH6UiAx+cEAMfpSaDH5wQAx+lKwM"
    "fnBADH6Uvgx+cEAMfpTQDH5wQAx+lOIMfnBADH6U9Ax+cEAMfpUGDH5wQAx+lRgMfnBADH6VKgx+cEAMfpU8DH5wQAx+lU4MfnBA"
    "DH6VYAx+cEAMfpVyDH5wQAx+lYQMfnBADH6Vlgx+cEAMfpWoDH5wQAx+lboMfnBADH6VzAx+cEAMfpXeDH5wQAx+lfAMfnBADH6W"
    "Agx+cEAMfpYUDH5wQAx+liYMfnBADH6WOAx+cEAMfpZKDH5wQAx+llwMfnBADH6Wbgx+cEAMfpaADH5wQAx+lpIMfnBADH6WpAx+"
    "cEAMfpa2DH5wQAx+lsgMfnBATH6Wtgx+cEBMfpakDH5wQEx+lpIMfnBATH6WgAx+cEBMfpZuDH5wQEx+llwMfnBATH6WSgx+cEBM"
    "fpY4DH5wQEx+liYMfnBATH6WFAx+cEBMfpYCDH5wQEx+lfAMfnBATH6V3gx+cEBMfpXMDH5wQEx+lboMfnBATH6VqAx+cEBMfpWW"
    "DH5wQEx+lYQMfnBATH6Vcgx+cEBMfpVgDH5wQEx+lU4MfnBATH6VPAx+cEBMfpUqDH5wQEx+lRgMfnBATH6VBgx+cEBMfpT0DH5w"
    "QEx+lOIMfnBATH6U0Ax+cEBMfpS+DH5wQEx+lKwMfnBATH6Umgx+cEBMfpSIDH5wQEx+lHYMfnBATH6UZAx+cEBMfpRSDH5wQEx+"
    "lEAMfnBATH6ULgx+cEBMfpQcDH5wQEx+lAoMfnBATH6T+Ax+cEBMfpPmDH5wQEx+k9QMfnBATH6Twgx+cEBMfpOwDH5wQEx+k54M"
    "fnBATH6TjAx+cEBMfpN6DH5wQEx+k2gMfnBATH6TVgx+cEBMfpNEDH5wQEx+kzIMfnBATH6TIAx+cEBMfpMODH5wQEx+kvwMfnBA"
    "TH6S6gx+cEBMfpLYDH5wQEx+ksYMfnBATH6StAx+cEBMfpKiDH5wQEx+kpAMfnBATH6Sfgx+cEBMfpJsDH5wQEx+kloMfnBAAAKr"
    "sQP/fprkDH7dMAx+mu4Mft1UDH6a+Ax+3XgMfpsCDH7dnAx+mwwMft3ADH6bFgx+3eQMfpsgDH7eCAx+myoMft4sDH6bNAx+3lAM"
    "fps+DH7edAx+m0gMft6YDH6bUgx+3rwMfptcDH7e4Ax+m2YMft8EDH6bcAx+3ygMfpt6DH7fTAx+m4QMft9wDH6bjgx+35QMfpuY"
    "DH7fuAx+m6IMft/cDH6brAx+4AAMfpu2DH7gJAx+m8AMfuBIDH6bygx+4GwMfpvUDH7gkAx+m94MfuC0DH6b6Ax+4NgMfpvyDH7g"
    "/Ax+m/wMfuEgDH6cBgx+4UQMfpwQDH7haAx+nBoMfuGMDH6cJAx+4bAMfpwuDH7h1Ax+nDgMfuH4DH6cQgx+4hwMfpxMDH7iQAx+"
    "nFYMfuJkDH6cYAx+4ogMfpxqDH7irAx+nHQMfuLQDH6cfgx+4vQMfpyIDH7jGAx+nJIMfuM8DH6cnAx+42AMfpymDH7jhAx+nLAM"
    "fuOoDH6cugx+48wMfpzEDH7j8Ax+nM4MfuQUDH6c2Ax+5DgMfpziDH7kXAx+nOwMfuSADH6c9gx+5KQMfp0ADH7kyAx+nQoMfuTs"
    "DH6dFAx+5RAMfp0eDH7lNAx+nSgMfuVYDH6dMgx+5XwMfp08DH7loAx+nUYMfuXEDH6dUAx+5egMfp1aDH7mDAx+nWQMfuYwTH6d"
    "Wgx+5gxMfp1QDH7l6Ex+nUYMfuXETH6dPAx+5aBMfp0yDH7lfEx+nSgMfuVYTH6dHgx+5TRMfp0UDH7lEEx+nQoMfuTsTH6dAAx+"
    "5MhMfpz2DH7kpEx+nOwMfuSATH6c4gx+5FxMfpzYDH7kOEx+nM4MfuQUTH6cxAx+4/BMfpy6DH7jzEx+nLAMfuOoTH6cpgx+44RM"
    "fpycDH7jYEx+nJIMfuM8TH6ciAx+4xhMfpx+DH7i9Ex+nHQMfuLQTH6cagx+4qxMfpxgDH7iiEx+nFYMfuJkTH6cTAx+4kBMfpxC"
    "DH7iHEx+nDgMfuH4TH6cLgx+4dRMfpwkDH7hsEx+nBoMfuGMTH6cEAx+4WhMfpwGDH7hREx+m/wMfuEgTH6b8gx+4PxMfpvoDH7g"
    "2Ex+m94MfuC0TH6b1Ax+4JBMfpvKDH7gbEx+m8AMfuBITH6btgx+4CRMfpusDH7gAEx+m6IMft/cTH6bmAx+37hMfpuODH7flEx+"
    "m4QMft9wTH6begx+30xMfptwDH7fKEx+m2YMft8ETH6bXAx+3uBMfptSDH7evEx+m0gMft6YTH6bPgx+3nRMfps0DH7eUEx+myoM"
    "ft4sTH6bIAx+3ghMfpsWDH7d5Ex+mwwMft3ATH6bAgx+3ZxMfpr4DH7deEx+mu4Mft1UAALCAQP/fqF4DH7mVAx+oYoMfuZ4DH6h"
    "nAx+5pwMfqGuDH7mwAx+ocAMfubkDH6h0gx+5wgMfqHkDH7nLAx+ofYMfudQDH6iCAx+53QMfqIaDH7nmAx+oiwMfue8DH6iPgx+"
    "5+AMfqJQDH7oBAx+omIMfugoDH6idAx+6EwMfqKGDH7ocAx+opgMfuiUDH6iqgx+6LgMfqK8DH7o3Ax+os4MfukADH6i4Ax+6SQM"
    "fqLyDH7pSAx+owQMfulsDH6jFgx+6ZAMfqMoDH7ptAx+ozoMfunYDH6jTAx+6fwMfqNeDH7qIAx+o3AMfupEDH6jggx+6mgMfqOU"
    "DH7qjAx+o6YMfuqwDH6juAx+6tQMfqPKDH7q+Ax+o9wMfuscDH6j7gx+60AMfqQADH7rZAx+pBIMfuuIDH6kJAx+66wMfqQ2DH7r"
    "0Ax+pEgMfuv0DH6kWgx+7BgMfqRsDH7sPAx+pH4MfuxgDH6kkAx+7IQMfqSiDH7sqAx+pLQMfuzMDH6kxgx+7PAMfqTYDH7tFAx+"
    "pOoMfu04DH6k/Ax+7VwMfqUODH7tgAx+pSAMfu2kDH6lMgx+7cgMfqVEDH7t7Ax+pVYMfu4QDH6laAx+7jQMfqV6DH7uWAx+pYwM"
    "fu58DH6lngx+7qAMfqWwDH7uxAx+pcIMfu7oDH6l1Ax+7wwMfqXmDH7vMAx+pfgMfu9UTH6l5gx+7zBMfqXUDH7vDEx+pcIMfu7o"
    "TH6lsAx+7sRMfqWeDH7uoEx+pYwMfu58TH6legx+7lhMfqVoDH7uNEx+pVYMfu4QTH6lRAx+7exMfqUyDH7tyEx+pSAMfu2kTH6l"
    "Dgx+7YBMfqT8DH7tXEx+pOoMfu04TH6k2Ax+7RRMfqTGDH7s8Ex+pLQMfuzMTH6kogx+7KhMfqSQDH7shEx+pH4MfuxgTH6kbAx+"
    "7DxMfqRaDH7sGEx+pEgMfuv0TH6kNgx+69BMfqQkDH7rrEx+pBIMfuuITH6kAAx+62RMfqPuDH7rQEx+o9wMfuscTH6jygx+6vhM"
    "fqO4DH7q1Ex+o6YMfuqwTH6jlAx+6oxMfqOCDH7qaEx+o3AMfupETH6jXgx+6iBMfqNMDH7p/Ex+ozoMfunYTH6jKAx+6bRMfqMW"
    "DH7pkEx+owQMfulsTH6i8gx+6UhMfqLgDH7pJEx+os4MfukATH6ivAx+6NxMfqKqDH7ouEx+opgMfuiUTH6ihgx+6HBMfqJ0DH7o"
    "TEx+omIMfugoTH6iUAx+6ARMfqI+DH7n4Ex+oiwMfue8TH6iGgx+55hMfqIIDH7ndEx+ofYMfudQTH6h5Ax+5yxMfqHSDH7nCEx+"
    "ocAMfubkTH6hrgx+5sBMfqGcDH7mnEx+oYoMfuZ4AALGCQP/fqYKDH7mVAx+phwMfuZ4DH6mLgx+5pwMfqZADH7mwAx+plIMfubk"
    "DH6mZAx+5wgMfqZ2DH7nLAx+pogMfudQDH6mmgx+53QMfqasDH7nmAx+pr4Mfue8DH6m0Ax+5+AMfqbiDH7oBAx+pvQMfugoDH6n"
    "Bgx+6EwMfqcYDH7ocAx+pyoMfuiUDH6nPAx+6LgMfqdODH7o3Ax+p2AMfukADH6ncgx+6SQMfqeEDH7pSAx+p5YMfulsDH6nqAx+"
    "6ZAMfqe6DH7ptAx+p8wMfunYDH6n3gx+6fwMfqfwDH7qIAx+qAIMfupEDH6oFAx+6mgMfqgmDH7qjAx+qDgMfuqwDH6oSgx+6tQM"
    "fqhcDH7q+Ax+qG4MfuscDH6ogAx+60AMfqiSDH7rZAx+qKQMfuuIDH6otgx+66wMfqjIDH7r0Ax+qNoMfuv0DH6o7Ax+7BgMfqj+"
    "DH7sPAx+qRAMfuxgDH6pIgx+7IQMfqk0DH7sqAx+qUYMfuzMDH6pWAx+7PAMfqlqDH7tFAx+qXwMfu04DH6pjgx+7VwMfqmgDH7t"
    "gAx+qbIMfu2kDH6pxAx+7cgMfqnWDH7t7Ax+qegMfu4QDH6p+gx+7jQMfqoMDH7uWAx+qh4Mfu58DH6qMAx+7qAMfqpCDH7uxAx+"
    "qlQMfu7oDH6qZgx+7wwMfqp4DH7vMAx+qooMfu9UTH6qeAx+7zBMfqpmDH7vDEx+qlQMfu7oTH6qQgx+7sRMfqowDH7uoEx+qh4M"
    "fu58TH6qDAx+7lhMfqn6DH7uNEx+qegMfu4QTH6p1gx+7exMfqnEDH7tyEx+qbIMfu2kTH6poAx+7YBMfqmODH7tXEx+qXwMfu04"
    "TH6pagx+7RRMfqlYDH7s8Ex+qUYMfuzMTH6pNAx+7KhMfqkiDH7shEx+qRAMfuxgTH6o/gx+7DxMfqjsDH7sGEx+qNoMfuv0TH6o"
    "yAx+69BMfqi2DH7rrEx+qKQMfuuITH6okgx+62RMfqiADH7rQEx+qG4MfuscTH6oXAx+6vhMfqhKDH7q1Ex+qDgMfuqwTH6oJgx+"
    "6oxMfqgUDH7qaEx+qAIMfupETH6n8Ax+6iBMfqfeDH7p/Ex+p8wMfunYTH6nugx+6bRMfqeoDH7pkEx+p5YMfulsTH6nhAx+6UhM"
    "fqdyDH7pJEx+p2AMfukATH6nTgx+6NxMfqc8DH7ouEx+pyoMfuiUTH6nGAx+6HBMfqcGDH7oTEx+pvQMfugoTH6m4gx+6ARMfqbQ"
    "DH7n4Ex+pr4Mfue8TH6mrAx+55hMfqaaDH7ndEx+pogMfudQTH6mdgx+5yxMfqZkDH7nCEx+plIMfubkTH6mQAx+5sBMfqYuDH7m"
    "nEx+phwMfuZ4AALKEQP/fqqcDH7mVAx+qq4MfuZ4DH6qwAx+5pwMfqrSDH7mwAx+quQMfubkDH6q9gx+5wgMfqsIDH7nLAx+qxoM"
    "fudQDH6rLAx+53QMfqs+DH7nmAx+q1AMfue8DH6rYgx+5+AMfqt0DH7oBAx+q4YMfugoDH6rmAx+6EwMfquqDH7ocAx+q7wMfuiU"
    "DH6rzgx+6LgMfqvgDH7o3Ax+q/IMfukADH6sBAx+6SQMfqwWDH7pSAx+rCgMfulsDH6sOgx+6ZAMfqxMDH7ptAx+rF4MfunYDH6s"
    "cAx+6fwMfqyCDH7qIAx+rJQMfupEDH6spgx+6mgMfqy4DH7qjAx+rMoMfuqwDH6s3Ax+6tQMfqzuDH7q+Ax+rQAMfuscDH6tEgx+"
    "60AMfq0kDH7rZAx+rTYMfuuIDH6tSAx+66wMfq1aDH7r0Ax+rWwMfuv0DH6tfgx+7BgMfq2QDH7sPAx+raIMfuxgDH6ttAx+7IQM"
    "fq3GDH7sqAx+rdgMfuzMDH6t6gx+7PAMfq38DH7tFAx+rg4Mfu04DH6uIAx+7VwMfq4yDH7tgAx+rkQMfu2kDH6uVgx+7cgMfq5o"
    "DH7t7Ax+rnoMfu4QDH6ujAx+7jQMfq6eDH7uWAx+rrAMfu58DH6uwgx+7qAMfq7UDH7uxAx+ruYMfu7oDH6u+Ax+7wwMfq8KDH7v"
    "MAx+rxwMfu9UTH6vCgx+7zBMfq74DH7vDEx+ruYMfu7oTH6u1Ax+7sRMfq7CDH7uoEx+rrAMfu58TH6ungx+7lhMfq6MDH7uNEx+"
    "rnoMfu4QTH6uaAx+7exMfq5WDH7tyEx+rkQMfu2kTH6uMgx+7YBMfq4gDH7tXEx+rg4Mfu04TH6t/Ax+7RRMfq3qDH7s8Ex+rdgM"
    "fuzMTH6txgx+7KhMfq20DH7shEx+raIMfuxgTH6tkAx+7DxMfq1+DH7sGEx+rWwMfuv0TH6tWgx+69BMfq1IDH7rrEx+rTYMfuuI"
    "TH6tJAx+62RMfq0SDH7rQEx+rQAMfuscTH6s7gx+6vhMfqzcDH7q1Ex+rMoMfuqwTH6suAx+6oxMfqymDH7qaEx+rJQMfupETH6s"
    "ggx+6iBMfqxwDH7p/Ex+rF4MfunYTH6sTAx+6bRMfqw6DH7pkEx+rCgMfulsTH6sFgx+6UhMfqwEDH7pJEx+q/IMfukATH6r4Ax+"
    "6NxMfqvODH7ouEx+q7wMfuiUTH6rqgx+6HBMfquYDH7oTEx+q4YMfugoTH6rdAx+6ARMfqtiDH7n4Ex+q1AMfue8TH6rPgx+55hM"
    "fqssDH7ndEx+qxoMfudQTH6rCAx+5yxMfqr2DH7nCEx+quQMfubkTH6q0gx+5sBMfqrADH7mnEx+qq4MfuZ4AALOGQP/fq8uDH7m"
    "VAx+r0AMfuZ4DH6vUgx+5pwMfq9kDH7mwAx+r3YMfubkDH6viAx+5wgMfq+aDH7nLAx+r6wMfudQDH6vvgx+53QMfq/QDH7nmAx+"
    "r+IMfue8DH6v9Ax+5+AMfrAGDH7oBAx+sBgMfugoDH6wKgx+6EwMfrA8DH7ocAx+sE4MfuiUDH6wYAx+6LgMfrByDH7o3Ax+sIQM"
    "fukADH6wlgx+6SQMfrCoDH7pSAx+sLoMfulsDH6wzAx+6ZAMfrDeDH7ptAx+sPAMfunYDH6xAgx+6fwMfrEUDH7qIAx+sSYMfupE"
    "DH6xOAx+6mgMfrFKDH7qjAx+sVwMfuqwDH6xbgx+6tQMfrGADH7q+Ax+sZIMfuscDH6xpAx+60AMfrG2DH7rZAx+scgMfuuIDH6x"
    "2gx+66wMfrHsDH7r0Ax+sf4Mfuv0DH6yEAx+7BgMfrIiDH7sPAx+sjQMfuxgDH6yRgx+7IQMfrJYDH7sqAx+smoMfuzMDH6yfAx+"
    "7PAMfrKODH7tFAx+sqAMfu04DH6ysgx+7VwMfrLEDH7tgAx+stYMfu2kDH6y6Ax+7cgMfrL6DH7t7Ax+swwMfu4QDH6zHgx+7jQM"
    "frMwDH7uWAx+s0IMfu58DH6zVAx+7qAMfrNmDH7uxAx+s3gMfu7oDH6zigx+7wwMfrOcDH7vMAx+s64Mfu9UTH6znAx+7zBMfrOK"
    "DH7vDEx+s3gMfu7oTH6zZgx+7sRMfrNUDH7uoEx+s0IMfu58TH6zMAx+7lhMfrMeDH7uNEx+swwMfu4QTH6y+gx+7exMfrLoDH7t"
    "yEx+stYMfu2kTH6yxAx+7YBMfrKyDH7tXEx+sqAMfu04TH6yjgx+7RRMfrJ8DH7s8Ex+smoMfuzMTH6yWAx+7KhMfrJGDH7shEx+"
    "sjQMfuxgTH6yIgx+7DxMfrIQDH7sGEx+sf4Mfuv0TH6x7Ax+69BMfrHaDH7rrEx+scgMfuuITH6xtgx+62RMfrGkDH7rQEx+sZIM"
    "fuscTH6xgAx+6vhMfrFuDH7q1Ex+sVwMfuqwTH6xSgx+6oxMfrE4DH7qaEx+sSYMfupETH6xFAx+6iBMfrECDH7p/Ex+sPAMfunY"
    "TH6w3gx+6bRMfrDMDH7pkEx+sLoMfulsTH6wqAx+6UhMfrCWDH7pJEx+sIQMfukATH6wcgx+6NxMfrBgDH7ouEx+sE4MfuiUTH6w"
    "PAx+6HBMfrAqDH7oTEx+sBgMfugoTH6wBgx+6ARMfq/0DH7n4Ex+r+IMfue8TH6v0Ax+55hMfq++DH7ndEx+r6wMfudQTH6vmgx+"
    "5yxMfq+IDH7nCEx+r3YMfubkTH6vZAx+5sBMfq9SDH7mnEx+r0AMfuZ4AALVgQF/fsPgDH70HAx+w/IMfvQwDH7EBAx+9EQMfsQW"
    "DH70WAx+xCgMfvRsDH7EOgx+9IAMfsRMDH70lAx+xF4MfvSoDH7EcAx+9LwMfsSCDH700Ax+xJQMfvTkDH7Epgx+9PgMfsS4DH71"
    "DAx+xMoMfvUgDH7E3Ax+9TQMfsTuDH71SAx+xQAMfvVcDH7FEgx+9XAMfsUkDH71hAx+xTYMfvWYDH7FSAx+9awMfsVaDH71wAx+"
    "xWwMfvXUDH7Ffgx+9egMfsWQDH71/Ax+xaIMfvYQDH7FtAx+9iQMfsXGDH72OAx+xdgMfvZMDH7F6gx+9mAMfsX8DH72dAx+xg4M"
    "fvaIDH7GIAx+9pwMfsYyDH72sAx+xkQMfvbEDH7GVgx+9tgMfsZoDH727Ax+xnoMfvcADH7GjAx+9xQMfsaeDH73KAx+xrAMfvc8"
    "DH7Gwgx+91AMfsbUDH73ZAx+xuYMfvd4DH7G+Ax+94wMfscKDH73oAx+xxwMfve0DH7HLgx+98gAAtcJAX9+w+AMfvQcTH7D8gx+"
    "9DBMfsQEDH70REx+xBYMfvRYTH7EKAx+9GxMfsQ6DH70gEx+xEwMfvSUTH7EXgx+9KhMfsRwDH70vEx+xIIMfvTQTH7ElAx+9ORM"
    "fsSmDH70+Ex+xLgMfvUMTH7Eygx+9SBMfsTcDH71NEx+xO4MfvVITH7FAAx+9VxMfsUSDH71cEx+xSQMfvWETH7FNgx+9ZhMfsVI"
    "DH71rEx+xVoMfvXATH7FbAx+9dRMfsV+DH716Ex+xZAMfvX8TH7Fogx+9hBMfsW0DH72JEx+xcYMfvY4TH7F2Ax+9kxMfsXqDH72"
    "YEx+xfwMfvZ0TH7GDgx+9ohMfsYgDH72nEx+xjIMfvawTH7GRAx+9sRMfsZWDH722Ex+xmgMfvbsTH7Gegx+9wBMfsaMDH73FEx+"
    "xp4MfvcoTH7GsAx+9zxMfsbCDH73UEx+xtQMfvdkTH7G5gx+93hMfsb4DH73jEx+xwoMfvegTH7HHAx+97RMfscuDH73yAAC2KUA"
    "B37KUAx+cEAAAti1AAd+ylAMfnBAAALYxQAHfspaDH5wQAAC2NUAB37KWgx+cEAAAtj5AAd+yqQMfnBAAALZCQAHfsqkDH5wQAAC"
    "2RkAB37Krgx+cEAAAtkpAAd+yq4MfnBAAALbpQAnfsr4DH5znAx+ywIMfnOcDH7LDAx+c5wMfssWDH5znAx+yyAMfnOcAALb1QAn"
    "fsr4DH5znEx+ywIMfnOcTH7LDAx+c5xMfssWDH5znEx+yyAMfnOcAALcBQBXfssqDH5znAx+yzQMfnOcDH7LPgx+c5wMfstIDH5z"
    "nAx+y1IMfnOcDH7LXAx+c5wMfstmDH5znAx+y3AMfnOcDH7Legx+c5wMfsuEDH5znAx+y44MfnOcAALcZQBXfsuYDH5znAx+y6IM"
    "fnOcDH7LrAx+c5wMfsu2DH5znAx+y8AMfnOcDH7Lygx+c5wMfsvUDH5znAx+y94MfnOcDH7L6Ax+c5wMfsvyDH5znAx+y/wMfnOc"
    "AALcxQBXfswGDH5znAx+zBAMfnOcDH7MGgx+c5wMfswkDH5znAx+zC4MfnOcDH7MOAx+c5wMfsxCDH5znAx+zEwMfnOcDH7MVgx+"
    "c5wMfsxgDH5znAx+zGoMfnOcAALdJQBXfssqDH5znEx+yzQMfnOcTH7LPgx+c5xMfstIDH5znEx+y1IMfnOcTH7LXAx+c5xMfstm"
    "DH5znEx+y3AMfnOcTH7Legx+c5xMfsuEDH5znEx+y44MfnOcAALdhQBXfsuYDH5znEx+y6IMfnOcTH7LrAx+c5xMfsu2DH5znEx+"
    "y8AMfnOcTH7Lygx+c5xMfsvUDH5znEx+y94MfnOcTH7L6Ax+c5xMfsvyDH5znEx+y/wMfnOcAALd5QBXfswGDH5znEx+zBAMfnOc"
    "TH7MGgx+c5xMfswkDH5znEx+zC4MfnOcTH7MOAx+c5xMfsxCDH5znEx+zEwMfnOcTH7MVgx+c5xMfsxgDH5znEx+zGoMfnOcAALe"
    "RQA/fsx0DH5wQAx+zH4MfnBADH7MiAx+cEAMfsySDH5wQAx+zJwMfnBADH7Mpgx+cEAMfsywDH5wQAx+zLoMfnBAAALejQA/fszE"
    "DH5wQAx+zM4MfnBADH7M2Ax+cEAMfsziDH5wQAx+zOwMfnBADH7M9gx+cEAMfs0ADH5wQAx+zQoMfnBAAALe1QA/fs0UDH5wQAx+"
    "zR4MfnBADH7NKAx+cEAMfs0yDH5wQAx+zTwMfnBADH7NRgx+cEAMfs1QDH5wQAx+zVoMfnBAAALj4QB/ftF8DH5zmAx+0YYMfnOY"
    "DH7RkAx+c5gMftGaDH5zmAx+0aQMfnOYDH7Rrgx+c5gMftG4DH5zmAx+0cIMfnOYDH7RzAx+c5gMftHWDH5zmAx+0eAMfnOYDH7R"
    "6gx+c5gMftH0DH5zmAx+0f4MfnOYDH7SCAx+c5gMftISDH5zmAAC5GkAf37TZgx+c5gMftNwDH5zmAx+03oMfnOYDH7ThAx+c5gM"
    "ftOODH5zmAx+05gMfnOYDH7Togx+c5gMftOsDH5zmAx+07YMfnOYDH7TwAx+c5gMftPKDH5zmAx+09QMfnOYDH7T3gx+c5gMftPo"
    "DH5zmAx+0/IMfnOYDH7T/Ax+c5gAAuTxAH9+1LAMfnOYDH7Uugx+c5gMftTEDH5zmAx+1M4MfnOYDH7U2Ax+c5gMftTiDH5zmAx+"
    "1OwMfnOYDH7U9gx+c5gMftUADH5zmAx+1QoMfnOYDH7VFAx+c5gMftUeDH5zmAx+1SgMfnOYDH7VMgx+c5gMftU8DH5zmAx+1UYM"
    "fnOYAALleQA/ftDcDH5zmAx+0OYMfnOYDH7Q8Ax+c5gMftD6DH5zmAx+0QQMfnOYDH7RDgx+c5gMftEYDH5zmAx+0SIMfnOYAALl"
    "wQA/ftEsDH5zmAx+0TYMfnOYDH7RQAx+c5gMftFKDH5zmAx+0VQMfnOYDH7RXgx+c5gMftFoDH5zmAx+0XIMfnOYAALmCQH/ftIc"
    "DH5zmAx+0iYMfnOYDH7SMAx+c5gMftI6DH5zmAx+0kQMfnOYDH7STgx+c5gMftJYDH5zmAx+0mIMfnOYDH7SbAx+c5gMftJ2DH5z"
    "mAx+0oAMfnOYDH7Sigx+c5gMftKUDH5zmAx+0p4MfnOYDH7SqAx+c5gMftKyDH5zmAx+0rwMfnOYDH7Sxgx+c5gMftLQDH5zmAx+"
    "0toMfnOYDH7S5Ax+c5gMftLuDH5zmAx+0vgMfnOYDH7TAgx+c5gMftMMDH5zmAx+0xYMfnOYDH7TIAx+c5gMftMqDH5zmAx+0zQM"
    "fnOYDH7TPgx+c5gMftNIDH5zmAx+01IMfnOYDH7TXAx+c5hMftNSDH5zmEx+00gMfnOYTH7TPgx+c5hMftM0DH5zmEx+0yoMfnOY"
    "TH7TIAx+c5hMftMWDH5zmEx+0wwMfnOYTH7TAgx+c5hMftL4DH5zmEx+0u4MfnOYTH7S5Ax+c5hMftLaDH5zmEx+0tAMfnOYTH7S"
    "xgx+c5hMftK8DH5zmEx+0rIMfnOYTH7SqAx+c5hMftKeDH5zmEx+0pQMfnOYTH7Sigx+c5hMftKADH5zmEx+0nYMfnOYTH7SbAx+"
    "c5hMftJiDH5zmEx+0lgMfnOYTH7STgx+c5hMftJEDH5zmEx+0joMfnOYTH7SMAx+c5hMftImDH5zmAAC6BEBB37UBgx+c5gMftQQ"
    "DH5zmAx+1BoMfnOYDH7UJAx+c5gMftQuDH5zmAx+1DgMfnOYDH7UQgx+c5gMftRMDH5zmAx+1FYMfnOYDH7UYAx+c5gMftRqDH5z"
    "mAx+1HQMfnOYDH7Ufgx+c5gMftSIDH5zmAx+1JIMfnOYDH7UnAx+c5gMftSmDH5zmEx+1JwMfnOYTH7Ukgx+c5hMftSIDH5zmEx+"
    "1H4MfnOYTH7UdAx+c5hMftRqDH5zmEx+1GAMfnOYTH7UVgx+c5hMftRMDH5zmEx+1EIMfnOYTH7UOAx+c5hMftQuDH5zmEx+1CQM"
    "fnOYTH7UGgx+c5hMftQQDH5zmEx+1AYMfnOYAALqYQB/ftrgDH5wQAx+2uoMfnBADH7a9Ax+cEAMftr+DH5wQAx+2wgMfnBADH7b"
    "Egx+cEAMftscDH5wQAx+2yYMfnBADH7bMAx+cEAMfts6DH5wQAx+20QMfnBADH7bTgx+cEAMfttYDH5wQAx+22IMfnBADH7bbAx+"
    "cEAMftt2DH5wQAAC6ukAf37bgAx+cEAMftuKDH5wQAx+25QMfnBADH7bngx+cEAMftuoDH5wQAx+27IMfnBADH7bvAx+cEAMftvG"
    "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"
    "AySwAAQMfxcgAAMk0ACYDH8XKAx+cEAMfxc6DH5wQAx/F0wMfnBADH8XXgx+cEAMfxdwDH5wQAx/F4IMfnBADH8XlAx+cEAMfxem"
    "DH5wQAx/F7gMfnBADH8Xygx+cEAMfxfcDH5wQAx/F+4MfnBADH8YAAx+cEAMfxgSDH5wQAx/GCQMfnBADH8YNgx+cEAMfxhIDH5w"
    "QAx/GFIMfnBADH8YXAx+cEAAAyaJAAEFAAMmkwABBQADJp0AAQMAAyaoAAwGYAZhBmIGlAarByMAA0EhAAd+LYwMfi14AANBPQAH"
    "fi2wDH4trAADQXEAf34t3Ax+LcgAAAAADH7ocAx+LawMfuh6DH4trAx+6JgMfi2sDH7orAx+LawMfui2DH4trAx+6MAMfi2sDH7o"
    "ygx+LawAAAAADH7ohAx+LawMfuiODH4trAx+6KIMfi2sTH7orAx+LaxMfui2DH4trEx+6MAMfi2sTH7oygx+LawAA0PNABN+81QA"
    "DQAADH4XcAANAAAMfhp8AANExQATfhqwAAkAAAx+HPAAEQAADH4hMAADRp0AA34toAADRq0AA34tvAADRr0AA34t8AADRs0AA37j"
    "5AADRt0AA37mBAADRu0AA37k9AADRv0AA37wJAADRw0AA37wrAADRx0AA37xNAADRy0AA37xvAADRz0AA37yRAADR00AA37yzAAD"
    "R10AA3759AADR20AA376fAADR30AA377BAADR40AA377jAADR50AA378FAADR60AA378nAADR70AA38PEAADR80AA37+FAADR90A"
    "A37+nAADR+0AA38AJAADR/0AA38ArAADSA0AA38CMAADSB0AA38CuAADSC0AA37qFAADSD0AA37q5AADSE0AA34t/AADSF0AA34u"
    "OAADSG0AA37rtAADSH0AA38GvAADSI0AA38HRAADSJ0AA38irAADSK0AA38WlAADSL0AA38YpAADSM0AA38atAADSN0AA38cxAAD"
    "SO0AA38e1AADSP0AA38hhAADSQ0AA38kdAADTF0AB35Blgx+QmwAA1DBAG9+ZWAMfmVwDH5mMAx+ZsAMfmgQDH5pcAx+aoAMfmrA"
    "DH5rAAx+azAMfmtgDH5RpAx+auAMfmugDH6BsAx+UaQMfmxgDH5tIAx+beAMfmogDH5qUAx+aKAMfmWwDH5nUAx+Z+AMfmXwDH5m"
    "cAx+abAAA1flABt+RFAMfkP4AAAAAAx+RFoMfkQcAAAAAAx+RewAA1gNAAN+RaQAA1gdAAN+SLQAA1gtAAN+SbwAA1g9AAN+RGQA"
    "A1hNAAN+RHAAA1klAD9+RQQMfhRQDH5FDgx+FFAMfkUYDH4UUAx+RSIMfhRQDH5FLAx+FFAMfkU2DH4UUAx+RUAMfhRQDH5FSgx+"
    "FFAAA1ltAD9+RVQMfhRQDH5FXgx+FFAMfkVoDH4UUAx+RXIMfhRQDH5FfAx+FFAMfkWGDH4UUAx+RZAMfhRQDH5Fmgx+FFAAA1w1"
    "AP9+RjQMfhRQDH5GPgx+FFAMfkZIDH4UUAx+RlIMfhRQDH5GXAx+FFAMfkZmDH4UUAx+RnAMfhRQDH5Gegx+FFAMfkaEDH4UUAx+"
    "Ro4MfhRQDH5GmAx+FFAMfkaiDH4UUAx+RqwMfhRQDH5Gtgx+FFAMfkbADH4UUAx+RsoMfhRQDH5G1Ax+FFAMfkbeDH4UUAx+RugM"
    "fhRQDH5G8gx+FFAMfkb8DH4UUAx+RwYMfhRQDH5HEAx+FFAMfkcaDH4UUAx+RyQMfhRQDH5HLgx+FFAMfkc4DH4UUAx+R0IMfhRQ"
    "DH5HTAx+FFAMfkdWDH4UUAx+R2AMfhRQDH5Hagx+FFAAA109AP9+R3QMfhRQDH5Hfgx+FFAMfkeIDH4UUAx+R5IMfhRQDH5HnAx+"
    "FFAMfkemDH4UUAx+R7AMfhRQDH5Hugx+FFAMfkfEDH4UUAx+R84MfhRQDH5H2Ax+FFAMfkfiDH4UUAx+R+wMfhRQDH5H9gx+FFAM"
    "fkgADH4UUAx+SAoMfhRQDH5IFAx+FFAMfkgeDH4UUAx+SCgMfhRQDH5IMgx+FFAMfkg8DH4UUAx+SEYMfhRQDH5IUAx+FFAMfkha"
    "DH4UUAx+SGQMfhRQDH5Ibgx+FFAMfkh4DH4UUAx+SIIMfhRQDH5IjAx+FFAMfkiWDH4UUAx+SKAMfhRQDH5Iqgx+FFAAA15hAB9+"
    "mfAMfjMcDH4XEAx+sRAMfqbADH6kwAx+pMAMfhcIAANfcQADflfSAANgcQADflfSAANioQATfmRADH5EfAx+Q+oMfl7gDH57MAAD"
    "Yr0AA35D4AADY2AAaAasBq0GrgavBrAGsQayBrMGtAa1BrYGtwa4BrkGuga7BrwGvQa+Br8GwAbBBsIGwwbEBsUOrA6tDq4Orw6w"
    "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"
    "A9kJAAN+gAAAA9ptABd9cAD/4AAADH6CUAx+OKAMfoCwDH6AAAAD3DUABn1wAAx+dgAD3EUAJ36AgAx+gEAMfnBAABgAAAx+gSAM"
    "foDwAAUAAAx+FIAMClSgDH6AsAAD3REAB352IAx9cAAAA969AAN9cAAAA97JAAZ+gAAMfnYAA97ZAAt+gIAMDVugDH6AsAAD37UA"
    "C36AAAx+diAMfXAAAAPhlQADfXAAAAPhoQAGfoAADH52AAPhsQAffoCADH6A8AAQAAAMfnBADH44pAx+OKYABAAADH5XHAAD4pkA"
    "E31wAAx+gLAMfoBADH594Ax+cKAAA+PtAAd+ecAMfXAAAAPkAQALfoCADH6AsAx+VSQAA+VBAAd+ecAMfXAAAAPlVQAHfoAADH6A"
    "sAAD5t0AB355wAx9cAAAA+bxABd+gAAMfoCwDH6AgAx+diAMfoEgDH6A8AAD6MkAH36AAAx+gLAMfXAADH52IAx+gSAMfoDwAAgA"
    "AAx+ggAAA+pRACt+feAMfnCgDH6CAAx+cEAAHAAADH6A8Ax+W0AMfjkQAAQAAAx+diAMfXAAAAPqiQADfoAAAAPsLQAHfnYgDH1w"
    "AAAD7EEAH36AAAx+OQgMfoCwDH6BIAAfAAAMfoDw//gAAAx+gIAAA+0pAAd+diAMfXAAAAPtRQAHfoCwDH6BIAAD92UBB37ghAx+"
    "2eAMfuCWDH7aRAx+4KgMftqoDH7gugx+2wwMfuDMDH7bcAx+4N4MftvUDH7g8Ax+3DgMfuECDH7cnAx+4RQMft0ADH7hJgx+3WQM"
    "fuE4DH7dyAx+4UoMft4sDH7hXAx+3pAMfuFuDH7e9Ax+4YAMft9YDH7hkgx+37wMfuGkDH7gIEx+4ZIMft+8TH7hgAx+31hMfuFu"
    "DH7e9Ex+4VwMft6QTH7hSgx+3ixMfuE4DH7dyEx+4SYMft1kTH7hFAx+3QBMfuECDH7cnEx+4PAMftw4TH7g3gx+29RMfuDMDH7b"
    "cEx+4LoMftsMTH7gqAx+2qhMfuCWDH7aREx+4IQMftngAAP4dQEHfuKyDH7Z4Ax+4sQMftpEDH7i1gx+2qgMfuLoDH7bDAx+4voM"
    "fttwDH7jDAx+29QMfuMeDH7cOAx+4zAMftycDH7jQgx+3QAMfuNUDH7dZAx+42YMft3IDH7jeAx+3iwMfuOKDH7ekAx+45wMft70"
    "DH7jrgx+31gMfuPADH7fvAx+49IMfuAgTH7jwAx+37xMfuOuDH7fWEx+45wMft70TH7jigx+3pBMfuN4DH7eLEx+42YMft3ITH7j"
    "VAx+3WRMfuNCDH7dAEx+4zAMftycTH7jHgx+3DhMfuMMDH7b1Ex+4voMfttwTH7i6Ax+2wxMfuLWDH7aqEx+4sQMftpETH7isgx+"
    "2eAAA/mFAG9+4bYMfuAgDH7hyAx+4CAMfuHaDH7gIAx+4ewMfuAgDH7h/gx+4CAMfuIQDH7gIAx+4iIMfuAgDH7iNAx+4CAMfuJG"
    "DH7gIAx+4lgMfuAgDH7iagx+4CAMfuJ8DH7gIAx+4o4MfuAgDH7ioAx+4CAAA/2VAMd+5nwMfhRQDH7mhgx+FFAMfuaQDH4UUAx+"
    "5poMfhRQDH7mpAx+FFAMfuauDH4UUAx+5rgMfhRQDH7mwgx+FFAMfubMDH4UUAx+5tYMfhRQDH7m4Ax+FFAMfubqDH4UUAx+5vQM"
    "fhRQDH7m/gx+FFAMfucIDH4UUAx+5xIMfhRQDH7nHAx+FFAMfucmDH4UUAx+5zAMfhRQDH7nOgx+FFAMfudEDH4UUAx+504MfhRQ"
    "DH7nWAx+FFAMfudiDH4UUAx+52wMfhRQAAP+ZQDHfud2DH4UUAx+54AMfhRQDH7nigx+FFAMfueUDH4UUAx+554MfhRQDH7nqAx+"
    "FFAMfueyDH4UUAx+57wMfhRQDH7nxgx+FFAMfufQDH4UUAx+59oMfhRQDH7n5Ax+FFAMfufuDH4UUAx+5/gMfhRQDH7oAgx+FFAM"
    "fugMDH4UUAx+6BYMfhRQDH7oIAx+FFAMfugqDH4UUAx+6DQMfhRQDH7oPgx+FFAMfuhIDH4UUAx+6FIMfhRQDH7oXAx+FFAMfuhm"
    "DH4UUAAD/zUA/37o1Ax+FFAMfujeDH4UUAx+6OgMfhRQDH7o8gx+FFAMfuj8DH4UUAx+6QYMfhRQDH7pEAx+FFAMfukaDH4UUAx+"
    "6SQMfhRQDH7pLgx+FFAMfuk4DH4UUAx+6UIMfhRQDH7pTAx+FFAMfulWDH4UUAx+6WAMfhRQDH7pagx+FFAMful0DH4UUAx+6X4M"
    "fhRQDH7piAx+FFAMfumSDH4UUAx+6ZwMfhRQDH7ppgx+FFAMfumwDH4UUAx+6boMfhRQDH7pxAx+FFAMfunODH4UUAx+6dgMfhRQ"
    "DH7p4gx+FFAMfunsDH4UUAx+6fYMfhRQDH7qAAx+FFAMfuoKDH4UUAAEA6UAf37sxAx+81QMfuzWDH7ziAx+7OgMfvO8DH7s+gx+"
    "8/AMfu0MDH70JAx+7R4MfvRYDH7tMAx+9IwMfu1CDH70wAx+7VQMfvT0DH7tZgx+9SgMfu14DH71XAx+7YoMfvWQDH7tnAx+9cQM"
    "fu2uDH71+Ax+7cAMfvYsDH7t0gx+9mAABAQtAH9+7eQMfhdwDH7t9gx+F6QMfu4IDH4X2Ax+7hoMfhgMDH7uLAx+GEAMfu4+DH4Y"
    "dAx+7lAMfhioDH7uYgx+GNwMfu50DH4ZEAx+7oYMfhlEDH7umAx+GXgMfu6qDH4ZrAx+7rwMfhngDH7uzgx+GhQMfu7gDH4aSAx+"
    "7vIMfhp8AAQEtQB/fu8EDH4afAx+7xYMfhp8DH7vKAx+GnwMfu86DH4afAx+70wMfhp8DH7vXgx+GnwMfu9wDH4afAx+74IMfhp8"
    "DH7vlAx+GnwMfu+mDH4afAx+77gMfhp8DH7vygx+GnwMfu/cDH4afAx+7+4Mfhp8DH7wAAx+GnwMfvASDH4afAAEBT0Af37sxAx+"
    "81RMfuzWDH7ziEx+7OgMfvO8TH7s+gx+8/BMfu0MDH70JEx+7R4MfvRYTH7tMAx+9IxMfu1CDH70wEx+7VQMfvT0TH7tZgx+9ShM"
    "fu14DH71XEx+7YoMfvWQTH7tnAx+9cRMfu2uDH71+Ex+7cAMfvYsTH7t0gx+9mAABAXFAH9+7eQMfhdwTH7t9gx+F6RMfu4IDH4X"
    "2Ex+7hoMfhgMTH7uLAx+GEBMfu4+DH4YdEx+7lAMfhioTH7uYgx+GNxMfu50DH4ZEEx+7oYMfhlETH7umAx+GXhMfu6qDH4ZrEx+"
    "7rwMfhngTH7uzgx+GhRMfu7gDH4aSEx+7vIMfhp8AAQGTQB/fu8EDH4afEx+7xYMfhp8TH7vKAx+GnxMfu86DH4afEx+70wMfhp8"
    "TH7vXgx+GnxMfu9wDH4afEx+74IMfhp8TH7vlAx+GnxMfu+mDH4afEx+77gMfhp8TH7vygx+GnxMfu/cDH4afEx+7+4Mfhp8TH7w"
    "AAx+GnxMfvASDH4afAAEDXUAf372lAx+GrAMfvamDH4a1Ax+9rgMfhr4DH72ygx+GxwMfvbcDH4bQAx+9u4MfhtkDH73AAx+G4gM"
    "fvcSDH4brAx+9yQMfhvQDH73Ngx+G/QMfvdIDH4cGAx+91oMfhw8DH73bAx+HGAMfvd+DH4chAx+95AMfhyoDH73ogx+HMwABA39"
    "AH9+97QMfhzwDH73xgx+HTQMfvfYDH4deAx+9+oMfh28DH73/Ax+HgAMfvgODH4eRAx++CAMfh6IDH74Mgx+HswMfvhEDH4fEAx+"
    "+FYMfh9UDH74aAx+H5gMfvh6DH4f3Ax++IwMfiAgDH74ngx+IGQMfviwDH4gqAx++MIMfiDsAAQOhQB/fvjUDH4hMAx++OYMfiGU"
    "DH74+Ax+IfgMfvkKDH4iXAx++RwMfiLADH75Lgx+IyQMfvlADH4jiAx++VIMfiPsDH75ZAx+JFAMfvl2DH4ktAx++YgMfiUYDH75"
    "mgx+JXwMfvmsDH4l4Ax++b4MfiZEDH750Ax+JqgMfvniDH4nDAAEDw0Af372lAx+GrBMfvamDH4a1Ex+9rgMfhr4TH72ygx+GxxM"
    "fvbcDH4bQEx+9u4MfhtkTH73AAx+G4hMfvcSDH4brEx+9yQMfhvQTH73Ngx+G/RMfvdIDH4cGEx+91oMfhw8TH73bAx+HGBMfvd+"
    "DH4chEx+95AMfhyoTH73ogx+HMwABA+VAH9+97QMfhzwTH73xgx+HTRMfvfYDH4deEx+9+oMfh28TH73/Ax+HgBMfvgODH4eREx+"
    "+CAMfh6ITH74Mgx+HsxMfvhEDH4fEEx++FYMfh9UTH74aAx+H5hMfvh6DH4f3Ex++IwMfiAgTH74ngx+IGRMfviwDH4gqEx++MIM"
    "fiDsAAQQHQB/fvjUDH4hMEx++OYMfiGUTH74+Ax+IfhMfvkKDH4iXEx++RwMfiLATH75Lgx+IyRMfvlADH4jiEx++VIMfiPsTH75"
    "ZAx+JFBMfvl2DH4ktEx++YgMfiUYTH75mgx+JXxMfvmsDH4l4Ex++b4MfiZETH750Ax+JqhMfvniDH4nDAAEEZUAf379JAx+J3AM"
    "fv0uDH4ncAx+/TgMfidwDH79Qgx+J3AMfv1MDH4ncAx+/VYMfidwDH79YAx+J3AMfv1qDH4ncAx+/XQMfidwDH79fgx+J3AMfv2I"
    "DH4ncAx+/ZIMfidwDH79nAx+J3AMfv2mDH4ncAx+/bAMfidwDH79ugx+J3AABBIdAD9+/cQMfidwDH79zgx+J3AMfv3YDH4ncAx+"
    "/eIMfidwDH797Ax+J3AMfv32DH4ncAx+/gAMfidwDH7+Cgx+J3AABBOlAH9+/uQMfieUDH7+7gx+J7gMfv74DH4n3Ax+/wIMfigA"
    "DH7/DAx+KCQMfv8WDH4oSAx+/yAMfihsDH7/Kgx+KJAMfv80DH4otAx+/z4MfijYDH7/SAx+KPwMfv9SDH4pIAx+/1wMfilEDH7/"
    "Zgx+KWgMfv9wDH4pjAx+/3oMfimwAAQULQB/fv+EDH4p1Ax+/44MfinUDH7/mAx+KdQMfv+iDH4p1Ax+/6wMfinUDH7/tgx+KdQM"
    "fv/ADH4p1Ax+/8oMfinUDH7/1Ax+KdQMfv/eDH4p1Ax+/+gMfinUDH7/8gx+KdQMfv/8DH4p1Ax/AAYMfinUDH8AEAx+KdQMfwAa"
    "DH4p1AAEFbEAf38BNAx+KfgMfwE+DH4qHAx/AUgMfipADH8BUgx+KmQMfwFcDH4qiAx/AWYMfiqsDH8BcAx+KtAMfwF6DH4q9Ax/"
    "AYQMfisYDH8Bjgx+KzwMfwGYDH4rYAx/AaIMfiuEDH8BrAx+K6gMfwG2DH4rzAx/AcAMfivwDH8Bygx+LBQABBY5AId/AdQMfiwU"
    "DH8B3gx+LBQMfwHoDH4sFAx/AfIMfiwUDH8B/Ax+LBQMfwIGDH4sFAx/AhAMfiwUDH8CGgx+LBQMfwIkDH4sFEx/AhoMfiwUTH8C"
    "EAx+LBRMfwIGDH4sFEx/AfwMfiwUTH8B8gx+LBRMfwHoDH4sFEx/Ad4MfiwUTH8B1Ax+LBQABBo9AH9/A0gMfiw4DH8DWgx+LEwM"
    "fwNsDH4sYAx/A34Mfix0DH8DkAx+LIgMfwOiDH4snAx/A7QMfiywDH8Dxgx+LMQMfwPYDH4s2Ax/A+oMfizsDH8D/Ax+LQAMfwQO"
    "DH4tFAx/BCAMfi0oDH8EMgx+LTwMfwREDH4tUAx/BFYMfi1kAAQaxQH/fwRoDH8JTAx/BHoMfwlwDH8EjAx/CZQMfwSeDH8JuAx/"
    "BLAMfwncDH8Ewgx/CgAMfwTUDH8KJAx/BOYMfwpIDH8E+Ax/CmwMfwUKDH8KkAx/BRwMfwq0DH8FLgx/CtgMfwVADH8K/Ax/BVIM"
    "fwsgDH8FZAx/C0QMfwV2DH8LaAx/BYgMfwuMDH8Fmgx/C7AMfwWsDH8L1Ax/Bb4Mfwv4DH8F0Ax/DBwMfwXiDH8MQAx/BfQMfwxk"
    "DH8GBgx/DIgMfwYYDH8MrAx/BioMfwzQDH8GPAx/DPQMfwZODH8NGAx/BmAMfw08DH8Gcgx/DWAMfwaEDH8NhAx/BpYMfw2oDH8G"
    "qAx/DcxMfwaWDH8NqEx/BoQMfw2ETH8Gcgx/DWBMfwZgDH8NPEx/Bk4Mfw0YTH8GPAx/DPRMfwYqDH8M0Ex/BhgMfwysTH8GBgx/"
    "DIhMfwX0DH8MZEx/BeIMfwxATH8F0Ax/DBxMfwW+DH8L+Ex/BawMfwvUTH8Fmgx/C7BMfwWIDH8LjEx/BXYMfwtoTH8FZAx/C0RM"
    "fwVSDH8LIEx/BUAMfwr8TH8FLgx/CthMfwUcDH8KtEx/BQoMfwqQTH8E+Ax/CmxMfwTmDH8KSEx/BNQMfwokTH8Ewgx/CgBMfwSw"
    "DH8J3Ex/BJ4Mfwm4TH8EjAx/CZRMfwR6DH8JcAAEIpEAf38N8Ax+FFAMfw4CDH4UUAx/DhQMfhRQDH8OJgx+FFAMfw44DH4UUAx/"
    "DkoMfhRQDH8OXAx+FFAMfw5uDH4UUAx/DoAMfhRQDH8Okgx+FFAMfw6kDH4UUAx/DrYMfhRQDH8OyAx+FFAMfw7aDH4UUAx/DuwM"
    "fhRQDH8O/gx+FFAABCoVAgd/ECAMfhRQDH8QKgx+FFAMfxA0DH4UUAx/ED4MfhRQDH8QSAx+FFAMfxBSDH4UUAx/EFwMfhRQDH8Q"
    "Zgx+FFAMfxBwDH4UUAx/EHoMfhRQDH8QhAx+FFAMfxCODH4UUAx/EJgMfhRQDH8Qogx+FFAMfxCsDH4UUAx/ELYMfhRQDH8QwAx+"
    "FFAMfxDKDH4UUAx/ENQMfhRQDH8Q3gx+FFAMfxDoDH4UUAx/EPIMfhRQDH8Q/Ax+FFAMfxEGDH4UUAx/ERAMfhRQDH8RGgx+FFAM"
    "fxEkDH4UUAx/ES4MfhRQDH8ROAx+FFAMfxFCDH4UUAx/EUwMfhRQDH8RVgx+FFAMfxFgDH4UUEx/EVYMfhRQTH8RTAx+FFBMfxFC"
    "DH4UUEx/ETgMfhRQTH8RLgx+FFBMfxEkDH4UUEx/ERoMfhRQTH8REAx+FFBMfxEGDH4UUEx/EPwMfhRQTH8Q8gx+FFBMfxDoDH4U"
    "UEx/EN4MfhRQTH8Q1Ax+FFBMfxDKDH4UUEx/EMAMfhRQTH8Qtgx+FFBMfxCsDH4UUEx/EKIMfhRQTH8QmAx+FFBMfxCODH4UUEx/"
    "EIQMfhRQTH8Qegx+FFBMfxBwDH4UUEx/EGYMfhRQTH8QXAx+FFBMfxBSDH4UUEx/EEgMfhRQTH8QPgx+FFBMfxA0DH4UUEx/ECoM"
    "fhRQTH8QIAx+FFAABCwlAgd/EWoMfhRQDH8RdAx+FFAMfxF+DH4UUAx/EYgMfhRQDH8Rkgx+FFAMfxGcDH4UUAx/EaYMfhRQDH8R"
    "sAx+FFAMfxG6DH4UUAx/EcQMfhRQDH8Rzgx+FFAMfxHYDH4UUAx/EeIMfhRQDH8R7Ax+FFAMfxH2DH4UUAx/EgAMfhRQDH8SCgx+"
    "FFAMfxIUDH4UUAx/Eh4MfhRQDH8SKAx+FFAMfxIyDH4UUAx/EjwMfhRQDH8SRgx+FFAMfxJQDH4UUAx/EloMfhRQDH8SZAx+FFAM"
    "fxJuDH4UUAx/EngMfhRQDH8Sggx+FFAMfxKMDH4UUAx/EpYMfhRQDH8SoAx+FFAMfxKqDH4UUEx/EqAMfhRQTH8Slgx+FFBMfxKM"
    "DH4UUEx/EoIMfhRQTH8SeAx+FFBMfxJuDH4UUEx/EmQMfhRQTH8SWgx+FFBMfxJQDH4UUEx/EkYMfhRQTH8SPAx+FFBMfxIyDH4U"
    "UEx/EigMfhRQTH8SHgx+FFBMfxIUDH4UUEx/EgoMfhRQTH8SAAx+FFBMfxH2DH4UUEx/EewMfhRQTH8R4gx+FFBMfxHYDH4UUEx/"
    "Ec4MfhRQTH8RxAx+FFBMfxG6DH4UUEx/EbAMfhRQTH8Rpgx+FFBMfxGcDH4UUEx/EZIMfhRQTH8RiAx+FFBMfxF+DH4UUEx/EXQM"
    "fhRQTH8Ragx+FFAABC41Agd/ErQMfhRQDH8Svgx+FFAMfxLIDH4UUAx/EtIMfhRQDH8S3Ax+FFAMfxLmDH4UUAx/EvAMfhRQDH8S"
    "+gx+FFAMfxMEDH4UUAx/Ew4MfhRQDH8TGAx+FFAMfxMiDH4UUAx/EywMfhRQDH8TNgx+FFAMfxNADH4UUAx/E0oMfhRQDH8TVAx+"
    "FFAMfxNeDH4UUAx/E2gMfhRQDH8Tcgx+FFAMfxN8DH4UUAx/E4YMfhRQDH8TkAx+FFAMfxOaDH4UUAx/E6QMfhRQDH8Trgx+FFAM"
    "fxO4DH4UUAx/E8IMfhRQDH8TzAx+FFAMfxPWDH4UUAx/E+AMfhRQDH8T6gx+FFAMfxP0DH4UUEx/E+oMfhRQTH8T4Ax+FFBMfxPW"
    "DH4UUEx/E8wMfhRQTH8Twgx+FFBMfxO4DH4UUEx/E64MfhRQTH8TpAx+FFBMfxOaDH4UUEx/E5AMfhRQTH8Thgx+FFBMfxN8DH4U"
    "UEx/E3IMfhRQTH8TaAx+FFBMfxNeDH4UUEx/E1QMfhRQTH8TSgx+FFBMfxNADH4UUEx/EzYMfhRQTH8TLAx+FFBMfxMiDH4UUEx/"
    "ExgMfhRQTH8TDgx+FFBMfxMEDH4UUEx/EvoMfhRQTH8S8Ax+FFBMfxLmDH4UUEx/EtwMfhRQTH8S0gx+FFBMfxLIDH4UUEx/Er4M"
    "fhRQTH8StAx+FFAABDBFAgd/E/4MfhRQDH8UCAx+FFAMfxQSDH4UUAx/FBwMfhRQDH8UJgx+FFAMfxQwDH4UUAx/FDoMfhRQDH8U"
    "RAx+FFAMfxRODH4UUAx/FFgMfhRQDH8UYgx+FFAMfxRsDH4UUAx/FHYMfhRQDH8UgAx+FFAMfxSKDH4UUAx/FJQMfhRQDH8Ungx+"
    "FFAMfxSoDH4UUAx/FLIMfhRQDH8UvAx+FFAMfxTGDH4UUAx/FNAMfhRQDH8U2gx+FFAMfxTkDH4UUAx/FO4MfhRQDH8U+Ax+FFAM"
    "fxUCDH4UUAx/FQwMfhRQDH8VFgx+FFAMfxUgDH4UUAx/FSoMfhRQDH8VNAx+FFAMfxU+DH4UUEx/FTQMfhRQTH8VKgx+FFBMfxUg"
    "DH4UUEx/FRYMfhRQTH8VDAx+FFBMfxUCDH4UUEx/FPgMfhRQTH8U7gx+FFBMfxTkDH4UUEx/FNoMfhRQTH8U0Ax+FFBMfxTGDH4U"
    "UEx/FLwMfhRQTH8Usgx+FFBMfxSoDH4UUEx/FJ4MfhRQTH8UlAx+FFBMfxSKDH4UUEx/FIAMfhRQTH8Udgx+FFBMfxRsDH4UUEx/"
    "FGIMfhRQTH8UWAx+FFBMfxRODH4UUEx/FEQMfhRQTH8UOgx+FFBMfxQwDH4UUEx/FCYMfhRQTH8UHAx+FFBMfxQSDH4UUEx/FAgM"
    "fhRQTH8T/gx+FFAABDJVAgd/FUgMfhRQDH8VUgx+FFAMfxVcDH4UUAx/FWYMfhRQDH8VcAx+FFAMfxV6DH4UUAx/FYQMfhRQDH8V"
    "jgx+FFAMfxWYDH4UUAx/FaIMfhRQDH8VrAx+FFAMfxW2DH4UUAx/FcAMfhRQDH8Vygx+FFAMfxXUDH4UUAx/Fd4MfhRQDH8V6Ax+"
    "FFAMfxXyDH4UUAx/FfwMfhRQDH8WBgx+FFAMfxYQDH4UUAx/FhoMfhRQDH8WJAx+FFAMfxYuDH4UUAx/FjgMfhRQDH8WQgx+FFAM"
    "fxZMDH4UUAx/FlYMfhRQDH8WYAx+FFAMfxZqDH4UUAx/FnQMfhRQDH8Wfgx+FFAMfxaIDH4UUEx/Fn4MfhRQTH8WdAx+FFBMfxZq"
    "DH4UUEx/FmAMfhRQTH8WVgx+FFBMfxZMDH4UUEx/FkIMfhRQTH8WOAx+FFBMfxYuDH4UUEx/FiQMfhRQTH8WGgx+FFBMfxYQDH4U"
    "UEx/FgYMfhRQTH8V/Ax+FFBMfxXyDH4UUEx/FegMfhRQTH8V3gx+FFBMfxXUDH4UUEx/FcoMfhRQTH8VwAx+FFBMfxW2DH4UUEx/"
    "FawMfhRQTH8Vogx+FFBMfxWYDH4UUEx/FY4MfhRQTH8VhAx+FFBMfxV6DH4UUEx/FXAMfhRQTH8VZgx+FFBMfxVcDH4UUEx/FVIM"
    "fhRQTH8VSAx+FFAABDUFAH9/IOQMfhRQDH8g7gx+FFAMfyD4DH4UUAx/IQIMfhRQDH8hDAx+FFAMfyEWDH4UUAx/ISAMfhRQDH8h"
    "Kgx+FFAMfyE0DH4UUAx/IT4MfhRQDH8hSAx+FFAMfyFSDH4UUAx/IVwMfhRQDH8hZgx+FFAMfyFwDH4UUAx/IXoMfhRQAAQ2LQB/"
    "fyIMDH4UUAx/IhYMfhRQDH8iIAx+FFAMfyIqDH4UUAx/IjQMfhRQDH8iPgx+FFAMfyJIDH4UUAx/IlIMfhRQDH8iXAx+FFAMfyJm"
    "DH4UUAx/InAMfhRQDH8iegx+FFAMfyKEDH4UUAx/Io4MfhRQDH8imAx+FFAMfyKiDH4UUAAEN/UA/38jNAx+FFAMfyM+DH4UUAx/"
    "I0gMfhRQDH8jUgx+FFAMfyNcDH4UUAx/I2YMfhRQDH8jcAx+FFAMfyN6DH4UUAx/I4QMfhRQDH8jjgx+FFAMfyOYDH4UUAx/I6IM"
    "fhRQDH8jrAx+FFAMfyO2DH4UUAx/I8AMfhRQDH8jygx+FFAMfyPUDH4UUAx/I94MfhRQDH8j6Ax+FFAMfyPyDH4UUAx/I/wMfhRQ"
    "DH8kBgx+FFAMfyQQDH4UUAx/JBoMfhRQDH8kJAx+FFAMfyQuDH4UUAx/JDgMfhRQDH8kQgx+FFAMfyRMDH4UUAx/JFYMfhRQDH8k"
    "YAx+FFAMfyRqDH4UUAAEPLEAC34XaAx+F4wMfhdkAARWKQArfn+0AAAABQx+gkgAAAAFDH6E3AAAAAkMfoTcAAAACQx+hNwAAAAJ"
    "DH6E3AAEWQ0AA346pAAEWR0AA348DAAEWS0AA349tAAEWT0AA347JAAEWU0AA36KSAAEWV0AA36K0AAEWW0AA36NeAAEWX0AA346"
    "tAAEWY0AA346xAAEWZ0AA35BMAAEWa0AA35EyAAEWb0AA35FUAAEWc0AA35F2AAEWd0AA35GgAAEWe0AA35fSAAEWf0AA35aKAAE"
    "Wg0AA35auAAEWh0AA35TOAAEWi0AA35UQAAEWj0AA35VSAAEWk0AA35WUAAEWl0AA35PmAAEWm0AA35QoAAEWn0AA35RqAAEWo0A"
    "A35ScAAEWp0AA35hBAAEWq0AA35hlAAEWr0AA35zhAAEWs0AA351jAAEWt0AA353lAAEWu0AA355nAAEWv0AA357pAAEWw0AA359"
    "rAAEWx0AA34/XAAEWy0AA3698AAEX6UAB346bAx+F2gABF+1AAd+On4MfheMAARfxQAHfjqQDH4XZAAEYCUAP3461Ax+FFAMfjre"
    "DH4UUAx+OugMfhRQDH468gx+FFAMfjr8DH4UUAx+OwYMfhRQDH47EAx+FFAMfjsaDH4UUAAEYQ0Af347bAx+FFAMfjt2DH4UUAx+"
    "O4AMfhRQDH47igx+FFAMfjuUDH4UUAx+O54MfhRQDH47qAx+FFAMfjuyDH4UUAx+O7wMfhRQDH47xgx+FFAMfjvQDH4UUAx+O9oM"
    "fhRQDH475Ax+FFAMfjvuDH4UUAx+O/gMfhRQDH48Agx+FFAABGK1AH9+PJQMfhRQDH48ngx+FFAMfjyoDH4UUAx+PLIMfhRQDH48"
    "vAx+FFAMfjzGDH4UUAx+PNAMfhRQDH482gx+FFAMfjzkDH4UUAx+PO4MfhRQDH48+Ax+FFAMfj0CDH4UUAx+PQwMfhRQDH49Fgx+"
    "FFAMfj0gDH4UUAx+PSoMfhRQAARkXQB/fj48DH4UUAx+PkYMfhRQDH4+UAx+FFAMfj5aDH4UUAx+PmQMfhRQDH4+bgx+FFAMfj54"
    "DH4UUAx+PoIMfhRQDH4+jAx+FFAMfj6WDH4UUAx+PqAMfhRQDH4+qgx+FFAMfj60DH4UUAx+Pr4MfhRQDH4+yAx+FFAMfj7SDH4U"
    "UAAEZjEBB34/5Ax+F7wMfj/uDH4XvAx+P/gMfhe8DH5AAgx+F7wMfkAMDH4XvAx+QBYMfhe8DH5AIAx+F7wMfkAqDH4XvAx+QDQM"
    "fhe8DH5APgx+F7wMfkBIDH4XvAx+QFIMfhe8DH5AXAx+F7wMfkBmDH4XvAx+QHAMfhe8DH5Aegx+F7wMfkCEDH4XvAx+QI4Mfhe8"
    "DH5AmAx+F7wMfkCiDH4XvAx+QKwMfhe8DH5Atgx+F7wMfkDADH4XvAx+QMoMfhe8DH5A1Ax+F7wMfkDeDH4XvAx+QOgMfhe8DH5A"
    "8gx+F7wMfkD8DH4XvAx+QQYMfhe8DH5BEAx+F7wMfkEaDH4XvAx+QSQMfhe8AARpyQB/fkJADH4qcAx+QlIMfiqEDH5CZAx+KpgM"
    "fkJ2DH4qrAx+QogMfirADH5Cmgx+KtQMfkKsDH4q6Ax+Qr4Mfir8DH5C0Ax+KxAMfkLiDH4rJAx+QvQMfis4DH5DBgx+K0wMfkMY"
    "DH4rYAx+QyoMfit0DH5DPAx+K4gMfkNODH4rnAAEalEAf35CQAx+KnBMfkJSDH4qhEx+QmQMfiqYTH5Cdgx+KqxMfkKIDH4qwEx+"
    "QpoMfirUTH5CrAx+KuhMfkK+DH4q/Ex+QtAMfisQTH5C4gx+KyRMfkL0DH4rOEx+QwYMfitMTH5DGAx+K2BMfkMqDH4rdEx+QzwM"
    "fiuITH5DTgx+K5wABGrZAJ9+Q2AMfiuwDH5Dcgx+K9QMfkOEDH4r+Ax+Q5YMfiwcDH5DqAx+LEAMfkO6DH4sZAx+Q8wMfiyIDH5D"
    "3gx+LKwMfkPwDH4s0Ax+RAIMfiz0DH5EFAx+LRgMfkQmDH4tPAx+RDgMfi1gDH5ESgx+LYQMfkRcDH4tqAx+RG4Mfi3MDH5EgAx+"
    "LfAMfkSSDH4uFAx+RKQMfi44DH5Etgx+LlwABGuBAJ9+Q2AMfiuwTH5Dcgx+K9RMfkOEDH4r+Ex+Q5YMfiwcTH5DqAx+LEBMfkO6"
    "DH4sZEx+Q8wMfiyITH5D3gx+LKxMfkPwDH4s0Ex+RAIMfiz0TH5EFAx+LRhMfkQmDH4tPEx+RDgMfi1gTH5ESgx+LYRMfkRcDH4t"
    "qEx+RG4Mfi3MTH5EgAx+LfBMfkSSDH4uFEx+RKQMfi44TH5Etgx+LlwABHSZAP9+S6gMfh+QDH5Lugx+H7QMfkvMDH4f2Ax+S94M"
    "fh/8DH5L8Ax+ICAMfkwCDH4gRAx+TBQMfiBoDH5MJgx+IIwMfkw4DH4gsAx+TEoMfiDUDH5MXAx+IPgMfkxuDH4hHAx+TIAMfiFA"
    "DH5Mkgx+IWQMfkykDH4hiAx+TLYMfiGsDH5MyAx+IdAMfkzaDH4h9Ax+TOwMfiIYDH5M/gx+IjwMfk0QDH4iYAx+TSIMfiKEDH5N"
    "NAx+IqgMfk1GDH4izAx+TVgMfiLwDH5Nagx+IxQMfk18DH4jOAx+TY4MfiNcDH5NoAx+I4AMfk2yDH4jpAx+TcQMfiPIDH5N1gx+"
    "I+wABHWhAP9+S6gMfh+QTH5Lugx+H7RMfkvMDH4f2Ex+S94Mfh/8TH5L8Ax+ICBMfkwCDH4gREx+TBQMfiBoTH5MJgx+IIxMfkw4"
    "DH4gsEx+TEoMfiDUTH5MXAx+IPhMfkxuDH4hHEx+TIAMfiFATH5Mkgx+IWRMfkykDH4hiEx+TLYMfiGsTH5MyAx+IdBMfkzaDH4h"
    "9Ex+TOwMfiIYTH5M/gx+IjxMfk0QDH4iYEx+TSIMfiKETH5NNAx+IqhMfk1GDH4izEx+TVgMfiLwTH5Nagx+IxRMfk18DH4jOEx+"
    "TY4MfiNcTH5NoAx+I4BMfk2yDH4jpEx+TcQMfiPITH5N1gx+I+wABHapAL9+TegMfiQQDH5N+gx+JFQMfk4MDH4kmAx+Th4MfiTc"
    "DH5OMAx+JSAMfk5CDH4lZAx+TlQMfiWoDH5OZgx+JewMfk54DH4mMAx+TooMfiZ0DH5OnAx+JrgMfk6uDH4m/Ax+TsAMfidADH5O"
    "0gx+J4QMfk7kDH4nyAx+TvYMfigMDH5PCAx+KFAMfk8aDH4olAx+TywMfijYDH5PPgx+KRwMfk9QDH4pYAx+T2IMfimkDH5PdAx+"
    "KegMfk+GDH4qLAAEd3EAv35N6Ax+JBBMfk36DH4kVEx+TgwMfiSYTH5OHgx+JNxMfk4wDH4lIEx+TkIMfiVkTH5OVAx+JahMfk5m"
    "DH4l7Ex+TngMfiYwTH5Oigx+JnRMfk6cDH4muEx+Tq4Mfib8TH5OwAx+J0BMfk7SDH4nhEx+TuQMfifITH5O9gx+KAxMfk8IDH4o"
    "UEx+TxoMfiiUTH5PLAx+KNhMfk8+DH4pHEx+T1AMfilgTH5PYgx+KaRMfk90DH4p6Ex+T4YMfiosAAR4OQD/fkcoDH5XWAx+RzoM"
    "fldsDH5HTAx+V4AMfkdeDH5XlAx+R3AMfleoDH5Hggx+V7wMfkeUDH5X0Ax+R6YMflfkDH5HuAx+V/gMfkfKDH5YDAx+R9wMflgg"
    "DH5H7gx+WDQMfkgADH5YSAx+SBIMflhcDH5IJAx+WHAMfkg2DH5YhAx+SEgMfliYDH5IWgx+WKwMfkhsDH5YwAx+SH4MfljUDH5I"
    "kAx+WOgMfkiiDH5Y/Ax+SLQMflkQDH5Ixgx+WSQMfkjYDH5ZOAx+SOoMfllMDH5I/Ax+WWAMfkkODH5ZdAx+SSAMflmIDH5JMgx+"
    "WZwMfklEDH5ZsAx+SVYMflnEAAR5QQD/fkcoDH5XWEx+RzoMfldsTH5HTAx+V4BMfkdeDH5XlEx+R3AMfleoTH5Hggx+V7xMfkeU"
    "DH5X0Ex+R6YMflfkTH5HuAx+V/hMfkfKDH5YDEx+R9wMflggTH5H7gx+WDRMfkgADH5YSEx+SBIMflhcTH5IJAx+WHBMfkg2DH5Y"
    "hEx+SEgMfliYTH5IWgx+WKxMfkhsDH5YwEx+SH4MfljUTH5IkAx+WOhMfkiiDH5Y/Ex+SLQMflkQTH5Ixgx+WSRMfkjYDH5ZOEx+"
    "SOoMfllMTH5I/Ax+WWBMfkkODH5ZdEx+SSAMflmITH5JMgx+WZxMfklEDH5ZsEx+SVYMflnEAAR6SQD/fkloDH4ZEAx+SXoMfhlE"
    "DH5JjAx+GXgMfkmeDH4ZrAx+SbAMfhngDH5Jwgx+GhQMfknUDH4aSAx+SeYMfhp8DH5J+Ax+GrAMfkoKDH4a5Ax+ShwMfhsYDH5K"
    "Lgx+G0wMfkpADH4bgAx+SlIMfhu0DH5KZAx+G+gMfkp2DH4cHAx+SogMfhxQDH5Kmgx+HIQMfkqsDH4cuAx+Sr4MfhzsDH5K0Ax+"
    "HSAMfkriDH4dVAx+SvQMfh2IDH5LBgx+HbwMfksYDH4d8Ax+SyoMfh4kDH5LPAx+HlgMfktODH4ejAx+S2AMfh7ADH5Lcgx+HvQM"
    "fkuEDH4fKAx+S5YMfh9cAAR7UQD/fkloDH4ZEEx+SXoMfhlETH5JjAx+GXhMfkmeDH4ZrEx+SbAMfhngTH5Jwgx+GhRMfknUDH4a"
    "SEx+SeYMfhp8TH5J+Ax+GrBMfkoKDH4a5Ex+ShwMfhsYTH5KLgx+G0xMfkpADH4bgEx+SlIMfhu0TH5KZAx+G+hMfkp2DH4cHEx+"
    "SogMfhxQTH5Kmgx+HIRMfkqsDH4cuEx+Sr4MfhzsTH5K0Ax+HSBMfkriDH4dVEx+SvQMfh2ITH5LBgx+HbxMfksYDH4d8Ex+SyoM"
    "fh4kTH5LPAx+HlhMfktODH4ejEx+S2AMfh7ATH5Lcgx+HvRMfkuEDH4fKEx+S5YMfh9cAAR/KQA/flnYDH4UUAx+WeIMfhRQDH5Z"
    "7Ax+FFAMfln2DH4UUAx+WgAMfhRQDH5aCgx+FFAMfloUDH4UUAx+Wh4MfhRQAAR/uQA/flnYDH4UUEx+WeIMfhRQTH5Z7Ax+FFBM"
    "fln2DH4UUEx+WgAMfhRQTH5aCgx+FFBMfloUDH4UUEx+Wh4MfhRQAASESQB/fl6oDH4X0Ax+XrIMfhfkDH5evAx+F/gMfl7GDH4Y"
    "DAx+XtAMfhggDH5e2gx+GDQMfl7kDH4YSAx+Xu4MfhhcDH5e+Ax+GHAMfl8CDH4YhAx+XwwMfhiYDH5fFgx+GKwMfl8gDH4YwAx+"
    "XyoMfhjUDH5fNAx+GOgMfl8+DH4Y/AAEhgUAh35f0Ax+YiQMfl/iDH5iWAx+X/QMfmKMDH5gBgx+YsAMfmAYDH5i9Ax+YCoMfmMo"
    "DH5gPAx+Y1wMfmBODH5jkAx+YGAMfmPEDH5gcgx+Y/gMfmCEDH5kLAx+YJYMfmRgDH5gqAx+ZJQMfmC6DH5kyAx+YMwMfmT8DH5g"
    "3gx+ZTAMfmDwDH5lZAAEhpUAh35f0Ax+YiRMfl/iDH5iWEx+X/QMfmKMTH5gBgx+YsBMfmAYDH5i9Ex+YCoMfmMoTH5gPAx+Y1xM"
    "fmBODH5jkEx+YGAMfmPETH5gcgx+Y/hMfmCEDH5kLEx+YJYMfmRgTH5gqAx+ZJRMfmC6DH5kyEx+YMwMfmT8TH5g3gx+ZTBMfmDw"
    "DH5lZAAEmIUB/35lmAx+f7QMfmWqDH5/yAx+ZbwMfn/cDH5lzgx+f/AMfmXgDH6ABAx+ZfIMfoAYDH5mBAx+gCwMfmYWDH6AQAx+"
    "ZigMfoBUDH5mOgx+gGgMfmZMDH6AfAx+Zl4MfoCQDH5mcAx+gKQMfmaCDH6AuAx+ZpQMfoDMDH5mpgx+gOAMfma4DH6A9Ax+ZsoM"
    "foEIDH5m3Ax+gRwMfmbuDH6BMAx+ZwAMfoFEDH5nEgx+gVgMfmckDH6BbAx+ZzYMfoGADH5nSAx+gZQMfmdaDH6BqAx+Z2wMfoG8"
    "DH5nfgx+gdAMfmeQDH6B5Ax+Z6IMfoH4DH5ntAx+ggwMfmfGDH6CIAx+Z9gMfoI0TH5nxgx+giBMfme0DH6CDEx+Z6IMfoH4TH5n"
    "kAx+geRMfmd+DH6B0Ex+Z2wMfoG8TH5nWgx+gahMfmdIDH6BlEx+ZzYMfoGATH5nJAx+gWxMfmcSDH6BWEx+ZwAMfoFETH5m7gx+"
    "gTBMfmbcDH6BHEx+ZsoMfoEITH5muAx+gPRMfmamDH6A4Ex+ZpQMfoDMTH5mggx+gLhMfmZwDH6ApEx+Zl4MfoCQTH5mTAx+gHxM"
    "fmY6DH6AaEx+ZigMfoBUTH5mFgx+gEBMfmYEDH6ALEx+ZfIMfoAYTH5l4Ax+gARMfmXODH5/8Ex+ZbwMfn/cTH5lqgx+f8gABJqN"
    "Af9+Z+oMfoJIDH5n/Ax+glwMfmgODH6CcAx+aCAMfoKEDH5oMgx+gpgMfmhEDH6CrAx+aFYMfoLADH5oaAx+gtQMfmh6DH6C6Ax+"
    "aIwMfoL8DH5ongx+gxAMfmiwDH6DJAx+aMIMfoM4DH5o1Ax+g0wMfmjmDH6DYAx+aPgMfoN0DH5pCgx+g4gMfmkcDH6DnAx+aS4M"
    "foOwDH5pQAx+g8QMfmlSDH6D2Ax+aWQMfoPsDH5pdgx+hAAMfmmIDH6EFAx+aZoMfoQoDH5prAx+hDwMfmm+DH6EUAx+adAMfoRk"
    "DH5p4gx+hHgMfmn0DH6EjAx+agYMfoSgDH5qGAx+hLQMfmoqDH6EyEx+ahgMfoS0TH5qBgx+hKBMfmn0DH6EjEx+aeIMfoR4TH5p"
    "0Ax+hGRMfmm+DH6EUEx+aawMfoQ8TH5pmgx+hChMfmmIDH6EFEx+aXYMfoQATH5pZAx+g+xMfmlSDH6D2Ex+aUAMfoPETH5pLgx+"
    "g7BMfmkcDH6DnEx+aQoMfoOITH5o+Ax+g3RMfmjmDH6DYEx+aNQMfoNMTH5owgx+gzhMfmiwDH6DJEx+aJ4MfoMQTH5ojAx+gvxM"
    "fmh6DH6C6Ex+aGgMfoLUTH5oVgx+gsBMfmhEDH6CrEx+aDIMfoKYTH5oIAx+goRMfmgODH6CcEx+Z/wMfoJcAASclQH/fmo8DH6E"
    "3Ax+ak4MfoUADH5qYAx+hSQMfmpyDH6FSAx+aoQMfoVsDH5qlgx+hZAMfmqoDH6FtAx+aroMfoXYDH5qzAx+hfwMfmreDH6GIAx+"
    "avAMfoZEDH5rAgx+hmgMfmsUDH6GjAx+ayYMfoawDH5rOAx+htQMfmtKDH6G+Ax+a1wMfoccDH5rbgx+h0AMfmuADH6HZAx+a5IM"
    "foeIDH5rpAx+h6wMfmu2DH6H0Ax+a8gMfof0DH5r2gx+iBgMfmvsDH6IPAx+a/4MfohgDH5sEAx+iIQMfmwiDH6IqAx+bDQMfojM"
    "DH5sRgx+iPAMfmxYDH6JFAx+bGoMfok4DH5sfAx+iVxMfmxqDH6JOEx+bFgMfokUTH5sRgx+iPBMfmw0DH6IzEx+bCIMfoioTH5s"
    "EAx+iIRMfmv+DH6IYEx+a+wMfog8TH5r2gx+iBhMfmvIDH6H9Ex+a7YMfofQTH5rpAx+h6xMfmuSDH6HiEx+a4AMfodkTH5rbgx+"
    "h0BMfmtcDH6HHEx+a0oMfob4TH5rOAx+htRMfmsmDH6GsEx+axQMfoaMTH5rAgx+hmhMfmrwDH6GREx+at4MfoYgTH5qzAx+hfxM"
    "fmq6DH6F2Ex+aqgMfoW0TH5qlgx+hZBMfmqEDH6FbEx+anIMfoVITH5qYAx+hSRMfmpODH6FAAAEnp0B/35sjgx+hNwMfmygDH6F"
    "AAx+bLIMfoUkDH5sxAx+hUgMfmzWDH6FbAx+bOgMfoWQDH5s+gx+hbQMfm0MDH6F2Ax+bR4MfoX8DH5tMAx+hiAMfm1CDH6GRAx+"
    "bVQMfoZoDH5tZgx+howMfm14DH6GsAx+bYoMfobUDH5tnAx+hvgMfm2uDH6HHAx+bcAMfodADH5t0gx+h2QMfm3kDH6HiAx+bfYM"
    "foesDH5uCAx+h9AMfm4aDH6H9Ax+biwMfogYDH5uPgx+iDwMfm5QDH6IYAx+bmIMfoiEDH5udAx+iKgMfm6GDH6IzAx+bpgMfojw"
    "DH5uqgx+iRQMfm68DH6JOAx+bs4MfolcTH5uvAx+iThMfm6qDH6JFEx+bpgMfojwTH5uhgx+iMxMfm50DH6IqEx+bmIMfoiETH5u"
    "UAx+iGBMfm4+DH6IPEx+biwMfogYTH5uGgx+h/RMfm4IDH6H0Ex+bfYMfoesTH5t5Ax+h4hMfm3SDH6HZEx+bcAMfodATH5trgx+"
    "hxxMfm2cDH6G+Ex+bYoMfobUTH5teAx+hrBMfm1mDH6GjEx+bVQMfoZoTH5tQgx+hkRMfm0wDH6GIEx+bR4MfoX8TH5tDAx+hdhM"
    "fmz6DH6FtEx+bOgMfoWQTH5s1gx+hWxMfmzEDH6FSEx+bLIMfoUkTH5soAx+hQAABKClAf9+buAMfoTcDH5u8gx+hQAMfm8EDH6F"
    "JAx+bxYMfoVIDH5vKAx+hWwMfm86DH6FkAx+b0wMfoW0DH5vXgx+hdgMfm9wDH6F/Ax+b4IMfoYgDH5vlAx+hkQMfm+mDH6GaAx+"
    "b7gMfoaMDH5vygx+hrAMfm/cDH6G1Ax+b+4Mfob4DH5wAAx+hxwMfnASDH6HQAx+cCQMfodkDH5wNgx+h4gMfnBIDH6HrAx+cFoM"
    "fofQDH5wbAx+h/QMfnB+DH6IGAx+cJAMfog8DH5wogx+iGAMfnC0DH6IhAx+cMYMfoioDH5w2Ax+iMwMfnDqDH6I8Ax+cPwMfokU"
    "DH5xDgx+iTgMfnEgDH6JXEx+cQ4Mfok4TH5w/Ax+iRRMfnDqDH6I8Ex+cNgMfojMTH5wxgx+iKhMfnC0DH6IhEx+cKIMfohgTH5w"
    "kAx+iDxMfnB+DH6IGEx+cGwMfof0TH5wWgx+h9BMfnBIDH6HrEx+cDYMfoeITH5wJAx+h2RMfnASDH6HQEx+cAAMfoccTH5v7gx+"
    "hvhMfm/cDH6G1Ex+b8oMfoawTH5vuAx+hoxMfm+mDH6GaEx+b5QMfoZETH5vggx+hiBMfm9wDH6F/Ex+b14MfoXYTH5vTAx+hbRM"
    "fm86DH6FkEx+bygMfoVsTH5vFgx+hUhMfm8EDH6FJEx+bvIMfoUAAASirQH/fnEyDH6E3Ax+cUQMfoUADH5xVgx+hSQMfnFoDH6F"
    "SAx+cXoMfoVsDH5xjAx+hZAMfnGeDH6FtAx+cbAMfoXYDH5xwgx+hfwMfnHUDH6GIAx+ceYMfoZEDH5x+Ax+hmgMfnIKDH6GjAx+"
    "chwMfoawDH5yLgx+htQMfnJADH6G+Ax+clIMfoccDH5yZAx+h0AMfnJ2DH6HZAx+cogMfoeIDH5ymgx+h6wMfnKsDH6H0Ax+cr4M"
    "fof0DH5y0Ax+iBgMfnLiDH6IPAx+cvQMfohgDH5zBgx+iIQMfnMYDH6IqAx+cyoMfojMDH5zPAx+iPAMfnNODH6JFAx+c2AMfok4"
    "DH5zcgx+iVxMfnNgDH6JOEx+c04MfokUTH5zPAx+iPBMfnMqDH6IzEx+cxgMfoioTH5zBgx+iIRMfnL0DH6IYEx+cuIMfog8TH5y"
    "0Ax+iBhMfnK+DH6H9Ex+cqwMfofQTH5ymgx+h6xMfnKIDH6HiEx+cnYMfodkTH5yZAx+h0BMfnJSDH6HHEx+ckAMfob4TH5yLgx+"
    "htRMfnIcDH6GsEx+cgoMfoaMTH5x+Ax+hmhMfnHmDH6GREx+cdQMfoYgTH5xwgx+hfxMfnGwDH6F2Ex+cZ4MfoW0TH5xjAx+hZBM"
    "fnF6DH6FbEx+cWgMfoVITH5xVgx+hSRMfnFEDH6FAAAEr0kAf36JgAx+FFAMfomKDH4UUAx+iZQMfhRQDH6Jngx+FFAMfomoDH4U"
    "UAx+ibIMfhRQDH6JvAx+FFAMfonGDH4UUAx+idAMfhRQDH6J2gx+FFAMfonkDH4UUAx+ie4MfhRQDH6J+Ax+FFAMfooCDH4UUAx+"
    "igwMfhRQDH6KFgx+FFAABK/RAB9+iiAMfhRQDH6KKgx+FFAMfoo0DH4UUAx+ij4MfhRQAASyeQH/for4DH4UUAx+iwIMfhRQDH6L"
    "DAx+FFAMfosWDH4UUAx+iyAMfhRQDH6LKgx+FFAMfos0DH4UUAx+iz4MfhRQDH6LSAx+FFAMfotSDH4UUAx+i1wMfhRQDH6LZgx+"
    "FFAMfotwDH4UUAx+i3oMfhRQDH6LhAx+FFAMfouODH4UUAx+i5gMfhRQDH6Logx+FFAMfousDH4UUAx+i7YMfhRQDH6LwAx+FFAM"
    "fovKDH4UUAx+i9QMfhRQDH6L3gx+FFAMfovoDH4UUAx+i/IMfhRQDH6L/Ax+FFAMfowGDH4UUAx+jBAMfhRQDH6MGgx+FFAMfowk"
    "DH4UUAx+jC4MfhRQDH6MOAx+FFAMfoxCDH4UUAx+jEwMfhRQDH6MVgx+FFAMfoxgDH4UUAx+jGoMfhRQDH6MdAx+FFAMfox+DH4U"
    "UAx+jIgMfhRQDH6Mkgx+FFAMfoycDH4UUAx+jKYMfhRQDH6MsAx+FFAMfoy6DH4UUAx+jMQMfhRQDH6Mzgx+FFAMfozYDH4UUAx+"
    "jOIMfhRQDH6M7Ax+FFAMfoz2DH4UUAx+jQAMfhRQDH6NCgx+FFAMfo0UDH4UUAx+jR4MfhRQDH6NKAx+FFAMfo0yDH4UUAx+jTwM"
    "fhRQDH6NRgx+FFAMfo1QDH4UUAx+jVoMfhRQDH6NZAx+FFAMfo1uDH4UUAAEtlUAA3698AAEtmUAA36+eAAEtnUAA36/AAAEtoUA"
    "A36/iAAEtpUAA37AEAAEtqUAA37AmAAEtrUAA37BIAAEtsUAA37BqAAEttUAA37CMAAEtuUAA37CuAAEtvUAA37DQAAEtwUAA37D"
    "yAAEtxUAA37EUAAEtyUAA37E2AAEtzUAA37FYAAEt0UAA37F6AAEt1UAA37GcAAEt2UAA36jqAAEyKkBf36dRgx+pTAMfp1oDH6l"
    "tAx+nYoMfqY4DH6drAx+prwMfp3ODH6nQAx+nfAMfqfEDH6eEgx+qEgMfp40DH6ozAx+nlYMfqlQDH6eeAx+qdQMfp6aDH6qWAx+"
    "nrwMfqrcDH6e3gx+q2AMfp8ADH6r5Ax+nyIMfqxoDH6fRAx+rOwMfp9mDH6tcAx+n4gMfq30DH6fqgx+rngMfp/MDH6u/Ax+n+4M"
    "fq+ADH6gEAx+sAQMfqAyDH6wiAx+oFQMfrEMDH6gdgx+sZAMfqCYDH6yFAx+oLoMfrKYDH6g3Ax+sxwMfqD+DH6zoAx+oSAMfrQk"
    "DH6hQgx+tKgMfqFkDH61LAx+oYYMfrWwDH6hqAx+tjQMfqHKDH62uAx+oewMfrc8DH6iDgx+t8AMfqIwDH64RAx+olIMfrjIDH6i"
    "dAx+uUwMfqKWDH650Ax+orgMfrpUDH6i2gx+utgMfqL8DH67XAx+ox4MfrvgDH6jQAx+vGQMfqNiDH686Ax+o4QMfr1sAATi8QB/"
    "fpKEDH6PrAx+kpYMfo+sDH6SqAx+j6wMfpK6DH6PrAx+kswMfo+sDH6S3gx+j6wMfpLwDH6PrAx+kwIMfo+sDH6TFAx+j6xMfpMC"
    "DH6PrEx+kvAMfo+sTH6S3gx+j6xMfpLMDH6PrEx+kroMfo+sTH6SqAx+j6xMfpKWDH6PrAAE43kAf36TJgx+j8AMfpM4DH6PwAx+"
    "k0oMfo/ADH6TXAx+j8AMfpNuDH6PwAx+k4AMfo/ADH6Tkgx+j8AMfpOkDH6PwAx+k7YMfo/ATH6TpAx+j8BMfpOSDH6PwEx+k4AM"
    "fo/ATH6Tbgx+j8BMfpNcDH6PwEx+k0oMfo/ATH6TOAx+j8AABOQBAH9+k8gMfo/UDH6T2gx+j9QMfpPsDH6P1Ax+k/4Mfo/UDH6U"
    "EAx+j9QMfpQiDH6P1Ax+lDQMfo/UDH6URgx+j9QMfpRYDH6P1Ex+lEYMfo/UTH6UNAx+j9RMfpQiDH6P1Ex+lBAMfo/UTH6T/gx+"
    "j9RMfpPsDH6P1Ex+k9oMfo/UAATkiQB/fpRqDH6P6Ax+lHwMfo/oDH6Ujgx+j+gMfpSgDH6P6Ax+lLIMfo/oDH6UxAx+j+gMfpTW"
    "DH6P6Ax+lOgMfo/oDH6U+gx+j+hMfpToDH6P6Ex+lNYMfo/oTH6UxAx+j+hMfpSyDH6P6Ex+lKAMfo/oTH6Ujgx+j+hMfpR8DH6P"
    "6AAE5REAf36VDAx+j/wMfpUeDH6P/Ax+lTAMfo/8DH6VQgx+j/wMfpVUDH6P/Ax+lWYMfo/8DH6VeAx+j/wMfpWKDH6P/Ax+lZwM"
    "fo/8TH6Vigx+j/xMfpV4DH6P/Ex+lWYMfo/8TH6VVAx+j/xMfpVCDH6P/Ex+lTAMfo/8TH6VHgx+j/wABOWZAH9+la4MfpAQDH6V"
    "wAx+kBAMfpXSDH6QEAx+leQMfpAQDH6V9gx+kBAMfpYIDH6QEAx+lhoMfpAQDH6WLAx+kBAMfpY+DH6QEEx+liwMfpAQTH6WGgx+"
    "kBBMfpYIDH6QEEx+lfYMfpAQTH6V5Ax+kBBMfpXSDH6QEEx+lcAMfpAQAATmIQB/fpZQDH6QJAx+lmIMfpAkDH6WdAx+kCQMfpaG"
    "DH6QJAx+lpgMfpAkDH6Wqgx+kCQMfpa8DH6QJAx+ls4MfpAkDH6W4Ax+kCRMfpbODH6QJEx+lrwMfpAkTH6Wqgx+kCRMfpaYDH6Q"
    "JEx+loYMfpAkTH6WdAx+kCRMfpZiDH6QJAAE5qkAf36W8gx+kDgMfpcEDH6QOAx+lxYMfpA4DH6XKAx+kDgMfpc6DH6QOAx+l0wM"
    "fpA4DH6XXgx+kDgMfpdwDH6QOAx+l4IMfpA4TH6XcAx+kDhMfpdeDH6QOEx+l0wMfpA4TH6XOgx+kDhMfpcoDH6QOEx+lxYMfpA4"
    "TH6XBAx+kDgABOcxAH9+l5QMfpBMDH6Xpgx+kEwMfpe4DH6QTAx+l8oMfpBMDH6X3Ax+kEwMfpfuDH6QTAx+mAAMfpBMDH6YEgx+"
    "kEwMfpgkDH6QTEx+mBIMfpBMTH6YAAx+kExMfpfuDH6QTEx+l9wMfpBMTH6Xygx+kExMfpe4DH6QTEx+l6YMfpBMAATnuQB/fpg2"
    "DH6QYAx+mEgMfpBgDH6YWgx+kGAMfphsDH6QYAx+mH4MfpBgDH6YkAx+kGAMfpiiDH6QYAx+mLQMfpBgDH6Yxgx+kGBMfpi0DH6Q"
    "YEx+mKIMfpBgTH6YkAx+kGBMfph+DH6QYEx+mGwMfpBgTH6YWgx+kGBMfphIDH6QYAAE6EEAf36Y2Ax+kHQMfpjqDH6QdAx+mPwM"
    "fpB0DH6ZDgx+kHQMfpkgDH6QdAx+mTIMfpB0DH6ZRAx+kHQMfplWDH6QdAx+mWgMfpB0TH6ZVgx+kHRMfplEDH6QdEx+mTIMfpB0"
    "TH6ZIAx+kHRMfpkODH6QdEx+mPwMfpB0TH6Y6gx+kHQABOjJAH9+mXoMfpCIDH6ZjAx+kIgMfpmeDH6QiAx+mbAMfpCIDH6Zwgx+"
    "kIgMfpnUDH6QiAx+meYMfpCIDH6Z+Ax+kIgMfpoKDH6QiEx+mfgMfpCITH6Z5gx+kIhMfpnUDH6QiEx+mcIMfpCITH6ZsAx+kIhM"
    "fpmeDH6QiEx+mYwMfpCIAATpUQB/fpocDH6QnAx+mi4MfpCcDH6aQAx+kJwMfppSDH6QnAx+mmQMfpCcDH6adgx+kJwMfpqIDH6Q"
    "nAx+mpoMfpCcDH6arAx+kJxMfpqaDH6QnEx+mogMfpCcTH6adgx+kJxMfppkDH6QnEx+mlIMfpCcTH6aQAx+kJxMfpouDH6QnAAE"
    "6dkAf36avgx+kLAMfprQDH6QsAx+muIMfpCwDH6a9Ax+kLAMfpsGDH6QsAx+mxgMfpCwDH6bKgx+kLAMfps8DH6QsAx+m04MfpCw"
    "TH6bPAx+kLBMfpsqDH6QsEx+mxgMfpCwTH6bBgx+kLBMfpr0DH6QsEx+muIMfpCwTH6a0Ax+kLAABOphAH9+m2AMfpDEDH6bcgx+"
    "kMQMfpuEDH6QxAx+m5YMfpDEDH6bqAx+kMQMfpu6DH6QxAx+m8wMfpDEDH6b3gx+kMQMfpvwDH6QxEx+m94MfpDETH6bzAx+kMRM"
    "fpu6DH6QxEx+m6gMfpDETH6blgx+kMRMfpuEDH6QxEx+m3IMfpDEAATq6QB/fpwCDH6Q2Ax+nBQMfpDYDH6cJgx+kNgMfpw4DH6Q"
    "2Ax+nEoMfpDYDH6cXAx+kNgMfpxuDH6Q2Ax+nIAMfpDYDH6ckgx+kNhMfpyADH6Q2Ex+nG4MfpDYTH6cXAx+kNhMfpxKDH6Q2Ex+"
    "nDgMfpDYTH6cJgx+kNhMfpwUDH6Q2AAE63EAf36cpAx+kOwMfpy2DH6Q7Ax+nMgMfpDsDH6c2gx+kOwMfpzsDH6Q7Ax+nP4MfpDs"
    "DH6dEAx+kOwMfp0iDH6Q7Ax+nTQMfpDsTH6dIgx+kOxMfp0QDH6Q7Ex+nP4MfpDsTH6c7Ax+kOxMfpzaDH6Q7Ex+nMgMfpDsTH6c"
    "tgx+kOwABPAgAHCMftjAjH7Y0Ix+2ZCMftogjH7bcIx+3NCMft3gjH7eIIx+3mCMft6QjH7ewIx+zPSMft5AjH7jIIx++hCMfsz0"
    "jH7j4Ix+5KCMfuVgjH7dgIx+3bCMftwAjH7ZEIx+2rCMfttAjH7ZUIx+2dCMft0QAATwwQADfwLgAATxgABkBt8G4AbhBuIO3w7g"
    "DuEO4gbMBs0GzgbPBtAG0QbSBtMG1AbVBtYG1wbYBtkG2gbbBtwG3QbeDswOzg7PDtAO0Q7SDtMO1A7VDtYO1w7YDtkO2g7bDtwO"
    "3QcUBxUHFgcXBxgHGQAE8fEEPwvgAAAL4AGQCmFDAQcIGtAEOAyQBQEHCRrQAwALOQwAzADIDH1wAAxLfJxgkigCYYNxRGKTckRg"
    "ISEB0Q8xrJAaApxjECEgMjiQFgOMMywINNEL0gvjAmASIgJQFxIGUBgSB5AGMQyQBUMQj/QyDAALAAkCTAK4AKgAsAx+CQAMUQso"
    "DH8HkFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CMGQxQjRkNUI4ZDlCPGQ9QihkJUIGIHYsGUIJwIxkDUIogCIkAGQlQgYgriwZQ"
    "gnAkGQNQiiAIiQAZCWGDcUBik3JAYBIiAoUScgQiAZASAYxx1mEeQRGJAdEKYRCQCwkUkAoBjZAJCRWQCAGMkAcJFAALAAkAxADA"
    "AJoAkgCwAKgACQxRXBgACwAJ0SWgAQAJ0SUvhi+WL6ZPImpDLxa/YgAJv3IACb/uAAnQHEALAAlh9lCBiB2LCNAUMQCJAtEUoA8A"
    "CdESoAwACVCBiCuLCNAOMQCJAtEQoAMACdEOoAAACUELZKOQDAGM0gYyrCIQv3kACbBnAAlPJmr2afYAC2j2ALAACQx+CQCMf1pQ"
    "jH7oUIx+54CMft8AjH7i8Ax+ChiMf1pQjH9N0E8i0ARACwAJ0ANACwAJTyYACwAJjH8/sIx+5iAvhi+WL6Yvtk8i0BRAC+RSIAiJ"
    "HNEW4CchAdEWYBHRFiEB0BFACwAJ0BBACwAJv4cACdASQAsACSAIiQiwIAAJ0QfgACEC0QchAqAB4AHgAE8ma/Zq9mn2AAto9gwG"
    "wEAMUQkMjH7RMIx/P7CMfuYgDH7MEAxIUZYMfswCjH9L4C+GL5Yvpi+2TyLRLWoSKqiJQ+AAIQLbK2SyvsFksuBSGQJQghkDUIMZ"
    "BFCBiB2LBlCCcCMZA1CKIAiJABkJUIGIK4sGUIJwJBkDUIogCIkAGQnQHUALZLJQgYgdiwHQFhkKUIGIK4sB0BQZCtAXQAtkspAa"
    "AY2QFgkWkBcBjZATCRaQE5ETCRWQEwGM0glgsgIUvsV7BEoQi75PJmv2avZp9gALaPYAgACEAJAAkgEAAMsAsAx+CQAMfw/+DH8Q"
    "Dox+0TSMftE4DAgsAAwILUBPIi9Gv5QACWTy0BNACwAJZPYgCIkZ0RHSEWMWIjFyAtYMYGJwASYCQAgwbCAykA8DBwMa0AszDOUz"
    "4AAjAkUQj/xzBEQQi+jgAU8mAAsACQDMAAmMftE0DAghYAxMJOwMfswiDH1wAJAQBAcBGtAIMQxSEkIIQghQFDIMcUSFJyEBUCER"
    "AVAiAAsRAgDMAAkMfXAA4E40AIsK0RpgEiAIiyvgASECTyKwhmTiTybkTpAFNACLCJQD0AJAKwAJAIJCSQAJDH4KMJAFNACLCJQD"
    "0AJAKwAJAIEzAwAJDH4KMNEHYBQgCIkINACNAmAUr/gACWQD0CpAKwAJAAsACQAJjH7RzIx+0TAABPbIA3YMCIzALkxOcS1LTDws"
    "SklBSj5IQEs9AAAvhi+WTyK9hwAJ4AwvBtAOLwbgdC8GVYtWjOcA0AlAC+QAfwxPJmn2AAto9k8iL0bQA0ALAAm/42T2TyYACwAJ"
    "jH9N0AwNv6AMEC8g0AFAK3T+AAkMBsDgL4Yvli+mL7Yvxi/WL+ZPIl34XPloQ2lTamNrc27FL9Zkg2WTZqPQJEALZ7N/BCAIiTfR"
    "ImESLxZgxUAYYA8vBmDFQBhgDy8G0B1V8UALZLMvBtAcVfFAC2SzYfYxCEEILxbQF2XTQAtks2H2MBxS8hIO0BRV8UALZLMvBtAQ"
    "VfFAC2SzYfYxDEEILxbQDWXTQAtks2H2MBxS8hIPfwxOEIu9TyZu9m32bPZr9mr2afZo9gAL4AEACQwNQ9AMY/z4DAaSUAwGkfDT"
    "SaB1AAnTSaByAAnTS6BvAAnTSKBsAAnTR6BpAAnTL6BmAAkvRi9WL2Yvdk8i0A9AC+QITyZn9mb2ZfZk9iAIiwEACwAJTyJQ8y8G"
    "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"
    "AAx+FBwACAAADAaTcAAFD/0AB31wAAwGk3AABRB4AAiMfvrwDH1wAAAFEWkAF31wAAwGk3CMfvuAAAEAAIx+9jSMfupAAAUR0QAH"
    "fXAADA4TIAAFEhUAA31wAAAFFiEAFxwzKEHGTm0MfweQBAAAAAx9cAAMfhRUAAUWtQAPfXAADH8HkAQAAAAMfhQcAAUXYQADfXAA"
    "AAUYAQADfXAAAAUaUQADfXAAAAUauQADfhRQAAUbGQADfhRQAAUcYQALfXAADH7/0Ax+y+IABRzxAAN+FFAABR1tAA8Nzv4Mfssg"
    "DH1wAAx+zHAABR2tAAN9cAAABR3pAAN9cAAABR4VAAN+xwgABR5NAAN+xwgABR6dAAt9cAAMfweQDAaTcAAFHvkAC31wAAx+zAKM"
    "fvsgAAUfUQAHfsxwDH1wAAAFH6UAA31wAAAFH+UAA31wAAAFIBQABIx++yAABSBFAAMcMygABSB8AASMfvMQAAUn4QB/fwHADH7L"
    "rAx/AdIMfsusDH8B5Ax+y6wMfwH2DH7LrAx/AggMfsusDH8CGgx+y6wMfwIsDH7LrAx/Aj4MfsusDH8CUAx+y6wMfwJiDH7LrAx/"
    "AnQMfsusDH8Chgx+y6wMfwKYDH7LrAx/AqoMfsusDH8CvAx+y6wMfwLODH7LrAAFKHAAFIx+5iAMfsvADH7Lpox+6FCMfueAAAUo"
    "jQADfsugAAUpsAAgjH8/sAx+NAwMfhcIjH9aUIx/TdCMf0vgjH9L4Ax+FwAABSo1AA5+kVQMfo+OjH7fAIx+4gAFKk0AA36PhAAF"
    "MgAABAx/DVAABTIQAAQMfw3QAAUyMAAEDH8N4AAFMlAAmAx/DegMfhRQDH8N+gx+FFAMfw4MDH4UUAx/Dh4MfhRQDH8OMAx+FFAM"
    "fw5CDH4UUAx/DlQMfhRQDH8OZgx+FFAMfw54DH4UUAx/DooMfhRQDH8OnAx+FFAMfw6uDH4UUAx/DsAMfhRQDH8O0gx+FFAMfw7k"
    "DH4UUAx/DvYMfhRQDH8PCAx+FFAMfw8SDH4UUAx/DxwMfhRQAAU0CQABBQAFNBMAAQUABTQdAAEDAAU0KAAMBmAGYQZiBn8GlAck"
    "AAU1AAAEBs8OzwAFNRAANAbfBuAG4QbiDt8O4A7hDuIHFAcVBxYHFwcYBxkAAAAADH46pAABhqAAACcQAAAAyAx+PAwABTVQAAQM"
    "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"
    "kAx+F8oMflqQDH4X3Ax+WpAMfhfuDH5akAx+GAAMflqQDH4YEgx+WpAMfhgkDH5akAx+GDYMflqQDH4YSAx+WpAMfhhaDH5akAx+"
    "GGwMflqQDH4Yfgx+WpAMfhiQDH5akAx+GKIMflqQDH4YtAx+WpAMfhjGDH5akAx+GNgMflqQDH4Y6gx+WpAMfhj8DH5akAx+GQ4M"
    "flqQDH4ZIAx+WpAMfhkyDH5akAx+GUQMflqQDH4ZVgx+WpAMfhloDH5akAx+GXoMflqQDH4ZjAx+WpAMfhmeDH5akAx+GbAMflqQ"
    "DH4Zwgx+WpAABbfVAP9+G34Mfpg0DH4bkAx+mDQMfhuiDH6YNAx+G7QMfpg0DH4bxgx+mDQMfhvYDH6YNAx+G+oMfpg0DH4b/Ax+"
    "mDQMfhwODH6YNAx+HCAMfpg0DH4cMgx+mDQMfhxEDH6YNAx+HFYMfpg0DH4caAx+mDQMfhx6DH6YNAx+HIwMfpg0DH4cngx+mDRM"
    "fhyMDH6YNEx+HHoMfpg0TH4caAx+mDRMfhxWDH6YNEx+HEQMfpg0TH4cMgx+mDRMfhwgDH6YNEx+HA4Mfpg0TH4b/Ax+mDRMfhvq"
    "DH6YNEx+G9gMfpg0TH4bxgx+mDRMfhu0DH6YNEx+G6IMfpg0TH4bkAx+mDQABbjdAQd+HLAMfpg0DH4cwgx+mDQMfhzUDH6YNAx+"
    "HOYMfpg0DH4c+Ax+mDQMfh0KDH6YNAx+HRwMfpg0DH4dLgx+mDQMfh1ADH6YNAx+HVIMfpg0DH4dZAx+mDQMfh12DH6YNAx+HYgM"
    "fpg0DH4dmgx+mDQMfh2sDH6YNAx+Hb4Mfpg0DH4d0Ax+mDRMfh2+DH6YNEx+HawMfpg0TH4dmgx+mDRMfh2IDH6YNEx+HXYMfpg0"
    "TH4dZAx+mDRMfh1SDH6YNEx+HUAMfpg0TH4dLgx+mDRMfh0cDH6YNEx+HQoMfpg0TH4c+Ax+mDRMfhzmDH6YNEx+HNQMfpg0TH4c"
    "wgx+mDRMfhywDH6YNAAFue0AP34d4gx+WpAMfh30DH5akAx+HgYMflqQDH4eGAx+WpAMfh4qDH5akAx+HjwMflqQDH4eTgx+WpAM"
    "fh5gDH5akAAFujUA/34ecgx+WpAMfh6EDH5akAx+HpYMflqQDH4eqAx+WpAMfh66DH5akAx+HswMflqQDH4e3gx+WpAMfh7wDH5a"
    "kAx+HwIMflqQDH4fFAx+WpAMfh8mDH5akAx+HzgMflqQDH4fSgx+WpAMfh9cDH5akAx+H24MflqQDH4fgAx+WpAMfh+SDH5akEx+"
    "H4AMflqQTH4fbgx+WpBMfh9cDH5akEx+H0oMflqQTH4fOAx+WpBMfh8mDH5akEx+HxQMflqQTH4fAgx+WpBMfh7wDH5akEx+Ht4M"
    "flqQTH4ezAx+WpBMfh66DH5akEx+HqgMflqQTH4elgx+WpBMfh6EDH5akAAFvHEA/34jDAx+WpAMfiMeDH5akAx+IzAMflqQDH4j"
    "Qgx+WpAMfiNUDH5akAx+I2YMflqQDH4jeAx+WpAMfiOKDH5akAx+I5wMflqQDH4jrgx+WpAMfiPADH5akAx+I9IMflqQDH4j5Ax+"
    "WpAMfiP2DH5akAx+JAgMflqQDH4kGgx+WpAMfiQsDH5akEx+JBoMflqQTH4kCAx+WpBMfiP2DH5akEx+I+QMflqQTH4j0gx+WpBM"
    "fiPADH5akEx+I64MflqQTH4jnAx+WpBMfiOKDH5akEx+I3gMflqQTH4jZgx+WpBMfiNUDH5akEx+I0IMflqQTH4jMAx+WpBMfiMe"
    "DH5akAAFvckAP34lSAx+mEgMfiVSDH6YSAx+JVwMfphIDH4lZgx+mEgMfiVwDH6YSAx+JXoMfphIDH4lhAx+mEgMfiWODH6YSAAF"
    "vzEAf34l4Ax+WpAMfiXyDH5akAx+JgQMflqQDH4mFgx+WpAMfiYoDH5akAx+JjoMflqQDH4mTAx+WpAMfiZeDH5akAx+JnAMflqQ"
    "DH4mggx+WpAMfiaUDH5akAx+JqYMflqQDH4muAx+WpAMfibKDH5akAx+JtwMflqQDH4m7gx+WpAABb+5AH9+JeAMflqQTH4l8gx+"
    "WpBMfiYEDH5akEx+JhYMflqQTH4mKAx+WpBMfiY6DH5akEx+JkwMflqQTH4mXgx+WpBMfiZwDH5akEx+JoIMflqQTH4mlAx+WpBM"
    "fiamDH5akEx+JrgMflqQTH4mygx+WpBMfibcDH5akEx+Ju4MflqQAAXEMQB/figQDH6YoAx+KCIMfpsEDH4oNAx+m0gMfihGDH6b"
    "jAx+KFgMfpvQDH4oagx+nBQMfih8DH6cWAx+KI4MfpycDH4ooAx+nOAMfiiyDH6dJAx+KMQMfp1oDH4o1gx+nawMfijoDH6d8Ax+"
    "KPoMfp4kDH4pDAx+nlgMfikeDH6eWAAFxLkAf34pMAx+mKAMfilCDH6Y5Ax+KVQMfpkoDH4pZgx+mWwMfil4DH6ZsAx+KYoMfpn0"
    "DH4pnAx+mjgMfimuDH6afAx+KcAMfprADH4p0gx+mnwMfinkDH6aOAx+KfYMfpn0DH4qCAx+mbAMfioaDH6ZbAx+KiwMfpkoDH4q"
    "Pgx+mOQABcVBAH9+KlAMfls0DH4qYgx+WzQMfip0DH5bNAx+KoYMfls0DH4qmAx+WzQMfiqqDH5bNAx+KrwMfls0DH4qzgx+WzQM"
    "firgDH5bNAx+KvIMfls0DH4rBAx+WzQMfisWDH5bNAx+KygMfls0DH4rOgx+WzQMfitMDH5bNAx+K14Mfls0AAXFyQB/figQDH6Y"
    "oEx+KCIMfpsETH4oNAx+m0hMfihGDH6bjEx+KFgMfpvQTH4oagx+nBRMfih8DH6cWEx+KI4MfpycTH4ooAx+nOBMfiiyDH6dJEx+"
    "KMQMfp1oTH4o1gx+naxMfijoDH6d8Ex+KPoMfp4kTH4pDAx+nlhMfikeDH6eWAAFxlEAf34pMAx+mKBMfilCDH6Y5Ex+KVQMfpko"
    "TH4pZgx+mWxMfil4DH6ZsEx+KYoMfpn0TH4pnAx+mjhMfimuDH6afEx+KcAMfprATH4p0gx+mnxMfinkDH6aOEx+KfYMfpn0TH4q"
    "CAx+mbBMfioaDH6ZbEx+KiwMfpkoTH4qPgx+mOQABcbZAH9+KlAMfls0TH4qYgx+WzRMfip0DH5bNEx+KoYMfls0TH4qmAx+WzRM"
    "fiqqDH5bNEx+KrwMfls0TH4qzgx+WzRMfirgDH5bNEx+KvIMfls0TH4rBAx+WzRMfisWDH5bNEx+KygMfls0TH4rOgx+WzRMfitM"
    "DH5bNEx+K14Mfls0AAXHYQA/fitwDH6YbAx+K4IMfphsDH4rlAx+mGwMfiumDH6YbAx+K7gMfphsDH4rygx+mGwMfivcDH6YbAx+"
    "K+4MfphsAAXHqQA/fitwDH6YbEx+K4IMfphsTH4rlAx+mGxMfiumDH6YbEx+K7gMfphsTH4rygx+mGxMfivcDH6YbEx+K+4Mfphs"
    "AAXIgQA/fi/ADH6YIAx+L9IMfpggDH4v5Ax+mCAMfi/2DH6YIAx+MAgMfpggDH4wGgx+mCAMfjAsDH6YIAx+MD4MfpggAAXIyQA/"
    "fi/ADH6YIEx+L9IMfpggTH4v5Ax+mCBMfi/2DH6YIEx+MAgMfpggTH4wGgx+mCBMfjAsDH6YIEx+MD4MfpggAAXJoQA/fjDgDH6W"
    "RAx+MPIMfpZEDH4xBAx+lkQMfjEWDH6WRAx+MSgMfpZEDH4xOgx+lkQMfjFMDH6WRAx+MV4MfpZEAAXMPQH/fjG4DH6WaAx+McoM"
    "fpZoDH4x3Ax+lmgMfjHuDH6WaAx+MgAMfpZoDH4yEgx+lmgMfjIkDH6WaAx+MjYMfpZoDH4ySAx+lmgMfjJaDH6WaAx+MmwMfpZo"
    "DH4yfgx+lmgMfjKQDH6WaAx+MqIMfpZoDH4ytAx+lmgMfjLGDH6WaAx+MtgMfpZoDH4y6gx+lmgMfjL8DH6WaAx+Mw4MfpZoDH4z"
    "IAx+lmgMfjMyDH6WaAx+M0QMfpZoDH4zVgx+lmgMfjNoDH6WaAx+M3oMfpZoDH4zjAx+lmgMfjOeDH6WaAx+M7AMfpZoDH4zwgx+"
    "lmgMfjPUDH6WaAx+M+YMfpZoDH4z+Ax+lmhMfjPmDH6WaEx+M9QMfpZoTH4zwgx+lmhMfjOwDH6WaEx+M54MfpZoTH4zjAx+lmhM"
    "fjN6DH6WaEx+M2gMfpZoTH4zVgx+lmhMfjNEDH6WaEx+MzIMfpZoTH4zIAx+lmhMfjMODH6WaEx+MvwMfpZoTH4y6gx+lmhMfjLY"
    "DH6WaEx+MsYMfpZoTH4ytAx+lmhMfjKiDH6WaEx+MpAMfpZoTH4yfgx+lmhMfjJsDH6WaEx+MloMfpZoTH4ySAx+lmhMfjI2DH6W"
    "aEx+MiQMfpZoTH4yEgx+lmhMfjIADH6WaEx+Me4MfpZoTH4x3Ax+lmhMfjHKDH6WaAAF0sUB/342FAx+PqQMfjYmDH4+yAx+NjgM"
    "fj7sDH42Sgx+PxAMfjZcDH4/NAx+Nm4Mfj9YDH42gAx+P3wMfjaSDH4/oAx+NqQMfj/EDH42tgx+P+gMfjbIDH5ADAx+NtoMfkAw"
    "DH427Ax+QFQMfjb+DH5AeAx+NxAMfkCcDH43Igx+QMAMfjc0DH5A5Ax+N0YMfkEIDH43WAx+QSwMfjdqDH5BUAx+N3wMfkF0DH43"
    "jgx+QZgMfjegDH5BvAx+N7IMfkHgDH43xAx+QgQMfjfWDH5CKAx+N+gMfkJMDH43+gx+QnAMfjgMDH5ClAx+OB4MfkK4DH44MAx+"
    "QtwMfjhCDH5DAAx+OFQMfkMkDH44Zgx+Q0gMfjh4DH5DbAx+OIoMfkOQDH44nAx+Q7QMfjiuDH5D2Ax+OMAMfkP8DH440gx+RCAM"
    "fjjkDH5ERAx+OPYMfkRoDH45CAx+RIwMfjkaDH5EsAx+OSwMfkTUDH45Pgx+RPgMfjlQDH5FHAx+OWIMfkVADH45dAx+RWQMfjmG"
    "DH5FiAx+OZgMfkWsDH45qgx+RdAMfjm8DH5F9Ax+Oc4MfkYYDH454Ax+RjwMfjnyDH5GYAx+OgQMfkaEDH46Fgx+RqgMfjooDH5G"
    "zAx+OjoMfkbwDH46TAx+RxQMfjpeDH5HOAx+OnAMfkdcDH46ggx+R4AABdTNAf9+NhQMfj6kTH42Jgx+PshMfjY4DH4+7Ex+NkoM"
    "fj8QTH42XAx+PzRMfjZuDH4/WEx+NoAMfj98TH42kgx+P6BMfjakDH4/xEx+NrYMfj/oTH42yAx+QAxMfjbaDH5AMEx+NuwMfkBU"
    "TH42/gx+QHhMfjcQDH5AnEx+NyIMfkDATH43NAx+QORMfjdGDH5BCEx+N1gMfkEsTH43agx+QVBMfjd8DH5BdEx+N44MfkGYTH43"
    "oAx+QbxMfjeyDH5B4Ex+N8QMfkIETH431gx+QihMfjfoDH5CTEx+N/oMfkJwTH44DAx+QpRMfjgeDH5CuEx+ODAMfkLcTH44Qgx+"
    "QwBMfjhUDH5DJEx+OGYMfkNITH44eAx+Q2xMfjiKDH5DkEx+OJwMfkO0TH44rgx+Q9hMfjjADH5D/Ex+ONIMfkQgTH445Ax+RERM"
    "fjj2DH5EaEx+OQgMfkSMTH45Ggx+RLBMfjksDH5E1Ex+OT4MfkT4TH45UAx+RRxMfjliDH5FQEx+OXQMfkVkTH45hgx+RYhMfjmY"
    "DH5FrEx+OaoMfkXQTH45vAx+RfRMfjnODH5GGEx+OeAMfkY8TH458gx+RmBMfjoEDH5GhEx+OhYMfkaoTH46KAx+RsxMfjo6DH5G"
    "8Ex+OkwMfkcUTH46Xgx+RzhMfjpwDH5HXEx+OoIMfkeAAAXgJQA/fkekDH5akAx+R64MflqQDH5HuAx+WpAMfkfCDH5akAx+R8wM"
    "flqQDH5H1gx+WpAMfkfgDH5akAx+R+oMflqQAAXgbQA/fkekDH5akEx+R64MflqQTH5HuAx+WpBMfkfCDH5akEx+R8wMflqQTH5H"
    "1gx+WpBMfkfgDH5akEx+R+oMflqQAAXjCQH/fkiEDH6WfAx+SJYMfpZ8DH5IqAx+lnwMfki6DH6WfAx+SMwMfpZ8DH5I3gx+lnwM"
    "fkjwDH6WfAx+SQIMfpZ8DH5JFAx+lnwMfkkmDH6WfAx+STgMfpZ8DH5JSgx+lnwMfklcDH6WfAx+SW4MfpZ8DH5JgAx+lnwMfkmS"
    "DH6WfAx+SaQMfpZ8DH5Jtgx+lnwMfknIDH6WfAx+SdoMfpZ8DH5J7Ax+lnwMfkn+DH6WfAx+ShAMfpZ8DH5KIgx+lnwMfko0DH6W"
    "fAx+SkYMfpZ8DH5KWAx+lnwMfkpqDH6WfAx+SnwMfpZ8DH5Kjgx+lnwMfkqgDH6WfAx+SrIMfpZ8DH5KxAx+lnxMfkqyDH6WfEx+"
    "SqAMfpZ8TH5Kjgx+lnxMfkp8DH6WfEx+SmoMfpZ8TH5KWAx+lnxMfkpGDH6WfEx+SjQMfpZ8TH5KIgx+lnxMfkoQDH6WfEx+Sf4M"
    "fpZ8TH5J7Ax+lnxMfknaDH6WfEx+ScgMfpZ8TH5Jtgx+lnxMfkmkDH6WfEx+SZIMfpZ8TH5JgAx+lnxMfkluDH6WfEx+SVwMfpZ8"
    "TH5JSgx+lnxMfkk4DH6WfEx+SSYMfpZ8TH5JFAx+lnxMfkkCDH6WfEx+SPAMfpZ8TH5I3gx+lnxMfkjMDH6WfEx+SLoMfpZ8TH5I"
    "qAx+lnxMfkiWDH6WfAAF5jEAf35M4Ax+WpAMfkzyDH5akAx+TQQMflqQDH5NFgx+WpAMfk0oDH5akAx+TToMflqQDH5NTAx+WpAM"
    "fk1eDH5akAx+TXAMflqQDH5Nggx+WpAMfk2UDH5akAx+TaYMflqQDH5NuAx+WpAMfk3KDH5akAx+TdwMflqQDH5N7gx+WpAABea5"
    "AH9+TOAMflqQTH5M8gx+WpBMfk0EDH5akEx+TRYMflqQTH5NKAx+WpBMfk06DH5akEx+TUwMflqQTH5NXgx+WpBMfk1wDH5akEx+"
    "TYIMflqQTH5NlAx+WpBMfk2mDH5akEx+TbgMflqQTH5Nygx+WpBMfk3cDH5akEx+Te4MflqQAAXoYQB/fk8QDH5akAx+TyIMflqQ"
    "DH5PNAx+WpAMfk9GDH5akAx+T1gMflqQDH5Pagx+WpAMfk98DH5akAx+T44MflqQDH5PoAx+WpAMfk+yDH5akAx+T8QMflqQDH5P"
    "1gx+WpAMfk/oDH5akAx+T/oMflqQDH5QDAx+WpAMflAeDH5akAAF6lEAn35QuAx+lpAMflDKDH6WpAx+UNwMfpa4DH5Q7gx+lswM"
    "flEADH6W4Ax+URIMfpb0DH5RJAx+lwgMflE2DH6XHAx+UUgMfpcwDH5RWgx+l0QMflFsDH6XWAx+UX4MfpdsDH5RkAx+l4AMflGi"
    "DH6XlAx+UbQMfpeoDH5Rxgx+l7wMflHYDH6X0Ax+UeoMfpfkDH5R/Ax+l/gMflIODH6YDAAF6vkAn35QuAx+lpBMflDKDH6WpEx+"
    "UNwMfpa4TH5Q7gx+lsxMflEADH6W4Ex+URIMfpb0TH5RJAx+lwhMflE2DH6XHEx+UUgMfpcwTH5RWgx+l0RMflFsDH6XWEx+UX4M"
    "fpdsTH5RkAx+l4BMflGiDH6XlEx+UbQMfpeoTH5Rxgx+l7xMflHYDH6X0Ex+UeoMfpfkTH5R/Ax+l/hMflIODH6YDAAF7gUAh35T"
    "cAx+WpAMflOCDH5akAx+U5QMflqQDH5Tpgx+WpAMflO4DH5akAx+U8oMflqQDH5T3Ax+WpAMflPuDH5akAx+VAAMflqQDH5UEgx+"
    "WpAMflQkDH5akAx+VDYMflqQDH5USAx+WpAMflRaDH5akAx+VGwMflqQDH5Ufgx+WpAMflSQDH5akAAF7pUAh35TcAx+WpBMflOC"
    "DH5akEx+U5QMflqQTH5Tpgx+WpBMflO4DH5akEx+U8oMflqQTH5T3Ax+WpBMflPuDH5akEx+VAAMflqQTH5UEgx+WpBMflQkDH5a"
    "kEx+VDYMflqQTH5USAx+WpBMflRaDH5akEx+VGwMflqQTH5Ufgx+WpBMflSQDH5akAAF7yUA/35Uogx+WpAMflS0DH5akAx+VMYM"
    "flqQDH5U2Ax+WpAMflTqDH5akAx+VPwMflqQDH5VDgx+WpAMflUgDH5akAx+VTIMflqQDH5VRAx+WpAMflVWDH5akAx+VWgMflqQ"
    "DH5Vegx+WpAMflWMDH5akAx+VZ4MflqQDH5VsAx+WpAMflXCDH5akEx+VbAMflqQTH5Vngx+WpBMflWMDH5akEx+VXoMflqQTH5V"
    "aAx+WpBMflVWDH5akEx+VUQMflqQTH5VMgx+WpBMflUgDH5akEx+VQ4MflqQTH5U/Ax+WpBMflTqDH5akEx+VNgMflqQTH5Uxgx+"
    "WpBMflS0DH5akAAF8U0Af35X/Ax+WpAMflgGDH5akAx+WBAMflqQDH5YGgx+WpAMflgkDH5akAx+WC4MflqQDH5YOAx+WpAMflhC"
    "DH5akAx+WEwMflqQDH5YVgx+WpAMflhgDH5akAx+WGoMflqQDH5YdAx+WpAMflh+DH5akAx+WIgMflqQDH5Ykgx+WpAABfHxAG9/"
    "g/AMf4QADH+EwAx/hVAMf4agDH+IAAx/iRAMf4lQDH+JkAx/icAMf4nwjH77pAx/iXAMf5kwjH8K4Ix++6QMf5nwDH+asAx/m3AM"
    "f4iwDH+I4Ax/hzAMf4RADH+F4Ax/hnAMf4SADH+FAAx/iEAABfMFAAN+YyQABfMVAAN+ZSwABfMlAAN+ZzQABfM1AAN+aTwABfNF"
    "AAN+a0QABfUVAAN/EFgABfVNAAN/EFgABftVAf9+XSgMfm1MDH5dOgx+bYAMfl1MDH5ttAx+XV4Mfm3oDH5dcAx+bhwMfl2CDH5u"
    "UAx+XZQMfm6EDH5dpgx+brgMfl24DH5u7Ax+XcoMfm8gDH5d3Ax+b1QMfl3uDH5viAx+XgAMfm+8DH5eEgx+b/AMfl4kDH5wJAx+"
    "XjYMfnBYDH5eSAx+cIyMfl42DH5wWIx+XiQMfnAkjH5eEgx+b/CMfl4ADH5vvIx+Xe4Mfm+IjH5d3Ax+b1SMfl3KDH5vIIx+XbgM"
    "fm7sjH5dpgx+briMfl2UDH5uhIx+XYIMfm5QjH5dcAx+bhyMfl1eDH5t6Ix+XUwMfm20jH5dOgx+bYDMfl0oDH5tTMx+XToMfm2A"
    "zH5dTAx+bbTMfl1eDH5t6Mx+XXAMfm4czH5dggx+blDMfl2UDH5uhMx+XaYMfm64zH5duAx+buzMfl3KDH5vIMx+XdwMfm9UzH5d"
    "7gx+b4jMfl4ADH5vvMx+XhIMfm/wzH5eJAx+cCTMfl42DH5wWMx+XkgMfnCMTH5eNgx+cFhMfl4kDH5wJEx+XhIMfm/wTH5eAAx+"
    "b7xMfl3uDH5viEx+XdwMfm9UTH5dygx+byBMfl24DH5u7Ex+XaYMfm64TH5dlAx+boRMfl2CDH5uUEx+XXAMfm4cTH5dXgx+behM"
    "fl1MDH5ttEx+XToMfm2AAAX9XQH/fl5aDH5tTAx+XmwMfm2ADH5efgx+bbQMfl6QDH5t6Ax+XqIMfm4cDH5etAx+blAMfl7GDH5u"
    "hAx+XtgMfm64DH5e6gx+buwMfl78DH5vIAx+Xw4Mfm9UDH5fIAx+b4gMfl8yDH5vvAx+X0QMfm/wDH5fVgx+cCQMfl9oDH5wWAx+"
    "X3oMfnCMjH5faAx+cFiMfl9WDH5wJIx+X0QMfm/wjH5fMgx+b7yMfl8gDH5viIx+Xw4Mfm9UjH5e/Ax+byCMfl7qDH5u7Ix+XtgM"
    "fm64jH5exgx+boSMfl60DH5uUIx+XqIMfm4cjH5ekAx+beiMfl5+DH5ttIx+XmwMfm2AzH5eWgx+bUzMfl5sDH5tgMx+Xn4Mfm20"
    "zH5ekAx+bejMfl6iDH5uHMx+XrQMfm5QzH5exgx+boTMfl7YDH5uuMx+XuoMfm7szH5e/Ax+byDMfl8ODH5vVMx+XyAMfm+IzH5f"
    "Mgx+b7zMfl9EDH5v8Mx+X1YMfnAkzH5faAx+cFjMfl96DH5wjEx+X2gMfnBYTH5fVgx+cCRMfl9EDH5v8Ex+XzIMfm+8TH5fIAx+"
    "b4hMfl8ODH5vVEx+XvwMfm8gTH5e6gx+buxMfl7YDH5uuEx+XsYMfm6ETH5etAx+blBMfl6iDH5uHEx+XpAMfm3oTH5efgx+bbRM"
    "fl5sDH5tgAAF/2UB/35fjAx+bUwMfl+eDH5tgAx+X7AMfm20DH5fwgx+begMfl/UDH5uHAx+X+YMfm5QDH5f+Ax+boQMfmAKDH5u"
    "uAx+YBwMfm7sDH5gLgx+byAMfmBADH5vVAx+YFIMfm+IDH5gZAx+b7wMfmB2DH5v8Ax+YIgMfnAkDH5gmgx+cFgMfmCsDH5wjIx+"
    "YJoMfnBYjH5giAx+cCSMfmB2DH5v8Ix+YGQMfm+8jH5gUgx+b4iMfmBADH5vVIx+YC4Mfm8gjH5gHAx+buyMfmAKDH5uuIx+X/gM"
    "fm6EjH5f5gx+blCMfl/UDH5uHIx+X8IMfm3ojH5fsAx+bbSMfl+eDH5tgMx+X4wMfm1MzH5fngx+bYDMfl+wDH5ttMx+X8IMfm3o"
    "zH5f1Ax+bhzMfl/mDH5uUMx+X/gMfm6EzH5gCgx+brjMfmAcDH5u7Mx+YC4Mfm8gzH5gQAx+b1TMfmBSDH5viMx+YGQMfm+8zH5g"
    "dgx+b/DMfmCIDH5wJMx+YJoMfnBYzH5grAx+cIxMfmCaDH5wWEx+YIgMfnAkTH5gdgx+b/BMfmBkDH5vvEx+YFIMfm+ITH5gQAx+"
    "b1RMfmAuDH5vIEx+YBwMfm7sTH5gCgx+brhMfl/4DH5uhEx+X+YMfm5QTH5f1Ax+bhxMfl/CDH5t6Ex+X7AMfm20TH5fngx+bYAA"
    "BgFtAf9+YL4Mfm1MDH5g0Ax+bYAMfmDiDH5ttAx+YPQMfm3oDH5hBgx+bhwMfmEYDH5uUAx+YSoMfm6EDH5hPAx+brgMfmFODH5u"
    "7Ax+YWAMfm8gDH5hcgx+b1QMfmGEDH5viAx+YZYMfm+8DH5hqAx+b/AMfmG6DH5wJAx+YcwMfnBYDH5h3gx+cIyMfmHMDH5wWIx+"
    "YboMfnAkjH5hqAx+b/CMfmGWDH5vvIx+YYQMfm+IjH5hcgx+b1SMfmFgDH5vIIx+YU4Mfm7sjH5hPAx+briMfmEqDH5uhIx+YRgM"
    "fm5QjH5hBgx+bhyMfmD0DH5t6Ix+YOIMfm20jH5g0Ax+bYDMfmC+DH5tTMx+YNAMfm2AzH5g4gx+bbTMfmD0DH5t6Mx+YQYMfm4c"
    "zH5hGAx+blDMfmEqDH5uhMx+YTwMfm64zH5hTgx+buzMfmFgDH5vIMx+YXIMfm9UzH5hhAx+b4jMfmGWDH5vvMx+YagMfm/wzH5h"
    "ugx+cCTMfmHMDH5wWMx+Yd4MfnCMTH5hzAx+cFhMfmG6DH5wJEx+YagMfm/wTH5hlgx+b7xMfmGEDH5viEx+YXIMfm9UTH5hYAx+"
    "byBMfmFODH5u7Ex+YTwMfm64TH5hKgx+boRMfmEYDH5uUEx+YQYMfm4cTH5g9Ax+behMfmDiDH5ttEx+YNAMfm2AAAYDdQH/fmHw"
    "DH5tTAx+YgIMfm2ADH5iFAx+bbQMfmImDH5t6Ax+YjgMfm4cDH5iSgx+blAMfmJcDH5uhAx+Ym4Mfm64DH5igAx+buwMfmKSDH5v"
    "IAx+YqQMfm9UDH5itgx+b4gMfmLIDH5vvAx+YtoMfm/wDH5i7Ax+cCQMfmL+DH5wWAx+YxAMfnCMjH5i/gx+cFiMfmLsDH5wJIx+"
    "YtoMfm/wjH5iyAx+b7yMfmK2DH5viIx+YqQMfm9UjH5ikgx+byCMfmKADH5u7Ix+Ym4Mfm64jH5iXAx+boSMfmJKDH5uUIx+YjgM"
    "fm4cjH5iJgx+beiMfmIUDH5ttIx+YgIMfm2AzH5h8Ax+bUzMfmICDH5tgMx+YhQMfm20zH5iJgx+bejMfmI4DH5uHMx+YkoMfm5Q"
    "zH5iXAx+boTMfmJuDH5uuMx+YoAMfm7szH5ikgx+byDMfmKkDH5vVMx+YrYMfm+IzH5iyAx+b7zMfmLaDH5v8Mx+YuwMfnAkzH5i"
    "/gx+cFjMfmMQDH5wjEx+Yv4MfnBYTH5i7Ax+cCRMfmLaDH5v8Ex+YsgMfm+8TH5itgx+b4hMfmKkDH5vVEx+YpIMfm8gTH5igAx+"
    "buxMfmJuDH5uuEx+YlwMfm6ETH5iSgx+blBMfmI4DH5uHEx+YiYMfm3oTH5iFAx+bbRMfmICDH5tgAAGGeUAA37FOAAGGfUAA37K"
    "gAAGGgUAA37PyAAGGhUAA37Q0AAGGiUAA37R2AAGHGQAIIx++6SMfv+wDH1wAAx+2RIMfoIIwAABAIx/HrCMfwAYAAYcxQADfXAA"
    "AAYehAAcjH8JoAx9cACMfyGADH6CjIx/G0CMfyKgDH5c8AAGHqkAEn5cwIx/ItAMfoKEjH8IeIx/CwAGILwAGIx/IYCMfv+wDH7Z"
    "EuCwAACMfx6wjH8AGAAGIOEAK31wACAAAACMfxtwjH8ARP9///+MfxtAjH8ioIx/ItAMflzwDH5cwIx/CKQABiG0ACCMfxtADH1w"
    "AIx/ItCMfwiIDH5c8AAgAAAMflzAjH8KQAAGIr0AT37EqIx/FfAAAIAFjH8dMAx+xTgMfoFYDH7FgAx/nkCMfx2QAACAAQx+yoAM"
    "foFsDH7OiAAAgAIMfs/IDH6BgAx+0NAMfn7YDH7R2Ax+gBgABiR5ADd++UCMfxXwDH7b9Ix/GcAMfubADH737Ax+79KMfxfwDH+f"
    "oAx+9jQMfqvgDH75YAx+XPAMflzAAAYmRQAffXAAjH8hgAx+XPAMflzA/2AAAIx/CzAAuAAADFPt4AAGJmwAB4x/G3CMfxsABidA"
    "ACuMfxtAjH8hgAx/naAMfXAAIAAAAIx/G3CMfwBEDH5bUAx+1ugABAAAjH8HAAYoeAAojH77pIx+/7AMftkSDH1wAMCwAQSMfx6w"
    "jH8AGAx+XPAMflzAjH8ARAAGKMkAB31wAIx/A6YABikZAAt9cAAMfoMijH8i0AAGNr0BN36YoAx+mwQMfptIDH6bjAx+m9AMfpwU"
    "DH6cWAx+nJwMfpzgDH6dJAx+nWgMfp2sDH6d8Ax+niQMfp5YDH6eWAx+mKAMfpjkDH6ZKAx+mWwMfpmwDH6Z9Ax+mjgMfpp8DH6a"
    "wAx+mnwMfpo4DH6Z9Ax+mbAMfplsDH6ZKAx+mOQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+"
    "WzQMfls0DH5bNAx+WzQMfls0DH4a3Ax+mDQMfhruDH6YNAx+GwAMfpg0DH4bEgx+mDQMfhskDH6YNAx+GzYMfpg0DH4bSAx+mDQM"
    "fhtaDH6YNAx+G2wMfpg0DH4bWgx+mDQMfhtIDH6YNAx+GzYMfpg0DH4bJAx+mDQMfhsSDH6YNAx+GwAMfpg0AAY76QADfhZsAAY7"
    "+QADfha0AAY8CQADfhcEAAY8GQADfp9MAAY8KQADfh+kAAY8OQADfiCsAAY8SQADfiG8AAY8WQADfiIEAAY8aQADfiRAAAY8eQAD"
    "fhnUAAY8iQADfkf0AAY8mQADfkg8AAY8qQADficAAAY8uQADfieIAAY8yQADfiWYAAY82QADfiyIAAY86QADfiwAAAY8+QADfi0Q"
    "AAY9CQADfi8wAAY9GQADfi4gAAY9KQADfi2YAAY9OQADfi6oAAY9SQADfi94AAY9WQADfjBQAAY9aQADfjCYAAY9eQADfjFwAAY9"
    "iQADfjQMAAY9mQADfkrYAAY9qQADfjqUAAY9uQADfjycAAY9yQADfk4AAAY92QADfk6IAAY96QADflIgAAY9+QADflLIAAY+CQAD"
    "flAwAAY+GQADflXUAAY+KQADflZkAAY+OQADflb0AAY+SQADflkcAAZdaQA/fsSoDH6BWAx+xLoMfoFYDH7EzAx+gVgMfsTeDH6B"
    "WAx+xPAMfoFYDH7FAgx+gVgMfsUUDH6BWAx+xSYMfoFYAAZisQP/fsWADH6BbAx+xYoMfoFsDH7FlAx+gWwMfsWeDH6BbAx+xagM"
    "foFsDH7Fsgx+gWwMfsW8DH6BbAx+xcYMfoFsDH7F0Ax+gWwMfsXaDH6BbAx+xeQMfoFsDH7F7gx+gWwMfsX4DH6BbAx+xgIMfoFs"
    "DH7GDAx+gWwMfsYWDH6BbAx+xiAMfoFsDH7GKgx+gWwMfsY0DH6BbAx+xj4MfoFsDH7GSAx+gWwMfsZSDH6BbAx+xlwMfoFsDH7G"
    "Zgx+gWwMfsZwDH6BbAx+xnoMfoFsDH7GhAx+gWwMfsaODH6BbAx+xpgMfoFsDH7Gogx+gWwMfsasDH6BbAx+xrYMfoFsDH7GwAx+"
    "gWwMfsbKDH6BbAx+xtQMfoFsDH7G3gx+gWwMfsboDH6BbAx+xvIMfoFsDH7G/Ax+gWwMfscGDH6BbAx+xxAMfoFsDH7HGgx+gWwM"
    "fsckDH6BbAx+xy4MfoFsDH7HOAx+gWwMfsdCDH6BbAx+x0wMfoFsDH7HVgx+gWwMfsdgDH6BbAx+x2oMfoFsDH7HdAx+gWwMfsd+"
    "DH6BbAx+x4gMfoFsDH7Hkgx+gWwMfsecDH6BbAx+x6YMfoFsDH7HsAx+gWwMfse6DH6BbAx+x8QMfoFsDH7Hzgx+gWwMfsfYDH6B"
    "bAx+x+IMfoFsDH7H7Ax+gWwMfsf2DH6BbAx+yAAMfoFsDH7ICgx+gWwMfsgUDH6BbAx+yB4MfoFsDH7IKAx+gWwMfsgyDH6BbAx+"
    "yDwMfoFsDH7IRgx+gWwMfshQDH6BbAx+yFoMfoFsDH7IZAx+gWwMfshuDH6BbAx+yHgMfoFsDH7Iggx+gWwMfsiMDH6BbAx+yJYM"
    "foFsDH7IoAx+gWwMfsiqDH6BbAx+yLQMfoFsDH7Ivgx+gWwMfsjIDH6BbAx+yNIMfoFsDH7I3Ax+gWwMfsjmDH6BbAx+yPAMfoFs"
    "DH7I+gx+gWwMfskEDH6BbAx+yQ4MfoFsDH7JGAx+gWwMfskiDH6BbAx+ySwMfoFsDH7JNgx+gWwMfslADH6BbAx+yUoMfoFsDH7J"
    "VAx+gWwMfsleDH6BbAx+yWgMfoFsDH7Jcgx+gWwMfsl8DH6BbAx+yYYMfoFsDH7JkAx+gWwMfsmaDH6BbAx+yaQMfoFsDH7Jrgx+"
    "gWwMfsm4DH6BbAx+ycIMfoFsDH7JzAx+gWwMfsnWDH6BbAx+yeAMfoFsDH7J6gx+gWwMfsn0DH6BbAx+yf4MfoFsDH7KCAx+gWwM"
    "fsoSDH6BbAx+yhwMfoFsDH7KJgx+gWwMfsowDH6BbAx+yjoMfoFsDH7KRAx+gWwMfspODH6BbAx+ylgMfoFsDH7KYgx+gWwMfsps"
    "DH6BbAx+ynYMfoFsAAZn+QD/fs6IDH6BgAx+zpIMfoGADH7OnAx+gYAMfs6mDH6BgAx+zrAMfoGADH7Ougx+gYAMfs7EDH6BgAx+"
    "zs4MfoGADH7O2Ax+gYAMfs7iDH6BgAx+zuwMfoGADH7O9gx+gYAMfs8ADH6BgAx+zwoMfoGADH7PFAx+gYAMfs8eDH6BgAx+zygM"
    "foGADH7PMgx+gYAMfs88DH6BgAx+z0YMfoGADH7PUAx+gYAMfs9aDH6BgAx+z2QMfoGADH7Pbgx+gYAMfs94DH6BgAx+z4IMfoGA"
    "DH7PjAx+gYAMfs+WDH6BgAx+z6AMfoGADH7Pqgx+gYAMfs+0DH6BgAx+z74MfoGAAAZpAQD/fn7YDH5akAx+fuIMflqQDH5+7Ax+"
    "WpAMfn72DH5akAx+fwAMflqQDH5/Cgx+WpAMfn8UDH5akAx+fx4MflqQDH5/KAx+WpAMfn8yDH5akAx+fzwMflqQDH5/Rgx+WpAM"
    "fn9QDH5akAx+f1oMflqQDH5/ZAx+WpAMfn9uDH5akAx+f3gMflqQDH5/ggx+WpAMfn+MDH5akAx+f5YMflqQDH5/oAx+WpAMfn+q"
    "DH5akAx+f7QMflqQDH5/vgx+WpAMfn/IDH5akAx+f9IMflqQDH5/3Ax+WpAMfn/mDH5akAx+f/AMflqQDH5/+gx+WpAMfoAEDH5a"
    "kAx+gA4MflqQAAZqCQD/foAYDH5akAx+gCIMflqQDH6ALAx+WpAMfoA2DH5akAx+gEAMflqQDH6ASgx+WpAMfoBUDH5akAx+gF4M"
    "flqQDH6AaAx+WpAMfoByDH5akAx+gHwMflqQDH6Ahgx+WpAMfoCQDH5akAx+gJoMflqQDH6ApAx+WpAMfoCuDH5akAx+gLgMflqQ"
    "DH6Awgx+WpAMfoDMDH5akAx+gNYMflqQDH6A4Ax+WpAMfoDqDH5akAx+gPQMflqQDH6A/gx+WpAMfoEIDH5akAx+gRIMflqQDH6B"
    "HAx+WpAMfoEmDH5akAx+gTAMflqQDH6BOgx+WpAMfoFEDH5akAx+gU4MflqQAAZzLQAXfXAADH8qEAQAAAAMflpcAAgAAAwGk3AA"
    "BnQNAAd9cAAMBpNwAAZ+8QB/ftv0DH737Ax+3AYMfvfsDH7cGAx+9+wMftwqDH737Ax+3DwMfvfsDH7cTgx+9+wMftxgDH737Ax+"
    "3HIMfvfsDH7chAx+9+xMftxyDH737Ex+3GAMfvfsTH7cTgx+9+xMftw8DH737Ex+3CoMfvfsTH7cGAx+9+xMftwGDH737AAGf3kA"
    "f37clgx++AAMftyoDH74AAx+3LoMfvgADH7czAx++AAMftzeDH74AAx+3PAMfvgADH7dAgx++AAMft0UDH74AAx+3SYMfvgATH7d"
    "FAx++ABMft0CDH74AEx+3PAMfvgATH7c3gx++ABMftzMDH74AEx+3LoMfvgATH7cqAx++AAABoABAH9+3TgMfvgUDH7dSgx++BQM"
    "ft1cDH74FAx+3W4MfvgUDH7dgAx++BQMft2SDH74FAx+3aQMfvgUDH7dtgx++BQMft3IDH74FEx+3bYMfvgUTH7dpAx++BRMft2S"
    "DH74FEx+3YAMfvgUTH7dbgx++BRMft1cDH74FEx+3UoMfvgUAAaAiQB/ft3aDH74KAx+3ewMfvgoDH7d/gx++CgMft4QDH74KAx+"
    "3iIMfvgoDH7eNAx++CgMft5GDH74KAx+3lgMfvgoDH7eagx++ChMft5YDH74KEx+3kYMfvgoTH7eNAx++ChMft4iDH74KEx+3hAM"
    "fvgoTH7d/gx++ChMft3sDH74KAAGgREAf37efAx++DwMft6ODH74PAx+3qAMfvg8DH7esgx++DwMft7EDH74PAx+3tYMfvg8DH7e"
    "6Ax++DwMft76DH74PAx+3wwMfvg8TH7e+gx++DxMft7oDH74PEx+3tYMfvg8TH7exAx++DxMft6yDH74PEx+3qAMfvg8TH7ejgx+"
    "+DwABoGZAH9+3x4MfvhQDH7fMAx++FAMft9CDH74UAx+31QMfvhQDH7fZgx++FAMft94DH74UAx+34oMfvhQDH7fnAx++FAMft+u"
    "DH74UEx+35wMfvhQTH7figx++FBMft94DH74UEx+32YMfvhQTH7fVAx++FBMft9CDH74UEx+3zAMfvhQAAaCIQB/ft/ADH74ZAx+"
    "39IMfvhkDH7f5Ax++GQMft/2DH74ZAx+4AgMfvhkDH7gGgx++GQMfuAsDH74ZAx+4D4MfvhkDH7gUAx++GRMfuA+DH74ZEx+4CwM"
    "fvhkTH7gGgx++GRMfuAIDH74ZEx+3/YMfvhkTH7f5Ax++GRMft/SDH74ZAAGgqkAf37gYgx++HgMfuB0DH74eAx+4IYMfvh4DH7g"
    "mAx++HgMfuCqDH74eAx+4LwMfvh4DH7gzgx++HgMfuDgDH74eAx+4PIMfvh4TH7g4Ax++HhMfuDODH74eEx+4LwMfvh4TH7gqgx+"
    "+HhMfuCYDH74eEx+4IYMfvh4TH7gdAx++HgABoMxAH9+4QQMfviMDH7hFgx++IwMfuEoDH74jAx+4ToMfviMDH7hTAx++IwMfuFe"
    "DH74jAx+4XAMfviMDH7hggx++IwMfuGUDH74jEx+4YIMfviMTH7hcAx++IxMfuFeDH74jEx+4UwMfviMTH7hOgx++IxMfuEoDH74"
    "jEx+4RYMfviMAAaDuQB/fuGmDH74oAx+4bgMfvigDH7hygx++KAMfuHcDH74oAx+4e4MfvigDH7iAAx++KAMfuISDH74oAx+4iQM"
    "fvigDH7iNgx++KBMfuIkDH74oEx+4hIMfvigTH7iAAx++KBMfuHuDH74oEx+4dwMfvigTH7hygx++KBMfuG4DH74oAAGhEEAf37i"
    "SAx++LQMfuJaDH74tAx+4mwMfvi0DH7ifgx++LQMfuKQDH74tAx+4qIMfvi0DH7itAx++LQMfuLGDH74tAx+4tgMfvi0TH7ixgx+"
    "+LRMfuK0DH74tEx+4qIMfvi0TH7ikAx++LRMfuJ+DH74tEx+4mwMfvi0TH7iWgx++LQABoTJAH9+4uoMfvjIDH7i/Ax++MgMfuMO"
    "DH74yAx+4yAMfvjIDH7jMgx++MgMfuNEDH74yAx+41YMfvjIDH7jaAx++MgMfuN6DH74yEx+42gMfvjITH7jVgx++MhMfuNEDH74"
    "yEx+4zIMfvjITH7jIAx++MhMfuMODH74yEx+4vwMfvjIAAaFUQB/fuOMDH743Ax+454MfvjcDH7jsAx++NwMfuPCDH743Ax+49QM"
    "fvjcDH7j5gx++NwMfuP4DH743Ax+5AoMfvjcDH7kHAx++NxMfuQKDH743Ex+4/gMfvjcTH7j5gx++NxMfuPUDH743Ex+48IMfvjc"
    "TH7jsAx++NxMfuOeDH743AAGhdkAf37kLgx++PAMfuRADH748Ax+5FIMfvjwDH7kZAx++PAMfuR2DH748Ax+5IgMfvjwDH7kmgx+"
    "+PAMfuSsDH748Ax+5L4MfvjwTH7krAx++PBMfuSaDH748Ex+5IgMfvjwTH7kdgx++PBMfuRkDH748Ex+5FIMfvjwTH7kQAx++PAA"
    "BoZhAH9+5NAMfvkEDH7k4gx++QQMfuT0DH75BAx+5QYMfvkEDH7lGAx++QQMfuUqDH75BAx+5TwMfvkEDH7lTgx++QQMfuVgDH75"
    "BEx+5U4MfvkETH7lPAx++QRMfuUqDH75BEx+5RgMfvkETH7lBgx++QRMfuT0DH75BEx+5OIMfvkEAAaG6QB/fuVyDH75GAx+5YQM"
    "fvkYDH7llgx++RgMfuWoDH75GAx+5boMfvkYDH7lzAx++RgMfuXeDH75GAx+5fAMfvkYDH7mAgx++RhMfuXwDH75GEx+5d4MfvkY"
    "TH7lzAx++RhMfuW6DH75GEx+5agMfvkYTH7llgx++RhMfuWEDH75GAAGh3EAf37mFAx++SwMfuYmDH75LAx+5jgMfvksDH7mSgx+"
    "+SwMfuZcDH75LAx+5m4MfvksDH7mgAx++SwMfuaSDH75LAx+5qQMfvksTH7mkgx++SxMfuaADH75LEx+5m4MfvksTH7mXAx++SxM"
    "fuZKDH75LEx+5jgMfvksTH7mJgx++SwABo5lAX9+79IMfqvgDH7v9Ax+rGQMfvAWDH6s6Ax+8DgMfq1sDH7wWgx+rfAMfvB8DH6u"
    "dAx+8J4Mfq74DH7wwAx+r3wMfvDiDH6wAAx+8QQMfrCEDH7xJgx+sQgMfvFIDH6xjAx+8WoMfrIQDH7xjAx+spQMfvGuDH6zGAx+"
    "8dAMfrOcDH7x8gx+tCAMfvIUDH60pAx+8jYMfrUoDH7yWAx+tawMfvJ6DH62MAx+8pwMfra0DH7yvgx+tzgMfvLgDH63vAx+8wIM"
    "frhADH7zJAx+uMQMfvNGDH65SAx+82gMfrnMDH7zigx+ulAMfvOsDH661Ax+884MfrtYDH7z8Ax+u9wMfvQSDH68YAx+9DQMfrzk"
    "DH70Vgx+vWgMfvR4DH697Ax+9JoMfr5wDH70vAx+vvQMfvTeDH6/eAx+9QAMfr/8DH71Igx+wIAMfvVEDH7BBAx+9WYMfsGIDH71"
    "iAx+wgwMfvWqDH7CkAx+9cwMfsMUDH717gx+w5gMfvYQDH7EHAAGkcUAA37mwAAGkdUAA37nSAAGkeUAA37n0AAGkfUAA37oWAAG"
    "kgUAA37o4AAGkhUAA37paAAGkiUAA37p8AAGkjUAA37qeAAGkkUAA37rAAAGklUAA37riAAGkmUAA37sEAAGknUAA37smAAGkoUA"
    "A37tIAAGkpUAA37tqAAGkqUAA37uMAAGkrUAA37uuAAGksUAA37vQAAGktUAA372NAAGkwAAwgbjBuQG5QbmBucG6AbpBuoG6wbs"
    "Bu0G7gbvBvAG8QbyBvMG9Ab1BvYG9wb4BvkG+gb7BvwG/Qb+Bv8HAAcBBwIG4gcDBwgHBAcFBwYHBwcJBwoHCwcQBwwHDQcOBw8H"
    "EQcSBxMG3wbgBuEHFAcVBxYHFwcYBxkO4w7kDuUO5g7nDugO6Q7qDusO7A7tDu4O7w7wDvEO8g7zDvQO9Q72DvcO+A75DvoO+w78"
    "Dv0O/g7/DwAPAQ8CDwcPDw7fDuAO4Q7iAAaT0QUvC+AAAAvgAZAKYUMBBwga0AQ4DJAFAQcJGtADAAs5DADMAMgMfXAADEt8nGCS"
    "KAJhg3FEYpNyRGAhIQHRDzGskBoCnGMQISAyOJAWA4wzLAg00QvSC+MCYBIiAlAXEgZQGBIHkAYxDJAFQxCP9DIMAAsACQJMArgA"
    "qACwDH4JAAxRCygMfyoQUIAZAFCCGQNQgxkEUIgZB1CHGQhQixkLUIwZDFCNGQ1QjhkOUI8ZD1CKGQlQgYgEiwZQgnAnGQNQiiAI"
    "iQAZCVCBiBmLBlCCcCwZA1CKIAiJABkJUIGIGosGUIJwMRkDUIogCIkAGQlQgYgriwZQgnA2GQNQiiAIiQAZCWGDcUBik3JAYBIi"
    "AoUScgQiAZASAYxx1mEeQRGJAdEKYRCQCwkUkAoBjZAJCRWQCAGMkAcJFAALAAkAxADAAJoAkgCwAKgACQxRXBgACwAJ0TagAQAJ"
    "0TYvhi+WL6ZPImpDLxa/TgAJv14ACb/uAAnQLUALAAm1awAJYfZQgYgEiwjQIDEAiQLRIKAnAAnRHqAkAAlQgYgZiwjQGjEAiQLR"
    "HKAbAAnRGqAYAAlQgYgaiwjQFDEAiQLRGKAPAAnRFqAMAAlQgYgriwjQDjEAiQLRFKADAAnREqAAAAlBC2SjkAwBjNIGMqwiEL9L"
    "AAmwgwAJTyZq9mn2AAto9gCwAAkMfgkADH9L4Ax/l2CMfyIADH6EYIx/HjAMfoRgjH8eMAx+jIAMfpBwDH4KGAx/S+AMfz0wTyLQ"
    "B0ALAAnQBkALAAnQBkALAAnQBUALAAlPJgALAAkMfzCADH+UYAx+ibAMforgL4Yvli+mL7ZPItAXQAvkVSAIiSLRG+AkIQHRG2AR"
    "0RshAdAUQAsACdATQAsACdATQAsACdASQAsACb9VAAnQFEALAAkgCIkIsCQACdEH4AAhAtEHIQKgAeAB4ABPJmv2avZp9gALaPYM"
    "BsBADFEJDIx/ANAMfzCADH+UYAx+ibAMforgDH7ZAAxIUZYMfoMiDH87MC+GL5Yvpi+2TyLRPmoSKqiJYeAAIQLbPGSyvndksuBV"
    "GQJQghkDUIMZBFCBiASLBlCCcCcZA1CKIAiJABkJUIGIGYsGUIJwLBkDUIogCIkAGQlQgYgaiwZQgnAxGQNQiiAIiQAZCVCBiCuL"
    "BlCCcDYZA1CKIAiJABkJ0CRAC2SyUIGIBIsB0BsZClCBiBmLAdAZGQpQgYgaiwHQGBkKUIGIK4sB0BYZCtAZQAtkspAaAY2QFgkW"
    "kBcBjZATCRaQE5ETCRWQEwGM0glgsgIUvl17BEoQi6BPJmv2avZp9gALaPYAgACEAJAAkgEAAMsAsAx+CQAMfxReDH8Ubgx/FI4M"
    "fxSujH8A1Ix/ANgMCCwADAgtQE8iL0a/cgAJZPLQE0ALAAlk9iAIiRnREdIRYxYiMXIC1gxgYnABJgJACDBsIDKQDwMHAxrQCzMM"
    "5TPgACMCRRCP/HMERBCL6OABTyYACwAJAMwACYx/ANQMCCFgDEwk7Ax+2RIMfXAAkBAEBwEa0AgxDFISQghCCFAUMgxxRIUnIQFQ"
    "IREBUCIACxECAMwACQx9cADgTjQAiwrRIGASIAiLN+ABIQJPIrC6ZOJPJuROkAU0AIsIlAPQAkArAAkAZToAAAkMfgowkAU0AIsI"
    "lAPQAkArAAkAbDoBAAkMfgowkAU0AIsIlAPQAkArAAkAaEkuAAkMfgow0QdgFCAIiQg0AI0CYBSv+AAJZAPQPkArAAkACwAJAAmM"
    "fwG8jH8A0AAGmegDdgwIjMAuTE5xLUtMPCxKSUFKPkhASz0AAC+GL5ZPIrznAAngDC8G0A4vBuB0LwZVi1aM5wDQCUAL5AB/DE8m"
    "afYAC2j2TyIvRtADQAsACb/jZPZPJgALAAkMfz0wDA2/oAwQLyDQAUArdP4ACQwGwOAvhi+WL6Yvti/GL9Yv5k8iXfhc+WhDaVNq"
    "Y2tzbsUv1mSDZZNmo9AkQAtns38EIAiJN9EiYRIvFmDFQBhgDy8GYMVAGGAPLwbQHVXxQAtksy8G0BxV8UALZLNh9jEIQQgvFtAX"
    "ZdNAC2SzYfYwHFLyEg7QFFXxQAtksy8G0BBV8UALZLNh9jEMQQgvFtANZdNAC2SzYfYwHFLyEg9/DE4Qi71PJm72bfZs9mv2avZp"
    "9mj2AAvgAQAJDA1D0Axj/PgMBpJQDAaR8NNJoHUACdNJoHIACdNLoG8ACdNIoGwACdNHoGkACdMvoGYACS9GL1YvZi92TyLQD0AL"
    "5AhPJmf2ZvZl9mT2IAiLAQALAAlPIlDzLwZQ8y8GUPMvBi92Z2NmU2VD0ARAC+QIfxBPJgALAAkACQwNn+AMDUyQL4Yvli+mL7Yv"
    "xi/WTyJoQ2lTamNrc1z3bcVmxTasZm9kg2WTZ7PQEUALAAlNEIv0TyZt9mz2a/Zq9mn2aPYAC+ABL4Yvli9GTyLQCUALAAlU8bv3"
    "AAngACgCKQJPJmT2afYAC2j2AAkMDTNADA1KwAwIVODTFaABAAnTENAIMFzRCDAWiQrRCGESYGMwGNEHMBzRBzAWiQFDKwAJAAvg"
    "AP+AAAAAwAAADFPt4P/4AAAA4AAADA0qQAwNK0AMDUTwDA00sAwNPlCMfwIoDA1D0E8iL4Yvli+mL7bQKtQrQAsACdEr4AEhAtAq"
    "QAvkANAqQAvkLiAIiT3QKEAL5AQgCIk42yfZJ+oEZLbheAQXCBrQJzgMYJYoAuAuGAFglhgCYJYYA9AjQAsACdAdYAJhg3FkIQJg"
    "lhgLGA1glhgMGA5glhgPYYNxQOAHIQBxCBgZ4AAhAhEB4H9xECEAcQZgliEBShCL0NEI4AEhANAO1A9ACwAJa/Zq9mn2aPZPJgAL"
    "4AEACQwIb9AMUVw4QAAAAAxRCQwMBf7YDAbCIAwIDjAMTCTsjH8FHAx+CgAAADW9DFK2SAwIDDDAAAAAAAAAAQAAAAEA8AAAAKAA"
    "Bp1nAAlAwAAAAAAAAAEABp1+AA7//wAAAADAAAAAAAAAAwAGnZgACQIHAAAAAAAAwAAGnbwEFE8iL4Yvli+makPheAQXCBrQXDgM"
    "UIKIAYtSUIOIAYtP0BJACwAJUI0YC9FXYBJAKUAYQBhRjjAcGAxhg3F0YBBig3JIiACJE4gBiR+IAokYiAOJHmAicPAiAhIBIAiL"
    "JtEBIQCgKQAJDFFcOAx+CgRgInAQIgISAZOAMDCJFKAWAAmEEcgBiQ+gEQAJ4wGgAQAJ4wKEE3ABgBOIHosH4ACAE4QRIDuAEWAQ"
    "cAEhAGr2afZo9k8mAAsACeAAr/coAtAyQAtko0ARi/fheAAXCRrQLDkMUJsYC1CcGAxhg3FIYpNySGAiIQJQIREBcSxyLWODcz5Q"
    "giAIiTaIAYsbYBAgCIsIYCDIAYnRkDhjg3M8IwGvyQAJYDBgDOUQMFaLBHDwIwCAMa/CAAlgIOX+IFkiAK/CAAlgECAIiwRgIMgC"
    "iRCvsQAJiAGLDGAwcBAjAGAMlRUwUosFYCDl/SBZIgCvogAJr6MACVCDcAPhDyAZGAPQB0ALZKOvmQAJAQACBADAAAkMUrZIDFPt"
    "4AwIDVAMCAzgZFNlY+ZKZ/JQ8U8iLwbQA0ALAAl/BE8mAAsACQwNCqAvhi+WL6Yvti/GL9ZPImhDaVNqY2tzXPhtxVD3LwZnxTe8"
    "ZINlk9AHQAtmo00Qj/R/BE8mbfZs9mv2avZp9mj2AAvgAQwNQ9BPIi9GL1YvZi92u4MACWf2ZvZl9mT2dtZQ8S8G0A9ACwAJfwQg"
    "CIkU0A1ACwAJ4Q8gGXABYgPRC2ES4GQwDAEHARrQCTEMkAcBJOAATyYACwAJTyYAC+ABAKoACQwM/2AMBrRQDEwk7AxLfJzRHGAS"
    "0hxjIjMAiSsiAtQblSpgQiAIiSFQQogBix5QQ4hAiRuQIQFMUkTjBCEYiQpx/wQUIRiJBDIziw/iAKANFCSgAhQ0MjOLCJAPAU6S"
    "DgIXARpBGUEJQQkEFpAIRRCP1zQMAAsACQDAAKoAnA98AMgACQxIV8SMfwh0DEt8nAAAAABQ8XDWHwHQAUArAAkMDZhwTyIvdnbW"
    "L2ZmU2VD5ADQBUAL5wB/CE8mAAsACdACQCt21gAJDA2KUAwNnyBPIrt75AFPJiAIiQnRBmERkAgBBwEa0AUxDNAFIBLgAQALAAkA"
    "zAAJDH7ZEgx9cAAMftmQTyLQCEAL5AEgCIkI0QbSB+MMYBYiAkMQj/tyBOABTyYACwAJDA2bgAxRXNwMftmgL4Yvlk8iL1a6vAAJ"
    "0Qa5P2QRZJNl9uYB1wTQBUALAAlPJmn2AAto9gx+2RIAQMBADA2W0GNDc1hgMXAB4QswF4sA4AAjAUAIcwgzDGMyYELhECAZYTIh"
    "C9AJIQsjEhNYE2kTemDyEwvgABME0AUTDJAEAExw1nNYAAsjAADEAAlAAAAAAgDAwAAGomEAA31wAAAGowEAA31wAAAGo1EAB376"
    "wAx9cAAABqOBABN/lGAMflrUDH5azgx/l2CMfyIAAAajnQADflrIAAalEAAEjH8DpgAGpTAABIx/A6YABqWpAAN+Wy4ABqW9AAN+"
    "WygABqYQAASMfyIAAAamIQATfomwDH6BtAx+frAMfoRgjH8eMAAGpj0AF35+qAwIgOAMfoG0DH5+xAx+hGCMfx4wAAamXQADfn6o"
    "AAancAAEjH8iAAAGp4EAH38wgAx+o7gMfpEIDH9L4Ax/PTAMfzswDH87MAx+kQAABqhhABN+iuAMfvmUDH73zgx+jIAMfpBwAAao"
    "fQADfvfEAAaskAACBwMABqygABIHCAcEBwUHBgcHBwkHCgcLDwcABqzAABIHEAcMBw0HDgcPBxEHEgcTDw8ABqzgABwG3wbgBuEG"
    "4g7fDuAO4Q7iBxQHFQcWBxcHGAcZAAax4QADflqQAAaybQADflqQAAazZQADflqQAAaznQADfXAAAAaz2QADfXAAAAa0YQAHfwrQ"
    "DH5bQgAGtLEAA31wAAAGtQUAA31wAAAGtVEAA31wAAAGtbkAA35akAAGthkAA35akAAGtkgADIx/ItAMfoMMDH6DMAAGts0AD31w"
    "ACAAAACMfxtwjH8ARAAGt3EAC31wAAx/CtAMfltCAAa39QAPfXAADH8qEAQAAAAMflpcAAa4kQADflqQAAa5IQADflqQAAa5nQAP"
    "Dc7+DH5ZwAx9cAAMfvrAAAa55QADfXAAAAa6JQADfXAAAAa6dQAHfXAADA1/wAAGur0AAw4TIAAGuvQABIx/ItAABrslAAMcMygA"
    "BrtYAASMfxpAAAbK9QBXflf8DH+eQIx/HZAMflkcjH8V8Ax+NhSMfx0wDH46lAx+PqQMflC4DH5SIAx+lpAMfk8QDH5QMAx+MOAM"
    "fjFwDH6WRAx+L8AMfjBQDH6YIAx+n8gMfhQIAAbOiACgjH8dMAx+kYwMfhQIDH4WbAx+FJgMfha0DH4XBAx+FToMfpHADH6gBIx/"
    "FfAMfheUDH4Z1Ax+oPQMfhrcjH8ZMAx+mDSMfx/gDH4fpAx+G34MfiCsDH4csAx+IbwMfh3iDH4iBAx+HnIMfiVIDH+eQIx/HZAM"
    "fiWYDH6YSAx+R6QMfkf0DH6h8Ax+JeAMficADH6iXAx+KBAMfiwADH6ejAAG0fQAZIx/HTAMfigQDH4vMAx+K3AMfphsDH6isIx/"
    "FfAMfkiEjH8gcAx+StgMfpZ8DH6ivwx+MbgMfjQMDH6WaAx+oswMfkzgDH5OAAx+ozwMflNwDH5V1Ix/GTAMflb0DH5Uogx+o54A"
    "BtMtABt+IwyMfxkwDH4kQAAFAAAMflzwDH5cwAx+PqQABtUdAD9+2QCMfvukjH7/sAx+2RIMfXAA4LCBBIx/HrABgAAADH6QoIx/"
    "ABgABAAADH6mLMAAAQCMfwIcDFPuFAxT7hUABtWpAAN9cAAABtexAC9/g6AMfqpMDH1wAIx/BDQMfqqEDH4KHAwNgsAMflzwDH5c"
    "wAwNf8BAAAAAjH8JoAAG2EQACIx/CaAMfXAAAAbYjQADfXAAAAbYxQADfXAAAAbaNQATfXAADH5c8Ax+XMAMfgoQjH77oAAG2lEA"
    "A34KDAAG3CkAJ31wAIx/IqAMfqqgDH+cMAAAv/+MfyGADH+coAx+qrAMfgoIjH77oAAG3HUAA31wAAAG3e0AE31wAIx/IqAMfqqm"
    "AAF//4x/IYAABt5NAAN9cAAABt+hACN9cAAMflzwDH5cwAx+CgiMfvugjH77oN////8MfgoMjH77oAAG4YUAJ31wAIx/IqAMfqq0"
    "DH+cMAAC//+MfyHADH+coIx/IYAMfgoIjH77oAAG4rgALIx/H1AMBpNwDH8qEAAF//8Mf52gjH8ioIx/ItAMfXAAAAUAAAx+1ugM"
    "DTSwAAbj5QAjfXAAAAL//wx/nKAMfgoUjH77oP/+AAAMU+4VDFPuFIx++6QABuRNAAN9cAAABuZxADt9cACMfyEADH8qEIx/IqCM"
    "fyLQDH5c8Ax+XMAMfqrc//oAAAwNgWCMfwBEDH9AIAx/naCMfxtAjH8hgAAG6DkAI3+doIx/G3CMfxtAjH8ARAx9cACMfyGADH6q"
    "vAADAAAMDSpAAAbpSQAPf52gjH8bcIx/CaAMfXAAAAbq+AAgjH8hgAx9cACMfxtADH6rHIx/G3AgsAAAjH77oAx/PTAABuvFABN9"
    "cACMfvugjH8hgIx/AEQMf0XgAAbtRQATfXAAjH8ARAx/naCMfx3wDH+eAAAG7skAK31wAAx/naAMfo9AAAGAAIx/AESMfweIjH8i"
    "0AAEAAAMfqs6DA1zkAx+q1IABvB1AA99cAAMf52gDH6rXgx/lZAABvCNABd+qzoMDXRwDH6rUgwNdACMfxxAjH8JoAAG8hAAOIx/"
    "IQAMfyoQjH8hgAx+qy6MfyLQjH8ioAx+XPAMflzADH6rOP/6AAAMDYFgjH8ARIx/CaAMfXAAAAbz7AAfjH8fUAx+2dAMfXAAjH8b"
    "QAx/naCMfyKgDH6rLIx/GwAG9a0AD31wAAwNVXAMDVXwjH8hgAAG91AACIx/CaAMfXAAAAb3aAAMjH8hgIx/G3CMfwBEAAb5WAAI"
    "jH8KQAx9cAAABvloACyMfxxAjH8bcIx/H1AMftnQDH+doAx+XPAAOAAADH5cwABAAAAMDXMgDH6rdgAG+1gADIx/CaAMfXAADH5c"
    "8AAG+20AA35cwAAG+4QABIx/HEAABv04AAiMfwpADH1wAAAG/UwAFIx/IYCMfxtADH+doAx+q9AMDXOQAAb+gAAIjH8JoAx9cAAA"
    "Bv6QAASMfwpAAAcAIQADfXAAAAcALQAHf52gDA1boAAHAbwACIx/CaAMfXAAAAcBzAAYjH8hgAx+q4WMfxtwjH8ARIx/G0AMfquM"
    "AAcDnAAIjH8JoAx9cAAABwOsABSMfyGADH6rhox/G3AMfquEDH6rjAAHBUwACIx/CaAMfXAAAAcFXQALfquHDH6rhQx+q4wABwc0"
    "AAiMfwmgDH1wAAAHB0QACIx/IYAMf52gAAcJbQALfquGjH8bcAx+q4wABwmAAAiMfwmgDH1wAAAHCZUAB35c8Ax+XMAABwp0AAiM"
    "fwmgDH1wAAAHDCUACn1wAIx/HJCMfxsABw4BAAd+XPAMflzAAAcOEAAIjH8JoAx9cAAABw+9AAt9cAAMflzwDH5cwAAHD9AABIx/"
    "CaAABxE9ABN9cAAMf52gDH5c8AAWwAAMflzAAAcRWQAXfyT+DA01cIx/HOCMfxyQjH8fUAx+2dAABxLZAAt9cAAMflzwDH5cwAAH"
    "EuwABIx/CaAABxSYABCMfyGADH1wAIx/G0CMfwmgAAcUsQADfqvYAAcWFAAIjH8JoAx9cAAABxYpABt/naCMfyLQjH8HQAADAAAM"
    "fteM//gAAIx/AEQABxdwAAiMfwmgDH1wAAAHF4AABIx/AEQABxj8AAiMfwmgDH1wAAAHGRAABIx/HEAABxskACiMfx9QDH7Z0Ax/"
    "naAMflzwABiAAAx+XMAAHAAAjH8ioAAEAACMfwcgAAcbVQATfyTejH8C9r////+MfwmgDH1wAAAHG3kAAw1ggAAHHBEAA31wAAAH"
    "HGEAB376wAx9cAAABxydAAd++sAMfXAAAAcc4QAHfXAADH76wAAHHR0AB376wAx9cAAABx1xAAt++sAMfXAADH8oHAAHHfUAEn1w"
    "AAx++sAMfyfQDGQPQIx/CwAHHoUAE31wAAx++sAMftmAjH8LMAx/J9AABx69AAd++sCMfwBEAAcfQQAOfXAADH76wAx/J9CMfwsA"
    "ByAdAA59cAAMfvrADH8n0Ix/CwAHIGUAB376wAx9cAAAByDRAAt++sAMfXAAjH8ioAAHIQkAA31wAAAHITkAA31wAAAHIXEAB31w"
    "AAx++sAAByGdAAN9cAAAByG1AANT7hUAByHlAAN9cAAAByIVAAN9cAAAByJRAAt++sAMfXBYDFFcOAAHIxAABAx/izAAByMgAAQM"
    "f4uwAAcjQAAEDH+LwAAHI2AAmAx/i8gMflqQDH+L2gx+WpAMf4vsDH5akAx/i/4MflqQDH+MEAx+WpAMf4wiDH5akAx/jDQMflqQ"
    "DH+MRgx+WpAMf4xYDH5akAx/jGoMflqQDH+MfAx+WpAMf4yODH5akAx/jKAMflqQDH+Msgx+WpAMf4zEDH5akAx/jNYMflqQDH+M"
    "6Ax+WpAMf4zyDH5akAx/jPwMflqQAAclGQABBQAHJSMAAQUAByUtAAEDAAclOAAMBmAGYQZiBn8GqwclAAcmEABkDH4WbAABhqAA"
    "ACcQAAABkAx+FrQAAYagAAAnEAAAAZAMfhcEAAGGoAAAJxAAAAGQDH6fTAABhqAAACcQAAAAyAx+H6QAAYagAAAnEAAAAMgMfiCs"
    "AAGGoAAAJxAAAADIDH4hvAAHJoAABAx+IgQAByaQAAQMfiRAAAcmoAAEDH4Z1AAHJrAABAx+R/QABybAAAQMfkg8AAcm0AADDH4n"
    "AAcm4AAEDH4niAAHJvAABAx+JZgABycAAAQMfiyIAAcnEAADDH4sAAcnIAAEDH4tEAAHJzAABAx+LzAABydAAAQMfi4gAAcnUAAE"
    "DH4tmAAHJ2AABAx+LqgABydwAAQMfi94AAcngAAEDH4wUAAHJ5AABAx+MJgAByegAAQMfjFwAAcnsAAEDH40DAAHJ8AABAx+StgA"
    "ByfQAAQMfjqUAAcn4AAEDH48nAAHJ/AAAwx+TgAHKAAABAx+TogABygQAAQMflIgAAcoIAAEDH5SyAAHKDAABAx+UDAAByhAAAQM"
    "flXUAAcoUAAEDH5WZAAHKGAABAx+VvQAByhwAAQMflkcAAcogABkDH5jJAAAAGQAAABkAAAAAQx+ZSwAAABkAAAAZAAAAAEMfmc0"
    "AAAAZAAAAGQAAAABDH5pPAAAAGQAAABkAAAAAQx+a0QAAABkAAAAZAAAAAEMfsU4AAAnEAAAA+gAAAADDH7KgAAHKPAABAx+z8gA"
    "BykAAAQMftDQAAcpEAAEDH7R2AAHKSAAFAx+xTgAACcQAAAD6AAAAAMMfsqAAAcpQAAEDH7PyAAHKVAABAx+0NAABylgAAQMftHY"
    "AAcpcAEUDH7mwAAAE4gAAAH0AAAABQx+50gAABOIAAAB9AAAAAUMfufQAAATiAAAAfQAAAAFDH7oWAAAE4gAAAH0AAAABQx+6OAA"
    "ABOIAAAB9AAAAAUMfuloAAATiAAAAfQAAAAFDH7p8AAAE4gAAAH0AAAABQx+6ngAABOIAAAB9AAAAAUMfusAAAATiAAAAfQAAAAF"
    "DH7riAAAE4gAAAH0AAAABQx+7BAAABOIAAAB9AAAAAUMfuyYAAATiAAAAfQAAAAFDH7tIAAAE4gAAAH0AAAABQx+7agAABOIAAAB"
    "9AAAAAUMfu4wAAATiAAAAfQAAAAFDH7uuAAAE4gAAAH0AAAABQx+70AAABOIAAAB9AAAAAUMfvY0AActkQATfl0oDH5bYIx/IwAM"
    "fmMkDH5tTAAHLa0AB35c8Ax+XMAABy8wAAOMfwsABy89AANT7eAABy9IAECMfvukjH8ItIx/COgMftmQjH8bsMCwAACMfyJQDH5c"
    "8Ax+XMCMfyLQDH7ZoIx/CRgAQMBADA2aMIx/AESMfyKgAAcxHQAafXAAjH8fUAx/KhAMBpNwjH8ckAx+XPCMfwsABzFBAAd+XMAM"
    "U+3gAAcxUAAMjH8i0AAMAACMfwlMAAcyCQAXfvrAjH8i0Ax9cAAMflzwDH5cwAwNf8AABzLJABd++sCMfyLQDH1wAAx+XPAMflzA"
    "DA2CwAAHM4kAF376wIx/ItAMfXAADH5c8Ax+XMAMDYKQAAc0SQAXfvrAjH8i0Ax9cAAMflzwDH5cwAwNgpAABzTIAAiMfyKgDH1w"
    "AAAHNbkAF31wAAwGk3CMfwswAAEAAAx/ikQMftsgAAc2IQAHfXAADA4TIAAHNmUAA31wAAAHOCkAA35akA==")


def find_u4(zf):
    for name in zf.namelist():
        if os.path.basename(name).lower() in ("u4", OUT_NAME):
            return name
    return None


def apply_patch(data, glyphs, boss):
    if len(data) != U4_SIZE:
        raise ValueError("u4 is %d bytes, expected %d" % (len(data), U4_SIZE))
    crc = zlib.crc32(data) & 0xFFFFFFFF
    if crc == PATCHED_CRC:
        raise ValueError("this u4 is already patched (CRC %08x)" % crc)
    if crc != ORIG_CRC:
        raise ValueError("u4 CRC is %08x, expected the original %08x" % (crc, ORIG_CRC))
    out = bytearray(data)
    for off, blob in PATCHES:
        out[off:off + len(blob)] = blob
    sw = bytearray(len(glyphs))
    sw[0::2] = glyphs[1::2]
    sw[1::2] = glyphs[0::2]
    out[GLYPH_FILE_OFF:GLYPH_FILE_OFF + len(sw)] = sw
    out[BLOB_ROM:BLOB_ROM + len(boss)] = swap16(boss)
    out = bytes(out)
    crc = zlib.crc32(out) & 0xFFFFFFFF
    if crc != PATCHED_CRC:
        raise ValueError("patched CRC is %08x, expected %08x" % (crc, PATCHED_CRC))
    return out


def mra_text():
    import re
    t = re.sub(r'(<part name="matsuri_u4" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % PATCHED_CRC, MRA_TEMPLATE)
    t = re.sub(r'(<part name="matsuri_u2" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % U2_PATCHED_CRC, t)
    return re.sub(r'(<part name="matsuri_u23" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % U23_PATCHED_CRC, t)


def main():
    ap = argparse.ArgumentParser(description="Patch Muchi Muchi Pork u4 into matsuri_u4 (Secret Matsuri, build 104)")
    ap.add_argument("input", help="mmpork.zip or a loose original u4 file")
    ap.add_argument("-o", "--output", help="where to write matsuri_u4")
    ap.add_argument("--zip", action="store_true", help="also write mmporkmat.zip (input must be a zip)")
    ap.add_argument("--mra", action="store_true", help="also write the MiSTer .mra")
    ap.add_argument("--god", required=True, help="your Xbox 360 Muchi Muchi Pork! GOD package (.zip or .7z) "
                    "holding D51AAA66751AC42DD8A0 and D51AAA66751AC42DD8A0.data")
    ap.add_argument("--pink", required=True, help="your Pink Sweets romset, pinkswts.zip (the extra bosses)")
    a = ap.parse_args()
    try:
        glyphs = build_glyphs(a.god)
    except (OSError, ValueError, KeyError, IndexError, struct.error, lzma.LZMAError, zipfile.BadZipFile) as e:
        sys.exit("error: GOD package: %s" % e)
    print("GOD package OK: FEVER counter digits read")
    try:
        mem, sheets = read_pink(a.pink)
        boss = build_blob(mem, BOSS_RECIPE)
        voices = read_voices(a.pink)
    except (OSError, ValueError, AssertionError, IndexError, struct.error, zipfile.BadZipFile) as e:
        sys.exit("error: Pink Sweets: %s" % e)
    print("Pink Sweets OK: bosses read")

    is_zip = zipfile.is_zipfile(a.input)
    if is_zip:
        with zipfile.ZipFile(a.input) as zf:
            name = find_u4(zf)
            if not name:
                sys.exit("error: no u4 inside %s" % a.input)
            data = zf.read(name)
    else:
        with open(a.input, "rb") as f:
            data = f.read()

    try:
        patched = apply_patch(data, glyphs, boss)
    except ValueError as e:
        sys.exit("error: %s" % e)

    folder = os.path.dirname(os.path.abspath(a.input))
    out = a.output or os.path.join(folder, OUT_NAME)
    with open(out, "wb") as f:
        f.write(patched)
    print("original u4 CRC %08x OK" % ORIG_CRC)
    print("wrote %s (CRC %08x)" % (out, PATCHED_CRC))

    if a.zip:
        if not is_zip:
            sys.exit("error: --zip needs mmpork.zip as input")
        zout = os.path.join(folder, SET_NAME)
        with zipfile.ZipFile(a.input) as zi, zipfile.ZipFile(zout, "w", zipfile.ZIP_DEFLATED) as zo:
            u2 = next((i for i in zi.infolist() if i.CRC == U2_ORIG_CRC and i.file_size == U2_SIZE), None)
            if u2 is None:
                sys.exit("error: no original u2 (CRC %08x) inside %s; it is needed for --zip" % (U2_ORIG_CRC, a.input))
            new_u2 = patch_u2(zi.read(u2), sheets)
            if zlib.crc32(new_u2) != U2_PATCHED_CRC:
                sys.exit("error: patched u2 CRC is %08x, expected %08x" % (zlib.crc32(new_u2), U2_PATCHED_CRC))
            u23, u24 = (next((i for i in zi.infolist() if i.CRC == c and i.file_size == 0x400000), None) for c in (U23_CRC, U24_CRC))
            if u23 is None or u24 is None:
                sys.exit("error: no original u23 and u24 (CRC %08x, %08x) inside %s; they are needed for --zip" % (U23_CRC, U24_CRC, a.input))
            new_u23, same_u24 = patch_sound(zi.read(u23), zi.read(u24), voices)
            if zlib.crc32(new_u23) != U23_PATCHED_CRC or zlib.crc32(same_u24) != U24_CRC:
                sys.exit("error: patched u23 CRC is %08x, expected %08x" % (zlib.crc32(new_u23), U23_PATCHED_CRC))
            for info in zi.infolist():
                if info.filename == name:
                    zo.writestr(OUT_NAME, patched)
                elif info is u2:
                    zo.writestr("matsuri_u2", new_u2)
                elif info is u23:
                    zo.writestr("matsuri_u23", new_u23)
                else:
                    zo.writestr(info.filename, zi.read(info.filename))
        print("wrote %s (%s; matsuri_u2 with the new pictures, CRC %08x; matsuri_u23 with the voices, CRC %08x)" % (zout, OUT_NAME, U2_PATCHED_CRC, U23_PATCHED_CRC))
        print("MAME: delete nvram/<set>/nand once, or MAME keeps using the old u2.")
    if a.mra:
        mout = os.path.join(folder, MRA_NAME)
        with open(mout, "w", newline="\n") as f:
            f.write(mra_text())
        print("wrote %s" % mout)
    print("Back up your original u4 before flashing real hardware.")


if __name__ == "__main__":
    main()

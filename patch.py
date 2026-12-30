#!/usr/bin/env python3
"""
Muchi Muchi Pork! Secret Matsuri (Cave CV1000) - patch build 105

Usage (GOD = your Xbox 360 Muchi Muchi Pork! Games-on-Demand package as a .zip or .7z, any name; required):
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip              -> writes matsuri_u4 next to the zip
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --zip        -> also writes mmporkmat.zip (the set with u4, u2 and u23 replaced)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --mra        -> also writes "Muchi Muchi Pork! Secret Matsuri.mra" (MiSTer)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip -o OUT       -> writes the patched matsuri_u4 to OUT
    python3 patch.py u4 --god GOD --pink pinkswts.zip                      -> a loose original u4 works too (no --zip)

The MATSURI ARRANGE FEVER counter digits are cut from the GOD package, and the extra bosses of MATSURI and MATSURI ARRANGE (code, pictures and voices) from
your Pink Sweets romset, pinkswts.zip (required); nothing of either game is stored here. The bosses' pictures go into
u2 and their voices into u23, so MATSURI and MATSURI ARRANGE need matsuri_u2 and matsuri_u23 from --zip as well.

The original u4 must have CRC32 d06cfa42; the result is checked to be 7b5d49e6.
Only the Python standard library is used.
"""
import argparse, base64, os, sys, zipfile, zlib

ORIG_CRC = 0xD06CFA42
PATCHED_CRC = 0x7B5D49E6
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
    "BdEG0gbTFmACIhBD+48EcgTQK0AJAAkAH4AAAAQMAMAAAOcLBAwowBnRM5IA4AIhEEL8jwRxENEt"
    "kgIhEEL8jwRxDtEO0g/TFmACIhBD+48Ecg3QC0AA5AbURmEYIQaJRmVGZhJiUDL3i/avYiEH0CtA"
    "CQAEDBzqfQwAcBCAAAB+DAAKAACAAn4MiAwGDNADBAwA+AACgCYB4APRAiED0QIhA9ArQAkASAys"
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
    "AOACIYYvDOCWL2Nopi8E0StBBwULAADgBAz84UgMmPUNDMx/AAAAAGTgAjQHi0NgfIgCixPQK0AC"
    "5AsAAeBGLyJPEdALQAkA8VD5cAfhFjALiQNhDsccBAzQC0AJAPFQAcgt5AeLBqAu5PhwA+EWMASJ"
    "8VQYdAXQC0AJACZPCwAEfwkABgxAwAYM4MAGDIDBIiEjJSQjIyUG0RJgCCADiQXSImAKiAKJBNAr"
    "QAkACwAA4AkABAz84UgMmPUIDMCMIk8W0AtACQAIICOJFNESYRghH4kT0QHgAiGGL5YvEtgB6Qh4"
    "gYSTcAThFjAEiRDQC0CTZADgACgBeQjgADnwiwrRAOAF6QAhEEn8jwZx9mn2aAHgJk8LAAkACQAJ"
    "DDApfgzwCQQM/OFODFSsUQy5TwUM2P4KDCDfmAC0AAAAAAD/ABAO/w3///////8AAAAA////////"
    "//8AAAAA//////////8AAAAA//////////8AAAAA//////////8LDPASmAC0AAAAAAD/ABAO/wD/"
    "//////8AAAAA//////////8AAAAA//////////8AAAAA//////////8AAAAA//////////8LDPCf"
    "mAC0AAAAAAABADAq/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////8A"
    "AAAA//////////8LDDDTVAC0AAAAAAABAKQfMzL///////8DADAqIyIlJP////8FACAc/wX/////"
    "//8AAAAA//////////8AAAAA//////////8MDLAcmAC0AAAAAAABADAq/wD///////8BASAc/wH/"
    "//////8AAAAA//////////8AAAAA//////////8AAAAA//////////8MDLBnVAC0AAAAAAABAKQf"
    "/z7///////8DADAq/zD///////8FACAc/wD///////8AAAAA//////////8AAAAA//////////8M"
    "DKC5mAC0AAAAAAABABAO/zj///////8DADAq/xr///////8FADAq/wD///////8CKjAq/yr/////"
    "//8AAAAA//////////8KDMD5mAC0AAEAAAABAAUM/wD///////8AAAAA//////////8AAAAA////"
    "//////8AAAAA//////////8AAAAA//////////8LDHAvmAC0AAEAAIABABIM/wD///////8AAAAA"
    "//////////8AAAAA//////////8AAAAA//////////8AAAAA//////////8LDFBLmAC0AAEAAAAB"
    "AFAK/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////8AAAAA////////"
    "//8LDFCAmAC3AAEAAAABAB4P/wD///////8AAAAA//////////8AAAAA//////////8AAAAA////"
    "//////8AAAAA//////////8LDJBomAC0AAEAAAABACYW/wD///////8AAAAA//////////8AAAAA"
    "//////////8AAAAA//////////8AAAAA//////////9+DOCRoAC4AAIAAAABARAO/wH///////8D"
    "ARgV/wH///////8AAAAA//////////8AAAAA//////////8AAAAA//////////9/DPiLWAC4AAIA"
    "AAABAKQf/wD///////8DACAc/wD///////8AAAAA//////////8AAAAA//////////8AAAAA////"
    "//////9/jCQ3oAC4AAIAAAABACAc/wD///////8DADAq/wD///////8AAAAA//////////8AAAAA"
    "//////////8AAAAA//////////9/jFQMoAC4AAIAAAABABAO/wD///////8DACAc/wD///////8F"
    "ADAq/wD///////8AAAAA//////////8AAAAA//////////9+DMRSoAC4AAIAAAABABgV/wD/////"
    "//8DACAc/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////9+jBzOoAC4"
    "AAIAAAABABAO/wD///////8DACAc/wD///////8FADAq/wD///////8AAAAA//////////8AAAAA"
    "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")),
]


# MiSTer MRA (the matsuri_u4 CRC is filled in from PATCHED_CRC when written)
MRA_TEMPLATE = """<!--
  ikacore_CV1k MRA - Muchi Muchi Pork! Secret Matsuri (2026/12/30 B105).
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
    <name>Muchi Muchi Pork! Secret Matsuri (2026/12/30 B105)</name>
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
        <part name="matsuri_u4" crc="7b5d49e6"/>
        <part name="matsuri_u4" crc="7b5d49e6"/>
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
    "AAc38AGSBxMAAAoAAAYqgAAAADAAAAowAAanQAAAAiAAAAxQAAa7wAAAAWAAAA2wAAa+kAAAAgAAAA+wAAbCkAAAAWAAABEQAAbK"
    "MAAAACAAABEwAAbKkAAAADAAABFgAAbK4AAAAGAAABHAAAbMUAAAAJAAABJQAAbX0AAAAMAAABMQAAeVEAAAAGAAABNwAAhUcAAA"
    "AFAAABPAAAhWcAAAAKAAABRgAAhXQAAAAHAAABTQAAhaIAAAAUAAABYQAAhcYAAAARAAABcgAAhzUAAAAIAAABegAAh0MAAABpAA"
    "AB4wAAh64AAAAwAAACEwAAh+EAAAAdAAACMAAAiAYAAAAEAAACNAAApHEAAAI7AAAEbwAA9GQAAAALAAAEegABBiwAAAAIAAAEgg"
    "AA9tYAAAAoAAAEqgABF2AAAAFgAAAGCgADFnkAAAE1AAAHPwAA9ksAAABBAAAHgAAA9pAAAAAJAAAHiQAA9v4AAABiAAAH6wABCV"
    "4AAAACAAAJEoABEL0gAAABIAAJE6ABEL5AAAABIAAJFMABEL9gAAABIAAJFeABEMCAAAABIAAJFwABEMGgAAABIAAJGCABEMLAAA"
    "ABIAAJGUABEMPgAAABIAAJGmABEMUAAAABIAAJG4ABEMYgAAABIAAJHKABEMdAAAABIAAJHcABEMhgAAABIAAJHuABEMmAAAABIA"
    "AJIAABEMqgAAABIAAJISABEMvAAAABIAAJIkABEMzgAAABIAAJI2ABEM4AAAABIAAJJIAC+IAAAAAAoAAJJSAC+ICgAAAAoAAJJc"
    "ABEOKAAAAAoAAJNAAAYqgAAAADAAAJNwAAanQAAAAiAAAJWQAAa+kAAAAgAAAJeQAAbCkAAAAsAAAJpQAAbKMAAAAJAAAJrgAAbK"
    "4AAAAGAAAJtAAAbMUAAAAJAAAJvQAAbX0AAAAMAAAJyQAAbZUAAAAGAAAJzwAAbhgAAAAJAAAJ2AAAeVEAAAAGAAAJ3gAAhUcAAA"
    "AFAAAJ4wAAhWcAAAAKAAAJ7QAAhXQAAAAHAAAJ9AAAhZMAAAAFAAAJ+QAAhaIAAAAUAAAKDQAAhcYAAAARAAAKHgAAh0gAAABkAA"
    "AKggAAh64AAAAwAAAKsgAAh+EAAAAdAAAKzwAAiAYAAAAEAAAK0wAAprQAAAOeAAAOcQAA9GQAAAALAAAOfAABBiwAAAAIAAAOhA"
    "AA9twAAAAUAAAOmAABGLMAAADpAAAPgQADF64AAANuAAAS7wAA9ksAAABBAAATMAAA9pAAAAAJAAATOQAA9v4AAABiAAATmwABCZ"
    "QAAAACAAAUzoABEL0gAAABIAAUz6ABEL5AAAABIAAU0MABEL9gAAABIAAU0eABEMCAAAABIAAU0wABEMGgAAABIAAU1CABEMLAAA"
    "ABIAAU1UABEMPgAAABIAAU1mABEMUAAAABIAAU14ABEMYgAAABIAAU2KABEMdAAAABIAAU2cABEMhgAAABIAAU2uABEMmAAAABIA"
    "AU3AABEMqgAAABIAAU3SABEMvAAAABIAAU3kABEMzgAAABIAAU32ABEM4AAAABIAAU4IAC+IFAAAAAoAAU4SAC+IHgAAAAoAAU4c"
    "ABEOKAAAAAoAAU8AAAYqgAAAADAAAU8wAAanQAAAAiAAAVFQAAa+kAAAAgAAAVNQAAbCkAAAAWAAAVSwAAbKMAAAACAAAVTQAAbK"
    "kAAAADAAAVUAAAbK4AAAAGAAAVVgAAbMUAAAAJAAAVXwAAbX0AAAAMAAAVawAAbckAAAAJAAAVdAAAbewAAAAIAAAVfAAAbhgAAA"
    "AJAAAVhQAAeVEAAAAGAAAViwAAhUcAAAAFAAAVkAAAhWcAAAAKAAAVmgAAhXQAAAAHAAAVoQAAhZMAAAAFAAAVpgAAhaIAAAAUAA"
    "AVugAAhcYAAAARAAAVywAAhzUAAAAIAAAV0wAAh0MAAABpAAAWPAAAh64AAAAwAAAWbAAAh+EAAAAdAAAWiQAAiAYAAAAIAAAWkQ"
    "AAtzsAAAQjAAAatAAA9GQAAAALAAAavwABBiwAAAAIAAAaxwABDLgAAAABAAAayAAA9tYAAAAaAAAa4gABHwkAAAF3AAAcWQADLG"
    "cAAAPGAAAgHwAA9ksAAABBAAAgYAAA9pAAAAAJAAAgaQAA9v4AAABiAAAgywABCUQAAAACAAAh/4ABEL0gAAABIAAiAKABEL5AAA"
    "ABIAAiAcABEL9gAAABIAAiAuABEMCAAAABIAAiBAABEMGgAAABIAAiBSABEMLAAAABIAAiBkABEMPgAAABIAAiB2ABEMUAAAABIA"
    "AiCIABEMYgAAABIAAiCaABEMdAAAABIAAiCsABEMhgAAABIAAiC+ABEMmAAAABIAAiDQABEMqgAAABIAAiDiABEMvAAAABIAAiD0"
    "ABEMzgAAABIAAiEGABEM4AAAABIAAiEYAC+IAAAAAAoAAiEiAC+ICgAAAAoAAiEsABEOKAAAAAoAAiIQAAYqgAAAADAAAiJAAAan"
    "QAAAAiAAAiRgAAa+kAAAAgAAAiZgAAbCkAAAAWAAAifAAAbKMAAAACAAAifgAAbKkAAAADAAAigQAAbK4AAAAGAAAihwAAbLkAAA"
    "AVAAAinAAAbNQAAAAGAAAiogAAbX0AAAAMAAAirgAAbdsAAAAJAAAitwAAbfcAAAASAAAiyQAAbhgAAAAJAAAi0gAAeVEAAAAGAA"
    "Ai2AAAhUcAAAAFAAAi3QAAhWcAAAAKAAAi5wAAhXQAAAAHAAAi7gAAhZMAAAAFAAAi8wAAhaIAAAAUAAAjBwAAhzUAAAAIAAAjDw"
    "AAh0MAAABpAAAjeAAAh64AAAAwAAAjqAAAh+EAAAAhAAAjyQAAiAYAAAAIAAAj0QAAqmoAAAPtAAAnvgAA9FkAAAADAAAnwQAA9G"
    "QAAAALAAAnzAAA9HoAAAAUAAAn4AABBiwAAAAIAAAn6AAA9tYAAAAoAAAoEAABGZsAAAEZAAApKQADGyQAAAc2AAAwXwAA9ksAAA"
    "BBAAAwoAAA9pAAAAAJAAAwqQAA9v4AAABiAAAxCwABCPAAAAACAAAyUoABEL0gAAABIAAyU6ABEL5AAAABIAAyVMABEL9gAAABIA"
    "AyVeABEMCAAAABIAAyVwABEMGgAAABIAAyWCABEMLAAAABIAAyWUABEMPgAAABIAAyWmABEMUAAAABIAAyW4ABEMYgAAABIAAyXK"
    "ABEMdAAAABIAAyXcABEMhgAAABIAAyXuABEMmAAAABIAAyYAABEMqgAAABIAAyYSABEMvAAAABIAAyYkABEMzgAAABIAAyY2ABEM"
    "4AAAABIAAyZIAC+IAAAAAAoAAyZSAC+ICgAAAAoAAyZcABEOKAAAAAoAA5WQAAYqgAAAADAAA4PgAAanQAAAAiAAA4YAAAa+kAAA"
    "AgAAA4gAAAbCkAAAAWAAA5YgAAbKMAAAACAAA5XAAAbKkAAAADAAA5QwAAbK4AAAAGAAA5EgAAbMUAAAAJAAA48QAAbX0AAAAMAA"
    "A4vgAAbckAAAASAAA5JAAAbeQAAAAIAAA5GwAAbg8AAAAJAAA5SQAAeVEAAAAGAAA5TwAAhUcAAAAFAAA5CAAAhWcAAAAKAAA5PA"
    "AAhXQAAAAHAAA5VAAAhZMAAAAFAAA4lgAAhaIAAAAUAAA40AAAhcYAAAARAAA5LAAAhzUAAAAIAAA3hQAAh0MAAABpAAA37gAAh6"
    "4AAABQAAA5NAAAiAYAAAAIAAA60wAAsx8AAAP+AAA3BgAAxssAAAB/AAA44QAAx1IAAAAQAAA5XwAA9FkAAAADAAA4/QAA9GQAAA"
    "ALAAA4qgAA9HoAAAAUAAAydAABBiwAAAAIAAAyfAAA9tYAAAAoAAAypAABHOgAAAIhgAA+0QADJ6wAAAS7AAA0xgAA9ksAAABBAA"
    "A1BwAA9pAAAAAJAAA1EAAA9v4AAABiAAA1cgABJJQAAAASAAA1hAADOdIAAABeAAA14gABCUAAAABGAAA57YABEL0gAAABIAA57q"
    "ABEL5AAAABIAA578ABEL9gAAABIAA58OABEMCAAAABIAA58gABEMGgAAABIAA58yABEMLAAAABIAA59EABEMPgAAABIAA59WABEM"
    "UAAAABIAA59oABEMYgAAABIAA596ABEMdAAAABIAA5+MABEMhgAAABIAA5+eABEMmAAAABIAA5+wABEMqgAAABIAA5/CABEMvAAA"
    "ABIAA5/UABEMzgAAABIAA5/mABEM4AAAABIAA5/4AC+IAAAAAAoAA6ACAC+ICgAAAAoAA6AMABEOKAAAAAoABR+wAAYqgAAAADAA"
    "BQ2wAAanQAAAAiAABRHgAAa+kAAAAgAABRPgAAbCkAAAAWAABSBAAAbKMAAAACAABR/gAAbKkAAAADAABR2wAAbK4AAAAGAABRVA"
    "AAbLkAAAAVAABR4QAAbNQAAAAGAABRogAAbX0AAAAMAABRwwAAbg8AAAAJAABR5wAAeVEAAAAGAABR7QAAhUcAAAAFAABRuQAAhW"
    "cAAAAKAABR1AAAhXQAAAAHAABR8gAAhZMAAAAFAABRaQAAhaIAAAAUAABRkQAAhcYAAAARAABRzAAAhzUAAAAIAABP0wAAh0MAAA"
    "BpAABQfgAAh64AAAAwAABQ/QAAh+EAAAAhAABR9wAAiAYAAAAEAABWRwAAroMAAAR4AABQPAAA2wAAAABCAABQrgAA29cAAAAtAA"
    "BSAQAA9FkAAAADAABRrgAA9GQAAAALAABRfQAA9HoAAAAUAABDjAABBiwAAAAIAABDlAAA9tYAAAAoAABDvAABGrIAAAI2AABF8g"
    "ADIloAAAVSAABLRAABKmcAAAAwAABLdAADVNIAAAK3AABOKwAGMQYAAACRAABOvAAA9ksAAABBAABO/QAA9pAAAAAJAABSBgAA9v"
    "4AAABiAABPBgABKseAAAADgABSaAADWFAAAAAbAABSgwABCSYAAAAeAABTKoABEL0gAAABIABTK6ABEL5AAAABIABTLMABEL9gAA"
    "ABIABTLeABEMCAAAABIABTLwABEMGgAAABIABTMCABEMLAAAABIABTMUABEMPgAAABIABTMmABEMUAAAABIABTM4ABEMYgAAABIA"
    "BTNKABEMdAAAABIABTNcABEMhgAAABIABTNuABEMmAAAABIABTOAABEMqgAAABIABTOSABEMvAAAABIABTOkABEMzgAAABIABTO2"
    "ABEM4AAAABIABTPIAC+IFAAAAAoABTPSAC+IHgAAAAoABTPcABEOKAAAAAoABrqQAAYqgAAAADAABnHAAAanQAAAAiAABfNQAAa7"
    "wAAAAWAABq3gAAa+kAAAAgAABzYwAAbCkAAAAWAABrIwAAbIMAAAAQAABqMgAAbKMAAAACAABrrAAAbKkAAAADAABfSwAAbK4AAA"
    "AGAABrdAAAbMUAAAAJAABrUgAAbX0AAAAMAABrfQAAbckAAAAJAABrrwAAbgkAAAADAABrhgAAbg8AAAAJAABrEgAAbicAAAARAA"
    "BiiQAAeVEAAAAGAABqLQAAhUcAAAAFAABragAAhWcAAAAKAABrMwAAhXQAAAAQAABrQwAAhY4AAAAPAABqGQAAhaIAAAAUAABrnw"
    "AAhxoAAAAFAABrpAAAhykAAAAFAABrjwAAhzUAAAAIAABxuQAAh0MAAABpAABzEgAAh64AAAAwAABzQgAAh+EAAAAhAABrlwAAiA"
    "YAAAAIAABhsgAAmZsAAAB7AABrXgAAmhoAAAAMAABshwAAu3cAAAUyAABq/gAAyBAAAAAUAABzeQAAyEkAAAAGAAByxQAA2iUAAA"
    "BNAABiLQAA2uYAAABcAAByIgAA9GQAAAALAABavwADMC0AAARbAABfUQADUkYAAAIYAABijwABIH4AAAGuAABkPQADVf0AAAGMAA"
    "BlyQADCT0AAADkAABnPgADVNIAAACsQABn6wAGMQYAAACRAABofAADVX5AAAB+wABmrQAA9v4AAABiAABqNAABCPQAAABQAABhaQ"
    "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"
    "jH7VkAAABkwAPAwRYe4MfhNygBWr8AAAYwAMfhQADA47wAwOO2AMfhGcjH792Ax/jeAMfvrQjH789Ix+/PqMfv4IjH7+CAAABpAA"
    "DAx/iuAMf40IjH8FgAAABqwDSAx+DPIMfnlYDH4QzAx+DPIMfgzyDH4M8gx+DPIAAAAABpUGlgaXBpgGmQaaBpsGnAadBp4Gnwag"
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
    "AYsMYDBwECMAYAyVFTBSiwVgIOX9IFkiAK+iAAmvowAJUINwA+EPIBkYA9AHQAtko6+ZAAkBAAIEAMAACQxStkgMU+3gDAgNUAwI"
    "DOBkU2Vj5kpn8lDxTyIvBtADQAsACX8ETyYACwAJDA0KoAZMBk0GTgZPBlAGUQZSBlMGVAZVBlYGVwZYBlkGWgZbBlwGXQZeBl8O"
    "TA5NDk4OTw5QDlEOUg5TDlQOVQ5WDlcOWA5ZDloOWw5cDl0OXg5fAACQQAAEDH6akAAAkFAABAx+mxAAAJBwAAQMfpsgAACQkACY"
    "DH6bKAx+UfAMfps6DH5R8Ax+m0wMflHwDH6bXgx+UfAMfptwDH5R8Ax+m4IMflHwDH6blAx+UfAMfpumDH5R8Ax+m7gMflHwDH6b"
    "ygx+UfAMfpvcDH5R8Ax+m+4MflHwDH6cAAx+UfAMfpwSDH5R8Ax+nCQMflHwDH6cNgx+UfAMfpxIDH5R8Ax+nFIMflHwDH6cXAx+"
    "UfAAAJJJAAEEAACSUwABBAAAkl0AAQMAAJJoAAoGYAZhBmIGYwchAACTZQADfuNwAACUnQAXfXAADH+FUAQAAAAMfzCcAAgAAAwG"
    "k3AAAJV9AAd9cAAMBpNwAACa1QADHDMoAACbBQACf3cAAJs9AAJ/dwAAm7UAD31wAAx/hVAEAAAADH8wnAAAnCkAA38w0AAAnIkA"
    "A38w0AAAnOkAA38w0AAAnXEAA38w0AAAnckAC31wAAx/gqIMfuNwAACeIQAHf4rQDH1wAAAAnsEAC31wAAx/d/AMf4KSAACe/QAD"
    "fXAAAACfOQADfXAAAACfhQADfXAAAACgIQADfXAAAACgwQADfXAAAACh0QADfXAAAACiIQAHf4rQDH1wAAAAol0AB3+K0Ax9cAAA"
    "AKKhAAd9cAAMf4rQAACi3QAHf4rQDH1wAAAAozEAC3+K0Ax9cAAMf4MMAACjtQATfXAADH+K0Ax/gsAMZA9ADH7jEAAApEUAE31w"
    "AAx/itAMf4rADH7jEAx/gsAAAKR9AAd/itAMf44IAAClAQAPfXAADH+K0Ax/gsAMfuMQAACl3QAPfXAADH+K0Ax/gsAMfuMQAACm"
    "JQAHf4rQDH1wAAAAppEAC3+K0Ax9cAAMftwAAACmyQADfXAAAACm+QADfXAAAACnMQAHfXAADH+K0AAAp10AA31wAAAAp3UAA1Pu"
    "FQAAp6UAA31wAAAAp9UAA31wAAAAqBEAC3+K0Ax9cFgMUVw4AACoyQAXf4rQDH7jcAx9cAAMfuPQDH7joAwNf8AAAKmJABd/itAM"
    "fuNwDH1wAAx+49AMfuOgDA2CwAAAqkkAF3+K0Ax+43AMfXAADH7j0Ax+46AMDYKQAACrCQAXf4rQDH7jcAx9cAAMfuPQDH7joAwN"
    "gpAAAKuJAAd+3AAMfXAAAACseQAXfXAADAaTcAx+4xAAAQAADH8v5Ax+3YAAAKzhAAd9cAAMDhMgAACtJQADfXAAAACvwQCbfuVQ"
    "DH93HAx/M1wMfuTwDH81fAx/d6QMfzWGDH7gUAx/QNgMf0EMDH8yqAx/QVwMf0H8DH9DrAx/REwMfzMMDH81qgx+3lAMf1FUDH7k"
    "kAx/NbYMf1HkDH8zNAx/RVwMf0ysDH8zSAx/TPQMf0XsDH9NfAx/RwwMf04EDH9ILAx/TowMf0lMDH9PFAx/SmwMf0+cDH9LjAx/"
    "QoQAALMhAGt/QyQMfzawDH9QJAx+5PAMf1DEDH83AQx+4FAMf25UDH7lsAx/cEAMf3DIDH83wQx/bvQMf3LQDH90bAx/dPQMf3Nw"
    "DH91fAx/OLQMf3ZMDH7hsAAAgAAMf1IsDH84bAx/XMwMfzMgDH9l1AAAtVkAF3+CsAwNp4QMf41YDH+FAgx9cAAMfubwAAC1eQAj"
    "fuZADH+NwAx/gwwAAgAADH88uMAAAQAMDVQ0DFPuFAxT7hUAALXpAAN9cAAAALhNAB9/kUAMfgocDA1/wAx9cAAMf44IDA2CwAAk"
    "AAAMfuhQAAC4sQADfXAAAAC6AQAbfXAADH7j0Ax+46AMfgoQDH+K4N////8MfgoMAAC8AQAffXAADH7cAAx/P4gMfvPgAAD//wx+"
    "9FAMfvWwDH8/jAAAvMkACn1wAAx+CggMf4oAAL5ZABt9cAAMftwADH8/kAAA//8MfvWwDH70UAx/P5QAAL9lABZ9cAAMfgoUDFPu"
    "FQxT7hQMf4rkDH+KAAC/uQADfXAAAADB3QAjfXAADH+K4AxkD0AMfueQDH+CwP/dAAAMDbSwDH8/wAwNsYAAAMIJAAdT7hUMfwEw"
    "AADD1QAHfuhQDH1wAAAAw+UAN1FcOAx/jxIMU+4VDH7jcAx+49AAGAAADH7joAARAAAMftwADH8/sP/6AAAMDYFgDH71UAx/P8QA"
    "AMQlAAMNc5AAAMW1AAd+6FAMfXAAAADFyQADfv5gAADGjQAHfuhQDH1wAAAAyC0AA31wAAAAyDkAD371UAAIAAAMfuPQDH+OCAAA"
    "ydEAG31wAAx+9VAABQAADH9/qgx/kAIAAQAADH7oUAAAypkAB37pkAx9cAAAAMsFAAN9cAAAAMydAAt9cAAMDVNwDH+OCAAAzZkA"
    "D31wAP//AAAMfujwDH7nkAAAzpUADw1TcAx9cAAMfuhQDH7nkAAA0BUAB37oUAx9cAAAANAlAAt+9bAMfvVQDH7cAAAA0VkAB37o"
    "UAx9cAAAANFpAAt+9bAMfueQDH+OCAAA0xEAB37oUAx9cAAAANMhACN+43AMfuPQABgAAAx+46AAEQAADH7cAAx/P+j/+gAADH71"
    "sAAA1I0AI38/1ACwAAQMf44I/0//+wx+55AMfvWwDH7cAAx/P9wMfufAAADWXQAHfuhQDH1wAAAA1m0AH371sAx+43AMfuPQABgA"
    "AAx+46AAEQAADH7cAAx/P+gAANgJAAd+6FAMfXAAAADYGQAHfuNwDH7j0AAA2CkAH37joAx+3AAMfz/oDH71sAx+55AMfvVQ/7gA"
    "AAwNdAAAANntACd/QHgMf5DqDH8xCAx9cAAMfvVQDH8/+Ax/kA4MfzGWAAMAAAx+58AAANsxAAd+6FAMfXAAAADbQQALfvWwDH7n"
    "wAx/jggAANx5AAd+6FAMfXAAAADciQATfuQADH7cMAx+6AAMfueQDH7nwAAA3lkAK37kAAx+3DAMfugADH9AqAx+49AMf0CqDH7j"
    "oAx/kBQABQAADH1wAAx+6FAAAN6NAAd/P5gMfvWwAADfxQAHfuhQDH1wAAAA39UAA38/mAAA4S0AG37kAAx+3DAMfueQDH71UAx9"
    "cAAMfuPQDH7joAAA4VUAA3+QCAAA4z0AB37oUAx9cAAAAONNAAN+58AAAONZAAd+49AMfuOgAADlIQATfuNQDH7jMAx+6FAMfXAA"
    "DH7nkAAA5UkAB37j0Ax+46AAAObRACN9cAAMfuQADH7cMAx+41AMfuMwDH71UAx+49AMfuOgDA1D0AAA5v0AA37oUAAA8DUAA393"
    "HAAA8EUAA39BDAAA8FUAA39BHAAA8GUAA39BLAAA8HUAA39BPAAA8IUAA39BTAAA8JUAA39B/AAA8KUAA39DJAAA8LUAA39ETAAA"
    "8MUAA39E1AAA8NUAA39QxAAA8OUAA39RDAAA8PUAA39MrAAA8QUAA39M9AAA8RUAA39NfAAA8SUAA39OBAAA8TUAA39OjAAA8UUA"
    "A39PFAAA8VUAA39PnAAA8WUAA39wQAAA8XUAA39wyAAA8YUAA390bAAA8ZUAA391fAAA8aUAA3909AAA8bUAA392TAAA8cUAA39g"
    "hAAA8dUAA39f/AAA8eUAA39fdAAA8fUAA39e7AAA8gUAA39eZAAA8hUAA39d3AAA8iUAA39dVAAA8jUAA39czAAA8kUAA39hDAAA"
    "8lUAA39hlAAA8mUAA39iHAAA8nUAA39ipAAA8oUAA39jLAAA8pUAA39jtAAA8qUAA39kPAAA8rUAA39kxAAA8sUAA39lTAAA8tUA"
    "A39tzAAA8uUAA39tRAAA8vUAA39svAAA8wUAA39sNAAA8xUAA39rrAAA8yUAA39rJAAA8zUAA39qnAAA80UAA39qFAAA81UAA39l"
    "1AAA82UAA39mXAAA83UAA39m5AAA84UAA39nbAAA85UAA39n9AAA86UAA39ofAAA87UAA39pBAAA88UAA39pjAAA89UAA39R5AAA"
    "8+UAA393pAAA+E0AB39A2Ax/MqgAAPhdAAd/QOIMfzK8AAD4bQAHf0DsDH8y0AAA+H0AB39A9gx/MuQAAPiNAAd/QQAMfzL4AAD5"
    "PQB/f0FcDH8w0Ax/QWYMfzDQDH9BcAx/MNAMf0F6DH8w0Ax/QYQMfzDQDH9Bjgx/MNAMf0GYDH8w0Ax/QaIMfzDQDH9BrAx/MNAM"
    "f0G2DH8w0Ax/QcAMfzDQDH9Bygx/MNAMf0HUDH8w0Ax/Qd4MfzDQDH9B6Ax/MNAMf0HyDH8w0AAA+mUAf39ChAx/MNAMf0KODH8w"
    "0Ax/QpgMfzDQDH9Cogx/MNAMf0KsDH8w0Ax/QrYMfzDQDH9CwAx/MNAMf0LKDH8w0Ax/QtQMfzDQDH9C3gx/MNAMf0LoDH8w0Ax/"
    "QvIMfzDQDH9C/Ax/MNAMf0MGDH8w0Ax/QxAMfzDQDH9DGgx/MNAAAPuNAH9/Q6wMfzMMDH9Dtgx/MwwMf0PADH8zDAx/Q8oMfzMM"
    "DH9D1Ax/MwwMf0PeDH8zDAx/Q+gMfzMMDH9D8gx/MwwMf0P8DH8zDAx/RAYMfzMMDH9EEAx/MwwMf0QaDH8zDAx/RCQMfzMMDH9E"
    "Lgx/MwwMf0Q4DH8zDAx/REIMfzMMAAD8FQB/f0OsDH8zDEx/Q7YMfzMMTH9DwAx/MwxMf0PKDH8zDEx/Q9QMfzMMTH9D3gx/MwxM"
    "f0PoDH8zDEx/Q/IMfzMMTH9D/Ax/MwxMf0QGDH8zDEx/RBAMfzMMTH9EGgx/MwxMf0QkDH8zDEx/RC4MfzMMTH9EOAx/MwxMf0RC"
    "DH8zDAABA+0AP39FXAx/MNAMf0VuDH8w0Ax/RYAMfzDQDH9Fkgx/MNAMf0WkDH8w0Ax/RbYMfzDQDH9FyAx/MNAMf0XaDH8w0AAB"
    "BDUAf39F7Ax/M0gMf0X+DH8zSAx/RhAMfzNIDH9GIgx/M0gMf0Y0DH8zSAx/RkYMfzNIDH9GWAx/M0gMf0ZqDH8zSAx/RnwMfzNI"
    "DH9Gjgx/M0gMf0agDH8zSAx/RrIMfzNIDH9GxAx/M0gMf0bWDH8zSAx/RugMfzNIDH9G+gx/M0gAAQS9AH9/RwwMfzNIDH9HHgx/"
    "M0gMf0cwDH8zSAx/R0IMfzNIDH9HVAx/M0gMf0dmDH8zSAx/R3gMfzNIDH9Higx/M0gMf0ecDH8zSAx/R64MfzNIDH9HwAx/M0gM"
    "f0fSDH8zSAx/R+QMfzNIDH9H9gx/M0gMf0gIDH8zSAx/SBoMfzNIAAEFRQB/f0gsDH8zSAx/SD4MfzNIDH9IUAx/M0gMf0hiDH8z"
    "SAx/SHQMfzNIDH9Ihgx/M0gMf0iYDH8zSAx/SKoMfzNIDH9IvAx/M0gMf0jODH8zSAx/SOAMfzNIDH9I8gx/M0gMf0kEDH8zSAx/"
    "SRYMfzNIDH9JKAx/M0gMf0k6DH8zSAABBc0Af39JTAx/M0gMf0leDH8zSAx/SXAMfzNIDH9Jggx/M0gMf0mUDH8zSAx/SaYMfzNI"
    "DH9JuAx/M0gMf0nKDH8zSAx/SdwMfzNIDH9J7gx/M0gMf0oADH8zSAx/ShIMfzNIDH9KJAx/M0gMf0o2DH8zSAx/SkgMfzNIDH9K"
    "Wgx/M0gAAQZVAH9/SmwMfzNIDH9Kfgx/M0gMf0qQDH8zSAx/SqIMfzNIDH9KtAx/M0gMf0rGDH8zSAx/StgMfzNIDH9K6gx/M0gM"
    "f0r8DH8zSAx/Sw4MfzNIDH9LIAx/M0gMf0syDH8zSAx/S0QMfzNIDH9LVgx/M0gMf0toDH8zSAx/S3oMfzNIAAEG3QB/f0uMDH8z"
    "SAx/S54MfzNIDH9LsAx/M0gMf0vCDH8zSAx/S9QMfzNIDH9L5gx/M0gMf0v4DH8zSAx/TAoMfzNIDH9MHAx/M0gMf0wuDH8zSAx/"
    "TEAMfzNIDH9MUgx/M0gMf0xkDH8zSAx/THYMfzNIDH9MiAx/M0gMf0yaDH8zSAABCAUAP39QJAx/MNAMf1AuDH8w0Ax/UDgMfzDQ"
    "DH9QQgx/MNAMf1BMDH8w0Ax/UFYMfzDQDH9QYAx/MNAMf1BqDH8w0AABCE0AP39QdAx/MNAMf1B+DH8w0Ax/UIgMfzDQDH9Qkgx/"
    "MNAMf1CcDH8w0Ax/UKYMfzDQDH9QsAx/MNAMf1C6DH8w0AABCSUAP39RVAx/MzQMf1FmDH8zNAx/UXgMfzM0DH9Rigx/MzQMf1Gc"
    "DH8zNAx/Ua4MfzM0DH9RwAx/MzQMf1HSDH8zNAABFA0Af39SLAx/MyAMf1I2DH8zIAx/UkAMfzMgDH9SSgx/MyAMf1JUDH8zIAx/"
    "Ul4MfzMgDH9SaAx/MyAMf1JyDH8zIAx/UnwMfzMgDH9Shgx/MyAMf1KQDH8zIAx/UpoMfzMgDH9SpAx/MyAMf1KuDH8zIAx/UrgM"
    "fzMgDH9Swgx/MyAAARSVAH9/UswMfzMgDH9S1gx/MyAMf1LgDH8zIAx/UuoMfzMgDH9S9Ax/MyAMf1L+DH8zIAx/UwgMfzMgDH9T"
    "Egx/MyAMf1McDH8zIAx/UyYMfzMgDH9TMAx/MyAMf1M6DH8zIAx/U0QMfzMgDH9TTgx/MyAMf1NYDH8zIAx/U2IMfzMgAAEVHQB/"
    "f1NsDH8zIAx/U3YMfzMgDH9TgAx/MyAMf1OKDH8zIAx/U5QMfzMgDH9Tngx/MyAMf1OoDH8zIAx/U7IMfzMgDH9TvAx/MyAMf1PG"
    "DH8zIAx/U9AMfzMgDH9T2gx/MyAMf1PkDH8zIAx/U+4MfzMgDH9T+Ax/MyAMf1QCDH8zIAABFaUAf39UDAx/MyAMf1QWDH8zIAx/"
    "VCAMfzMgDH9UKgx/MyAMf1Q0DH8zIAx/VD4MfzMgDH9USAx/MyAMf1RSDH8zIAx/VFwMfzMgDH9UZgx/MyAMf1RwDH8zIAx/VHoM"
    "fzMgDH9UhAx/MyAMf1SODH8zIAx/VJgMfzMgDH9Uogx/MyAAARYtAH9/VKwMfzMgDH9Utgx/MyAMf1TADH8zIAx/VMoMfzMgDH9U"
    "1Ax/MyAMf1TeDH8zIAx/VOgMfzMgDH9U8gx/MyAMf1T8DH8zIAx/VQYMfzMgDH9VEAx/MyAMf1UaDH8zIAx/VSQMfzMgDH9VLgx/"
    "MyAMf1U4DH8zIAx/VUIMfzMgAAEWtQB/f1VMDH8zIAx/VVYMfzMgDH9VYAx/MyAMf1VqDH8zIAx/VXQMfzMgDH9Vfgx/MyAMf1WI"
    "DH8zIAx/VZIMfzMgDH9VnAx/MyAMf1WmDH8zIAx/VbAMfzMgDH9Vugx/MyAMf1XEDH8zIAx/Vc4MfzMgDH9V2Ax/MyAMf1XiDH8z"
    "IAABFz0Af39V7Ax/MyAMf1X2DH8zIAx/VgAMfzMgDH9WCgx/MyAMf1YUDH8zIAx/Vh4MfzMgDH9WKAx/MyAMf1YyDH8zIAx/VjwM"
    "fzMgDH9WRgx/MyAMf1ZQDH8zIAx/VloMfzMgDH9WZAx/MyAMf1ZuDH8zIAx/VngMfzMgDH9Wggx/MyAAARfFAH9/VowMfzMgDH9W"
    "lgx/MyAMf1agDH8zIAx/VqoMfzMgDH9WtAx/MyAMf1a+DH8zIAx/VsgMfzMgDH9W0gx/MyAMf1bcDH8zIAx/VuYMfzMgDH9W8Ax/"
    "MyAMf1b6DH8zIAx/VwQMfzMgDH9XDgx/MyAMf1cYDH8zIAx/VyIMfzMgAAEYTQB/f1csDH8zIAx/VzYMfzMgDH9XQAx/MyAMf1dK"
    "DH8zIAx/V1QMfzMgDH9XXgx/MyAMf1doDH8zIAx/V3IMfzMgDH9XfAx/MyAMf1eGDH8zIAx/V5AMfzMgDH9Xmgx/MyAMf1ekDH8z"
    "IAx/V64MfzMgDH9XuAx/MyAMf1fCDH8zIAABGNUAf39XzAx/MyAMf1fWDH8zIAx/V+AMfzMgDH9X6gx/MyAMf1f0DH8zIAx/V/4M"
    "fzMgDH9YCAx/MyAMf1gSDH8zIAx/WBwMfzMgDH9YJgx/MyAMf1gwDH8zIAx/WDoMfzMgDH9YRAx/MyAMf1hODH8zIAx/WFgMfzMg"
    "DH9YYgx/MyAAARldAH9/WGwMfzMgDH9Ydgx/MyAMf1iADH8zIAx/WIoMfzMgDH9YlAx/MyAMf1ieDH8zIAx/WKgMfzMgDH9Ysgx/"
    "MyAMf1i8DH8zIAx/WMYMfzMgDH9Y0Ax/MyAMf1jaDH8zIAx/WOQMfzMgDH9Y7gx/MyAMf1j4DH8zIAx/WQIMfzMgAAEZ5QB/f1kM"
    "DH8zIAx/WRYMfzMgDH9ZIAx/MyAMf1kqDH8zIAx/WTQMfzMgDH9ZPgx/MyAMf1lIDH8zIAx/WVIMfzMgDH9ZXAx/MyAMf1lmDH8z"
    "IAx/WXAMfzMgDH9Zegx/MyAMf1mEDH8zIAx/WY4MfzMgDH9ZmAx/MyAMf1miDH8zIAABGm0Af39ZrAx/MyAMf1m2DH8zIAx/WcAM"
    "fzMgDH9Zygx/MyAMf1nUDH8zIAx/Wd4MfzMgDH9Z6Ax/MyAMf1nyDH8zIAx/WfwMfzMgDH9aBgx/MyAMf1oQDH8zIAx/WhoMfzMg"
    "DH9aJAx/MyAMf1ouDH8zIAx/WjgMfzMgDH9aQgx/MyAAARr1AH9/WkwMfzMgDH9aVgx/MyAMf1pgDH8zIAx/WmoMfzMgDH9adAx/"
    "MyAMf1p+DH8zIAx/WogMfzMgDH9akgx/MyAMf1qcDH8zIAx/WqYMfzMgDH9asAx/MyAMf1q6DH8zIAx/WsQMfzMgDH9azgx/MyAM"
    "f1rYDH8zIAx/WuIMfzMgAAEbfQB/f1rsDH8zIAx/WvYMfzMgDH9bAAx/MyAMf1sKDH8zIAx/WxQMfzMgDH9bHgx/MyAMf1soDH8z"
    "IAx/WzIMfzMgDH9bPAx/MyAMf1tGDH8zIAx/W1AMfzMgDH9bWgx/MyAMf1tkDH8zIAx/W24MfzMgDH9beAx/MyAMf1uCDH8zIAAB"
    "HAUAf39bjAx/MyAMf1uWDH8zIAx/W6AMfzMgDH9bqgx/MyAMf1u0DH8zIAx/W74MfzMgDH9byAx/MyAMf1vSDH8zIAx/W9wMfzMg"
    "DH9b5gx/MyAMf1vwDH8zIAx/W/oMfzMgDH9cBAx/MyAMf1wODH8zIAx/XBgMfzMgDH9cIgx/MyAAARyNAH9/XCwMfzMgDH9cNgx/"
    "MyAMf1xADH8zIAx/XEoMfzMgDH9cVAx/MyAMf1xeDH8zIAx/XGgMfzMgDH9ccgx/MyAMf1x8DH8zIAx/XIYMfzMgDH9ckAx/MyAM"
    "f1yaDH8zIAx/XKQMfzMgDH9crgx/MyAMf1y4DH8zIAx/XMIMfzMgAAEdFQB/f1IsDH8zIEx/UjYMfzMgTH9SQAx/MyBMf1JKDH8z"
    "IEx/UlQMfzMgTH9SXgx/MyBMf1JoDH8zIEx/UnIMfzMgTH9SfAx/MyBMf1KGDH8zIEx/UpAMfzMgTH9Smgx/MyBMf1KkDH8zIEx/"
    "Uq4MfzMgTH9SuAx/MyBMf1LCDH8zIAABHZ0Af39SzAx/MyBMf1LWDH8zIEx/UuAMfzMgTH9S6gx/MyBMf1L0DH8zIEx/Uv4MfzMg"
    "TH9TCAx/MyBMf1MSDH8zIEx/UxwMfzMgTH9TJgx/MyBMf1MwDH8zIEx/UzoMfzMgTH9TRAx/MyBMf1NODH8zIEx/U1gMfzMgTH9T"
    "Ygx/MyAAAR4lAH9/U2wMfzMgTH9Tdgx/MyBMf1OADH8zIEx/U4oMfzMgTH9TlAx/MyBMf1OeDH8zIEx/U6gMfzMgTH9Tsgx/MyBM"
    "f1O8DH8zIEx/U8YMfzMgTH9T0Ax/MyBMf1PaDH8zIEx/U+QMfzMgTH9T7gx/MyBMf1P4DH8zIEx/VAIMfzMgAAEerQB/f1QMDH8z"
    "IEx/VBYMfzMgTH9UIAx/MyBMf1QqDH8zIEx/VDQMfzMgTH9UPgx/MyBMf1RIDH8zIEx/VFIMfzMgTH9UXAx/MyBMf1RmDH8zIEx/"
    "VHAMfzMgTH9Uegx/MyBMf1SEDH8zIEx/VI4MfzMgTH9UmAx/MyBMf1SiDH8zIAABHzUAf39UrAx/MyBMf1S2DH8zIEx/VMAMfzMg"
    "TH9Uygx/MyBMf1TUDH8zIEx/VN4MfzMgTH9U6Ax/MyBMf1TyDH8zIEx/VPwMfzMgTH9VBgx/MyBMf1UQDH8zIEx/VRoMfzMgTH9V"
    "JAx/MyBMf1UuDH8zIEx/VTgMfzMgTH9VQgx/MyAAAR+9AH9/VUwMfzMgTH9VVgx/MyBMf1VgDH8zIEx/VWoMfzMgTH9VdAx/MyBM"
    "f1V+DH8zIEx/VYgMfzMgTH9Vkgx/MyBMf1WcDH8zIEx/VaYMfzMgTH9VsAx/MyBMf1W6DH8zIEx/VcQMfzMgTH9Vzgx/MyBMf1XY"
    "DH8zIEx/VeIMfzMgAAEgRQB/f1XsDH8zIEx/VfYMfzMgTH9WAAx/MyBMf1YKDH8zIEx/VhQMfzMgTH9WHgx/MyBMf1YoDH8zIEx/"
    "VjIMfzMgTH9WPAx/MyBMf1ZGDH8zIEx/VlAMfzMgTH9WWgx/MyBMf1ZkDH8zIEx/Vm4MfzMgTH9WeAx/MyBMf1aCDH8zIAABIM0A"
    "f39WjAx/MyBMf1aWDH8zIEx/VqAMfzMgTH9Wqgx/MyBMf1a0DH8zIEx/Vr4MfzMgTH9WyAx/MyBMf1bSDH8zIEx/VtwMfzMgTH9W"
    "5gx/MyBMf1bwDH8zIEx/VvoMfzMgTH9XBAx/MyBMf1cODH8zIEx/VxgMfzMgTH9XIgx/MyAAASFVAH9/VywMfzMgTH9XNgx/MyBM"
    "f1dADH8zIEx/V0oMfzMgTH9XVAx/MyBMf1deDH8zIEx/V2gMfzMgTH9Xcgx/MyBMf1d8DH8zIEx/V4YMfzMgTH9XkAx/MyBMf1ea"
    "DH8zIEx/V6QMfzMgTH9Xrgx/MyBMf1e4DH8zIEx/V8IMfzMgAAEh3QB/f1fMDH8zIEx/V9YMfzMgTH9X4Ax/MyBMf1fqDH8zIEx/"
    "V/QMfzMgTH9X/gx/MyBMf1gIDH8zIEx/WBIMfzMgTH9YHAx/MyBMf1gmDH8zIEx/WDAMfzMgTH9YOgx/MyBMf1hEDH8zIEx/WE4M"
    "fzMgTH9YWAx/MyBMf1hiDH8zIAABImUAf39YbAx/MyBMf1h2DH8zIEx/WIAMfzMgTH9Yigx/MyBMf1iUDH8zIEx/WJ4MfzMgTH9Y"
    "qAx/MyBMf1iyDH8zIEx/WLwMfzMgTH9Yxgx/MyBMf1jQDH8zIEx/WNoMfzMgTH9Y5Ax/MyBMf1juDH8zIEx/WPgMfzMgTH9ZAgx/"
    "MyAAASLtAH9/WQwMfzMgTH9ZFgx/MyBMf1kgDH8zIEx/WSoMfzMgTH9ZNAx/MyBMf1k+DH8zIEx/WUgMfzMgTH9ZUgx/MyBMf1lc"
    "DH8zIEx/WWYMfzMgTH9ZcAx/MyBMf1l6DH8zIEx/WYQMfzMgTH9Zjgx/MyBMf1mYDH8zIEx/WaIMfzMgAAEjdQB/f1msDH8zIEx/"
    "WbYMfzMgTH9ZwAx/MyBMf1nKDH8zIEx/WdQMfzMgTH9Z3gx/MyBMf1noDH8zIEx/WfIMfzMgTH9Z/Ax/MyBMf1oGDH8zIEx/WhAM"
    "fzMgTH9aGgx/MyBMf1okDH8zIEx/Wi4MfzMgTH9aOAx/MyBMf1pCDH8zIAABI/0Af39aTAx/MyBMf1pWDH8zIEx/WmAMfzMgTH9a"
    "agx/MyBMf1p0DH8zIEx/Wn4MfzMgTH9aiAx/MyBMf1qSDH8zIEx/WpwMfzMgTH9apgx/MyBMf1qwDH8zIEx/WroMfzMgTH9axAx/"
    "MyBMf1rODH8zIEx/WtgMfzMgTH9a4gx/MyAAASSFAH9/WuwMfzMgTH9a9gx/MyBMf1sADH8zIEx/WwoMfzMgTH9bFAx/MyBMf1se"
    "DH8zIEx/WygMfzMgTH9bMgx/MyBMf1s8DH8zIEx/W0YMfzMgTH9bUAx/MyBMf1taDH8zIEx/W2QMfzMgTH9bbgx/MyBMf1t4DH8z"
    "IEx/W4IMfzMgAAElDQB/f1uMDH8zIEx/W5YMfzMgTH9boAx/MyBMf1uqDH8zIEx/W7QMfzMgTH9bvgx/MyBMf1vIDH8zIEx/W9IM"
    "fzMgTH9b3Ax/MyBMf1vmDH8zIEx/W/AMfzMgTH9b+gx/MyBMf1wEDH8zIEx/XA4MfzMgTH9cGAx/MyBMf1wiDH8zIAABJ4EAf39u"
    "VAx/MNAMf25eDH8w0Ax/bmgMfzDQDH9ucgx/MNAMf258DH8w0Ax/boYMfzDQDH9ukAx/MNAMf26aDH8w0Ax/bqQMfzDQDH9urgx/"
    "MNAMf264DH8w0Ax/bsIMfzDQDH9uzAx/MNAMf27WDH8w0Ax/buAMfzDQDH9u6gx/MNAAASgJAf9/bvQMfzDQDH9u/gx/MNAMf28I"
    "DH8w0Ax/bxIMfzDQDH9vHAx/MNAMf28mDH8w0Ax/bzAMfzDQDH9vOgx/MNAMf29EDH8w0Ax/b04MfzDQDH9vWAx/MNAMf29iDH8w"
    "0Ax/b2wMfzDQDH9vdgx/MNAMf2+ADH8w0Ax/b4oMfzDQDH9vlAx/MNAMf2+eDH8w0Ax/b6gMfzDQDH9vsgx/MNAMf2+8DH8w0Ax/"
    "b8YMfzDQDH9v0Ax/MNAMf2/aDH8w0Ax/b+QMfzDQDH9v7gx/MNAMf2/4DH8w0Ax/cAIMfzDQDH9wDAx/MNAMf3AWDH8w0Ax/cCAM"
    "fzDQDH9wKgx/MNAMf3A0DH8w0Ex/cCoMfzDQTH9wIAx/MNBMf3AWDH8w0Ex/cAwMfzDQTH9wAgx/MNBMf2/4DH8w0Ex/b+4MfzDQ"
    "TH9v5Ax/MNBMf2/aDH8w0Ex/b9AMfzDQTH9vxgx/MNBMf2+8DH8w0Ex/b7IMfzDQTH9vqAx/MNBMf2+eDH8w0Ex/b5QMfzDQTH9v"
    "igx/MNBMf2+ADH8w0Ex/b3YMfzDQTH9vbAx/MNBMf29iDH8w0Ex/b1gMfzDQTH9vTgx/MNBMf29EDH8w0Ex/bzoMfzDQTH9vMAx/"
    "MNBMf28mDH8w0Ex/bxwMfzDQTH9vEgx/MNBMf28IDH8w0Ex/bv4MfzDQAAErrQB/f3LQDH8w0Ex/ctoMfzDQTH9y5Ax/MNBMf3Lu"
    "DH8w0Ex/cvgMfzDQTH9zAgx/MNBMf3MMDH8w0Ex/cxYMfzDQTH9zIAx/MNBMf3MqDH8w0Ex/czQMfzDQTH9zPgx/MNBMf3NIDH8w"
    "0Ex/c1IMfzDQTH9zXAx/MNBMf3NmDH8w0AABLDUAf39y0Ax/MNAMf3LaDH8w0Ax/cuQMfzDQDH9y7gx/MNAMf3L4DH8w0Ax/cwIM"
    "fzDQDH9zDAx/MNAMf3MWDH8w0Ax/cyAMfzDQDH9zKgx/MNAMf3M0DH8w0Ax/cz4MfzDQDH9zSAx/MNAMf3NSDH8w0Ax/c1wMfzDQ"
    "DH9zZgx/MNAAASy9AMd/c3AMfzDQTH9zegx/MNBMf3OEDH8w0Ex/c44MfzDQTH9zmAx/MNBMf3OiDH8w0Ex/c6wMfzDQTH9ztgx/"
    "MNBMf3PADH8w0Ex/c8oMfzDQTH9z1Ax/MNBMf3PeDH8w0Ex/c+gMfzDQTH9z8gx/MNBMf3P8DH8w0Ex/dAYMfzDQTH90EAx/MNBM"
    "f3QaDH8w0Ex/dCQMfzDQTH90Lgx/MNBMf3Q4DH8w0Ex/dEIMfzDQTH90TAx/MNBMf3RWDH8w0Ex/dGAMfzDQAAEtjQDHf3NwDH8w"
    "0Ax/c3oMfzDQDH9zhAx/MNAMf3OODH8w0Ax/c5gMfzDQDH9zogx/MNAMf3OsDH8w0Ax/c7YMfzDQDH9zwAx/MNAMf3PKDH8w0Ax/"
    "c9QMfzDQDH9z3gx/MNAMf3PoDH8w0Ax/c/IMfzDQDH9z/Ax/MNAMf3QGDH8w0Ax/dBAMfzDQDH90Ggx/MNAMf3QkDH8w0Ax/dC4M"
    "fzDQDH90OAx/MNAMf3RCDH8w0Ax/dEwMfzDQDH90Vgx/MNAMf3RgDH8w0AABLl0Af38zXAx/MNAMfzN+DH8w0Ax/M6AMfzDQDH8z"
    "wgx/MNAMfzPkDH8w0Ax/NAYMfzDQDH80KAx/MNAMfzRKDH8w0Ax/NGwMfzDQDH80jgx/MNAMfzSwDH8w0Ax/NNIMfzDQDH809Ax/"
    "MNAMfzUWDH8w0Ax/NTgMfzDQDH81Wgx/MNAAAS7lAAd/NXwMfzDQAAEzEQBvfuqgDH7qsAx+63AMfuwADH7tUAx+7rAMfu/ADH7w"
    "AAx+8EAMfvBwDH7woAx/iuQMfvAgDH7w4Ax+5qAMf4rkDH7xoAx+8mAMfvMgDH7vYAx+75AMfu3gDH7q8Ax+7JAMfu0gDH7rMAx+"
    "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"
    "AAADAAFJtAAJAgcAAAAAAADAAAFJ2AIaTyIvhi+WL6ZqQ+F4BBcIGtBcOAxQgogBi1JQg4gBi0/QEkALAAlQjRgL0VdgEkApQBhA"
    "GFGOMBwYDGGDcXRgEGKDckiIAIkTiAGJH4gCiRiIA4keYCJw8CICEgEgCIsm0QEhAKApAAkMUVw4DH4KBGAicBAiAhIBk4AwMIkU"
    "oBYACYQRyAGJD6ARAAnjAaABAAnjAoQTcAGAE4geiwfgAIAThBEgO4ARYBBwASEAavZp9mj2TyYACwAJ4ACv9ygC0DJAC2SjQBGL"
    "9+F4ABcJGtAsOQxQmxgLUJwYDGGDcUhik3JIYCIhAlAhEQFxLHItY4NzPlCCIAiJNogBixtgECAIiwhgIMgBidGQOGODczwjAa/J"
    "AAlgMGAM5RAwVosEcPAjAIAxr8IACWAg5f4gWSIAr8IACWAQIAiLBGAgyAKJEK+xAAmIAYsMYDBwECMAYAyVFTBSiwVgIOX9IFki"
    "AK+iAAmvowAJUINwA+EPIBkYA9AHQAtko6+ZAAkBAAIEAMAACQxStkgMU+3gDAgNUAwIDOBkU2Vj5kpn8lDxTyIvBtADQAsACX8E"
    "TyYACwAJDA0KoAAAAAAGZAZlBmYGZwZoBmkGagZrBmwGbQZuBm8GcAZxBnIGcwZ0BnUGdgZ3BngGeQZ6BnsGfAZ9Bn4WZxZoFmkW"
    "ahZrFmwWbRZuDmQOcQ5yDnMOdA51DnYOdw54DnkOeg57DnwOfQABTAAABAx/lRAAAUwQAAQMf5WQAAFMMAAEDH+VoAABTFAAmAx/"
    "lagMfzDQDH+Vugx/MNAMf5XMDH8w0Ax/ld4MfzDQDH+V8Ax/MNAMf5YCDH8w0Ax/lhQMfzDQDH+WJgx/MNAMf5Y4DH8w0Ax/lkoM"
    "fzDQDH+WXAx/MNAMf5ZuDH8w0Ax/loAMfzDQDH+Wkgx/MNAMf5akDH8w0Ax/lrYMfzDQDH+WyAx/MNAMf5bSDH8w0Ax/ltwMfzDQ"
    "AAFOCQABBAABThMAAQQAAU4dAAEDAAFOKAAKBmAGYQZiBn8HIgABTyQABIx+dcAAAVBdABd9cAAMfzCQBAAAAAx+zPwACAAADAaT"
    "cAABUT0AB31wAAwGk3AAAVT1AAMcMygAAVUlAAN/IugAAVVdAAN/IugAAVXVAA99cAAMfzCQBAAAAAx+zPwAAVZJAAN+zTAAAVap"
    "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"
    "AAG+jQADfwRYAAG+nQADfwTgAAG+rQADfwVoAAG+vQADfwXwAAG+zQADfwZ4AAG+3QADfwcAAAG+7QADfwh0AAG+/QADfxIEAAG/"
    "DQADfxKMAAG/HQADfxMUAAG/LQADfxSEAAG/PQADfxUUAAG/TQADfxTMAAG/XQADfxVcAAG/bQADfxZEAAG/fQADftk8AAG/jQAD"
    "ftlIAAG/nQADftmcAAG/rQADftmoAAG/vQADfxi4AAG/zQADfxlAAAG/3QADfxuYAAG/7QADfx9AAAG//QADfx/IAAHADQADfyBQ"
    "AAHAHQADfyFoAAHALQADfyJQAAHG0QEHfuaMDH7PvAx+5p4Mfs+8DH7msAx+z7wMfubCDH7PvAx+5tQMfs+8DH7m5gx+z7wMfub4"
    "DH7PvAx+5woMfs+8DH7nHAx+z7wMfucuDH7PvAx+50AMfs+8DH7nUgx+z7wMfudkDH7PvAx+53YMfs+8DH7niAx+z7wMfueaDH7P"
    "vAx+56wMfs+8TH7nmgx+z7xMfueIDH7PvEx+53YMfs+8TH7nZAx+z7xMfudSDH7PvEx+50AMfs+8TH7nLgx+z7xMfuccDH7PvEx+"
    "5woMfs+8TH7m+Ax+z7xMfubmDH7PvEx+5tQMfs+8TH7mwgx+z7xMfuawDH7PvEx+5p4Mfs+8TH7mjAx+z7wAAcmRAL9+6NAMfs0w"
    "DH7o4gx+zTAMfuj0DH7NMAx+6QYMfs0wDH7pGAx+zTAMfukqDH7NMAx+6TwMfs0wDH7pTgx+zTAMfulgDH7NMAx+6XIMfs0wDH7p"
    "hAx+zTAMfumWDH7NMAx+6agMfs0wDH7pugx+zTAMfunMDH7NMAx+6d4Mfs0wDH7p8Ax+zTAMfuoCDH7NMAx+6hQMfs0wDH7qJgx+"
    "zTAMfuo4DH7NMAx+6koMfs0wDH7qXAx+zTAMfupuDH7NMAABzAkAt37rSAx+7cAMfutaDH7t5Ax+62wMfu4IDH7rfgx+7iwMfuuQ"
    "DH7uUAx+66IMfu50DH7rtAx+7pgMfuvGDH7uvAx+69gMfu7gDH7r6gx+7wQMfuv8DH7vKAx+7A4Mfu9MDH7sIAx+73AMfuwyDH7v"
    "lAx+7EQMfu+4DH7sVgx+79wMfuxoDH7wAAx+7HoMfvAkDH7sjAx+8EgMfuyeDH7wbAx+7LAMfvCQDH7swgx+8LQMfuzUDH7w2AAB"
    "06UAN37xIAx+zTAMfvEyDH7NMAx+8UQMfs0wDH7xVgx+zTAMfvFoDH7NMAx+8XoMfs0wDH7xjAx+zTAAAdPlADd+8Z4Mfs0wDH7x"
    "sAx+zTAMfvHCDH7NMAx+8dQMfs0wDH7x5gx+zTAMfvH4DH7NMAx+8goMfs0wAAHUJQA3fvIcDH7NMAx+8i4Mfs0wDH7yQAx+zTAM"
    "fvJSDH7NMAx+8mQMfs0wDH7ydgx+zTAMfvKIDH7NMAAB1GUAN37ymgx+zTAMfvKsDH7NMAx+8r4Mfs0wDH7y0Ax+zTAMfvLiDH7N"
    "MAx+8vQMfs0wDH7zBgx+zTAAAdSlADd+8xgMfs0wDH7zKgx+zTAMfvM8DH7NMAx+804Mfs0wDH7zYAx+zTAMfvNyDH7NMAx+84QM"
    "fs0wAAHU5QA3fvOWDH7NMAx+86gMfs0wDH7zugx+zTAMfvPMDH7NMAx+894Mfs0wDH7z8Ax+zTAMfvQCDH7NMAAB1SUAN370FAx+"
    "zTAMfvQmDH7NMAx+9DgMfs0wDH70Sgx+zTAMfvRcDH7NMAx+9G4Mfs0wDH70gAx+zTAAAdX1AD9+9lQMfs/QDH72Zgx+z9AMfvZ4"
    "DH7P0Ax+9ooMfs/QDH72nAx+z9AMfvauDH7P0Ax+9sAMfs/QDH720gx+z9AAAdgBAH9+9ywMfs/0DH73Pgx+z/QMfvdQDH7P9Ax+"
    "92IMfs/0DH73dAx+z/QMfveGDH7P9Ax+95gMfs/0DH73qgx+z/QMfve8DH7P9Ax+984Mfs/0DH734Ax+z/QMfvfyDH7P9Ax++AQM"
    "fs/0DH74Fgx+z/QMfvgoDH7P9Ax++DoMfs/0AAHYiQCHfvhMDH7P9Ax++F4Mfs/0DH74cAx+z/QMfviCDH7P9Ax++JQMfs/0DH74"
    "pgx+z/QMfvi4DH7P9Ax++MoMfs/0DH743Ax+z/RMfvjKDH7P9Ex++LgMfs/0TH74pgx+z/RMfviUDH7P9Ex++IIMfs/0TH74cAx+"
    "z/RMfvheDH7P9Ex++EwMfs/0AAHceQB/fvoIDH7QCAx++hoMftAIDH76LAx+0AgMfvo+DH7QCAx++lAMftAIDH76Ygx+0AgMfvp0"
    "DH7QCAx++oYMftAIDH76mAx+0AgMfvqqDH7QCAx++rwMftAIDH76zgx+0AgMfvrgDH7QCAx++vIMftAIDH77BAx+0AgMfvsWDH7Q"
    "CAAB3QEAf377KAx+0EQMfvs6DH7QRAx++0wMftBEDH77Xgx+0EQMfvtwDH7QRAx++4IMftBEDH77lAx+0EQMfvumDH7QRAx++7gM"
    "ftBEDH77ygx+0EQMfvvcDH7QRAx+++4MftBEDH78AAx+0EQMfvwSDH7QRAx+/CQMftBEDH78Ngx+0EQAAd2JAH9+/EgMftCADH78"
    "Wgx+0IAMfvxsDH7QgAx+/H4MftCADH78kAx+0IAMfvyiDH7QgAx+/LQMftCADH78xgx+0IAMfvzYDH7QgAx+/OoMftCADH78/Ax+"
    "0IAMfv0ODH7QgAx+/SAMftCADH79Mgx+0IAMfv1EDH7QgAx+/VYMftCAAAHesQB/fv8ADH7NMAx+/woMfs0wDH7/FAx+zTAMfv8e"
    "DH7NMAx+/ygMfs0wDH7/Mgx+zTAMfv88DH7NMAx+/0YMfs0wDH7/UAx+zTAMfv9aDH7NMAx+/2QMfs0wDH7/bgx+zTAMfv94DH7N"
    "MAx+/4IMfs0wDH7/jAx+zTAMfv+WDH7NMAAB4uEAf38AKAx+0LwMfwA6DH7QvAx/AEwMftC8DH8AXgx+0LwMfwBwDH7QvAx/AIIM"
    "ftC8DH8AlAx+0LwMfwCmDH7QvAx/ALgMftC8DH8Aygx+0LwMfwDcDH7QvAx/AO4MftC8DH8BAAx+0LwMfwESDH7QvAx/ASQMftC8"
    "DH8BNgx+0LwAAeNpAH9/AUgMftC8DH8BWgx+0OAMfwFsDH7RBAx/AX4MftEoDH8BkAx+0UwMfwGiDH7RcAx/AbQMftGUDH8Bxgx+"
    "0bgMfwHYDH7R3Ax/AeoMftIADH8B/Ax+0iQMfwIODH7SSAx/AiAMftJsDH8CMgx+0pAMfwJEDH7StAx/AlYMftLYAAHj8QB/fwJo"
    "DH7S/Ax/AnoMftL8DH8CjAx+0vwMfwKeDH7S/Ax/ArAMftL8DH8Cwgx+0vwMfwLUDH7S/Ax/AuYMftL8DH8C+Ax+0vwMfwMKDH7S"
    "/Ax/AxwMftL8DH8DLgx+0vwMfwNADH7S/Ax/A1IMftL8DH8DZAx+0vwMfwN2DH7S/AAB5HkAf38AKAx+0LxMfwA6DH7QvEx/AEwM"
    "ftC8TH8AXgx+0LxMfwBwDH7QvEx/AIIMftC8TH8AlAx+0LxMfwCmDH7QvEx/ALgMftC8TH8Aygx+0LxMfwDcDH7QvEx/AO4MftC8"
    "TH8BAAx+0LxMfwESDH7QvEx/ASQMftC8TH8BNgx+0LwAAeUBAH9/AUgMftC8TH8BWgx+0OBMfwFsDH7RBEx/AX4MftEoTH8BkAx+"
    "0UxMfwGiDH7RcEx/AbQMftGUTH8Bxgx+0bhMfwHYDH7R3Ex/AeoMftIATH8B/Ax+0iRMfwIODH7SSEx/AiAMftJsTH8CMgx+0pBM"
    "fwJEDH7StEx/AlYMftLYAAHliQB/fwJoDH7S/Ex/AnoMftL8TH8CjAx+0vxMfwKeDH7S/Ex/ArAMftL8TH8Cwgx+0vxMfwLUDH7S"
    "/Ex/AuYMftL8TH8C+Ax+0vxMfwMKDH7S/Ex/AxwMftL8TH8DLgx+0vxMfwNADH7S/Ex/A1IMftL8TH8DZAx+0vxMfwN2DH7S/AAB"
    "5hEAH38DiAx+0vwMfwOaDH7S/Ax/A6wMftL8DH8Dvgx+0vwAAeeFAf9/BygMfwp8DH8HMgx/CqAMfwc8DH8KxAx/B0YMfwroDH8H"
    "UAx/CwwMfwdaDH8LMAx/B2QMfwtUDH8Hbgx/C3gMfwd4DH8LnAx/B4IMfwvADH8HjAx/C+QMfweWDH8MCAx/B6AMfwwsDH8Hqgx/"
    "DFAMfwe0DH8MdAx/B74MfwyYDH8HyAx/DLwMfwfSDH8M4Ax/B9wMfw0EDH8H5gx/DSgMfwfwDH8NTAx/B/oMfw1wDH8IBAx/DZQM"
    "fwgODH8NuAx/CBgMfw3cDH8IIgx/DgAMfwgsDH8OJAx/CDYMfw5IDH8IQAx/DmwMfwhKDH8OkAx/CFQMfw60DH8IXgx/DtgMfwho"
    "DH8O/Ex/CF4Mfw7YTH8IVAx/DrRMfwhKDH8OkEx/CEAMfw5sTH8INgx/DkhMfwgsDH8OJEx/CCIMfw4ATH8IGAx/DdxMfwgODH8N"
    "uEx/CAQMfw2UTH8H+gx/DXBMfwfwDH8NTEx/B+YMfw0oTH8H3Ax/DQRMfwfSDH8M4Ex/B8gMfwy8TH8Hvgx/DJhMfwe0DH8MdEx/"
    "B6oMfwxQTH8HoAx/DCxMfweWDH8MCEx/B4wMfwvkTH8Hggx/C8BMfwd4DH8LnEx/B24Mfwt4TH8HZAx/C1RMfwdaDH8LMEx/B1AM"
    "fwsMTH8HRgx/CuhMfwc8DH8KxEx/BzIMfwqgAAHxFQB/fw8gDH7TMAx/DzIMftMwDH8PRAx+0zAMfw9WDH7TMAx/D2gMftMwDH8P"
    "egx+0zAMfw+MDH7TMAx/D54MftMwDH8PsAx+0zAMfw/CDH7TMAx/D9QMftMwDH8P5gx+0zAMfw/4DH7TMAx/EAoMftMwDH8QHAx+"
    "0zAMfxAuDH7TMAAB8Z0Af38QQAx+0zAMfxBSDH7TZAx/EGQMftOYDH8Qdgx+08wMfxCIDH7UAAx/EJoMftQ0DH8QrAx+1GgMfxC+"
    "DH7UnAx/ENAMftTQDH8Q4gx+1QQMfxD0DH7VOAx/EQYMftVsDH8RGAx+1aAMfxEqDH7V1Ax/ETwMftYIDH8RTgx+1jwAAfIlAEd/"
    "EWAMftZwDH8Rcgx+1qQMfxGEDH7W2Ax/EZYMftcMDH8RqAx+10AMfxG6DH7XdAx/EcwMfteoDH8R3gx+19wMfxHwDH7YEAAB85UA"
    "P38TZAx+2EQMfxN2DH7YRAx/E4gMfthEDH8Tmgx+2EQMfxOsDH7YRAx/E74MfthEDH8T0Ax+2EQMfxPiDH7YRAAB890AP38T9Ax+"
    "2EQMfxQGDH7YRAx/FBgMfthEDH8UKgx+2EQMfxQ8DH7YRAx/FE4MfthEDH8UYAx+2EQMfxRyDH7YRAAB9CUAP38TZAx+2ERMfxN2"
    "DH7YREx/E4gMfthETH8Tmgx+2ERMfxOsDH7YREx/E74MfthETH8T0Ax+2ERMfxPiDH7YRAAB9G0AP38T9Ax+2ERMfxQGDH7YREx/"
    "FBgMfthETH8UKgx+2ERMfxQ8DH7YREx/FE4MfthETH8UYAx+2ERMfxRyDH7YRAAB9VUAf38VpAx+zTAMfxWuDH7NMAx/FbgMfs0w"
    "DH8Vwgx+zTAMfxXMDH7NMAx/FdYMfs0wDH8V4Ax+zTAMfxXqDH7NMAx/FfQMfs0wDH8V/gx+zTAMfxYIDH7NMAx/FhIMfs0wDH8W"
    "HAx+zTAMfxYmDH7NMAx/FjAMfs0wDH8WOgx+zTAAAffJAH9/FswMfthYDH8W1gx+2FgMfxbgDH7YWAx/FuoMfthYDH8W9Ax+2FgM"
    "fxb+DH7YWAx/FwgMfthYDH8XEgx+2FgMfxccDH7YWAx/FyYMfthYDH8XMAx+2FgMfxc6DH7YWAx/F0QMfthYDH8XTgx+2FgMfxdY"
    "DH7YWAx/F2IMfthYAAH4UQH/fxdsDH7YWAx/F3YMfthYDH8XgAx+2FgMfxeKDH7YWAx/F5QMfthYDH8Xngx+2FgMfxeoDH7YWAx/"
    "F7IMfthYDH8XvAx+2FgMfxfGDH7YWAx/F9AMfthYDH8X2gx+2FgMfxfkDH7YWAx/F+4MfthYDH8X+Ax+2FgMfxgCDH7YWAx/GAwM"
    "fthYDH8YFgx+2FgMfxggDH7YWAx/GCoMfthYDH8YNAx+2FgMfxg+DH7YWAx/GEgMfthYDH8YUgx+2FgMfxhcDH7YWAx/GGYMfthY"
    "DH8YcAx+2FgMfxh6DH7YWAx/GIQMfthYDH8Yjgx+2FgMfxiYDH7YWAx/GKIMfthYDH8YrAx+2FhMfxiiDH7YWEx/GJgMfthYTH8Y"
    "jgx+2FhMfxiEDH7YWEx/GHoMfthYTH8YcAx+2FhMfxhmDH7YWEx/GFwMfthYTH8YUgx+2FhMfxhIDH7YWEx/GD4MfthYTH8YNAx+"
    "2FhMfxgqDH7YWEx/GCAMfthYTH8YFgx+2FhMfxgMDH7YWEx/GAIMfthYTH8X+Ax+2FhMfxfuDH7YWEx/F+QMfthYTH8X2gx+2FhM"
    "fxfQDH7YWEx/F8YMfthYTH8XvAx+2FhMfxeyDH7YWEx/F6gMfthYTH8Xngx+2FhMfxeUDH7YWEx/F4oMfthYTH8XgAx+2FhMfxd2"
    "DH7YWAAB+qkAP38bSAx+zTAMfxtSDH7NMAx/G1wMfs0wDH8bZgx+zTAMfxtwDH7NMAx/G3oMfs0wDH8bhAx+zTAMfxuODH7NMAAB"
    "/lEAf38b4Ax+2GwMfxvyDH7YbAx/HAQMfthsDH8cFgx+2GwMfxwoDH7YbAx/HDoMfthsDH8cTAx+2GwMfxxeDH7YbAx/HHAMfths"
    "DH8cggx+2GwMfxyUDH7YbAx/HKYMfthsDH8cuAx+2GwMfxzKDH7YbAx/HNwMfthsDH8c7gx+2GwAAf7ZAH9/HQAMfthsDH8dEgx+"
    "2GwMfx0kDH7YbAx/HTYMfthsDH8dSAx+2GwMfx1aDH7YbAx/HWwMfthsDH8dfgx+2GwMfx2QDH7YbAx/HaIMfthsDH8dtAx+2GwM"
    "fx3GDH7YbAx/HdgMfthsDH8d6gx+2GwMfx38DH7YbAx/Hg4MfthsAAH/YQB/fx4gDH7YbAx/HjIMfthsDH8eRAx+2GwMfx5WDH7Y"
    "bAx/HmgMfthsDH8eegx+2GwMfx6MDH7YbAx/Hp4MfthsDH8esAx+2GwMfx7CDH7YbAx/HtQMfthsDH8e5gx+2GwMfx74DH7YbAx/"
    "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"
    "mAx/QOgMfs0wDH9A+gx+zTAMf0EMDH7NMAx/QR4Mfs0wDH9BMAx+zTAMf0FCDH7NMAx/QVQMfs0wDH9BZgx+zTAMf0F4DH7NMAx/"
    "QYoMfs0wDH9BnAx+zTAMf0GuDH7NMAx/QcAMfs0wDH9B0gx+zTAMf0HkDH7NMAx/QfYMfs0wDH9CCAx+zTAMf0ISDH7NMAx/QhwM"
    "fs0wAAIhGQABBAACISMAAQQAAiEtAAEDAAIhOAAMBmAGYQZiBpQGqwcjAAIiNAAEjH4Z0AACI20AF31wAAx/BcAEAAAADH5wDAAI"
    "AAAMBpNwAAIkTQAHfXAADAaTcAACKAUAAxwzKAACKDUAA3736AACKG0AA3736AACKREAFxwzKEHGTm0MfwXABAAAAAx9cAAMfnBE"
    "AAIppQAPfXAADH8FwAQAAAAMfnAMAAIqDQALfXAADH8FwAwGk3AAAip5AAN+cEAAAirZAAN+cEAAAithAAN+cEAAAivxAAN+cEAA"
    "AiyBAAN+cEAAAi0RAAN+cEAAAi1pAAt9cAAMfwLSjH4Z0AACLcEAB38LQAx9cAAAAi5hAAt9cAAMfwJgDH8CwgACLp0AA31wAAAC"
    "LtkAA31wAAACLyUAA31wAAACL8EAA31wAAACMGEAA31wAAACMN0ADw3O/gx+/AAMfXAADH8LQAACMTEAA31wAAACMYEAB38LQAx9"
    "cAAAAjG9AAd/C0AMfXAAAAIyAQAHfXAADH8LQAACMj0AB38LQAx9cAAAAjKRAAt/C0AMfXAADH8DPAACMxUAE31wAAx/C0AMfwLw"
    "DGQPQIx+GbAAAjOlABN9cAAMfwtADH8LMIx+GbAMfwLwAAIz3QAHfwtAjH8OdAACNGEAD31wAAx/C0AMfwLwjH4ZsAACNT0AD31w"
    "AAx/C0AMfwLwjH4ZsAACNYUAB38LQAx9cAAAAjXxAAt/C0AMfXAAjH4UAAACNikAA31wAAACNlkAA31wAAACNpEAB31wAAx/C0AA"
    "Aja9AAN9cAAAAjbVAANT7hUAAjcFAAN9cAAAAjc1AAN9cAAAAjdxAAt/C0AMfXBYDFFcOAACOCkAF38LQIx+GdAMfXAAjH4aMIx+"
    "GgAMDX/AAAI46QAXfwtAjH4Z0Ax9cACMfhowjH4aAAwNgsAAAjmpABd/C0CMfhnQDH1wAIx+GjCMfhoADA2CkAACOmkAF38LQIx+"
    "GdAMfXAAjH4aMIx+GgAMDYKQAAI66AAIjH4UAAx9cAAAAjvZABd9cAAMBpNwjH4ZsAABAACMfm4UjH4VgAACPEEAB31wAAwOEyAA"
    "AjyFAAN9cAAAAjzFAAN9cAAAAj0FAAN9cAAAAj8IAGyMfhZQDH6EjIx+HBAMfoSgDH5zPIx+GFAMfoSwjH4ccAx+hVAMfoXYDH50"
    "NAx+hvgMfnNgDH6HgIx+HNAMfogsDH5zhAx+iTwMfoncDH50RAx+jUwMfo5sDH6O9Ix+HoAMfpBADH7veAx+dHQAAkJhAHd+kkiM"
    "fh1gDH6W3Ax+dTSMfhhQDH6a5Ix+HfAMfp1wDH511Ax+3TCMfhZQDH6heIx+bdAMfrPADH7mVAx+dnwMfsPgjH4cEAx+x0AMfvQc"
    "DH527Ax+imSMfhxwDH6KtAx+ivwMfoucDH6MJAx+jMQMfsqkDH7KUAACRMgAQIx+HHAMfsq4DH7KpAx+ymQMfnb+jH4YUAx+yvgM"
    "fs1kDH5znAx+zcQMfssqDH7QBAx+zHQMfndODH7Q3Ax+1zgAAkcRAEt+0NwMfnOYjH4ccIx+HoAMftWgDH7RfAx+18gMftIcjH4c"
    "0Ax+1igMftNmDH7Z0Ax+1AYMfnhcDH7WsAx+1LCMfhhQDH7a4Ax+3CAAAkdkACCMfhowDH7dMAABAACMfhoADH7mVAx+73gADAAA"
    "DH70HAACSU0AP38C4AwNp4SMfw3gDH8FMgx9cADgsIEEjH4fwAGAAACMfh8QjH8OSAAEAAAMfnxMwAABAAwNVDQMU+4UDFPuFQAC"
    "SckAA31wAAACSyAAJIx+IuCMfxLUDH6DaAx+ChyMfiEgDH1wAN////8MDYLADA1/wAACS40AA31wAAACS8UAA31wAAACTSEAF31w"
    "AIx+GjCMfhoADH4KEIx/C1AMfgoMAAJPTQAXfXAAjH4UAIx+LHCMfi7AjH4s4Ax+CggAAk+VAAN9cAAAAlEVABN9cAAAAP//jH4s"
    "4Ix+LsAMfgoIAAJR6QALfXAADH4KJIx+LoAAAlNRAA99cAAAAP//jH4uwIx+LeAAAlQFABd9cAAMfgoUDFPuFQxT7hSMfwtUjH8L"
    "UAACVFkAA31wAAACVgkAO31wAIx+PUCMfwtQjH4iYAx/BcCMfi6ADH6DqIx+GdCMfhQAjH4aMIx+GgAMfoOk//wAAAwNgWCMfw50"
    "AAJW7AAIjH4hIAx9cAAAAljFAC99cACMfiBgjH4uwIx+GgAACAAAjH4aMAx+cHyMfxEWAAUAAAwKU4AMfnCQjH8OdAACWpUAA31w"
    "AAACWqAAB4x+O4CMfiEAAlqwAASMfiBgAAJb0QAHfXAAjH8OdAACW+AABIx+LeAAAl14ABSMfiEgDH1wAIx+IGCMfi3gjH4aAAAC"
    "XZQAEIx+GjAABAAADApTgIx/ERAAAl8kACeMfi6AjH4Z0Ix+FACMfhowDH1wAIx+GgAMfoO0//wAAAwNgWCMfiEAAl9UAAiMfhQw"
    "jH4gYAACYR0AI31wAIx+LeAACAAAjH4aMIx+GgAMClOAAAMAAIx+LkCMfw50AAJiOQAOfXAA//8AAIx+GyCMfiEAAmJQAASMfiBg"
    "AAJj4QAffXAAjH4aYIx+G7AMfoO4jH8RNIx+LoCMfhQADH8FwAACZbEAE31wAIx+IcAAMAAAjH4aMIx+GgAAAmXMAAeMfiBgjH4h"
    "AAJnSAAUjH4hwAx9cAAAMAAAjH4aMIx+GgAAAmdkAAyMfiCQACAAAIx+LeAAAmeBAAMNKkAAAmjQAAiMfiEgDH1wAAACafwAEIx+"
    "ISAMfXAAjH4aMIx+GgAAAmoUAASMfiDQAAJrqAAnjH4t4Ax9cAAMfoP2DH6D9Ix+GjCMfhoAAAQAAAwKU4CMfi5AjH4hAAJthAAQ"
    "jH4hIAx9cACMfhowjH4aAAACbZwAA4x+IQACbxwACIx+ISAMfXAAAAJvLAAQjH4ugAx+hDyMfiCQjH8OdAACcMwACIx+ISAMfXAA"
    "AAJw3AAIjH4ugAx+hDwAAnFJAAN9cAAAAnLZAD99cAAMfoRcjH4gkIx+LeCMfhpgjH4bsIx+LoAABAAAjH8RIgAFAAAMfv9mDH8A"
    "iIx/EfQAAwAAjH8Sfgx+cQgAAnQtAB99cACMfiEgjH4t4Ix+GmCMfhuwAAMAAAx+co6MfxISAAJ1dAAkjH4t4Ix+GmCMfhuwDH1w"
    "AAAEAACMfxEujH4ugAx+hDCMfw50AAJ2yAAMjH4hIAx9cACMfi6AAAJ4iAAcjH4hIAx9cACMfhsgjH4UMIx+INCMfi3gDA1ggAAC"
    "ei0AH31wAIx+IGCMfi3gABQAAIx/ERCMfhowAAQAAIx+GgAAAnu8ABiMfiCQDH1wAIx+LoCMfiEgjH4gYAx9cD4AAnwMAASMfm6w"
    "AAKBwQB/ftVQDH5zmAx+1VoMfnOYDH7VZAx+c5gMftVuDH5zmAx+1XgMfnOYDH7Vggx+c5gMftWMDH5zmAx+1ZYMfnOYTH7Vlgx+"
    "c5hMftWMDH5zmEx+1YIMfnOYTH7VeAx+c5hMftVuDH5zmEx+1WQMfnOYTH7VWgx+c5hMftVQDH5zmAACh2kAA36EoAACh3kAA36F"
    "UAACh4kAA36G+AACh5kAA36J3AACh6kAA36ILAACh7kAA36ObAACh8kAA36W3AACh9kAA36dcAACh+kAA36zwAACh/kAA363yAAC"
    "iAkAA3670AACiBkAA36/2AACiCkAA37HQAACiDkAA37IyAACiEkAA37KZAACiFkAA37KdAACiGkAA37KhAACiHkAA37KlAACiIkA"
    "A36QQAACiJkAA36KtAACiKkAA36LnAACiLkAA36MxAACiMkAA37KuAACiNkAA37KyAACiOkAA37K2AACiPkAA37K6AACiQkAA37N"
    "ZAACiRkAA37NlAACiSkAA37NxAACiTkAA37O5AACiUkAA37QBAACiVkAA37OJAACiWkAA37PRAACiXkAA37QTAACiYkAA37OhAAC"
    "iZkAA37PpAACiakAA37QlAACibkAA37XOAACickAA37XgAACidkAA37VoAACiekAA37XyAACifkAA37WKAACigkAA37Z0AACihkA"
    "A37WsAACiikAA35zsAACijkAA37cIAACikkAA37cqAACkrEAB36EjAx+czwAApNhAH9+hLAMfnBADH6Eugx+cEAMfoTEDH5wQAx+"
    "hM4MfnBADH6E2Ax+cEAMfoTiDH5wQAx+hOwMfnBADH6E9gx+cEAMfoUADH5wQAx+hQoMfnBADH6FFAx+cEAMfoUeDH5wQAx+hSgM"
    "fnBADH6FMgx+cEAMfoU8DH5wQAx+hUYMfnBAAAKVCQB/foXYDH5zYAx+heoMfnNgDH6F/Ax+c2AMfoYODH5zYAx+hiAMfnNgDH6G"
    "Mgx+c2AMfoZEDH5zYAx+hlYMfnNgDH6GaAx+c2AMfoZ6DH5zYAx+howMfnNgDH6Gngx+c2AMfoawDH5zYAx+hsIMfnNgDH6G1Ax+"
    "c2AMfobmDH5zYAAClj0BB36HgAx+c4QMfoeKDH5zhAx+h5QMfnOEDH6Hngx+c4QMfoeoDH5zhAx+h7IMfnOEDH6HvAx+c4QMfofG"
    "DH5zhAx+h9AMfnOEDH6H2gx+c4QMfofkDH5zhAx+h+4MfnOEDH6H+Ax+c4QMfogCDH5zhAx+iAwMfnOEDH6IFgx+c4QMfoggDH5z"
    "hEx+iBYMfnOETH6IDAx+c4RMfogCDH5zhEx+h/gMfnOETH6H7gx+c4RMfofkDH5zhEx+h9oMfnOETH6H0Ax+c4RMfofGDH5zhEx+"
    "h7wMfnOETH6Hsgx+c4RMfoeoDH5zhEx+h54MfnOETH6HlAx+c4RMfoeKDH5zhEx+h4AMfnOEAAKX7QB/fok8DH5wQAx+iUYMfnBA"
    "DH6JUAx+cEAMfolaDH5wQAx+iWQMfnBADH6Jbgx+cEAMfol4DH5wQAx+iYIMfnBADH6JjAx+cEAMfomWDH5wQAx+iaAMfnBADH6J"
    "qgx+cEAMfom0DH5wQAx+ib4MfnBADH6JyAx+cEAMfonSDH5wQAACmMUAP36KZAx+cEAMfopuDH5wQAx+ingMfnBADH6Kggx+cEAM"
    "foqMDH5wQAx+ipYMfnBADH6KoAx+cEAMfoqqDH5wQAACma0Af36K/Ax+cEAMfosGDH5wQAx+ixAMfnBADH6LGgx+cEAMfoskDH5w"
    "QAx+iy4MfnBADH6LOAx+cEAMfotCDH5wQAx+i0wMfnBADH6LVgx+cEAMfotgDH5wQAx+i2oMfnBADH6LdAx+cEAMfot+DH5wQAx+"
    "i4gMfnBADH6Lkgx+cEAAAprVAH9+jCQMfnBADH6MLgx+cEAMfow4DH5wQAx+jEIMfnBADH6MTAx+cEAMfoxWDH5wQAx+jGAMfnBA"
    "DH6Magx+cEAMfox0DH5wQAx+jH4MfnBADH6MiAx+cEAMfoySDH5wQAx+jJwMfnBADH6Mpgx+cEAMfoywDH5wQAx+jLoMfnBAAAKc"
    "fQB/fo1MDH5wQAx+jV4MfnBADH6NcAx+cEAMfo2CDH5wQAx+jZQMfnBADH6Npgx+cEAMfo24DH5wQAx+jcoMfnBADH6N3Ax+cEAM"
    "fo3uDH5wQAx+jgAMfnBADH6OEgx+cEAMfo4kDH5wQAx+jjYMfnBADH6OSAx+cEAMfo5aDH5wQAACnlEB/36O9Ax+73gMfo7+DH7v"
    "nAx+jwgMfu/ADH6PEgx+7+QMfo8cDH7wCAx+jyYMfvAsDH6PMAx+8FAMfo86DH7wdAx+j0QMfvCYDH6PTgx+8LwMfo9YDH7w4Ax+"
    "j2IMfvEEDH6PbAx+8SgMfo92DH7xTAx+j4AMfvFwDH6Pigx+8ZQMfo+UDH7xuAx+j54MfvHcDH6PqAx+8gAMfo+yDH7yJAx+j7wM"
    "fvJIDH6Pxgx+8mwMfo/QDH7ykAx+j9oMfvK0DH6P5Ax+8tgMfo/uDH7y/Ax+j/gMfvMgDH6QAgx+80QMfpAMDH7zaAx+kBYMfvOM"
    "DH6QIAx+87AMfpAqDH7z1Ax+kDQMfvP4TH6QKgx+89RMfpAgDH7zsEx+kBYMfvOMTH6QDAx+82hMfpACDH7zREx+j/gMfvMgTH6P"
    "7gx+8vxMfo/kDH7y2Ex+j9oMfvK0TH6P0Ax+8pBMfo/GDH7ybEx+j7wMfvJITH6Psgx+8iRMfo+oDH7yAEx+j54MfvHcTH6PlAx+"
    "8bhMfo+KDH7xlEx+j4AMfvFwTH6Pdgx+8UxMfo9sDH7xKEx+j2IMfvEETH6PWAx+8OBMfo9ODH7wvEx+j0QMfvCYTH6POgx+8HRM"
    "fo8wDH7wUEx+jyYMfvAsTH6PHAx+8AhMfo8SDH7v5Ex+jwgMfu/ATH6O/gx+75wAAqTtA/9+kkgMfnBADH6SWgx+cEAMfpJsDH5w"
    "QAx+kn4MfnBADH6SkAx+cEAMfpKiDH5wQAx+krQMfnBADH6Sxgx+cEAMfpLYDH5wQAx+kuoMfnBADH6S/Ax+cEAMfpMODH5wQAx+"
    "kyAMfnBADH6TMgx+cEAMfpNEDH5wQAx+k1YMfnBADH6TaAx+cEAMfpN6DH5wQAx+k4wMfnBADH6Tngx+cEAMfpOwDH5wQAx+k8IM"
    "fnBADH6T1Ax+cEAMfpPmDH5wQAx+k/gMfnBADH6UCgx+cEAMfpQcDH5wQAx+lC4MfnBADH6UQAx+cEAMfpRSDH5wQAx+lGQMfnBA"
    "DH6Udgx+cEAMfpSIDH5wQAx+lJoMfnBADH6UrAx+cEAMfpS+DH5wQAx+lNAMfnBADH6U4gx+cEAMfpT0DH5wQAx+lQYMfnBADH6V"
    "GAx+cEAMfpUqDH5wQAx+lTwMfnBADH6VTgx+cEAMfpVgDH5wQAx+lXIMfnBADH6VhAx+cEAMfpWWDH5wQAx+lagMfnBADH6Vugx+"
    "cEAMfpXMDH5wQAx+ld4MfnBADH6V8Ax+cEAMfpYCDH5wQAx+lhQMfnBADH6WJgx+cEAMfpY4DH5wQAx+lkoMfnBADH6WXAx+cEAM"
    "fpZuDH5wQAx+loAMfnBADH6Wkgx+cEAMfpakDH5wQAx+lrYMfnBADH6WyAx+cEBMfpa2DH5wQEx+lqQMfnBATH6Wkgx+cEBMfpaA"
    "DH5wQEx+lm4MfnBATH6WXAx+cEBMfpZKDH5wQEx+ljgMfnBATH6WJgx+cEBMfpYUDH5wQEx+lgIMfnBATH6V8Ax+cEBMfpXeDH5w"
    "QEx+lcwMfnBATH6Vugx+cEBMfpWoDH5wQEx+lZYMfnBATH6VhAx+cEBMfpVyDH5wQEx+lWAMfnBATH6VTgx+cEBMfpU8DH5wQEx+"
    "lSoMfnBATH6VGAx+cEBMfpUGDH5wQEx+lPQMfnBATH6U4gx+cEBMfpTQDH5wQEx+lL4MfnBATH6UrAx+cEBMfpSaDH5wQEx+lIgM"
    "fnBATH6Udgx+cEBMfpRkDH5wQEx+lFIMfnBATH6UQAx+cEBMfpQuDH5wQEx+lBwMfnBATH6UCgx+cEBMfpP4DH5wQEx+k+YMfnBA"
    "TH6T1Ax+cEBMfpPCDH5wQEx+k7AMfnBATH6Tngx+cEBMfpOMDH5wQEx+k3oMfnBATH6TaAx+cEBMfpNWDH5wQEx+k0QMfnBATH6T"
    "Mgx+cEBMfpMgDH5wQEx+kw4MfnBATH6S/Ax+cEBMfpLqDH5wQEx+ktgMfnBATH6Sxgx+cEBMfpK0DH5wQEx+kqIMfnBATH6SkAx+"
    "cEBMfpJ+DH5wQEx+kmwMfnBATH6SWgx+cEAAAquBA/9+muQMft0wDH6a7gx+3VQMfpr4DH7deAx+mwIMft2cDH6bDAx+3cAMfpsW"
    "DH7d5Ax+myAMft4IDH6bKgx+3iwMfps0DH7eUAx+mz4Mft50DH6bSAx+3pgMfptSDH7evAx+m1wMft7gDH6bZgx+3wQMfptwDH7f"
    "KAx+m3oMft9MDH6bhAx+33AMfpuODH7flAx+m5gMft+4DH6bogx+39wMfpusDH7gAAx+m7YMfuAkDH6bwAx+4EgMfpvKDH7gbAx+"
    "m9QMfuCQDH6b3gx+4LQMfpvoDH7g2Ax+m/IMfuD8DH6b/Ax+4SAMfpwGDH7hRAx+nBAMfuFoDH6cGgx+4YwMfpwkDH7hsAx+nC4M"
    "fuHUDH6cOAx+4fgMfpxCDH7iHAx+nEwMfuJADH6cVgx+4mQMfpxgDH7iiAx+nGoMfuKsDH6cdAx+4tAMfpx+DH7i9Ax+nIgMfuMY"
    "DH6ckgx+4zwMfpycDH7jYAx+nKYMfuOEDH6csAx+46gMfpy6DH7jzAx+nMQMfuPwDH6czgx+5BQMfpzYDH7kOAx+nOIMfuRcDH6c"
    "7Ax+5IAMfpz2DH7kpAx+nQAMfuTIDH6dCgx+5OwMfp0UDH7lEAx+nR4MfuU0DH6dKAx+5VgMfp0yDH7lfAx+nTwMfuWgDH6dRgx+"
    "5cQMfp1QDH7l6Ax+nVoMfuYMDH6dZAx+5jBMfp1aDH7mDEx+nVAMfuXoTH6dRgx+5cRMfp08DH7loEx+nTIMfuV8TH6dKAx+5VhM"
    "fp0eDH7lNEx+nRQMfuUQTH6dCgx+5OxMfp0ADH7kyEx+nPYMfuSkTH6c7Ax+5IBMfpziDH7kXEx+nNgMfuQ4TH6czgx+5BRMfpzE"
    "DH7j8Ex+nLoMfuPMTH6csAx+46hMfpymDH7jhEx+nJwMfuNgTH6ckgx+4zxMfpyIDH7jGEx+nH4MfuL0TH6cdAx+4tBMfpxqDH7i"
    "rEx+nGAMfuKITH6cVgx+4mRMfpxMDH7iQEx+nEIMfuIcTH6cOAx+4fhMfpwuDH7h1Ex+nCQMfuGwTH6cGgx+4YxMfpwQDH7haEx+"
    "nAYMfuFETH6b/Ax+4SBMfpvyDH7g/Ex+m+gMfuDYTH6b3gx+4LRMfpvUDH7gkEx+m8oMfuBsTH6bwAx+4EhMfpu2DH7gJEx+m6wM"
    "fuAATH6bogx+39xMfpuYDH7fuEx+m44Mft+UTH6bhAx+33BMfpt6DH7fTEx+m3AMft8oTH6bZgx+3wRMfptcDH7e4Ex+m1IMft68"
    "TH6bSAx+3phMfps+DH7edEx+mzQMft5QTH6bKgx+3ixMfpsgDH7eCEx+mxYMft3kTH6bDAx+3cBMfpsCDH7dnEx+mvgMft14TH6a"
    "7gx+3VQAAsHRA/9+oXgMfuZUDH6higx+5ngMfqGcDH7mnAx+oa4MfubADH6hwAx+5uQMfqHSDH7nCAx+oeQMfucsDH6h9gx+51AM"
    "fqIIDH7ndAx+ohoMfueYDH6iLAx+57wMfqI+DH7n4Ax+olAMfugEDH6iYgx+6CgMfqJ0DH7oTAx+ooYMfuhwDH6imAx+6JQMfqKq"
    "DH7ouAx+orwMfujcDH6izgx+6QAMfqLgDH7pJAx+ovIMfulIDH6jBAx+6WwMfqMWDH7pkAx+oygMfum0DH6jOgx+6dgMfqNMDH7p"
    "/Ax+o14MfuogDH6jcAx+6kQMfqOCDH7qaAx+o5QMfuqMDH6jpgx+6rAMfqO4DH7q1Ax+o8oMfur4DH6j3Ax+6xwMfqPuDH7rQAx+"
    "pAAMfutkDH6kEgx+64gMfqQkDH7rrAx+pDYMfuvQDH6kSAx+6/QMfqRaDH7sGAx+pGwMfuw8DH6kfgx+7GAMfqSQDH7shAx+pKIM"
    "fuyoDH6ktAx+7MwMfqTGDH7s8Ax+pNgMfu0UDH6k6gx+7TgMfqT8DH7tXAx+pQ4Mfu2ADH6lIAx+7aQMfqUyDH7tyAx+pUQMfu3s"
    "DH6lVgx+7hAMfqVoDH7uNAx+pXoMfu5YDH6ljAx+7nwMfqWeDH7uoAx+pbAMfu7EDH6lwgx+7ugMfqXUDH7vDAx+peYMfu8wDH6l"
    "+Ax+71RMfqXmDH7vMEx+pdQMfu8MTH6lwgx+7uhMfqWwDH7uxEx+pZ4Mfu6gTH6ljAx+7nxMfqV6DH7uWEx+pWgMfu40TH6lVgx+"
    "7hBMfqVEDH7t7Ex+pTIMfu3ITH6lIAx+7aRMfqUODH7tgEx+pPwMfu1cTH6k6gx+7ThMfqTYDH7tFEx+pMYMfuzwTH6ktAx+7MxM"
    "fqSiDH7sqEx+pJAMfuyETH6kfgx+7GBMfqRsDH7sPEx+pFoMfuwYTH6kSAx+6/RMfqQ2DH7r0Ex+pCQMfuusTH6kEgx+64hMfqQA"
    "DH7rZEx+o+4MfutATH6j3Ax+6xxMfqPKDH7q+Ex+o7gMfurUTH6jpgx+6rBMfqOUDH7qjEx+o4IMfupoTH6jcAx+6kRMfqNeDH7q"
    "IEx+o0wMfun8TH6jOgx+6dhMfqMoDH7ptEx+oxYMfumQTH6jBAx+6WxMfqLyDH7pSEx+ouAMfukkTH6izgx+6QBMfqK8DH7o3Ex+"
    "oqoMfui4TH6imAx+6JRMfqKGDH7ocEx+onQMfuhMTH6iYgx+6ChMfqJQDH7oBEx+oj4MfufgTH6iLAx+57xMfqIaDH7nmEx+oggM"
    "fud0TH6h9gx+51BMfqHkDH7nLEx+odIMfucITH6hwAx+5uRMfqGuDH7mwEx+oZwMfuacTH6higx+5ngAAsXZA/9+pgoMfuZUDH6m"
    "HAx+5ngMfqYuDH7mnAx+pkAMfubADH6mUgx+5uQMfqZkDH7nCAx+pnYMfucsDH6miAx+51AMfqaaDH7ndAx+pqwMfueYDH6mvgx+"
    "57wMfqbQDH7n4Ax+puIMfugEDH6m9Ax+6CgMfqcGDH7oTAx+pxgMfuhwDH6nKgx+6JQMfqc8DH7ouAx+p04MfujcDH6nYAx+6QAM"
    "fqdyDH7pJAx+p4QMfulIDH6nlgx+6WwMfqeoDH7pkAx+p7oMfum0DH6nzAx+6dgMfqfeDH7p/Ax+p/AMfuogDH6oAgx+6kQMfqgU"
    "DH7qaAx+qCYMfuqMDH6oOAx+6rAMfqhKDH7q1Ax+qFwMfur4DH6obgx+6xwMfqiADH7rQAx+qJIMfutkDH6opAx+64gMfqi2DH7r"
    "rAx+qMgMfuvQDH6o2gx+6/QMfqjsDH7sGAx+qP4Mfuw8DH6pEAx+7GAMfqkiDH7shAx+qTQMfuyoDH6pRgx+7MwMfqlYDH7s8Ax+"
    "qWoMfu0UDH6pfAx+7TgMfqmODH7tXAx+qaAMfu2ADH6psgx+7aQMfqnEDH7tyAx+qdYMfu3sDH6p6Ax+7hAMfqn6DH7uNAx+qgwM"
    "fu5YDH6qHgx+7nwMfqowDH7uoAx+qkIMfu7EDH6qVAx+7ugMfqpmDH7vDAx+qngMfu8wDH6qigx+71RMfqp4DH7vMEx+qmYMfu8M"
    "TH6qVAx+7uhMfqpCDH7uxEx+qjAMfu6gTH6qHgx+7nxMfqoMDH7uWEx+qfoMfu40TH6p6Ax+7hBMfqnWDH7t7Ex+qcQMfu3ITH6p"
    "sgx+7aRMfqmgDH7tgEx+qY4Mfu1cTH6pfAx+7ThMfqlqDH7tFEx+qVgMfuzwTH6pRgx+7MxMfqk0DH7sqEx+qSIMfuyETH6pEAx+"
    "7GBMfqj+DH7sPEx+qOwMfuwYTH6o2gx+6/RMfqjIDH7r0Ex+qLYMfuusTH6opAx+64hMfqiSDH7rZEx+qIAMfutATH6obgx+6xxM"
    "fqhcDH7q+Ex+qEoMfurUTH6oOAx+6rBMfqgmDH7qjEx+qBQMfupoTH6oAgx+6kRMfqfwDH7qIEx+p94Mfun8TH6nzAx+6dhMfqe6"
    "DH7ptEx+p6gMfumQTH6nlgx+6WxMfqeEDH7pSEx+p3IMfukkTH6nYAx+6QBMfqdODH7o3Ex+pzwMfui4TH6nKgx+6JRMfqcYDH7o"
    "cEx+pwYMfuhMTH6m9Ax+6ChMfqbiDH7oBEx+ptAMfufgTH6mvgx+57xMfqasDH7nmEx+ppoMfud0TH6miAx+51BMfqZ2DH7nLEx+"
    "pmQMfucITH6mUgx+5uRMfqZADH7mwEx+pi4MfuacTH6mHAx+5ngAAsnhA/9+qpwMfuZUDH6qrgx+5ngMfqrADH7mnAx+qtIMfubA"
    "DH6q5Ax+5uQMfqr2DH7nCAx+qwgMfucsDH6rGgx+51AMfqssDH7ndAx+qz4MfueYDH6rUAx+57wMfqtiDH7n4Ax+q3QMfugEDH6r"
    "hgx+6CgMfquYDH7oTAx+q6oMfuhwDH6rvAx+6JQMfqvODH7ouAx+q+AMfujcDH6r8gx+6QAMfqwEDH7pJAx+rBYMfulIDH6sKAx+"
    "6WwMfqw6DH7pkAx+rEwMfum0DH6sXgx+6dgMfqxwDH7p/Ax+rIIMfuogDH6slAx+6kQMfqymDH7qaAx+rLgMfuqMDH6sygx+6rAM"
    "fqzcDH7q1Ax+rO4Mfur4DH6tAAx+6xwMfq0SDH7rQAx+rSQMfutkDH6tNgx+64gMfq1IDH7rrAx+rVoMfuvQDH6tbAx+6/QMfq1+"
    "DH7sGAx+rZAMfuw8DH6togx+7GAMfq20DH7shAx+rcYMfuyoDH6t2Ax+7MwMfq3qDH7s8Ax+rfwMfu0UDH6uDgx+7TgMfq4gDH7t"
    "XAx+rjIMfu2ADH6uRAx+7aQMfq5WDH7tyAx+rmgMfu3sDH6uegx+7hAMfq6MDH7uNAx+rp4Mfu5YDH6usAx+7nwMfq7CDH7uoAx+"
    "rtQMfu7EDH6u5gx+7ugMfq74DH7vDAx+rwoMfu8wDH6vHAx+71RMfq8KDH7vMEx+rvgMfu8MTH6u5gx+7uhMfq7UDH7uxEx+rsIM"
    "fu6gTH6usAx+7nxMfq6eDH7uWEx+rowMfu40TH6uegx+7hBMfq5oDH7t7Ex+rlYMfu3ITH6uRAx+7aRMfq4yDH7tgEx+riAMfu1c"
    "TH6uDgx+7ThMfq38DH7tFEx+reoMfuzwTH6t2Ax+7MxMfq3GDH7sqEx+rbQMfuyETH6togx+7GBMfq2QDH7sPEx+rX4MfuwYTH6t"
    "bAx+6/RMfq1aDH7r0Ex+rUgMfuusTH6tNgx+64hMfq0kDH7rZEx+rRIMfutATH6tAAx+6xxMfqzuDH7q+Ex+rNwMfurUTH6sygx+"
    "6rBMfqy4DH7qjEx+rKYMfupoTH6slAx+6kRMfqyCDH7qIEx+rHAMfun8TH6sXgx+6dhMfqxMDH7ptEx+rDoMfumQTH6sKAx+6WxM"
    "fqwWDH7pSEx+rAQMfukkTH6r8gx+6QBMfqvgDH7o3Ex+q84Mfui4TH6rvAx+6JRMfquqDH7ocEx+q5gMfuhMTH6rhgx+6ChMfqt0"
    "DH7oBEx+q2IMfufgTH6rUAx+57xMfqs+DH7nmEx+qywMfud0TH6rGgx+51BMfqsIDH7nLEx+qvYMfucITH6q5Ax+5uRMfqrSDH7m"
    "wEx+qsAMfuacTH6qrgx+5ngAAs3pA/9+ry4MfuZUDH6vQAx+5ngMfq9SDH7mnAx+r2QMfubADH6vdgx+5uQMfq+IDH7nCAx+r5oM"
    "fucsDH6vrAx+51AMfq++DH7ndAx+r9AMfueYDH6v4gx+57wMfq/0DH7n4Ax+sAYMfugEDH6wGAx+6CgMfrAqDH7oTAx+sDwMfuhw"
    "DH6wTgx+6JQMfrBgDH7ouAx+sHIMfujcDH6whAx+6QAMfrCWDH7pJAx+sKgMfulIDH6wugx+6WwMfrDMDH7pkAx+sN4Mfum0DH6w"
    "8Ax+6dgMfrECDH7p/Ax+sRQMfuogDH6xJgx+6kQMfrE4DH7qaAx+sUoMfuqMDH6xXAx+6rAMfrFuDH7q1Ax+sYAMfur4DH6xkgx+"
    "6xwMfrGkDH7rQAx+sbYMfutkDH6xyAx+64gMfrHaDH7rrAx+sewMfuvQDH6x/gx+6/QMfrIQDH7sGAx+siIMfuw8DH6yNAx+7GAM"
    "frJGDH7shAx+slgMfuyoDH6yagx+7MwMfrJ8DH7s8Ax+so4Mfu0UDH6yoAx+7TgMfrKyDH7tXAx+ssQMfu2ADH6y1gx+7aQMfrLo"
    "DH7tyAx+svoMfu3sDH6zDAx+7hAMfrMeDH7uNAx+szAMfu5YDH6zQgx+7nwMfrNUDH7uoAx+s2YMfu7EDH6zeAx+7ugMfrOKDH7v"
    "DAx+s5wMfu8wDH6zrgx+71RMfrOcDH7vMEx+s4oMfu8MTH6zeAx+7uhMfrNmDH7uxEx+s1QMfu6gTH6zQgx+7nxMfrMwDH7uWEx+"
    "sx4Mfu40TH6zDAx+7hBMfrL6DH7t7Ex+sugMfu3ITH6y1gx+7aRMfrLEDH7tgEx+srIMfu1cTH6yoAx+7ThMfrKODH7tFEx+snwM"
    "fuzwTH6yagx+7MxMfrJYDH7sqEx+skYMfuyETH6yNAx+7GBMfrIiDH7sPEx+shAMfuwYTH6x/gx+6/RMfrHsDH7r0Ex+sdoMfuus"
    "TH6xyAx+64hMfrG2DH7rZEx+saQMfutATH6xkgx+6xxMfrGADH7q+Ex+sW4MfurUTH6xXAx+6rBMfrFKDH7qjEx+sTgMfupoTH6x"
    "Jgx+6kRMfrEUDH7qIEx+sQIMfun8TH6w8Ax+6dhMfrDeDH7ptEx+sMwMfumQTH6wugx+6WxMfrCoDH7pSEx+sJYMfukkTH6whAx+"
    "6QBMfrByDH7o3Ex+sGAMfui4TH6wTgx+6JRMfrA8DH7ocEx+sCoMfuhMTH6wGAx+6ChMfrAGDH7oBEx+r/QMfufgTH6v4gx+57xM"
    "fq/QDH7nmEx+r74Mfud0TH6vrAx+51BMfq+aDH7nLEx+r4gMfucITH6vdgx+5uRMfq9kDH7mwEx+r1IMfuacTH6vQAx+5ngAAtVR"
    "AX9+w+AMfvQcDH7D8gx+9DAMfsQEDH70RAx+xBYMfvRYDH7EKAx+9GwMfsQ6DH70gAx+xEwMfvSUDH7EXgx+9KgMfsRwDH70vAx+"
    "xIIMfvTQDH7ElAx+9OQMfsSmDH70+Ax+xLgMfvUMDH7Eygx+9SAMfsTcDH71NAx+xO4MfvVIDH7FAAx+9VwMfsUSDH71cAx+xSQM"
    "fvWEDH7FNgx+9ZgMfsVIDH71rAx+xVoMfvXADH7FbAx+9dQMfsV+DH716Ax+xZAMfvX8DH7Fogx+9hAMfsW0DH72JAx+xcYMfvY4"
    "DH7F2Ax+9kwMfsXqDH72YAx+xfwMfvZ0DH7GDgx+9ogMfsYgDH72nAx+xjIMfvawDH7GRAx+9sQMfsZWDH722Ax+xmgMfvbsDH7G"
    "egx+9wAMfsaMDH73FAx+xp4MfvcoDH7GsAx+9zwMfsbCDH73UAx+xtQMfvdkDH7G5gx+93gMfsb4DH73jAx+xwoMfvegDH7HHAx+"
    "97QMfscuDH73yAAC1tkBf37D4Ax+9BxMfsPyDH70MEx+xAQMfvRETH7EFgx+9FhMfsQoDH70bEx+xDoMfvSATH7ETAx+9JRMfsRe"
    "DH70qEx+xHAMfvS8TH7Eggx+9NBMfsSUDH705Ex+xKYMfvT4TH7EuAx+9QxMfsTKDH71IEx+xNwMfvU0TH7E7gx+9UhMfsUADH71"
    "XEx+xRIMfvVwTH7FJAx+9YRMfsU2DH71mEx+xUgMfvWsTH7FWgx+9cBMfsVsDH711Ex+xX4MfvXoTH7FkAx+9fxMfsWiDH72EEx+"
    "xbQMfvYkTH7Fxgx+9jhMfsXYDH72TEx+xeoMfvZgTH7F/Ax+9nRMfsYODH72iEx+xiAMfvacTH7GMgx+9rBMfsZEDH72xEx+xlYM"
    "fvbYTH7GaAx+9uxMfsZ6DH73AEx+xowMfvcUTH7Gngx+9yhMfsawDH73PEx+xsIMfvdQTH7G1Ax+92RMfsbmDH73eEx+xvgMfveM"
    "TH7HCgx+96BMfsccDH73tEx+xy4MfvfIAALYdQAHfspQDH5wQAAC2IUAB37KUAx+cEAAAtiVAAd+yloMfnBAAALYpQAHfspaDH5w"
    "QAAC2MkAB37KpAx+cEAAAtjZAAd+yqQMfnBAAALY6QAHfsquDH5wQAAC2PkAB37Krgx+cEAAAtt1ACd+yvgMfnOcDH7LAgx+c5wM"
    "fssMDH5znAx+yxYMfnOcDH7LIAx+c5wAAtulACd+yvgMfnOcTH7LAgx+c5xMfssMDH5znEx+yxYMfnOcTH7LIAx+c5wAAtvVAFd+"
    "yyoMfnOcDH7LNAx+c5wMfss+DH5znAx+y0gMfnOcDH7LUgx+c5wMfstcDH5znAx+y2YMfnOcDH7LcAx+c5wMfst6DH5znAx+y4QM"
    "fnOcDH7Ljgx+c5wAAtw1AFd+y5gMfnOcDH7Logx+c5wMfsusDH5znAx+y7YMfnOcDH7LwAx+c5wMfsvKDH5znAx+y9QMfnOcDH7L"
    "3gx+c5wMfsvoDH5znAx+y/IMfnOcDH7L/Ax+c5wAAtyVAFd+zAYMfnOcDH7MEAx+c5wMfswaDH5znAx+zCQMfnOcDH7MLgx+c5wM"
    "fsw4DH5znAx+zEIMfnOcDH7MTAx+c5wMfsxWDH5znAx+zGAMfnOcDH7Magx+c5wAAtz1AFd+yyoMfnOcTH7LNAx+c5xMfss+DH5z"
    "nEx+y0gMfnOcTH7LUgx+c5xMfstcDH5znEx+y2YMfnOcTH7LcAx+c5xMfst6DH5znEx+y4QMfnOcTH7Ljgx+c5wAAt1VAFd+y5gM"
    "fnOcTH7Logx+c5xMfsusDH5znEx+y7YMfnOcTH7LwAx+c5xMfsvKDH5znEx+y9QMfnOcTH7L3gx+c5xMfsvoDH5znEx+y/IMfnOc"
    "TH7L/Ax+c5wAAt21AFd+zAYMfnOcTH7MEAx+c5xMfswaDH5znEx+zCQMfnOcTH7MLgx+c5xMfsw4DH5znEx+zEIMfnOcTH7MTAx+"
    "c5xMfsxWDH5znEx+zGAMfnOcTH7Magx+c5wAAt4VAD9+zHQMfnBADH7Mfgx+cEAMfsyIDH5wQAx+zJIMfnBADH7MnAx+cEAMfsym"
    "DH5wQAx+zLAMfnBADH7Mugx+cEAAAt5dAD9+zMQMfnBADH7Mzgx+cEAMfszYDH5wQAx+zOIMfnBADH7M7Ax+cEAMfsz2DH5wQAx+"
    "zQAMfnBADH7NCgx+cEAAAt6lAD9+zRQMfnBADH7NHgx+cEAMfs0oDH5wQAx+zTIMfnBADH7NPAx+cEAMfs1GDH5wQAx+zVAMfnBA"
    "DH7NWgx+cEAAAuOxAH9+0XwMfnOYDH7Rhgx+c5gMftGQDH5zmAx+0ZoMfnOYDH7RpAx+c5gMftGuDH5zmAx+0bgMfnOYDH7Rwgx+"
    "c5gMftHMDH5zmAx+0dYMfnOYDH7R4Ax+c5gMftHqDH5zmAx+0fQMfnOYDH7R/gx+c5gMftIIDH5zmAx+0hIMfnOYAALkOQB/ftNm"
    "DH5zmAx+03AMfnOYDH7Tegx+c5gMftOEDH5zmAx+044MfnOYDH7TmAx+c5gMftOiDH5zmAx+06wMfnOYDH7Ttgx+c5gMftPADH5z"
    "mAx+08oMfnOYDH7T1Ax+c5gMftPeDH5zmAx+0+gMfnOYDH7T8gx+c5gMftP8DH5zmAAC5MEAf37UsAx+c5gMftS6DH5zmAx+1MQM"
    "fnOYDH7Uzgx+c5gMftTYDH5zmAx+1OIMfnOYDH7U7Ax+c5gMftT2DH5zmAx+1QAMfnOYDH7VCgx+c5gMftUUDH5zmAx+1R4MfnOY"
    "DH7VKAx+c5gMftUyDH5zmAx+1TwMfnOYDH7VRgx+c5gAAuVJAD9+0NwMfnOYDH7Q5gx+c5gMftDwDH5zmAx+0PoMfnOYDH7RBAx+"
    "c5gMftEODH5zmAx+0RgMfnOYDH7RIgx+c5gAAuWRAD9+0SwMfnOYDH7RNgx+c5gMftFADH5zmAx+0UoMfnOYDH7RVAx+c5gMftFe"
    "DH5zmAx+0WgMfnOYDH7Rcgx+c5gAAuXZAf9+0hwMfnOYDH7SJgx+c5gMftIwDH5zmAx+0joMfnOYDH7SRAx+c5gMftJODH5zmAx+"
    "0lgMfnOYDH7SYgx+c5gMftJsDH5zmAx+0nYMfnOYDH7SgAx+c5gMftKKDH5zmAx+0pQMfnOYDH7Sngx+c5gMftKoDH5zmAx+0rIM"
    "fnOYDH7SvAx+c5gMftLGDH5zmAx+0tAMfnOYDH7S2gx+c5gMftLkDH5zmAx+0u4MfnOYDH7S+Ax+c5gMftMCDH5zmAx+0wwMfnOY"
    "DH7TFgx+c5gMftMgDH5zmAx+0yoMfnOYDH7TNAx+c5gMftM+DH5zmAx+00gMfnOYDH7TUgx+c5gMftNcDH5zmEx+01IMfnOYTH7T"
    "SAx+c5hMftM+DH5zmEx+0zQMfnOYTH7TKgx+c5hMftMgDH5zmEx+0xYMfnOYTH7TDAx+c5hMftMCDH5zmEx+0vgMfnOYTH7S7gx+"
    "c5hMftLkDH5zmEx+0toMfnOYTH7S0Ax+c5hMftLGDH5zmEx+0rwMfnOYTH7Ssgx+c5hMftKoDH5zmEx+0p4MfnOYTH7SlAx+c5hM"
    "ftKKDH5zmEx+0oAMfnOYTH7Sdgx+c5hMftJsDH5zmEx+0mIMfnOYTH7SWAx+c5hMftJODH5zmEx+0kQMfnOYTH7SOgx+c5hMftIw"
    "DH5zmEx+0iYMfnOYAALn4QEHftQGDH5zmAx+1BAMfnOYDH7UGgx+c5gMftQkDH5zmAx+1C4MfnOYDH7UOAx+c5gMftRCDH5zmAx+"
    "1EwMfnOYDH7UVgx+c5gMftRgDH5zmAx+1GoMfnOYDH7UdAx+c5gMftR+DH5zmAx+1IgMfnOYDH7Ukgx+c5gMftScDH5zmAx+1KYM"
    "fnOYTH7UnAx+c5hMftSSDH5zmEx+1IgMfnOYTH7Ufgx+c5hMftR0DH5zmEx+1GoMfnOYTH7UYAx+c5hMftRWDH5zmEx+1EwMfnOY"
    "TH7UQgx+c5hMftQ4DH5zmEx+1C4MfnOYTH7UJAx+c5hMftQaDH5zmEx+1BAMfnOYTH7UBgx+c5gAAuoxAH9+2uAMfnBADH7a6gx+"
    "cEAMftr0DH5wQAx+2v4MfnBADH7bCAx+cEAMftsSDH5wQAx+2xwMfnBADH7bJgx+cEAMftswDH5wQAx+2zoMfnBADH7bRAx+cEAM"
    "fttODH5wQAx+21gMfnBADH7bYgx+cEAMfttsDH5wQAx+23YMfnBAAALquQB/ftuADH5wQAx+24oMfnBADH7blAx+cEAMftueDH5w"
    "QAx+26gMfnBADH7bsgx+cEAMftu8DH5wQAx+28YMfnBADH7b0Ax+cEAMftvaDH5wQAx+2+QMfnBADH7b7gx+cEAMftv4DH5wQAx+"
    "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"
    "DH8XhAx+cEAMfxeWDH5wQAx/F6gMfnBADH8Xugx+cEAMfxfMDH5wQAx/F94MfnBADH8X8Ax+cEAMfxgCDH5wQAx/GBQMfnBADH8Y"
    "Jgx+cEAMfxg4DH5wQAx/GEIMfnBADH8YTAx+cEAAAyZJAAEFAAMmUwABBQADJl0AAQMAAyZoAAwGYAZhBmIGlAarByMAA0DhAAd+"
    "LYwMfi14AANA/QAHfi2wDH4trAADQTEAf34t3Ax+LcgAAAAADH7ocAx+LawMfuh6DH4trAx+6JgMfi2sDH7orAx+LawMfui2DH4t"
    "rAx+6MAMfi2sDH7oygx+LawAAAAADH7ohAx+LawMfuiODH4trAx+6KIMfi2sTH7orAx+LaxMfui2DH4trEx+6MAMfi2sTH7oygx+"
    "LawAA0ONABN+81QADQAADH4XcAANAAAMfhp8AANEhQATfhqwAAkAAAx+HPAAEQAADH4hMAADRl0AA34toAADRm0AA34tvAADRn0A"
    "A34t8AADRo0AA37j5AADRp0AA37mBAADRq0AA37k9AADRr0AA37wJAADRs0AA37wrAADRt0AA37xNAADRu0AA37xvAADRv0AA37y"
    "RAADRw0AA37yzAADRx0AA3759AADRy0AA376fAADRz0AA377BAADR00AA377jAADR10AA378FAADR20AA378nAADR30AA38PEAAD"
    "R40AA37+FAADR50AA37+nAADR60AA38AJAADR70AA38ArAADR80AA38CMAADR90AA38CuAADR+0AA37qFAADR/0AA37q5AADSA0A"
    "A34t/AADSB0AA34uOAADSC0AA37rtAADSD0AA38GvAADSE0AA38HRAADSF0AA38irAADSG0AA38WlAADSH0AA38YpAADSI0AA38a"
    "tAADSJ0AA38cxAADSK0AA38e1AADSL0AA38hhAADSM0AA38kdAADTB0AB35Blgx+QmwAA1CBAG9+ZWAMfmVwDH5mMAx+ZsAMfmgQ"
    "DH5pcAx+aoAMfmrADH5rAAx+azAMfmtgDH5RpAx+auAMfmugDH6BsAx+UaQMfmxgDH5tIAx+beAMfmogDH5qUAx+aKAMfmWwDH5n"
    "UAx+Z+AMfmXwDH5mcAx+abAAA1elABt+RFAMfkP4AAAAAAx+RFoMfkQcAAAAAAx+RewAA1fNAAN+RaQAA1fdAAN+SLQAA1ftAAN+"
    "SbwAA1f9AAN+RGQAA1gNAAN+RHAAA1jlAD9+RQQMfhRQDH5FDgx+FFAMfkUYDH4UUAx+RSIMfhRQDH5FLAx+FFAMfkU2DH4UUAx+"
    "RUAMfhRQDH5FSgx+FFAAA1ktAD9+RVQMfhRQDH5FXgx+FFAMfkVoDH4UUAx+RXIMfhRQDH5FfAx+FFAMfkWGDH4UUAx+RZAMfhRQ"
    "DH5Fmgx+FFAAA1v1AP9+RjQMfhRQDH5GPgx+FFAMfkZIDH4UUAx+RlIMfhRQDH5GXAx+FFAMfkZmDH4UUAx+RnAMfhRQDH5Gegx+"
    "FFAMfkaEDH4UUAx+Ro4MfhRQDH5GmAx+FFAMfkaiDH4UUAx+RqwMfhRQDH5Gtgx+FFAMfkbADH4UUAx+RsoMfhRQDH5G1Ax+FFAM"
    "fkbeDH4UUAx+RugMfhRQDH5G8gx+FFAMfkb8DH4UUAx+RwYMfhRQDH5HEAx+FFAMfkcaDH4UUAx+RyQMfhRQDH5HLgx+FFAMfkc4"
    "DH4UUAx+R0IMfhRQDH5HTAx+FFAMfkdWDH4UUAx+R2AMfhRQDH5Hagx+FFAAA1z9AP9+R3QMfhRQDH5Hfgx+FFAMfkeIDH4UUAx+"
    "R5IMfhRQDH5HnAx+FFAMfkemDH4UUAx+R7AMfhRQDH5Hugx+FFAMfkfEDH4UUAx+R84MfhRQDH5H2Ax+FFAMfkfiDH4UUAx+R+wM"
    "fhRQDH5H9gx+FFAMfkgADH4UUAx+SAoMfhRQDH5IFAx+FFAMfkgeDH4UUAx+SCgMfhRQDH5IMgx+FFAMfkg8DH4UUAx+SEYMfhRQ"
    "DH5IUAx+FFAMfkhaDH4UUAx+SGQMfhRQDH5Ibgx+FFAMfkh4DH4UUAx+SIIMfhRQDH5IjAx+FFAMfkiWDH4UUAx+SKAMfhRQDH5I"
    "qgx+FFAAA14hAB9+mfAMfjMcDH4XEAx+sRAMfqbADH6kwAx+pMAMfhcIAANfMQADflfGAANgMQADflfGAANiYQATfmRADH5EfAx+"
    "Q+oMfl7gDH57MAADYn0AA35D4AADYyAAaAasBq0GrgavBrAGsQayBrMGtAa1BrYGtwa4BrkGuga7BrwGvQa+Br8GwAbBBsIGwwbE"
    "BsUOrA6tDq4Orw6wDrEOsg6zDrQOtQ62DrcOuw68Dr0Ovg6/DsAOwQ7CBsYGxwbIBskGygbLAANjkAAMBsYGxwbIBskGygbLAANk"
    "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"
    "foDwAAUAAAx+FIAMClSgDH6AsAAD3NEAB352IAx9cAAAA959AAN9cAAAA96JAAZ+gAAMfnYAA96ZAAt+gIAMDVugDH6AsAAD33UA"
    "C36AAAx+diAMfXAAAAPhVQADfXAAAAPhYQAGfoAADH52AAPhcQAffoCADH6A8AAQAAAMfnBADH44pAx+OKYABAAADH5XEAAD4lkA"
    "E31wAAx+gLAMfoBADH594Ax+cKAAA+OtAAd+ecAMfXAAAAPjwQALfoCADH6AsAx+VSQAA+UBAAd+ecAMfXAAAAPlFQAHfoAADH6A"
    "sAAD5p0AB355wAx9cAAAA+axABd+gAAMfoCwDH6AgAx+diAMfoEgDH6A8AAD6IkAH36AAAx+gLAMfXAADH52IAx+gSAMfoDwAAgA"
    "AAx+ggAAA+oRACt+feAMfnCgDH6CAAx+cEAAHAAADH6A8Ax+WzQMfjkQAAQAAAx+diAMfXAAAAPqSQADfoAAAAPr7QAHfnYgDH1w"
    "AAAD7AEAH36AAAx+OQgMfoCwDH6BIAAfAAAMfoDw//gAAAx+gIAAA+zpAAd+diAMfXAAAAPtBQAHfoCwDH6BIAAD9yUBB37ghAx+"
    "2eAMfuCWDH7aRAx+4KgMftqoDH7gugx+2wwMfuDMDH7bcAx+4N4MftvUDH7g8Ax+3DgMfuECDH7cnAx+4RQMft0ADH7hJgx+3WQM"
    "fuE4DH7dyAx+4UoMft4sDH7hXAx+3pAMfuFuDH7e9Ax+4YAMft9YDH7hkgx+37wMfuGkDH7gIEx+4ZIMft+8TH7hgAx+31hMfuFu"
    "DH7e9Ex+4VwMft6QTH7hSgx+3ixMfuE4DH7dyEx+4SYMft1kTH7hFAx+3QBMfuECDH7cnEx+4PAMftw4TH7g3gx+29RMfuDMDH7b"
    "cEx+4LoMftsMTH7gqAx+2qhMfuCWDH7aREx+4IQMftngAAP4NQEHfuKyDH7Z4Ax+4sQMftpEDH7i1gx+2qgMfuLoDH7bDAx+4voM"
    "fttwDH7jDAx+29QMfuMeDH7cOAx+4zAMftycDH7jQgx+3QAMfuNUDH7dZAx+42YMft3IDH7jeAx+3iwMfuOKDH7ekAx+45wMft70"
    "DH7jrgx+31gMfuPADH7fvAx+49IMfuAgTH7jwAx+37xMfuOuDH7fWEx+45wMft70TH7jigx+3pBMfuN4DH7eLEx+42YMft3ITH7j"
    "VAx+3WRMfuNCDH7dAEx+4zAMftycTH7jHgx+3DhMfuMMDH7b1Ex+4voMfttwTH7i6Ax+2wxMfuLWDH7aqEx+4sQMftpETH7isgx+"
    "2eAAA/lFAG9+4bYMfuAgDH7hyAx+4CAMfuHaDH7gIAx+4ewMfuAgDH7h/gx+4CAMfuIQDH7gIAx+4iIMfuAgDH7iNAx+4CAMfuJG"
    "DH7gIAx+4lgMfuAgDH7iagx+4CAMfuJ8DH7gIAx+4o4MfuAgDH7ioAx+4CAAA/1VAMd+5nwMfhRQDH7mhgx+FFAMfuaQDH4UUAx+"
    "5poMfhRQDH7mpAx+FFAMfuauDH4UUAx+5rgMfhRQDH7mwgx+FFAMfubMDH4UUAx+5tYMfhRQDH7m4Ax+FFAMfubqDH4UUAx+5vQM"
    "fhRQDH7m/gx+FFAMfucIDH4UUAx+5xIMfhRQDH7nHAx+FFAMfucmDH4UUAx+5zAMfhRQDH7nOgx+FFAMfudEDH4UUAx+504MfhRQ"
    "DH7nWAx+FFAMfudiDH4UUAx+52wMfhRQAAP+JQDHfud2DH4UUAx+54AMfhRQDH7nigx+FFAMfueUDH4UUAx+554MfhRQDH7nqAx+"
    "FFAMfueyDH4UUAx+57wMfhRQDH7nxgx+FFAMfufQDH4UUAx+59oMfhRQDH7n5Ax+FFAMfufuDH4UUAx+5/gMfhRQDH7oAgx+FFAM"
    "fugMDH4UUAx+6BYMfhRQDH7oIAx+FFAMfugqDH4UUAx+6DQMfhRQDH7oPgx+FFAMfuhIDH4UUAx+6FIMfhRQDH7oXAx+FFAMfuhm"
    "DH4UUAAD/vUA/37o1Ax+FFAMfujeDH4UUAx+6OgMfhRQDH7o8gx+FFAMfuj8DH4UUAx+6QYMfhRQDH7pEAx+FFAMfukaDH4UUAx+"
    "6SQMfhRQDH7pLgx+FFAMfuk4DH4UUAx+6UIMfhRQDH7pTAx+FFAMfulWDH4UUAx+6WAMfhRQDH7pagx+FFAMful0DH4UUAx+6X4M"
    "fhRQDH7piAx+FFAMfumSDH4UUAx+6ZwMfhRQDH7ppgx+FFAMfumwDH4UUAx+6boMfhRQDH7pxAx+FFAMfunODH4UUAx+6dgMfhRQ"
    "DH7p4gx+FFAMfunsDH4UUAx+6fYMfhRQDH7qAAx+FFAMfuoKDH4UUAAEA2UAf37sxAx+81QMfuzWDH7ziAx+7OgMfvO8DH7s+gx+"
    "8/AMfu0MDH70JAx+7R4MfvRYDH7tMAx+9IwMfu1CDH70wAx+7VQMfvT0DH7tZgx+9SgMfu14DH71XAx+7YoMfvWQDH7tnAx+9cQM"
    "fu2uDH71+Ax+7cAMfvYsDH7t0gx+9mAABAPtAH9+7eQMfhdwDH7t9gx+F6QMfu4IDH4X2Ax+7hoMfhgMDH7uLAx+GEAMfu4+DH4Y"
    "dAx+7lAMfhioDH7uYgx+GNwMfu50DH4ZEAx+7oYMfhlEDH7umAx+GXgMfu6qDH4ZrAx+7rwMfhngDH7uzgx+GhQMfu7gDH4aSAx+"
    "7vIMfhp8AAQEdQB/fu8EDH4afAx+7xYMfhp8DH7vKAx+GnwMfu86DH4afAx+70wMfhp8DH7vXgx+GnwMfu9wDH4afAx+74IMfhp8"
    "DH7vlAx+GnwMfu+mDH4afAx+77gMfhp8DH7vygx+GnwMfu/cDH4afAx+7+4Mfhp8DH7wAAx+GnwMfvASDH4afAAEBP0Af37sxAx+"
    "81RMfuzWDH7ziEx+7OgMfvO8TH7s+gx+8/BMfu0MDH70JEx+7R4MfvRYTH7tMAx+9IxMfu1CDH70wEx+7VQMfvT0TH7tZgx+9ShM"
    "fu14DH71XEx+7YoMfvWQTH7tnAx+9cRMfu2uDH71+Ex+7cAMfvYsTH7t0gx+9mAABAWFAH9+7eQMfhdwTH7t9gx+F6RMfu4IDH4X"
    "2Ex+7hoMfhgMTH7uLAx+GEBMfu4+DH4YdEx+7lAMfhioTH7uYgx+GNxMfu50DH4ZEEx+7oYMfhlETH7umAx+GXhMfu6qDH4ZrEx+"
    "7rwMfhngTH7uzgx+GhRMfu7gDH4aSEx+7vIMfhp8AAQGDQB/fu8EDH4afEx+7xYMfhp8TH7vKAx+GnxMfu86DH4afEx+70wMfhp8"
    "TH7vXgx+GnxMfu9wDH4afEx+74IMfhp8TH7vlAx+GnxMfu+mDH4afEx+77gMfhp8TH7vygx+GnxMfu/cDH4afEx+7+4Mfhp8TH7w"
    "AAx+GnxMfvASDH4afAAEDTUAf372lAx+GrAMfvamDH4a1Ax+9rgMfhr4DH72ygx+GxwMfvbcDH4bQAx+9u4MfhtkDH73AAx+G4gM"
    "fvcSDH4brAx+9yQMfhvQDH73Ngx+G/QMfvdIDH4cGAx+91oMfhw8DH73bAx+HGAMfvd+DH4chAx+95AMfhyoDH73ogx+HMwABA29"
    "AH9+97QMfhzwDH73xgx+HTQMfvfYDH4deAx+9+oMfh28DH73/Ax+HgAMfvgODH4eRAx++CAMfh6IDH74Mgx+HswMfvhEDH4fEAx+"
    "+FYMfh9UDH74aAx+H5gMfvh6DH4f3Ax++IwMfiAgDH74ngx+IGQMfviwDH4gqAx++MIMfiDsAAQORQB/fvjUDH4hMAx++OYMfiGU"
    "DH74+Ax+IfgMfvkKDH4iXAx++RwMfiLADH75Lgx+IyQMfvlADH4jiAx++VIMfiPsDH75ZAx+JFAMfvl2DH4ktAx++YgMfiUYDH75"
    "mgx+JXwMfvmsDH4l4Ax++b4MfiZEDH750Ax+JqgMfvniDH4nDAAEDs0Af372lAx+GrBMfvamDH4a1Ex+9rgMfhr4TH72ygx+GxxM"
    "fvbcDH4bQEx+9u4MfhtkTH73AAx+G4hMfvcSDH4brEx+9yQMfhvQTH73Ngx+G/RMfvdIDH4cGEx+91oMfhw8TH73bAx+HGBMfvd+"
    "DH4chEx+95AMfhyoTH73ogx+HMwABA9VAH9+97QMfhzwTH73xgx+HTRMfvfYDH4deEx+9+oMfh28TH73/Ax+HgBMfvgODH4eREx+"
    "+CAMfh6ITH74Mgx+HsxMfvhEDH4fEEx++FYMfh9UTH74aAx+H5hMfvh6DH4f3Ex++IwMfiAgTH74ngx+IGRMfviwDH4gqEx++MIM"
    "fiDsAAQP3QB/fvjUDH4hMEx++OYMfiGUTH74+Ax+IfhMfvkKDH4iXEx++RwMfiLATH75Lgx+IyRMfvlADH4jiEx++VIMfiPsTH75"
    "ZAx+JFBMfvl2DH4ktEx++YgMfiUYTH75mgx+JXxMfvmsDH4l4Ex++b4MfiZETH750Ax+JqhMfvniDH4nDAAEEVUAf379JAx+J3AM"
    "fv0uDH4ncAx+/TgMfidwDH79Qgx+J3AMfv1MDH4ncAx+/VYMfidwDH79YAx+J3AMfv1qDH4ncAx+/XQMfidwDH79fgx+J3AMfv2I"
    "DH4ncAx+/ZIMfidwDH79nAx+J3AMfv2mDH4ncAx+/bAMfidwDH79ugx+J3AABBHdAD9+/cQMfidwDH79zgx+J3AMfv3YDH4ncAx+"
    "/eIMfidwDH797Ax+J3AMfv32DH4ncAx+/gAMfidwDH7+Cgx+J3AABBNlAH9+/uQMfieUDH7+7gx+J7gMfv74DH4n3Ax+/wIMfigA"
    "DH7/DAx+KCQMfv8WDH4oSAx+/yAMfihsDH7/Kgx+KJAMfv80DH4otAx+/z4MfijYDH7/SAx+KPwMfv9SDH4pIAx+/1wMfilEDH7/"
    "Zgx+KWgMfv9wDH4pjAx+/3oMfimwAAQT7QB/fv+EDH4p1Ax+/44MfinUDH7/mAx+KdQMfv+iDH4p1Ax+/6wMfinUDH7/tgx+KdQM"
    "fv/ADH4p1Ax+/8oMfinUDH7/1Ax+KdQMfv/eDH4p1Ax+/+gMfinUDH7/8gx+KdQMfv/8DH4p1Ax/AAYMfinUDH8AEAx+KdQMfwAa"
    "DH4p1AAEFXEAf38BNAx+KfgMfwE+DH4qHAx/AUgMfipADH8BUgx+KmQMfwFcDH4qiAx/AWYMfiqsDH8BcAx+KtAMfwF6DH4q9Ax/"
    "AYQMfisYDH8Bjgx+KzwMfwGYDH4rYAx/AaIMfiuEDH8BrAx+K6gMfwG2DH4rzAx/AcAMfivwDH8Bygx+LBQABBX5AId/AdQMfiwU"
    "DH8B3gx+LBQMfwHoDH4sFAx/AfIMfiwUDH8B/Ax+LBQMfwIGDH4sFAx/AhAMfiwUDH8CGgx+LBQMfwIkDH4sFEx/AhoMfiwUTH8C"
    "EAx+LBRMfwIGDH4sFEx/AfwMfiwUTH8B8gx+LBRMfwHoDH4sFEx/Ad4MfiwUTH8B1Ax+LBQABBn9AH9/A0gMfiw4DH8DWgx+LEwM"
    "fwNsDH4sYAx/A34Mfix0DH8DkAx+LIgMfwOiDH4snAx/A7QMfiywDH8Dxgx+LMQMfwPYDH4s2Ax/A+oMfizsDH8D/Ax+LQAMfwQO"
    "DH4tFAx/BCAMfi0oDH8EMgx+LTwMfwREDH4tUAx/BFYMfi1kAAQahQH/fwRoDH8JTAx/BHoMfwlwDH8EjAx/CZQMfwSeDH8JuAx/"
    "BLAMfwncDH8Ewgx/CgAMfwTUDH8KJAx/BOYMfwpIDH8E+Ax/CmwMfwUKDH8KkAx/BRwMfwq0DH8FLgx/CtgMfwVADH8K/Ax/BVIM"
    "fwsgDH8FZAx/C0QMfwV2DH8LaAx/BYgMfwuMDH8Fmgx/C7AMfwWsDH8L1Ax/Bb4Mfwv4DH8F0Ax/DBwMfwXiDH8MQAx/BfQMfwxk"
    "DH8GBgx/DIgMfwYYDH8MrAx/BioMfwzQDH8GPAx/DPQMfwZODH8NGAx/BmAMfw08DH8Gcgx/DWAMfwaEDH8NhAx/BpYMfw2oDH8G"
    "qAx/DcxMfwaWDH8NqEx/BoQMfw2ETH8Gcgx/DWBMfwZgDH8NPEx/Bk4Mfw0YTH8GPAx/DPRMfwYqDH8M0Ex/BhgMfwysTH8GBgx/"
    "DIhMfwX0DH8MZEx/BeIMfwxATH8F0Ax/DBxMfwW+DH8L+Ex/BawMfwvUTH8Fmgx/C7BMfwWIDH8LjEx/BXYMfwtoTH8FZAx/C0RM"
    "fwVSDH8LIEx/BUAMfwr8TH8FLgx/CthMfwUcDH8KtEx/BQoMfwqQTH8E+Ax/CmxMfwTmDH8KSEx/BNQMfwokTH8Ewgx/CgBMfwSw"
    "DH8J3Ex/BJ4Mfwm4TH8EjAx/CZRMfwR6DH8JcAAEIlEAf38N8Ax+FFAMfw4CDH4UUAx/DhQMfhRQDH8OJgx+FFAMfw44DH4UUAx/"
    "DkoMfhRQDH8OXAx+FFAMfw5uDH4UUAx/DoAMfhRQDH8Okgx+FFAMfw6kDH4UUAx/DrYMfhRQDH8OyAx+FFAMfw7aDH4UUAx/DuwM"
    "fhRQDH8O/gx+FFAABCnVAgd/ECAMfhRQDH8QKgx+FFAMfxA0DH4UUAx/ED4MfhRQDH8QSAx+FFAMfxBSDH4UUAx/EFwMfhRQDH8Q"
    "Zgx+FFAMfxBwDH4UUAx/EHoMfhRQDH8QhAx+FFAMfxCODH4UUAx/EJgMfhRQDH8Qogx+FFAMfxCsDH4UUAx/ELYMfhRQDH8QwAx+"
    "FFAMfxDKDH4UUAx/ENQMfhRQDH8Q3gx+FFAMfxDoDH4UUAx/EPIMfhRQDH8Q/Ax+FFAMfxEGDH4UUAx/ERAMfhRQDH8RGgx+FFAM"
    "fxEkDH4UUAx/ES4MfhRQDH8ROAx+FFAMfxFCDH4UUAx/EUwMfhRQDH8RVgx+FFAMfxFgDH4UUEx/EVYMfhRQTH8RTAx+FFBMfxFC"
    "DH4UUEx/ETgMfhRQTH8RLgx+FFBMfxEkDH4UUEx/ERoMfhRQTH8REAx+FFBMfxEGDH4UUEx/EPwMfhRQTH8Q8gx+FFBMfxDoDH4U"
    "UEx/EN4MfhRQTH8Q1Ax+FFBMfxDKDH4UUEx/EMAMfhRQTH8Qtgx+FFBMfxCsDH4UUEx/EKIMfhRQTH8QmAx+FFBMfxCODH4UUEx/"
    "EIQMfhRQTH8Qegx+FFBMfxBwDH4UUEx/EGYMfhRQTH8QXAx+FFBMfxBSDH4UUEx/EEgMfhRQTH8QPgx+FFBMfxA0DH4UUEx/ECoM"
    "fhRQTH8QIAx+FFAABCvlAgd/EWoMfhRQDH8RdAx+FFAMfxF+DH4UUAx/EYgMfhRQDH8Rkgx+FFAMfxGcDH4UUAx/EaYMfhRQDH8R"
    "sAx+FFAMfxG6DH4UUAx/EcQMfhRQDH8Rzgx+FFAMfxHYDH4UUAx/EeIMfhRQDH8R7Ax+FFAMfxH2DH4UUAx/EgAMfhRQDH8SCgx+"
    "FFAMfxIUDH4UUAx/Eh4MfhRQDH8SKAx+FFAMfxIyDH4UUAx/EjwMfhRQDH8SRgx+FFAMfxJQDH4UUAx/EloMfhRQDH8SZAx+FFAM"
    "fxJuDH4UUAx/EngMfhRQDH8Sggx+FFAMfxKMDH4UUAx/EpYMfhRQDH8SoAx+FFAMfxKqDH4UUEx/EqAMfhRQTH8Slgx+FFBMfxKM"
    "DH4UUEx/EoIMfhRQTH8SeAx+FFBMfxJuDH4UUEx/EmQMfhRQTH8SWgx+FFBMfxJQDH4UUEx/EkYMfhRQTH8SPAx+FFBMfxIyDH4U"
    "UEx/EigMfhRQTH8SHgx+FFBMfxIUDH4UUEx/EgoMfhRQTH8SAAx+FFBMfxH2DH4UUEx/EewMfhRQTH8R4gx+FFBMfxHYDH4UUEx/"
    "Ec4MfhRQTH8RxAx+FFBMfxG6DH4UUEx/EbAMfhRQTH8Rpgx+FFBMfxGcDH4UUEx/EZIMfhRQTH8RiAx+FFBMfxF+DH4UUEx/EXQM"
    "fhRQTH8Ragx+FFAABC31Agd/ErQMfhRQDH8Svgx+FFAMfxLIDH4UUAx/EtIMfhRQDH8S3Ax+FFAMfxLmDH4UUAx/EvAMfhRQDH8S"
    "+gx+FFAMfxMEDH4UUAx/Ew4MfhRQDH8TGAx+FFAMfxMiDH4UUAx/EywMfhRQDH8TNgx+FFAMfxNADH4UUAx/E0oMfhRQDH8TVAx+"
    "FFAMfxNeDH4UUAx/E2gMfhRQDH8Tcgx+FFAMfxN8DH4UUAx/E4YMfhRQDH8TkAx+FFAMfxOaDH4UUAx/E6QMfhRQDH8Trgx+FFAM"
    "fxO4DH4UUAx/E8IMfhRQDH8TzAx+FFAMfxPWDH4UUAx/E+AMfhRQDH8T6gx+FFAMfxP0DH4UUEx/E+oMfhRQTH8T4Ax+FFBMfxPW"
    "DH4UUEx/E8wMfhRQTH8Twgx+FFBMfxO4DH4UUEx/E64MfhRQTH8TpAx+FFBMfxOaDH4UUEx/E5AMfhRQTH8Thgx+FFBMfxN8DH4U"
    "UEx/E3IMfhRQTH8TaAx+FFBMfxNeDH4UUEx/E1QMfhRQTH8TSgx+FFBMfxNADH4UUEx/EzYMfhRQTH8TLAx+FFBMfxMiDH4UUEx/"
    "ExgMfhRQTH8TDgx+FFBMfxMEDH4UUEx/EvoMfhRQTH8S8Ax+FFBMfxLmDH4UUEx/EtwMfhRQTH8S0gx+FFBMfxLIDH4UUEx/Er4M"
    "fhRQTH8StAx+FFAABDAFAgd/E/4MfhRQDH8UCAx+FFAMfxQSDH4UUAx/FBwMfhRQDH8UJgx+FFAMfxQwDH4UUAx/FDoMfhRQDH8U"
    "RAx+FFAMfxRODH4UUAx/FFgMfhRQDH8UYgx+FFAMfxRsDH4UUAx/FHYMfhRQDH8UgAx+FFAMfxSKDH4UUAx/FJQMfhRQDH8Ungx+"
    "FFAMfxSoDH4UUAx/FLIMfhRQDH8UvAx+FFAMfxTGDH4UUAx/FNAMfhRQDH8U2gx+FFAMfxTkDH4UUAx/FO4MfhRQDH8U+Ax+FFAM"
    "fxUCDH4UUAx/FQwMfhRQDH8VFgx+FFAMfxUgDH4UUAx/FSoMfhRQDH8VNAx+FFAMfxU+DH4UUEx/FTQMfhRQTH8VKgx+FFBMfxUg"
    "DH4UUEx/FRYMfhRQTH8VDAx+FFBMfxUCDH4UUEx/FPgMfhRQTH8U7gx+FFBMfxTkDH4UUEx/FNoMfhRQTH8U0Ax+FFBMfxTGDH4U"
    "UEx/FLwMfhRQTH8Usgx+FFBMfxSoDH4UUEx/FJ4MfhRQTH8UlAx+FFBMfxSKDH4UUEx/FIAMfhRQTH8Udgx+FFBMfxRsDH4UUEx/"
    "FGIMfhRQTH8UWAx+FFBMfxRODH4UUEx/FEQMfhRQTH8UOgx+FFBMfxQwDH4UUEx/FCYMfhRQTH8UHAx+FFBMfxQSDH4UUEx/FAgM"
    "fhRQTH8T/gx+FFAABDIVAgd/FUgMfhRQDH8VUgx+FFAMfxVcDH4UUAx/FWYMfhRQDH8VcAx+FFAMfxV6DH4UUAx/FYQMfhRQDH8V"
    "jgx+FFAMfxWYDH4UUAx/FaIMfhRQDH8VrAx+FFAMfxW2DH4UUAx/FcAMfhRQDH8Vygx+FFAMfxXUDH4UUAx/Fd4MfhRQDH8V6Ax+"
    "FFAMfxXyDH4UUAx/FfwMfhRQDH8WBgx+FFAMfxYQDH4UUAx/FhoMfhRQDH8WJAx+FFAMfxYuDH4UUAx/FjgMfhRQDH8WQgx+FFAM"
    "fxZMDH4UUAx/FlYMfhRQDH8WYAx+FFAMfxZqDH4UUAx/FnQMfhRQDH8Wfgx+FFAMfxaIDH4UUEx/Fn4MfhRQTH8WdAx+FFBMfxZq"
    "DH4UUEx/FmAMfhRQTH8WVgx+FFBMfxZMDH4UUEx/FkIMfhRQTH8WOAx+FFBMfxYuDH4UUEx/FiQMfhRQTH8WGgx+FFBMfxYQDH4U"
    "UEx/FgYMfhRQTH8V/Ax+FFBMfxXyDH4UUEx/FegMfhRQTH8V3gx+FFBMfxXUDH4UUEx/FcoMfhRQTH8VwAx+FFBMfxW2DH4UUEx/"
    "FawMfhRQTH8Vogx+FFBMfxWYDH4UUEx/FY4MfhRQTH8VhAx+FFBMfxV6DH4UUEx/FXAMfhRQTH8VZgx+FFBMfxVcDH4UUEx/FVIM"
    "fhRQTH8VSAx+FFAABDTFAH9/IOQMfhRQDH8g7gx+FFAMfyD4DH4UUAx/IQIMfhRQDH8hDAx+FFAMfyEWDH4UUAx/ISAMfhRQDH8h"
    "Kgx+FFAMfyE0DH4UUAx/IT4MfhRQDH8hSAx+FFAMfyFSDH4UUAx/IVwMfhRQDH8hZgx+FFAMfyFwDH4UUAx/IXoMfhRQAAQ17QB/"
    "fyIMDH4UUAx/IhYMfhRQDH8iIAx+FFAMfyIqDH4UUAx/IjQMfhRQDH8iPgx+FFAMfyJIDH4UUAx/IlIMfhRQDH8iXAx+FFAMfyJm"
    "DH4UUAx/InAMfhRQDH8iegx+FFAMfyKEDH4UUAx/Io4MfhRQDH8imAx+FFAMfyKiDH4UUAAEN7UA/38jNAx+FFAMfyM+DH4UUAx/"
    "I0gMfhRQDH8jUgx+FFAMfyNcDH4UUAx/I2YMfhRQDH8jcAx+FFAMfyN6DH4UUAx/I4QMfhRQDH8jjgx+FFAMfyOYDH4UUAx/I6IM"
    "fhRQDH8jrAx+FFAMfyO2DH4UUAx/I8AMfhRQDH8jygx+FFAMfyPUDH4UUAx/I94MfhRQDH8j6Ax+FFAMfyPyDH4UUAx/I/wMfhRQ"
    "DH8kBgx+FFAMfyQQDH4UUAx/JBoMfhRQDH8kJAx+FFAMfyQuDH4UUAx/JDgMfhRQDH8kQgx+FFAMfyRMDH4UUAx/JFYMfhRQDH8k"
    "YAx+FFAMfyRqDH4UUAAEPHEAC34XaAx+F4wMfhdkAARV6QArfn+0AAAABQx+gkgAAAAFDH6E3AAAAAkMfoTcAAAACQx+hNwAAAAJ"
    "DH6E3AAEWM0AA346pAAEWN0AA348DAAEWO0AA349tAAEWP0AA347JAAEWQ0AA36KSAAEWR0AA36K0AAEWS0AA36NeAAEWT0AA346"
    "tAAEWU0AA346xAAEWV0AA35BMAAEWW0AA35EyAAEWX0AA35FUAAEWY0AA35F2AAEWZ0AA35GgAAEWa0AA35fSAAEWb0AA35aKAAE"
    "Wc0AA35auAAEWd0AA35TOAAEWe0AA35UQAAEWf0AA35VSAAEWg0AA35WUAAEWh0AA35PmAAEWi0AA35QoAAEWj0AA35RqAAEWk0A"
    "A35ScAAEWl0AA35hBAAEWm0AA35hlAAEWn0AA35zhAAEWo0AA351jAAEWp0AA353lAAEWq0AA355nAAEWr0AA357pAAEWs0AA359"
    "rAAEWt0AA34/XAAEWu0AA3698AAEX2UAB346bAx+F2gABF91AAd+On4MfheMAARfhQAHfjqQDH4XZAAEX+UAP3461Ax+FFAMfjre"
    "DH4UUAx+OugMfhRQDH468gx+FFAMfjr8DH4UUAx+OwYMfhRQDH47EAx+FFAMfjsaDH4UUAAEYM0Af347bAx+FFAMfjt2DH4UUAx+"
    "O4AMfhRQDH47igx+FFAMfjuUDH4UUAx+O54MfhRQDH47qAx+FFAMfjuyDH4UUAx+O7wMfhRQDH47xgx+FFAMfjvQDH4UUAx+O9oM"
    "fhRQDH475Ax+FFAMfjvuDH4UUAx+O/gMfhRQDH48Agx+FFAABGJ1AH9+PJQMfhRQDH48ngx+FFAMfjyoDH4UUAx+PLIMfhRQDH48"
    "vAx+FFAMfjzGDH4UUAx+PNAMfhRQDH482gx+FFAMfjzkDH4UUAx+PO4MfhRQDH48+Ax+FFAMfj0CDH4UUAx+PQwMfhRQDH49Fgx+"
    "FFAMfj0gDH4UUAx+PSoMfhRQAARkHQB/fj48DH4UUAx+PkYMfhRQDH4+UAx+FFAMfj5aDH4UUAx+PmQMfhRQDH4+bgx+FFAMfj54"
    "DH4UUAx+PoIMfhRQDH4+jAx+FFAMfj6WDH4UUAx+PqAMfhRQDH4+qgx+FFAMfj60DH4UUAx+Pr4MfhRQDH4+yAx+FFAMfj7SDH4U"
    "UAAEZfEBB34/5Ax+F7wMfj/uDH4XvAx+P/gMfhe8DH5AAgx+F7wMfkAMDH4XvAx+QBYMfhe8DH5AIAx+F7wMfkAqDH4XvAx+QDQM"
    "fhe8DH5APgx+F7wMfkBIDH4XvAx+QFIMfhe8DH5AXAx+F7wMfkBmDH4XvAx+QHAMfhe8DH5Aegx+F7wMfkCEDH4XvAx+QI4Mfhe8"
    "DH5AmAx+F7wMfkCiDH4XvAx+QKwMfhe8DH5Atgx+F7wMfkDADH4XvAx+QMoMfhe8DH5A1Ax+F7wMfkDeDH4XvAx+QOgMfhe8DH5A"
    "8gx+F7wMfkD8DH4XvAx+QQYMfhe8DH5BEAx+F7wMfkEaDH4XvAx+QSQMfhe8AARpiQB/fkJADH4qcAx+QlIMfiqEDH5CZAx+KpgM"
    "fkJ2DH4qrAx+QogMfirADH5Cmgx+KtQMfkKsDH4q6Ax+Qr4Mfir8DH5C0Ax+KxAMfkLiDH4rJAx+QvQMfis4DH5DBgx+K0wMfkMY"
    "DH4rYAx+QyoMfit0DH5DPAx+K4gMfkNODH4rnAAEahEAf35CQAx+KnBMfkJSDH4qhEx+QmQMfiqYTH5Cdgx+KqxMfkKIDH4qwEx+"
    "QpoMfirUTH5CrAx+KuhMfkK+DH4q/Ex+QtAMfisQTH5C4gx+KyRMfkL0DH4rOEx+QwYMfitMTH5DGAx+K2BMfkMqDH4rdEx+QzwM"
    "fiuITH5DTgx+K5wABGqZAJ9+Q2AMfiuwDH5Dcgx+K9QMfkOEDH4r+Ax+Q5YMfiwcDH5DqAx+LEAMfkO6DH4sZAx+Q8wMfiyIDH5D"
    "3gx+LKwMfkPwDH4s0Ax+RAIMfiz0DH5EFAx+LRgMfkQmDH4tPAx+RDgMfi1gDH5ESgx+LYQMfkRcDH4tqAx+RG4Mfi3MDH5EgAx+"
    "LfAMfkSSDH4uFAx+RKQMfi44DH5Etgx+LlwABGtBAJ9+Q2AMfiuwTH5Dcgx+K9RMfkOEDH4r+Ex+Q5YMfiwcTH5DqAx+LEBMfkO6"
    "DH4sZEx+Q8wMfiyITH5D3gx+LKxMfkPwDH4s0Ex+RAIMfiz0TH5EFAx+LRhMfkQmDH4tPEx+RDgMfi1gTH5ESgx+LYRMfkRcDH4t"
    "qEx+RG4Mfi3MTH5EgAx+LfBMfkSSDH4uFEx+RKQMfi44TH5Etgx+LlwABHRZAP9+S6gMfh+QDH5Lugx+H7QMfkvMDH4f2Ax+S94M"
    "fh/8DH5L8Ax+ICAMfkwCDH4gRAx+TBQMfiBoDH5MJgx+IIwMfkw4DH4gsAx+TEoMfiDUDH5MXAx+IPgMfkxuDH4hHAx+TIAMfiFA"
    "DH5Mkgx+IWQMfkykDH4hiAx+TLYMfiGsDH5MyAx+IdAMfkzaDH4h9Ax+TOwMfiIYDH5M/gx+IjwMfk0QDH4iYAx+TSIMfiKEDH5N"
    "NAx+IqgMfk1GDH4izAx+TVgMfiLwDH5Nagx+IxQMfk18DH4jOAx+TY4MfiNcDH5NoAx+I4AMfk2yDH4jpAx+TcQMfiPIDH5N1gx+"
    "I+wABHVhAP9+S6gMfh+QTH5Lugx+H7RMfkvMDH4f2Ex+S94Mfh/8TH5L8Ax+ICBMfkwCDH4gREx+TBQMfiBoTH5MJgx+IIxMfkw4"
    "DH4gsEx+TEoMfiDUTH5MXAx+IPhMfkxuDH4hHEx+TIAMfiFATH5Mkgx+IWRMfkykDH4hiEx+TLYMfiGsTH5MyAx+IdBMfkzaDH4h"
    "9Ex+TOwMfiIYTH5M/gx+IjxMfk0QDH4iYEx+TSIMfiKETH5NNAx+IqhMfk1GDH4izEx+TVgMfiLwTH5Nagx+IxRMfk18DH4jOEx+"
    "TY4MfiNcTH5NoAx+I4BMfk2yDH4jpEx+TcQMfiPITH5N1gx+I+wABHZpAL9+TegMfiQQDH5N+gx+JFQMfk4MDH4kmAx+Th4MfiTc"
    "DH5OMAx+JSAMfk5CDH4lZAx+TlQMfiWoDH5OZgx+JewMfk54DH4mMAx+TooMfiZ0DH5OnAx+JrgMfk6uDH4m/Ax+TsAMfidADH5O"
    "0gx+J4QMfk7kDH4nyAx+TvYMfigMDH5PCAx+KFAMfk8aDH4olAx+TywMfijYDH5PPgx+KRwMfk9QDH4pYAx+T2IMfimkDH5PdAx+"
    "KegMfk+GDH4qLAAEdzEAv35N6Ax+JBBMfk36DH4kVEx+TgwMfiSYTH5OHgx+JNxMfk4wDH4lIEx+TkIMfiVkTH5OVAx+JahMfk5m"
    "DH4l7Ex+TngMfiYwTH5Oigx+JnRMfk6cDH4muEx+Tq4Mfib8TH5OwAx+J0BMfk7SDH4nhEx+TuQMfifITH5O9gx+KAxMfk8IDH4o"
    "UEx+TxoMfiiUTH5PLAx+KNhMfk8+DH4pHEx+T1AMfilgTH5PYgx+KaRMfk90DH4p6Ex+T4YMfiosAAR3+QD/fkcoDH5XWAx+RzoM"
    "fldsDH5HTAx+V4AMfkdeDH5XlAx+R3AMfleoDH5Hggx+V7wMfkeUDH5X0Ax+R6YMflfkDH5HuAx+V/gMfkfKDH5YDAx+R9wMflgg"
    "DH5H7gx+WDQMfkgADH5YSAx+SBIMflhcDH5IJAx+WHAMfkg2DH5YhAx+SEgMfliYDH5IWgx+WKwMfkhsDH5YwAx+SH4MfljUDH5I"
    "kAx+WOgMfkiiDH5Y/Ax+SLQMflkQDH5Ixgx+WSQMfkjYDH5ZOAx+SOoMfllMDH5I/Ax+WWAMfkkODH5ZdAx+SSAMflmIDH5JMgx+"
    "WZwMfklEDH5ZsAx+SVYMflnEAAR5AQD/fkcoDH5XWEx+RzoMfldsTH5HTAx+V4BMfkdeDH5XlEx+R3AMfleoTH5Hggx+V7xMfkeU"
    "DH5X0Ex+R6YMflfkTH5HuAx+V/hMfkfKDH5YDEx+R9wMflggTH5H7gx+WDRMfkgADH5YSEx+SBIMflhcTH5IJAx+WHBMfkg2DH5Y"
    "hEx+SEgMfliYTH5IWgx+WKxMfkhsDH5YwEx+SH4MfljUTH5IkAx+WOhMfkiiDH5Y/Ex+SLQMflkQTH5Ixgx+WSRMfkjYDH5ZOEx+"
    "SOoMfllMTH5I/Ax+WWBMfkkODH5ZdEx+SSAMflmITH5JMgx+WZxMfklEDH5ZsEx+SVYMflnEAAR6CQD/fkloDH4ZEAx+SXoMfhlE"
    "DH5JjAx+GXgMfkmeDH4ZrAx+SbAMfhngDH5Jwgx+GhQMfknUDH4aSAx+SeYMfhp8DH5J+Ax+GrAMfkoKDH4a5Ax+ShwMfhsYDH5K"
    "Lgx+G0wMfkpADH4bgAx+SlIMfhu0DH5KZAx+G+gMfkp2DH4cHAx+SogMfhxQDH5Kmgx+HIQMfkqsDH4cuAx+Sr4MfhzsDH5K0Ax+"
    "HSAMfkriDH4dVAx+SvQMfh2IDH5LBgx+HbwMfksYDH4d8Ax+SyoMfh4kDH5LPAx+HlgMfktODH4ejAx+S2AMfh7ADH5Lcgx+HvQM"
    "fkuEDH4fKAx+S5YMfh9cAAR7EQD/fkloDH4ZEEx+SXoMfhlETH5JjAx+GXhMfkmeDH4ZrEx+SbAMfhngTH5Jwgx+GhRMfknUDH4a"
    "SEx+SeYMfhp8TH5J+Ax+GrBMfkoKDH4a5Ex+ShwMfhsYTH5KLgx+G0xMfkpADH4bgEx+SlIMfhu0TH5KZAx+G+hMfkp2DH4cHEx+"
    "SogMfhxQTH5Kmgx+HIRMfkqsDH4cuEx+Sr4MfhzsTH5K0Ax+HSBMfkriDH4dVEx+SvQMfh2ITH5LBgx+HbxMfksYDH4d8Ex+SyoM"
    "fh4kTH5LPAx+HlhMfktODH4ejEx+S2AMfh7ATH5Lcgx+HvRMfkuEDH4fKEx+S5YMfh9cAAR+6QA/flnYDH4UUAx+WeIMfhRQDH5Z"
    "7Ax+FFAMfln2DH4UUAx+WgAMfhRQDH5aCgx+FFAMfloUDH4UUAx+Wh4MfhRQAAR/eQA/flnYDH4UUEx+WeIMfhRQTH5Z7Ax+FFBM"
    "fln2DH4UUEx+WgAMfhRQTH5aCgx+FFBMfloUDH4UUEx+Wh4MfhRQAASECQB/fl6oDH4X0Ax+XrIMfhfkDH5evAx+F/gMfl7GDH4Y"
    "DAx+XtAMfhggDH5e2gx+GDQMfl7kDH4YSAx+Xu4MfhhcDH5e+Ax+GHAMfl8CDH4YhAx+XwwMfhiYDH5fFgx+GKwMfl8gDH4YwAx+"
    "XyoMfhjUDH5fNAx+GOgMfl8+DH4Y/AAEhcUAh35f0Ax+YiQMfl/iDH5iWAx+X/QMfmKMDH5gBgx+YsAMfmAYDH5i9Ax+YCoMfmMo"
    "DH5gPAx+Y1wMfmBODH5jkAx+YGAMfmPEDH5gcgx+Y/gMfmCEDH5kLAx+YJYMfmRgDH5gqAx+ZJQMfmC6DH5kyAx+YMwMfmT8DH5g"
    "3gx+ZTAMfmDwDH5lZAAEhlUAh35f0Ax+YiRMfl/iDH5iWEx+X/QMfmKMTH5gBgx+YsBMfmAYDH5i9Ex+YCoMfmMoTH5gPAx+Y1xM"
    "fmBODH5jkEx+YGAMfmPETH5gcgx+Y/hMfmCEDH5kLEx+YJYMfmRgTH5gqAx+ZJRMfmC6DH5kyEx+YMwMfmT8TH5g3gx+ZTBMfmDw"
    "DH5lZAAEmEUB/35lmAx+f7QMfmWqDH5/yAx+ZbwMfn/cDH5lzgx+f/AMfmXgDH6ABAx+ZfIMfoAYDH5mBAx+gCwMfmYWDH6AQAx+"
    "ZigMfoBUDH5mOgx+gGgMfmZMDH6AfAx+Zl4MfoCQDH5mcAx+gKQMfmaCDH6AuAx+ZpQMfoDMDH5mpgx+gOAMfma4DH6A9Ax+ZsoM"
    "foEIDH5m3Ax+gRwMfmbuDH6BMAx+ZwAMfoFEDH5nEgx+gVgMfmckDH6BbAx+ZzYMfoGADH5nSAx+gZQMfmdaDH6BqAx+Z2wMfoG8"
    "DH5nfgx+gdAMfmeQDH6B5Ax+Z6IMfoH4DH5ntAx+ggwMfmfGDH6CIAx+Z9gMfoI0TH5nxgx+giBMfme0DH6CDEx+Z6IMfoH4TH5n"
    "kAx+geRMfmd+DH6B0Ex+Z2wMfoG8TH5nWgx+gahMfmdIDH6BlEx+ZzYMfoGATH5nJAx+gWxMfmcSDH6BWEx+ZwAMfoFETH5m7gx+"
    "gTBMfmbcDH6BHEx+ZsoMfoEITH5muAx+gPRMfmamDH6A4Ex+ZpQMfoDMTH5mggx+gLhMfmZwDH6ApEx+Zl4MfoCQTH5mTAx+gHxM"
    "fmY6DH6AaEx+ZigMfoBUTH5mFgx+gEBMfmYEDH6ALEx+ZfIMfoAYTH5l4Ax+gARMfmXODH5/8Ex+ZbwMfn/cTH5lqgx+f8gABJpN"
    "Af9+Z+oMfoJIDH5n/Ax+glwMfmgODH6CcAx+aCAMfoKEDH5oMgx+gpgMfmhEDH6CrAx+aFYMfoLADH5oaAx+gtQMfmh6DH6C6Ax+"
    "aIwMfoL8DH5ongx+gxAMfmiwDH6DJAx+aMIMfoM4DH5o1Ax+g0wMfmjmDH6DYAx+aPgMfoN0DH5pCgx+g4gMfmkcDH6DnAx+aS4M"
    "foOwDH5pQAx+g8QMfmlSDH6D2Ax+aWQMfoPsDH5pdgx+hAAMfmmIDH6EFAx+aZoMfoQoDH5prAx+hDwMfmm+DH6EUAx+adAMfoRk"
    "DH5p4gx+hHgMfmn0DH6EjAx+agYMfoSgDH5qGAx+hLQMfmoqDH6EyEx+ahgMfoS0TH5qBgx+hKBMfmn0DH6EjEx+aeIMfoR4TH5p"
    "0Ax+hGRMfmm+DH6EUEx+aawMfoQ8TH5pmgx+hChMfmmIDH6EFEx+aXYMfoQATH5pZAx+g+xMfmlSDH6D2Ex+aUAMfoPETH5pLgx+"
    "g7BMfmkcDH6DnEx+aQoMfoOITH5o+Ax+g3RMfmjmDH6DYEx+aNQMfoNMTH5owgx+gzhMfmiwDH6DJEx+aJ4MfoMQTH5ojAx+gvxM"
    "fmh6DH6C6Ex+aGgMfoLUTH5oVgx+gsBMfmhEDH6CrEx+aDIMfoKYTH5oIAx+goRMfmgODH6CcEx+Z/wMfoJcAAScVQH/fmo8DH6E"
    "3Ax+ak4MfoUADH5qYAx+hSQMfmpyDH6FSAx+aoQMfoVsDH5qlgx+hZAMfmqoDH6FtAx+aroMfoXYDH5qzAx+hfwMfmreDH6GIAx+"
    "avAMfoZEDH5rAgx+hmgMfmsUDH6GjAx+ayYMfoawDH5rOAx+htQMfmtKDH6G+Ax+a1wMfoccDH5rbgx+h0AMfmuADH6HZAx+a5IM"
    "foeIDH5rpAx+h6wMfmu2DH6H0Ax+a8gMfof0DH5r2gx+iBgMfmvsDH6IPAx+a/4MfohgDH5sEAx+iIQMfmwiDH6IqAx+bDQMfojM"
    "DH5sRgx+iPAMfmxYDH6JFAx+bGoMfok4DH5sfAx+iVxMfmxqDH6JOEx+bFgMfokUTH5sRgx+iPBMfmw0DH6IzEx+bCIMfoioTH5s"
    "EAx+iIRMfmv+DH6IYEx+a+wMfog8TH5r2gx+iBhMfmvIDH6H9Ex+a7YMfofQTH5rpAx+h6xMfmuSDH6HiEx+a4AMfodkTH5rbgx+"
    "h0BMfmtcDH6HHEx+a0oMfob4TH5rOAx+htRMfmsmDH6GsEx+axQMfoaMTH5rAgx+hmhMfmrwDH6GREx+at4MfoYgTH5qzAx+hfxM"
    "fmq6DH6F2Ex+aqgMfoW0TH5qlgx+hZBMfmqEDH6FbEx+anIMfoVITH5qYAx+hSRMfmpODH6FAAAEnl0B/35sjgx+hNwMfmygDH6F"
    "AAx+bLIMfoUkDH5sxAx+hUgMfmzWDH6FbAx+bOgMfoWQDH5s+gx+hbQMfm0MDH6F2Ax+bR4MfoX8DH5tMAx+hiAMfm1CDH6GRAx+"
    "bVQMfoZoDH5tZgx+howMfm14DH6GsAx+bYoMfobUDH5tnAx+hvgMfm2uDH6HHAx+bcAMfodADH5t0gx+h2QMfm3kDH6HiAx+bfYM"
    "foesDH5uCAx+h9AMfm4aDH6H9Ax+biwMfogYDH5uPgx+iDwMfm5QDH6IYAx+bmIMfoiEDH5udAx+iKgMfm6GDH6IzAx+bpgMfojw"
    "DH5uqgx+iRQMfm68DH6JOAx+bs4MfolcTH5uvAx+iThMfm6qDH6JFEx+bpgMfojwTH5uhgx+iMxMfm50DH6IqEx+bmIMfoiETH5u"
    "UAx+iGBMfm4+DH6IPEx+biwMfogYTH5uGgx+h/RMfm4IDH6H0Ex+bfYMfoesTH5t5Ax+h4hMfm3SDH6HZEx+bcAMfodATH5trgx+"
    "hxxMfm2cDH6G+Ex+bYoMfobUTH5teAx+hrBMfm1mDH6GjEx+bVQMfoZoTH5tQgx+hkRMfm0wDH6GIEx+bR4MfoX8TH5tDAx+hdhM"
    "fmz6DH6FtEx+bOgMfoWQTH5s1gx+hWxMfmzEDH6FSEx+bLIMfoUkTH5soAx+hQAABKBlAf9+buAMfoTcDH5u8gx+hQAMfm8EDH6F"
    "JAx+bxYMfoVIDH5vKAx+hWwMfm86DH6FkAx+b0wMfoW0DH5vXgx+hdgMfm9wDH6F/Ax+b4IMfoYgDH5vlAx+hkQMfm+mDH6GaAx+"
    "b7gMfoaMDH5vygx+hrAMfm/cDH6G1Ax+b+4Mfob4DH5wAAx+hxwMfnASDH6HQAx+cCQMfodkDH5wNgx+h4gMfnBIDH6HrAx+cFoM"
    "fofQDH5wbAx+h/QMfnB+DH6IGAx+cJAMfog8DH5wogx+iGAMfnC0DH6IhAx+cMYMfoioDH5w2Ax+iMwMfnDqDH6I8Ax+cPwMfokU"
    "DH5xDgx+iTgMfnEgDH6JXEx+cQ4Mfok4TH5w/Ax+iRRMfnDqDH6I8Ex+cNgMfojMTH5wxgx+iKhMfnC0DH6IhEx+cKIMfohgTH5w"
    "kAx+iDxMfnB+DH6IGEx+cGwMfof0TH5wWgx+h9BMfnBIDH6HrEx+cDYMfoeITH5wJAx+h2RMfnASDH6HQEx+cAAMfoccTH5v7gx+"
    "hvhMfm/cDH6G1Ex+b8oMfoawTH5vuAx+hoxMfm+mDH6GaEx+b5QMfoZETH5vggx+hiBMfm9wDH6F/Ex+b14MfoXYTH5vTAx+hbRM"
    "fm86DH6FkEx+bygMfoVsTH5vFgx+hUhMfm8EDH6FJEx+bvIMfoUAAASibQH/fnEyDH6E3Ax+cUQMfoUADH5xVgx+hSQMfnFoDH6F"
    "SAx+cXoMfoVsDH5xjAx+hZAMfnGeDH6FtAx+cbAMfoXYDH5xwgx+hfwMfnHUDH6GIAx+ceYMfoZEDH5x+Ax+hmgMfnIKDH6GjAx+"
    "chwMfoawDH5yLgx+htQMfnJADH6G+Ax+clIMfoccDH5yZAx+h0AMfnJ2DH6HZAx+cogMfoeIDH5ymgx+h6wMfnKsDH6H0Ax+cr4M"
    "fof0DH5y0Ax+iBgMfnLiDH6IPAx+cvQMfohgDH5zBgx+iIQMfnMYDH6IqAx+cyoMfojMDH5zPAx+iPAMfnNODH6JFAx+c2AMfok4"
    "DH5zcgx+iVxMfnNgDH6JOEx+c04MfokUTH5zPAx+iPBMfnMqDH6IzEx+cxgMfoioTH5zBgx+iIRMfnL0DH6IYEx+cuIMfog8TH5y"
    "0Ax+iBhMfnK+DH6H9Ex+cqwMfofQTH5ymgx+h6xMfnKIDH6HiEx+cnYMfodkTH5yZAx+h0BMfnJSDH6HHEx+ckAMfob4TH5yLgx+"
    "htRMfnIcDH6GsEx+cgoMfoaMTH5x+Ax+hmhMfnHmDH6GREx+cdQMfoYgTH5xwgx+hfxMfnGwDH6F2Ex+cZ4MfoW0TH5xjAx+hZBM"
    "fnF6DH6FbEx+cWgMfoVITH5xVgx+hSRMfnFEDH6FAAAErwkAf36JgAx+FFAMfomKDH4UUAx+iZQMfhRQDH6Jngx+FFAMfomoDH4U"
    "UAx+ibIMfhRQDH6JvAx+FFAMfonGDH4UUAx+idAMfhRQDH6J2gx+FFAMfonkDH4UUAx+ie4MfhRQDH6J+Ax+FFAMfooCDH4UUAx+"
    "igwMfhRQDH6KFgx+FFAABK+RAB9+iiAMfhRQDH6KKgx+FFAMfoo0DH4UUAx+ij4MfhRQAASyOQH/for4DH4UUAx+iwIMfhRQDH6L"
    "DAx+FFAMfosWDH4UUAx+iyAMfhRQDH6LKgx+FFAMfos0DH4UUAx+iz4MfhRQDH6LSAx+FFAMfotSDH4UUAx+i1wMfhRQDH6LZgx+"
    "FFAMfotwDH4UUAx+i3oMfhRQDH6LhAx+FFAMfouODH4UUAx+i5gMfhRQDH6Logx+FFAMfousDH4UUAx+i7YMfhRQDH6LwAx+FFAM"
    "fovKDH4UUAx+i9QMfhRQDH6L3gx+FFAMfovoDH4UUAx+i/IMfhRQDH6L/Ax+FFAMfowGDH4UUAx+jBAMfhRQDH6MGgx+FFAMfowk"
    "DH4UUAx+jC4MfhRQDH6MOAx+FFAMfoxCDH4UUAx+jEwMfhRQDH6MVgx+FFAMfoxgDH4UUAx+jGoMfhRQDH6MdAx+FFAMfox+DH4U"
    "UAx+jIgMfhRQDH6Mkgx+FFAMfoycDH4UUAx+jKYMfhRQDH6MsAx+FFAMfoy6DH4UUAx+jMQMfhRQDH6Mzgx+FFAMfozYDH4UUAx+"
    "jOIMfhRQDH6M7Ax+FFAMfoz2DH4UUAx+jQAMfhRQDH6NCgx+FFAMfo0UDH4UUAx+jR4MfhRQDH6NKAx+FFAMfo0yDH4UUAx+jTwM"
    "fhRQDH6NRgx+FFAMfo1QDH4UUAx+jVoMfhRQDH6NZAx+FFAMfo1uDH4UUAAEthUAA3698AAEtiUAA36+eAAEtjUAA36/AAAEtkUA"
    "A36/iAAEtlUAA37AEAAEtmUAA37AmAAEtnUAA37BIAAEtoUAA37BqAAEtpUAA37CMAAEtqUAA37CuAAEtrUAA37DQAAEtsUAA37D"
    "yAAEttUAA37EUAAEtuUAA37E2AAEtvUAA37FYAAEtwUAA37F6AAEtxUAA37GcAAEtyUAA36jqAAEyGkBf36dRgx+pTAMfp1oDH6l"
    "tAx+nYoMfqY4DH6drAx+prwMfp3ODH6nQAx+nfAMfqfEDH6eEgx+qEgMfp40DH6ozAx+nlYMfqlQDH6eeAx+qdQMfp6aDH6qWAx+"
    "nrwMfqrcDH6e3gx+q2AMfp8ADH6r5Ax+nyIMfqxoDH6fRAx+rOwMfp9mDH6tcAx+n4gMfq30DH6fqgx+rngMfp/MDH6u/Ax+n+4M"
    "fq+ADH6gEAx+sAQMfqAyDH6wiAx+oFQMfrEMDH6gdgx+sZAMfqCYDH6yFAx+oLoMfrKYDH6g3Ax+sxwMfqD+DH6zoAx+oSAMfrQk"
    "DH6hQgx+tKgMfqFkDH61LAx+oYYMfrWwDH6hqAx+tjQMfqHKDH62uAx+oewMfrc8DH6iDgx+t8AMfqIwDH64RAx+olIMfrjIDH6i"
    "dAx+uUwMfqKWDH650Ax+orgMfrpUDH6i2gx+utgMfqL8DH67XAx+ox4MfrvgDH6jQAx+vGQMfqNiDH686Ax+o4QMfr1sAATisQB/"
    "fpKEDH6PrAx+kpYMfo+sDH6SqAx+j6wMfpK6DH6PrAx+kswMfo+sDH6S3gx+j6wMfpLwDH6PrAx+kwIMfo+sDH6TFAx+j6xMfpMC"
    "DH6PrEx+kvAMfo+sTH6S3gx+j6xMfpLMDH6PrEx+kroMfo+sTH6SqAx+j6xMfpKWDH6PrAAE4zkAf36TJgx+j8AMfpM4DH6PwAx+"
    "k0oMfo/ADH6TXAx+j8AMfpNuDH6PwAx+k4AMfo/ADH6Tkgx+j8AMfpOkDH6PwAx+k7YMfo/ATH6TpAx+j8BMfpOSDH6PwEx+k4AM"
    "fo/ATH6Tbgx+j8BMfpNcDH6PwEx+k0oMfo/ATH6TOAx+j8AABOPBAH9+k8gMfo/UDH6T2gx+j9QMfpPsDH6P1Ax+k/4Mfo/UDH6U"
    "EAx+j9QMfpQiDH6P1Ax+lDQMfo/UDH6URgx+j9QMfpRYDH6P1Ex+lEYMfo/UTH6UNAx+j9RMfpQiDH6P1Ex+lBAMfo/UTH6T/gx+"
    "j9RMfpPsDH6P1Ex+k9oMfo/UAATkSQB/fpRqDH6P6Ax+lHwMfo/oDH6Ujgx+j+gMfpSgDH6P6Ax+lLIMfo/oDH6UxAx+j+gMfpTW"
    "DH6P6Ax+lOgMfo/oDH6U+gx+j+hMfpToDH6P6Ex+lNYMfo/oTH6UxAx+j+hMfpSyDH6P6Ex+lKAMfo/oTH6Ujgx+j+hMfpR8DH6P"
    "6AAE5NEAf36VDAx+j/wMfpUeDH6P/Ax+lTAMfo/8DH6VQgx+j/wMfpVUDH6P/Ax+lWYMfo/8DH6VeAx+j/wMfpWKDH6P/Ax+lZwM"
    "fo/8TH6Vigx+j/xMfpV4DH6P/Ex+lWYMfo/8TH6VVAx+j/xMfpVCDH6P/Ex+lTAMfo/8TH6VHgx+j/wABOVZAH9+la4MfpAQDH6V"
    "wAx+kBAMfpXSDH6QEAx+leQMfpAQDH6V9gx+kBAMfpYIDH6QEAx+lhoMfpAQDH6WLAx+kBAMfpY+DH6QEEx+liwMfpAQTH6WGgx+"
    "kBBMfpYIDH6QEEx+lfYMfpAQTH6V5Ax+kBBMfpXSDH6QEEx+lcAMfpAQAATl4QB/fpZQDH6QJAx+lmIMfpAkDH6WdAx+kCQMfpaG"
    "DH6QJAx+lpgMfpAkDH6Wqgx+kCQMfpa8DH6QJAx+ls4MfpAkDH6W4Ax+kCRMfpbODH6QJEx+lrwMfpAkTH6Wqgx+kCRMfpaYDH6Q"
    "JEx+loYMfpAkTH6WdAx+kCRMfpZiDH6QJAAE5mkAf36W8gx+kDgMfpcEDH6QOAx+lxYMfpA4DH6XKAx+kDgMfpc6DH6QOAx+l0wM"
    "fpA4DH6XXgx+kDgMfpdwDH6QOAx+l4IMfpA4TH6XcAx+kDhMfpdeDH6QOEx+l0wMfpA4TH6XOgx+kDhMfpcoDH6QOEx+lxYMfpA4"
    "TH6XBAx+kDgABObxAH9+l5QMfpBMDH6Xpgx+kEwMfpe4DH6QTAx+l8oMfpBMDH6X3Ax+kEwMfpfuDH6QTAx+mAAMfpBMDH6YEgx+"
    "kEwMfpgkDH6QTEx+mBIMfpBMTH6YAAx+kExMfpfuDH6QTEx+l9wMfpBMTH6Xygx+kExMfpe4DH6QTEx+l6YMfpBMAATneQB/fpg2"
    "DH6QYAx+mEgMfpBgDH6YWgx+kGAMfphsDH6QYAx+mH4MfpBgDH6YkAx+kGAMfpiiDH6QYAx+mLQMfpBgDH6Yxgx+kGBMfpi0DH6Q"
    "YEx+mKIMfpBgTH6YkAx+kGBMfph+DH6QYEx+mGwMfpBgTH6YWgx+kGBMfphIDH6QYAAE6AEAf36Y2Ax+kHQMfpjqDH6QdAx+mPwM"
    "fpB0DH6ZDgx+kHQMfpkgDH6QdAx+mTIMfpB0DH6ZRAx+kHQMfplWDH6QdAx+mWgMfpB0TH6ZVgx+kHRMfplEDH6QdEx+mTIMfpB0"
    "TH6ZIAx+kHRMfpkODH6QdEx+mPwMfpB0TH6Y6gx+kHQABOiJAH9+mXoMfpCIDH6ZjAx+kIgMfpmeDH6QiAx+mbAMfpCIDH6Zwgx+"
    "kIgMfpnUDH6QiAx+meYMfpCIDH6Z+Ax+kIgMfpoKDH6QiEx+mfgMfpCITH6Z5gx+kIhMfpnUDH6QiEx+mcIMfpCITH6ZsAx+kIhM"
    "fpmeDH6QiEx+mYwMfpCIAATpEQB/fpocDH6QnAx+mi4MfpCcDH6aQAx+kJwMfppSDH6QnAx+mmQMfpCcDH6adgx+kJwMfpqIDH6Q"
    "nAx+mpoMfpCcDH6arAx+kJxMfpqaDH6QnEx+mogMfpCcTH6adgx+kJxMfppkDH6QnEx+mlIMfpCcTH6aQAx+kJxMfpouDH6QnAAE"
    "6ZkAf36avgx+kLAMfprQDH6QsAx+muIMfpCwDH6a9Ax+kLAMfpsGDH6QsAx+mxgMfpCwDH6bKgx+kLAMfps8DH6QsAx+m04MfpCw"
    "TH6bPAx+kLBMfpsqDH6QsEx+mxgMfpCwTH6bBgx+kLBMfpr0DH6QsEx+muIMfpCwTH6a0Ax+kLAABOohAH9+m2AMfpDEDH6bcgx+"
    "kMQMfpuEDH6QxAx+m5YMfpDEDH6bqAx+kMQMfpu6DH6QxAx+m8wMfpDEDH6b3gx+kMQMfpvwDH6QxEx+m94MfpDETH6bzAx+kMRM"
    "fpu6DH6QxEx+m6gMfpDETH6blgx+kMRMfpuEDH6QxEx+m3IMfpDEAATqqQB/fpwCDH6Q2Ax+nBQMfpDYDH6cJgx+kNgMfpw4DH6Q"
    "2Ax+nEoMfpDYDH6cXAx+kNgMfpxuDH6Q2Ax+nIAMfpDYDH6ckgx+kNhMfpyADH6Q2Ex+nG4MfpDYTH6cXAx+kNhMfpxKDH6Q2Ex+"
    "nDgMfpDYTH6cJgx+kNhMfpwUDH6Q2AAE6zEAf36cpAx+kOwMfpy2DH6Q7Ax+nMgMfpDsDH6c2gx+kOwMfpzsDH6Q7Ax+nP4MfpDs"
    "DH6dEAx+kOwMfp0iDH6Q7Ax+nTQMfpDsTH6dIgx+kOxMfp0QDH6Q7Ex+nP4MfpDsTH6c7Ax+kOxMfpzaDH6Q7Ex+nMgMfpDsTH6c"
    "tgx+kOwABO/gAHCMftjAjH7Y0Ix+2ZCMftogjH7bcIx+3NCMft3gjH7eIIx+3mCMft6QjH7ewIx+zPSMft5AjH7jIIx++hCMfsz0"
    "jH7j4Ix+5KCMfuVgjH7dgIx+3bCMftwAjH7ZEIx+2rCMfttAjH7ZUIx+2dCMft0QAATwgQADfwLgAATxQABkBt8G4AbhBuIO3w7g"
    "DuEO4gbMBs0GzgbPBtAG0QbSBtMG1AbVBtYG1wbYBtkG2gbbBtwG3QbeDswOzg7PDtAO0Q7SDtMO1A7VDtYO1w7YDtkO2g7bDtwO"
    "3QcUBxUHFgcXBxgHGQAE8bEEPwvgAAAL4AGQCmFDAQcIGtAEOAyQBQEHCRrQAwALOQwAzADIDH1wAAxLfJxgkigCYYNxRGKTckRg"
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
    "0AJAKwAJAIEzAwAJDH4KMNEHYBQgCIkINACNAmAUr/gACWQD0CpAKwAJAAsACQAJjH7RzIx+0TAABPaIA2oMCIzALkxOcS1LTDws"
    "SklBSj5IQEs9AAAvhi+WTyK9hwAJ4AwvBtAOLwbgdC8GVYtWjOcA0AlAC+QAfwxPJmn2AAto9k8iL0bQA0ALAAm/42T2TyYACwAJ"
    "jH9N0AwNv6AMEC8gL4Yvli+mL7Yvxi/WL+ZPIl34XPloQ2lTamNrc27FL9Zkg2WTZqPQJEALZ7N/BCAIiTfRImESLxZgxUAYYA8v"
    "BmDFQBhgDy8G0B1V8UALZLMvBtAcVfFAC2SzYfYxCEEILxbQF2XTQAtks2H2MBxS8hIO0BRV8UALZLMvBtAQVfFAC2SzYfYxDEEI"
    "LxbQDWXTQAtks2H2MBxS8hIPfwxOEIu9TyZu9m32bPZr9mr2afZo9gAL4AEACQwNQ9AMY/z4DAaSUAwGkfDTSaB1AAnTSaByAAnT"
    "S6BvAAnTSKBsAAnTR6BpAAnTL6BmAAkvRi9WL2Yvdk8i0A9AC+QITyZn9mb2ZfZk9iAIiwEACwAJTyJQ8y8GUPMvBlDzLwYvdmdj"
    "ZlNlQ9AEQAvkCH8QTyYACwAJAAkMDZ/gDA1MkC+GL5Yvpi+2L8Yv1k8iaENpU2pja3Nc923FZsU2rGZvZINlk2ez0BFACwAJTRCL"
    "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"
    "cAAABRXhABccMyhBxk5tDH8HkAQAAAAMfXAADH4UVAAFFnUAD31wAAx/B5AEAAAADH4UHAAFFyEAA31wAAAFF8EAA31wAAAFGhEA"
    "A31wAAAFGnkAA34UUAAFGtkAA34UUAAFHCEAC31wAAx+/9AMfsviAAUcsQADfhRQAAUdLQAPDc7+DH7LIAx9cAAMfsxwAAUdbQAD"
    "fXAAAAUdqQADfXAAAAUd1QADfscIAAUeDQADfscIAAUeXQALfXAADH8HkAwGk3AABR65AAt9cAAMfswCjH77IAAFHxEAB37McAx9"
    "cAAABR9lAAN9cAAABR+lAAN9cAAABR/UAASMfvsgAAUgBQADHDMoAAUgPAAEjH7zEAAFJ6EAf38BwAx+y6wMfwHSDH7LrAx/AeQM"
    "fsusDH8B9gx+y6wMfwIIDH7LrAx/AhoMfsusDH8CLAx+y6wMfwI+DH7LrAx/AlAMfsusDH8CYgx+y6wMfwJ0DH7LrAx/AoYMfsus"
    "DH8CmAx+y6wMfwKqDH7LrAx/ArwMfsusDH8Czgx+y6wABSgwABSMfuYgDH7LwAx+y6aMfuhQjH7ngAAFKE0AA37LoAAFKXAAIIx/"
    "P7AMfjQMDH4XCIx/WlCMf03QjH9L4Ix/S+AMfhcAAAUp9QAOfpFUDH6Pjox+3wCMfuIABSoNAAN+j4QABTHAAAQMfw1QAAUx0AAE"
    "DH8N0AAFMfAABAx/DeAABTIQAJgMfw3oDH4UUAx/DfoMfhRQDH8ODAx+FFAMfw4eDH4UUAx/DjAMfhRQDH8OQgx+FFAMfw5UDH4U"
    "UAx/DmYMfhRQDH8OeAx+FFAMfw6KDH4UUAx/DpwMfhRQDH8Orgx+FFAMfw7ADH4UUAx/DtIMfhRQDH8O5Ax+FFAMfw72DH4UUAx/"
    "DwgMfhRQDH8PEgx+FFAMfw8cDH4UUAAFM8kAAQUABTPTAAEFAAUz3QABAwAFM+gADAZgBmEGYgZ/BpQHJAAFNMAABAbPDs8ABTTQ"
    "ADQG3wbgBuEG4g7fDuAO4Q7iBxQHFQcWBxcHGAcZAAAAAAx+OqQAAYagAAAnEAAAAMgMfjwMAAU1EAAEDH49tAAFNSAABAx+OyQA"
    "BTUwAAQMfopIAAU1QAAEDH6K0AAFNVAABAx+jXgABTVgACQMfjq0AADDUAAAE4gAAABkDH46xAAAw1AAABOIAAAAZAx+QTAABTWQ"
    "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"
    "DH4YkAx+WpAMfhiiDH5akAx+GLQMflqQDH4Yxgx+WpAMfhjYDH5akAx+GOoMflqQDH4Y/Ax+WpAMfhkODH5akAx+GSAMflqQDH4Z"
    "Mgx+WpAMfhlEDH5akAx+GVYMflqQDH4ZaAx+WpAMfhl6DH5akAx+GYwMflqQDH4Zngx+WpAMfhmwDH5akAx+GcIMflqQAAW3lQD/"
    "fht+DH6YNAx+G5AMfpg0DH4bogx+mDQMfhu0DH6YNAx+G8YMfpg0DH4b2Ax+mDQMfhvqDH6YNAx+G/wMfpg0DH4cDgx+mDQMfhwg"
    "DH6YNAx+HDIMfpg0DH4cRAx+mDQMfhxWDH6YNAx+HGgMfpg0DH4cegx+mDQMfhyMDH6YNAx+HJ4Mfpg0TH4cjAx+mDRMfhx6DH6Y"
    "NEx+HGgMfpg0TH4cVgx+mDRMfhxEDH6YNEx+HDIMfpg0TH4cIAx+mDRMfhwODH6YNEx+G/wMfpg0TH4b6gx+mDRMfhvYDH6YNEx+"
    "G8YMfpg0TH4btAx+mDRMfhuiDH6YNEx+G5AMfpg0AAW4nQEHfhywDH6YNAx+HMIMfpg0DH4c1Ax+mDQMfhzmDH6YNAx+HPgMfpg0"
    "DH4dCgx+mDQMfh0cDH6YNAx+HS4Mfpg0DH4dQAx+mDQMfh1SDH6YNAx+HWQMfpg0DH4ddgx+mDQMfh2IDH6YNAx+HZoMfpg0DH4d"
    "rAx+mDQMfh2+DH6YNAx+HdAMfpg0TH4dvgx+mDRMfh2sDH6YNEx+HZoMfpg0TH4diAx+mDRMfh12DH6YNEx+HWQMfpg0TH4dUgx+"
    "mDRMfh1ADH6YNEx+HS4Mfpg0TH4dHAx+mDRMfh0KDH6YNEx+HPgMfpg0TH4c5gx+mDRMfhzUDH6YNEx+HMIMfpg0TH4csAx+mDQA"
    "BbmtAD9+HeIMflqQDH4d9Ax+WpAMfh4GDH5akAx+HhgMflqQDH4eKgx+WpAMfh48DH5akAx+Hk4MflqQDH4eYAx+WpAABbn1AP9+"
    "HnIMflqQDH4ehAx+WpAMfh6WDH5akAx+HqgMflqQDH4eugx+WpAMfh7MDH5akAx+Ht4MflqQDH4e8Ax+WpAMfh8CDH5akAx+HxQM"
    "flqQDH4fJgx+WpAMfh84DH5akAx+H0oMflqQDH4fXAx+WpAMfh9uDH5akAx+H4AMflqQDH4fkgx+WpBMfh+ADH5akEx+H24MflqQ"
    "TH4fXAx+WpBMfh9KDH5akEx+HzgMflqQTH4fJgx+WpBMfh8UDH5akEx+HwIMflqQTH4e8Ax+WpBMfh7eDH5akEx+HswMflqQTH4e"
    "ugx+WpBMfh6oDH5akEx+HpYMflqQTH4ehAx+WpAABbwxAP9+IwwMflqQDH4jHgx+WpAMfiMwDH5akAx+I0IMflqQDH4jVAx+WpAM"
    "fiNmDH5akAx+I3gMflqQDH4jigx+WpAMfiOcDH5akAx+I64MflqQDH4jwAx+WpAMfiPSDH5akAx+I+QMflqQDH4j9gx+WpAMfiQI"
    "DH5akAx+JBoMflqQDH4kLAx+WpBMfiQaDH5akEx+JAgMflqQTH4j9gx+WpBMfiPkDH5akEx+I9IMflqQTH4jwAx+WpBMfiOuDH5a"
    "kEx+I5wMflqQTH4jigx+WpBMfiN4DH5akEx+I2YMflqQTH4jVAx+WpBMfiNCDH5akEx+IzAMflqQTH4jHgx+WpAABb2JAD9+JUgM"
    "fphIDH4lUgx+mEgMfiVcDH6YSAx+JWYMfphIDH4lcAx+mEgMfiV6DH6YSAx+JYQMfphIDH4ljgx+mEgABb7xAH9+JeAMflqQDH4l"
    "8gx+WpAMfiYEDH5akAx+JhYMflqQDH4mKAx+WpAMfiY6DH5akAx+JkwMflqQDH4mXgx+WpAMfiZwDH5akAx+JoIMflqQDH4mlAx+"
    "WpAMfiamDH5akAx+JrgMflqQDH4mygx+WpAMfibcDH5akAx+Ju4MflqQAAW/eQB/fiXgDH5akEx+JfIMflqQTH4mBAx+WpBMfiYW"
    "DH5akEx+JigMflqQTH4mOgx+WpBMfiZMDH5akEx+Jl4MflqQTH4mcAx+WpBMfiaCDH5akEx+JpQMflqQTH4mpgx+WpBMfia4DH5a"
    "kEx+JsoMflqQTH4m3Ax+WpBMfibuDH5akAAFw/EAf34oEAx+mKAMfigiDH6bBAx+KDQMfptIDH4oRgx+m4wMfihYDH6b0Ax+KGoM"
    "fpwUDH4ofAx+nFgMfiiODH6cnAx+KKAMfpzgDH4osgx+nSQMfijEDH6daAx+KNYMfp2sDH4o6Ax+nfAMfij6DH6eJAx+KQwMfp5Y"
    "DH4pHgx+nlgABcR5AH9+KTAMfpigDH4pQgx+mOQMfilUDH6ZKAx+KWYMfplsDH4peAx+mbAMfimKDH6Z9Ax+KZwMfpo4DH4prgx+"
    "mnwMfinADH6awAx+KdIMfpp8DH4p5Ax+mjgMfin2DH6Z9Ax+KggMfpmwDH4qGgx+mWwMfiosDH6ZKAx+Kj4MfpjkAAXFAQB/fipQ"
    "DH5bNAx+KmIMfls0DH4qdAx+WzQMfiqGDH5bNAx+KpgMfls0DH4qqgx+WzQMfiq8DH5bNAx+Ks4Mfls0DH4q4Ax+WzQMfiryDH5b"
    "NAx+KwQMfls0DH4rFgx+WzQMfisoDH5bNAx+KzoMfls0DH4rTAx+WzQMfiteDH5bNAAFxYkAf34oEAx+mKBMfigiDH6bBEx+KDQM"
    "fptITH4oRgx+m4xMfihYDH6b0Ex+KGoMfpwUTH4ofAx+nFhMfiiODH6cnEx+KKAMfpzgTH4osgx+nSRMfijEDH6daEx+KNYMfp2s"
    "TH4o6Ax+nfBMfij6DH6eJEx+KQwMfp5YTH4pHgx+nlgABcYRAH9+KTAMfpigTH4pQgx+mORMfilUDH6ZKEx+KWYMfplsTH4peAx+"
    "mbBMfimKDH6Z9Ex+KZwMfpo4TH4prgx+mnxMfinADH6awEx+KdIMfpp8TH4p5Ax+mjhMfin2DH6Z9Ex+KggMfpmwTH4qGgx+mWxM"
    "fiosDH6ZKEx+Kj4MfpjkAAXGmQB/fipQDH5bNEx+KmIMfls0TH4qdAx+WzRMfiqGDH5bNEx+KpgMfls0TH4qqgx+WzRMfiq8DH5b"
    "NEx+Ks4Mfls0TH4q4Ax+WzRMfiryDH5bNEx+KwQMfls0TH4rFgx+WzRMfisoDH5bNEx+KzoMfls0TH4rTAx+WzRMfiteDH5bNAAF"
    "xyEAP34rcAx+mGwMfiuCDH6YbAx+K5QMfphsDH4rpgx+mGwMfiu4DH6YbAx+K8oMfphsDH4r3Ax+mGwMfivuDH6YbAAFx2kAP34r"
    "cAx+mGxMfiuCDH6YbEx+K5QMfphsTH4rpgx+mGxMfiu4DH6YbEx+K8oMfphsTH4r3Ax+mGxMfivuDH6YbAAFyEEAP34vwAx+mCAM"
    "fi/SDH6YIAx+L+QMfpggDH4v9gx+mCAMfjAIDH6YIAx+MBoMfpggDH4wLAx+mCAMfjA+DH6YIAAFyIkAP34vwAx+mCBMfi/SDH6Y"
    "IEx+L+QMfpggTH4v9gx+mCBMfjAIDH6YIEx+MBoMfpggTH4wLAx+mCBMfjA+DH6YIAAFyWEAP34w4Ax+lkQMfjDyDH6WRAx+MQQM"
    "fpZEDH4xFgx+lkQMfjEoDH6WRAx+MToMfpZEDH4xTAx+lkQMfjFeDH6WRAAFy/0B/34xuAx+lmgMfjHKDH6WaAx+MdwMfpZoDH4x"
    "7gx+lmgMfjIADH6WaAx+MhIMfpZoDH4yJAx+lmgMfjI2DH6WaAx+MkgMfpZoDH4yWgx+lmgMfjJsDH6WaAx+Mn4MfpZoDH4ykAx+"
    "lmgMfjKiDH6WaAx+MrQMfpZoDH4yxgx+lmgMfjLYDH6WaAx+MuoMfpZoDH4y/Ax+lmgMfjMODH6WaAx+MyAMfpZoDH4zMgx+lmgM"
    "fjNEDH6WaAx+M1YMfpZoDH4zaAx+lmgMfjN6DH6WaAx+M4wMfpZoDH4zngx+lmgMfjOwDH6WaAx+M8IMfpZoDH4z1Ax+lmgMfjPm"
    "DH6WaAx+M/gMfpZoTH4z5gx+lmhMfjPUDH6WaEx+M8IMfpZoTH4zsAx+lmhMfjOeDH6WaEx+M4wMfpZoTH4zegx+lmhMfjNoDH6W"
    "aEx+M1YMfpZoTH4zRAx+lmhMfjMyDH6WaEx+MyAMfpZoTH4zDgx+lmhMfjL8DH6WaEx+MuoMfpZoTH4y2Ax+lmhMfjLGDH6WaEx+"
    "MrQMfpZoTH4yogx+lmhMfjKQDH6WaEx+Mn4MfpZoTH4ybAx+lmhMfjJaDH6WaEx+MkgMfpZoTH4yNgx+lmhMfjIkDH6WaEx+MhIM"
    "fpZoTH4yAAx+lmhMfjHuDH6WaEx+MdwMfpZoTH4xygx+lmgABdKFAf9+NhQMfj6kDH42Jgx+PsgMfjY4DH4+7Ax+NkoMfj8QDH42"
    "XAx+PzQMfjZuDH4/WAx+NoAMfj98DH42kgx+P6AMfjakDH4/xAx+NrYMfj/oDH42yAx+QAwMfjbaDH5AMAx+NuwMfkBUDH42/gx+"
    "QHgMfjcQDH5AnAx+NyIMfkDADH43NAx+QOQMfjdGDH5BCAx+N1gMfkEsDH43agx+QVAMfjd8DH5BdAx+N44MfkGYDH43oAx+QbwM"
    "fjeyDH5B4Ax+N8QMfkIEDH431gx+QigMfjfoDH5CTAx+N/oMfkJwDH44DAx+QpQMfjgeDH5CuAx+ODAMfkLcDH44Qgx+QwAMfjhU"
    "DH5DJAx+OGYMfkNIDH44eAx+Q2wMfjiKDH5DkAx+OJwMfkO0DH44rgx+Q9gMfjjADH5D/Ax+ONIMfkQgDH445Ax+REQMfjj2DH5E"
    "aAx+OQgMfkSMDH45Ggx+RLAMfjksDH5E1Ax+OT4MfkT4DH45UAx+RRwMfjliDH5FQAx+OXQMfkVkDH45hgx+RYgMfjmYDH5FrAx+"
    "OaoMfkXQDH45vAx+RfQMfjnODH5GGAx+OeAMfkY8DH458gx+RmAMfjoEDH5GhAx+OhYMfkaoDH46KAx+RswMfjo6DH5G8Ax+OkwM"
    "fkcUDH46Xgx+RzgMfjpwDH5HXAx+OoIMfkeAAAXUjQH/fjYUDH4+pEx+NiYMfj7ITH42OAx+PuxMfjZKDH4/EEx+NlwMfj80TH42"
    "bgx+P1hMfjaADH4/fEx+NpIMfj+gTH42pAx+P8RMfja2DH4/6Ex+NsgMfkAMTH422gx+QDBMfjbsDH5AVEx+Nv4MfkB4TH43EAx+"
    "QJxMfjciDH5AwEx+NzQMfkDkTH43Rgx+QQhMfjdYDH5BLEx+N2oMfkFQTH43fAx+QXRMfjeODH5BmEx+N6AMfkG8TH43sgx+QeBM"
    "fjfEDH5CBEx+N9YMfkIoTH436Ax+QkxMfjf6DH5CcEx+OAwMfkKUTH44Hgx+QrhMfjgwDH5C3Ex+OEIMfkMATH44VAx+QyRMfjhm"
    "DH5DSEx+OHgMfkNsTH44igx+Q5BMfjicDH5DtEx+OK4MfkPYTH44wAx+Q/xMfjjSDH5EIEx+OOQMfkRETH449gx+RGhMfjkIDH5E"
    "jEx+ORoMfkSwTH45LAx+RNRMfjk+DH5E+Ex+OVAMfkUcTH45Ygx+RUBMfjl0DH5FZEx+OYYMfkWITH45mAx+RaxMfjmqDH5F0Ex+"
    "ObwMfkX0TH45zgx+RhhMfjngDH5GPEx+OfIMfkZgTH46BAx+RoRMfjoWDH5GqEx+OigMfkbMTH46Ogx+RvBMfjpMDH5HFEx+Ol4M"
    "fkc4TH46cAx+R1xMfjqCDH5HgAAF3+UAP35HpAx+WpAMfkeuDH5akAx+R7gMflqQDH5Hwgx+WpAMfkfMDH5akAx+R9YMflqQDH5H"
    "4Ax+WpAMfkfqDH5akAAF4C0AP35HpAx+WpBMfkeuDH5akEx+R7gMflqQTH5Hwgx+WpBMfkfMDH5akEx+R9YMflqQTH5H4Ax+WpBM"
    "fkfqDH5akAAF4skB/35IhAx+lnwMfkiWDH6WfAx+SKgMfpZ8DH5Iugx+lnwMfkjMDH6WfAx+SN4MfpZ8DH5I8Ax+lnwMfkkCDH6W"
    "fAx+SRQMfpZ8DH5JJgx+lnwMfkk4DH6WfAx+SUoMfpZ8DH5JXAx+lnwMfkluDH6WfAx+SYAMfpZ8DH5Jkgx+lnwMfkmkDH6WfAx+"
    "SbYMfpZ8DH5JyAx+lnwMfknaDH6WfAx+SewMfpZ8DH5J/gx+lnwMfkoQDH6WfAx+SiIMfpZ8DH5KNAx+lnwMfkpGDH6WfAx+SlgM"
    "fpZ8DH5Kagx+lnwMfkp8DH6WfAx+So4MfpZ8DH5KoAx+lnwMfkqyDH6WfAx+SsQMfpZ8TH5Ksgx+lnxMfkqgDH6WfEx+So4MfpZ8"
    "TH5KfAx+lnxMfkpqDH6WfEx+SlgMfpZ8TH5KRgx+lnxMfko0DH6WfEx+SiIMfpZ8TH5KEAx+lnxMfkn+DH6WfEx+SewMfpZ8TH5J"
    "2gx+lnxMfknIDH6WfEx+SbYMfpZ8TH5JpAx+lnxMfkmSDH6WfEx+SYAMfpZ8TH5Jbgx+lnxMfklcDH6WfEx+SUoMfpZ8TH5JOAx+"
    "lnxMfkkmDH6WfEx+SRQMfpZ8TH5JAgx+lnxMfkjwDH6WfEx+SN4MfpZ8TH5IzAx+lnxMfki6DH6WfEx+SKgMfpZ8TH5Ilgx+lnwA"
    "BeXxAH9+TOAMflqQDH5M8gx+WpAMfk0EDH5akAx+TRYMflqQDH5NKAx+WpAMfk06DH5akAx+TUwMflqQDH5NXgx+WpAMfk1wDH5a"
    "kAx+TYIMflqQDH5NlAx+WpAMfk2mDH5akAx+TbgMflqQDH5Nygx+WpAMfk3cDH5akAx+Te4MflqQAAXmeQB/fkzgDH5akEx+TPIM"
    "flqQTH5NBAx+WpBMfk0WDH5akEx+TSgMflqQTH5NOgx+WpBMfk1MDH5akEx+TV4MflqQTH5NcAx+WpBMfk2CDH5akEx+TZQMflqQ"
    "TH5Npgx+WpBMfk24DH5akEx+TcoMflqQTH5N3Ax+WpBMfk3uDH5akAAF6CEAf35PEAx+WpAMfk8iDH5akAx+TzQMflqQDH5PRgx+"
    "WpAMfk9YDH5akAx+T2oMflqQDH5PfAx+WpAMfk+ODH5akAx+T6AMflqQDH5Psgx+WpAMfk/EDH5akAx+T9YMflqQDH5P6Ax+WpAM"
    "fk/6DH5akAx+UAwMflqQDH5QHgx+WpAABeoRAJ9+ULgMfpaQDH5Qygx+lqQMflDcDH6WuAx+UO4MfpbMDH5RAAx+luAMflESDH6W"
    "9Ax+USQMfpcIDH5RNgx+lxwMflFIDH6XMAx+UVoMfpdEDH5RbAx+l1gMflF+DH6XbAx+UZAMfpeADH5Rogx+l5QMflG0DH6XqAx+"
    "UcYMfpe8DH5R2Ax+l9AMflHqDH6X5Ax+UfwMfpf4DH5SDgx+mAwABeq5AJ9+ULgMfpaQTH5Qygx+lqRMflDcDH6WuEx+UO4MfpbM"
    "TH5RAAx+luBMflESDH6W9Ex+USQMfpcITH5RNgx+lxxMflFIDH6XMEx+UVoMfpdETH5RbAx+l1hMflF+DH6XbEx+UZAMfpeATH5R"
    "ogx+l5RMflG0DH6XqEx+UcYMfpe8TH5R2Ax+l9BMflHqDH6X5Ex+UfwMfpf4TH5SDgx+mAwABe3FAId+U3AMflqQDH5Tggx+WpAM"
    "flOUDH5akAx+U6YMflqQDH5TuAx+WpAMflPKDH5akAx+U9wMflqQDH5T7gx+WpAMflQADH5akAx+VBIMflqQDH5UJAx+WpAMflQ2"
    "DH5akAx+VEgMflqQDH5UWgx+WpAMflRsDH5akAx+VH4MflqQDH5UkAx+WpAABe5VAId+U3AMflqQTH5Tggx+WpBMflOUDH5akEx+"
    "U6YMflqQTH5TuAx+WpBMflPKDH5akEx+U9wMflqQTH5T7gx+WpBMflQADH5akEx+VBIMflqQTH5UJAx+WpBMflQ2DH5akEx+VEgM"
    "flqQTH5UWgx+WpBMflRsDH5akEx+VH4MflqQTH5UkAx+WpAABe7lAP9+VKIMflqQDH5UtAx+WpAMflTGDH5akAx+VNgMflqQDH5U"
    "6gx+WpAMflT8DH5akAx+VQ4MflqQDH5VIAx+WpAMflUyDH5akAx+VUQMflqQDH5VVgx+WpAMflVoDH5akAx+VXoMflqQDH5VjAx+"
    "WpAMflWeDH5akAx+VbAMflqQDH5Vwgx+WpBMflWwDH5akEx+VZ4MflqQTH5VjAx+WpBMflV6DH5akEx+VWgMflqQTH5VVgx+WpBM"
    "flVEDH5akEx+VTIMflqQTH5VIAx+WpBMflUODH5akEx+VPwMflqQTH5U6gx+WpBMflTYDH5akEx+VMYMflqQTH5UtAx+WpAABfEN"
    "AH9+V/wMflqQDH5YBgx+WpAMflgQDH5akAx+WBoMflqQDH5YJAx+WpAMflguDH5akAx+WDgMflqQDH5YQgx+WpAMflhMDH5akAx+"
    "WFYMflqQDH5YYAx+WpAMflhqDH5akAx+WHQMflqQDH5Yfgx+WpAMfliIDH5akAx+WJIMflqQAAXxsQBvf4PwDH+EAAx/hMAMf4VQ"
    "DH+GoAx/iAAMf4kQDH+JUAx/iZAMf4nADH+J8Ix++6QMf4lwDH+ZMIx/CuCMfvukDH+Z8Ax/mrAMf5twDH+IsAx/iOAMf4cwDH+E"
    "QAx/heAMf4ZwDH+EgAx/hQAMf4hAAAXyxQADfmMkAAXy1QADfmUsAAXy5QADfmc0AAXy9QADfmk8AAXzBQADfmtEAAX01QADfxBY"
    "AAX1DQADfxBYAAX7FQH/fl0oDH5tTAx+XToMfm2ADH5dTAx+bbQMfl1eDH5t6Ax+XXAMfm4cDH5dggx+blAMfl2UDH5uhAx+XaYM"
    "fm64DH5duAx+buwMfl3KDH5vIAx+XdwMfm9UDH5d7gx+b4gMfl4ADH5vvAx+XhIMfm/wDH5eJAx+cCQMfl42DH5wWAx+XkgMfnCM"
    "jH5eNgx+cFiMfl4kDH5wJIx+XhIMfm/wjH5eAAx+b7yMfl3uDH5viIx+XdwMfm9UjH5dygx+byCMfl24DH5u7Ix+XaYMfm64jH5d"
    "lAx+boSMfl2CDH5uUIx+XXAMfm4cjH5dXgx+beiMfl1MDH5ttIx+XToMfm2AzH5dKAx+bUzMfl06DH5tgMx+XUwMfm20zH5dXgx+"
    "bejMfl1wDH5uHMx+XYIMfm5QzH5dlAx+boTMfl2mDH5uuMx+XbgMfm7szH5dygx+byDMfl3cDH5vVMx+Xe4Mfm+IzH5eAAx+b7zM"
    "fl4SDH5v8Mx+XiQMfnAkzH5eNgx+cFjMfl5IDH5wjEx+XjYMfnBYTH5eJAx+cCRMfl4SDH5v8Ex+XgAMfm+8TH5d7gx+b4hMfl3c"
    "DH5vVEx+XcoMfm8gTH5duAx+buxMfl2mDH5uuEx+XZQMfm6ETH5dggx+blBMfl1wDH5uHEx+XV4Mfm3oTH5dTAx+bbRMfl06DH5t"
    "gAAF/R0B/35eWgx+bUwMfl5sDH5tgAx+Xn4Mfm20DH5ekAx+begMfl6iDH5uHAx+XrQMfm5QDH5exgx+boQMfl7YDH5uuAx+XuoM"
    "fm7sDH5e/Ax+byAMfl8ODH5vVAx+XyAMfm+IDH5fMgx+b7wMfl9EDH5v8Ax+X1YMfnAkDH5faAx+cFgMfl96DH5wjIx+X2gMfnBY"
    "jH5fVgx+cCSMfl9EDH5v8Ix+XzIMfm+8jH5fIAx+b4iMfl8ODH5vVIx+XvwMfm8gjH5e6gx+buyMfl7YDH5uuIx+XsYMfm6EjH5e"
    "tAx+blCMfl6iDH5uHIx+XpAMfm3ojH5efgx+bbSMfl5sDH5tgMx+XloMfm1MzH5ebAx+bYDMfl5+DH5ttMx+XpAMfm3ozH5eogx+"
    "bhzMfl60DH5uUMx+XsYMfm6EzH5e2Ax+brjMfl7qDH5u7Mx+XvwMfm8gzH5fDgx+b1TMfl8gDH5viMx+XzIMfm+8zH5fRAx+b/DM"
    "fl9WDH5wJMx+X2gMfnBYzH5fegx+cIxMfl9oDH5wWEx+X1YMfnAkTH5fRAx+b/BMfl8yDH5vvEx+XyAMfm+ITH5fDgx+b1RMfl78"
    "DH5vIEx+XuoMfm7sTH5e2Ax+brhMfl7GDH5uhEx+XrQMfm5QTH5eogx+bhxMfl6QDH5t6Ex+Xn4Mfm20TH5ebAx+bYAABf8lAf9+"
    "X4wMfm1MDH5fngx+bYAMfl+wDH5ttAx+X8IMfm3oDH5f1Ax+bhwMfl/mDH5uUAx+X/gMfm6EDH5gCgx+brgMfmAcDH5u7Ax+YC4M"
    "fm8gDH5gQAx+b1QMfmBSDH5viAx+YGQMfm+8DH5gdgx+b/AMfmCIDH5wJAx+YJoMfnBYDH5grAx+cIyMfmCaDH5wWIx+YIgMfnAk"
    "jH5gdgx+b/CMfmBkDH5vvIx+YFIMfm+IjH5gQAx+b1SMfmAuDH5vIIx+YBwMfm7sjH5gCgx+briMfl/4DH5uhIx+X+YMfm5QjH5f"
    "1Ax+bhyMfl/CDH5t6Ix+X7AMfm20jH5fngx+bYDMfl+MDH5tTMx+X54Mfm2AzH5fsAx+bbTMfl/CDH5t6Mx+X9QMfm4czH5f5gx+"
    "blDMfl/4DH5uhMx+YAoMfm64zH5gHAx+buzMfmAuDH5vIMx+YEAMfm9UzH5gUgx+b4jMfmBkDH5vvMx+YHYMfm/wzH5giAx+cCTM"
    "fmCaDH5wWMx+YKwMfnCMTH5gmgx+cFhMfmCIDH5wJEx+YHYMfm/wTH5gZAx+b7xMfmBSDH5viEx+YEAMfm9UTH5gLgx+byBMfmAc"
    "DH5u7Ex+YAoMfm64TH5f+Ax+boRMfl/mDH5uUEx+X9QMfm4cTH5fwgx+behMfl+wDH5ttEx+X54Mfm2AAAYBLQH/fmC+DH5tTAx+"
    "YNAMfm2ADH5g4gx+bbQMfmD0DH5t6Ax+YQYMfm4cDH5hGAx+blAMfmEqDH5uhAx+YTwMfm64DH5hTgx+buwMfmFgDH5vIAx+YXIM"
    "fm9UDH5hhAx+b4gMfmGWDH5vvAx+YagMfm/wDH5hugx+cCQMfmHMDH5wWAx+Yd4MfnCMjH5hzAx+cFiMfmG6DH5wJIx+YagMfm/w"
    "jH5hlgx+b7yMfmGEDH5viIx+YXIMfm9UjH5hYAx+byCMfmFODH5u7Ix+YTwMfm64jH5hKgx+boSMfmEYDH5uUIx+YQYMfm4cjH5g"
    "9Ax+beiMfmDiDH5ttIx+YNAMfm2AzH5gvgx+bUzMfmDQDH5tgMx+YOIMfm20zH5g9Ax+bejMfmEGDH5uHMx+YRgMfm5QzH5hKgx+"
    "boTMfmE8DH5uuMx+YU4Mfm7szH5hYAx+byDMfmFyDH5vVMx+YYQMfm+IzH5hlgx+b7zMfmGoDH5v8Mx+YboMfnAkzH5hzAx+cFjM"
    "fmHeDH5wjEx+YcwMfnBYTH5hugx+cCRMfmGoDH5v8Ex+YZYMfm+8TH5hhAx+b4hMfmFyDH5vVEx+YWAMfm8gTH5hTgx+buxMfmE8"
    "DH5uuEx+YSoMfm6ETH5hGAx+blBMfmEGDH5uHEx+YPQMfm3oTH5g4gx+bbRMfmDQDH5tgAAGAzUB/35h8Ax+bUwMfmICDH5tgAx+"
    "YhQMfm20DH5iJgx+begMfmI4DH5uHAx+YkoMfm5QDH5iXAx+boQMfmJuDH5uuAx+YoAMfm7sDH5ikgx+byAMfmKkDH5vVAx+YrYM"
    "fm+IDH5iyAx+b7wMfmLaDH5v8Ax+YuwMfnAkDH5i/gx+cFgMfmMQDH5wjIx+Yv4MfnBYjH5i7Ax+cCSMfmLaDH5v8Ix+YsgMfm+8"
    "jH5itgx+b4iMfmKkDH5vVIx+YpIMfm8gjH5igAx+buyMfmJuDH5uuIx+YlwMfm6EjH5iSgx+blCMfmI4DH5uHIx+YiYMfm3ojH5i"
    "FAx+bbSMfmICDH5tgMx+YfAMfm1MzH5iAgx+bYDMfmIUDH5ttMx+YiYMfm3ozH5iOAx+bhzMfmJKDH5uUMx+YlwMfm6EzH5ibgx+"
    "brjMfmKADH5u7Mx+YpIMfm8gzH5ipAx+b1TMfmK2DH5viMx+YsgMfm+8zH5i2gx+b/DMfmLsDH5wJMx+Yv4MfnBYzH5jEAx+cIxM"
    "fmL+DH5wWEx+YuwMfnAkTH5i2gx+b/BMfmLIDH5vvEx+YrYMfm+ITH5ipAx+b1RMfmKSDH5vIEx+YoAMfm7sTH5ibgx+brhMfmJc"
    "DH5uhEx+YkoMfm5QTH5iOAx+bhxMfmImDH5t6Ex+YhQMfm20TH5iAgx+bYAABhmlAAN+xTgABhm1AAN+yoAABhnFAAN+z8gABhnV"
    "AAN+0NAABhnlAAN+0dgABhwlAB8Np4SMfv+wDH1wAAx+2RIMfoIIwAABAIx/HrCMfwAYAAYchQADfXAAAAYeRAAcjH8JoAx9cACM"
    "fyGADH6CjIx/G0CMfyKgDH5c8AAGHmkAEn5cwIx/ItAMfoKEjH8IbIx/CwAGIHwAGIx/IYCMfv+wDH7ZEuCwAACMfx6wjH8AGAAG"
    "IKEAK31wACAAAACMfxtwjH8ARP9///+MfxtAjH8ioIx/ItAMflzwDH5cwIx/CJgABiF0ACCMfxtADH1wAIx/ItCMfwh8DH5c8AAg"
    "AAAMflzAjH8KQAAGIn0AT37EqIx/FfAAAIAFjH8dMAx+xTgMfoFYDH7FgAx/nkCMfx2QAACAAQx+yoAMfoFsDH7OiAAAgAIMfs/I"
    "DH6BgAx+0NAMfn7YDH7R2Ax+gBgABiQ5ADd++UCMfxXwDH7b9Ix/GcAMfubADH737Ax+79KMfxfwDH+foAx+9jQMfqvgDH75YAx+"
    "XPAMflzAAAYmBQAffXAAjH8hgAx+XPAMflzA/2AAAIx/CzAAuAAADFPt4AAGJiwAB4x/G3CMfxsABicAACyMfxtAjH8hgAx/naAM"
    "fXAAIAAAAIx/G3CMfwBEDH5bUAx+1ugABAAAjH8HNAAGKDkAJw2nhIx+/7AMftkSDH1wAMCwAQSMfx6wjH8AGAx+XPAMflzAjH8A"
    "RAAGKIkAB31wAIx/A5oABijZAAt9cAAMfoMijH8i0AAGNn0BN36YoAx+mwQMfptIDH6bjAx+m9AMfpwUDH6cWAx+nJwMfpzgDH6d"
    "JAx+nWgMfp2sDH6d8Ax+niQMfp5YDH6eWAx+mKAMfpjkDH6ZKAx+mWwMfpmwDH6Z9Ax+mjgMfpp8DH6awAx+mnwMfpo4DH6Z9Ax+"
    "mbAMfplsDH6ZKAx+mOQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQM"
    "fls0DH4a3Ax+mDQMfhruDH6YNAx+GwAMfpg0DH4bEgx+mDQMfhskDH6YNAx+GzYMfpg0DH4bSAx+mDQMfhtaDH6YNAx+G2wMfpg0"
    "DH4bWgx+mDQMfhtIDH6YNAx+GzYMfpg0DH4bJAx+mDQMfhsSDH6YNAx+GwAMfpg0AAY7qQADfhZsAAY7uQADfha0AAY7yQADfhcE"
    "AAY72QADfp9MAAY76QADfh+kAAY7+QADfiCsAAY8CQADfiG8AAY8GQADfiIEAAY8KQADfiRAAAY8OQADfhnUAAY8SQADfkf0AAY8"
    "WQADfkg8AAY8aQADficAAAY8eQADfieIAAY8iQADfiWYAAY8mQADfiyIAAY8qQADfiwAAAY8uQADfi0QAAY8yQADfi8wAAY82QAD"
    "fi4gAAY86QADfi2YAAY8+QADfi6oAAY9CQADfi94AAY9GQADfjBQAAY9KQADfjCYAAY9OQADfjFwAAY9SQADfjQMAAY9WQADfkrY"
    "AAY9aQADfjqUAAY9eQADfjycAAY9iQADfk4AAAY9mQADfk6IAAY9qQADflIgAAY9uQADflLIAAY9yQADflAwAAY92QADflXUAAY9"
    "6QADflZkAAY9+QADflb0AAY+CQADflkcAAZdKQA/fsSoDH6BWAx+xLoMfoFYDH7EzAx+gVgMfsTeDH6BWAx+xPAMfoFYDH7FAgx+"
    "gVgMfsUUDH6BWAx+xSYMfoFYAAZicQP/fsWADH6BbAx+xYoMfoFsDH7FlAx+gWwMfsWeDH6BbAx+xagMfoFsDH7Fsgx+gWwMfsW8"
    "DH6BbAx+xcYMfoFsDH7F0Ax+gWwMfsXaDH6BbAx+xeQMfoFsDH7F7gx+gWwMfsX4DH6BbAx+xgIMfoFsDH7GDAx+gWwMfsYWDH6B"
    "bAx+xiAMfoFsDH7GKgx+gWwMfsY0DH6BbAx+xj4MfoFsDH7GSAx+gWwMfsZSDH6BbAx+xlwMfoFsDH7GZgx+gWwMfsZwDH6BbAx+"
    "xnoMfoFsDH7GhAx+gWwMfsaODH6BbAx+xpgMfoFsDH7Gogx+gWwMfsasDH6BbAx+xrYMfoFsDH7GwAx+gWwMfsbKDH6BbAx+xtQM"
    "foFsDH7G3gx+gWwMfsboDH6BbAx+xvIMfoFsDH7G/Ax+gWwMfscGDH6BbAx+xxAMfoFsDH7HGgx+gWwMfsckDH6BbAx+xy4MfoFs"
    "DH7HOAx+gWwMfsdCDH6BbAx+x0wMfoFsDH7HVgx+gWwMfsdgDH6BbAx+x2oMfoFsDH7HdAx+gWwMfsd+DH6BbAx+x4gMfoFsDH7H"
    "kgx+gWwMfsecDH6BbAx+x6YMfoFsDH7HsAx+gWwMfse6DH6BbAx+x8QMfoFsDH7Hzgx+gWwMfsfYDH6BbAx+x+IMfoFsDH7H7Ax+"
    "gWwMfsf2DH6BbAx+yAAMfoFsDH7ICgx+gWwMfsgUDH6BbAx+yB4MfoFsDH7IKAx+gWwMfsgyDH6BbAx+yDwMfoFsDH7IRgx+gWwM"
    "fshQDH6BbAx+yFoMfoFsDH7IZAx+gWwMfshuDH6BbAx+yHgMfoFsDH7Iggx+gWwMfsiMDH6BbAx+yJYMfoFsDH7IoAx+gWwMfsiq"
    "DH6BbAx+yLQMfoFsDH7Ivgx+gWwMfsjIDH6BbAx+yNIMfoFsDH7I3Ax+gWwMfsjmDH6BbAx+yPAMfoFsDH7I+gx+gWwMfskEDH6B"
    "bAx+yQ4MfoFsDH7JGAx+gWwMfskiDH6BbAx+ySwMfoFsDH7JNgx+gWwMfslADH6BbAx+yUoMfoFsDH7JVAx+gWwMfsleDH6BbAx+"
    "yWgMfoFsDH7Jcgx+gWwMfsl8DH6BbAx+yYYMfoFsDH7JkAx+gWwMfsmaDH6BbAx+yaQMfoFsDH7Jrgx+gWwMfsm4DH6BbAx+ycIM"
    "foFsDH7JzAx+gWwMfsnWDH6BbAx+yeAMfoFsDH7J6gx+gWwMfsn0DH6BbAx+yf4MfoFsDH7KCAx+gWwMfsoSDH6BbAx+yhwMfoFs"
    "DH7KJgx+gWwMfsowDH6BbAx+yjoMfoFsDH7KRAx+gWwMfspODH6BbAx+ylgMfoFsDH7KYgx+gWwMfspsDH6BbAx+ynYMfoFsAAZn"
    "uQD/fs6IDH6BgAx+zpIMfoGADH7OnAx+gYAMfs6mDH6BgAx+zrAMfoGADH7Ougx+gYAMfs7EDH6BgAx+zs4MfoGADH7O2Ax+gYAM"
    "fs7iDH6BgAx+zuwMfoGADH7O9gx+gYAMfs8ADH6BgAx+zwoMfoGADH7PFAx+gYAMfs8eDH6BgAx+zygMfoGADH7PMgx+gYAMfs88"
    "DH6BgAx+z0YMfoGADH7PUAx+gYAMfs9aDH6BgAx+z2QMfoGADH7Pbgx+gYAMfs94DH6BgAx+z4IMfoGADH7PjAx+gYAMfs+WDH6B"
    "gAx+z6AMfoGADH7Pqgx+gYAMfs+0DH6BgAx+z74MfoGAAAZowQD/fn7YDH5akAx+fuIMflqQDH5+7Ax+WpAMfn72DH5akAx+fwAM"
    "flqQDH5/Cgx+WpAMfn8UDH5akAx+fx4MflqQDH5/KAx+WpAMfn8yDH5akAx+fzwMflqQDH5/Rgx+WpAMfn9QDH5akAx+f1oMflqQ"
    "DH5/ZAx+WpAMfn9uDH5akAx+f3gMflqQDH5/ggx+WpAMfn+MDH5akAx+f5YMflqQDH5/oAx+WpAMfn+qDH5akAx+f7QMflqQDH5/"
    "vgx+WpAMfn/IDH5akAx+f9IMflqQDH5/3Ax+WpAMfn/mDH5akAx+f/AMflqQDH5/+gx+WpAMfoAEDH5akAx+gA4MflqQAAZpyQD/"
    "foAYDH5akAx+gCIMflqQDH6ALAx+WpAMfoA2DH5akAx+gEAMflqQDH6ASgx+WpAMfoBUDH5akAx+gF4MflqQDH6AaAx+WpAMfoBy"
    "DH5akAx+gHwMflqQDH6Ahgx+WpAMfoCQDH5akAx+gJoMflqQDH6ApAx+WpAMfoCuDH5akAx+gLgMflqQDH6Awgx+WpAMfoDMDH5a"
    "kAx+gNYMflqQDH6A4Ax+WpAMfoDqDH5akAx+gPQMflqQDH6A/gx+WpAMfoEIDH5akAx+gRIMflqQDH6BHAx+WpAMfoEmDH5akAx+"
    "gTAMflqQDH6BOgx+WpAMfoFEDH5akAx+gU4MflqQAAZy7QAXfXAADH8qEAQAAAAMflpcAAgAAAwGk3AABnPNAAd9cAAMBpNwAAZ+"
    "sQB/ftv0DH737Ax+3AYMfvfsDH7cGAx+9+wMftwqDH737Ax+3DwMfvfsDH7cTgx+9+wMftxgDH737Ax+3HIMfvfsDH7chAx+9+xM"
    "ftxyDH737Ex+3GAMfvfsTH7cTgx+9+xMftw8DH737Ex+3CoMfvfsTH7cGAx+9+xMftwGDH737AAGfzkAf37clgx++AAMftyoDH74"
    "AAx+3LoMfvgADH7czAx++AAMftzeDH74AAx+3PAMfvgADH7dAgx++AAMft0UDH74AAx+3SYMfvgATH7dFAx++ABMft0CDH74AEx+"
    "3PAMfvgATH7c3gx++ABMftzMDH74AEx+3LoMfvgATH7cqAx++AAABn/BAH9+3TgMfvgUDH7dSgx++BQMft1cDH74FAx+3W4MfvgU"
    "DH7dgAx++BQMft2SDH74FAx+3aQMfvgUDH7dtgx++BQMft3IDH74FEx+3bYMfvgUTH7dpAx++BRMft2SDH74FEx+3YAMfvgUTH7d"
    "bgx++BRMft1cDH74FEx+3UoMfvgUAAaASQB/ft3aDH74KAx+3ewMfvgoDH7d/gx++CgMft4QDH74KAx+3iIMfvgoDH7eNAx++CgM"
    "ft5GDH74KAx+3lgMfvgoDH7eagx++ChMft5YDH74KEx+3kYMfvgoTH7eNAx++ChMft4iDH74KEx+3hAMfvgoTH7d/gx++ChMft3s"
    "DH74KAAGgNEAf37efAx++DwMft6ODH74PAx+3qAMfvg8DH7esgx++DwMft7EDH74PAx+3tYMfvg8DH7e6Ax++DwMft76DH74PAx+"
    "3wwMfvg8TH7e+gx++DxMft7oDH74PEx+3tYMfvg8TH7exAx++DxMft6yDH74PEx+3qAMfvg8TH7ejgx++DwABoFZAH9+3x4MfvhQ"
    "DH7fMAx++FAMft9CDH74UAx+31QMfvhQDH7fZgx++FAMft94DH74UAx+34oMfvhQDH7fnAx++FAMft+uDH74UEx+35wMfvhQTH7f"
    "igx++FBMft94DH74UEx+32YMfvhQTH7fVAx++FBMft9CDH74UEx+3zAMfvhQAAaB4QB/ft/ADH74ZAx+39IMfvhkDH7f5Ax++GQM"
    "ft/2DH74ZAx+4AgMfvhkDH7gGgx++GQMfuAsDH74ZAx+4D4MfvhkDH7gUAx++GRMfuA+DH74ZEx+4CwMfvhkTH7gGgx++GRMfuAI"
    "DH74ZEx+3/YMfvhkTH7f5Ax++GRMft/SDH74ZAAGgmkAf37gYgx++HgMfuB0DH74eAx+4IYMfvh4DH7gmAx++HgMfuCqDH74eAx+"
    "4LwMfvh4DH7gzgx++HgMfuDgDH74eAx+4PIMfvh4TH7g4Ax++HhMfuDODH74eEx+4LwMfvh4TH7gqgx++HhMfuCYDH74eEx+4IYM"
    "fvh4TH7gdAx++HgABoLxAH9+4QQMfviMDH7hFgx++IwMfuEoDH74jAx+4ToMfviMDH7hTAx++IwMfuFeDH74jAx+4XAMfviMDH7h"
    "ggx++IwMfuGUDH74jEx+4YIMfviMTH7hcAx++IxMfuFeDH74jEx+4UwMfviMTH7hOgx++IxMfuEoDH74jEx+4RYMfviMAAaDeQB/"
    "fuGmDH74oAx+4bgMfvigDH7hygx++KAMfuHcDH74oAx+4e4MfvigDH7iAAx++KAMfuISDH74oAx+4iQMfvigDH7iNgx++KBMfuIk"
    "DH74oEx+4hIMfvigTH7iAAx++KBMfuHuDH74oEx+4dwMfvigTH7hygx++KBMfuG4DH74oAAGhAEAf37iSAx++LQMfuJaDH74tAx+"
    "4mwMfvi0DH7ifgx++LQMfuKQDH74tAx+4qIMfvi0DH7itAx++LQMfuLGDH74tAx+4tgMfvi0TH7ixgx++LRMfuK0DH74tEx+4qIM"
    "fvi0TH7ikAx++LRMfuJ+DH74tEx+4mwMfvi0TH7iWgx++LQABoSJAH9+4uoMfvjIDH7i/Ax++MgMfuMODH74yAx+4yAMfvjIDH7j"
    "Mgx++MgMfuNEDH74yAx+41YMfvjIDH7jaAx++MgMfuN6DH74yEx+42gMfvjITH7jVgx++MhMfuNEDH74yEx+4zIMfvjITH7jIAx+"
    "+MhMfuMODH74yEx+4vwMfvjIAAaFEQB/fuOMDH743Ax+454MfvjcDH7jsAx++NwMfuPCDH743Ax+49QMfvjcDH7j5gx++NwMfuP4"
    "DH743Ax+5AoMfvjcDH7kHAx++NxMfuQKDH743Ex+4/gMfvjcTH7j5gx++NxMfuPUDH743Ex+48IMfvjcTH7jsAx++NxMfuOeDH74"
    "3AAGhZkAf37kLgx++PAMfuRADH748Ax+5FIMfvjwDH7kZAx++PAMfuR2DH748Ax+5IgMfvjwDH7kmgx++PAMfuSsDH748Ax+5L4M"
    "fvjwTH7krAx++PBMfuSaDH748Ex+5IgMfvjwTH7kdgx++PBMfuRkDH748Ex+5FIMfvjwTH7kQAx++PAABoYhAH9+5NAMfvkEDH7k"
    "4gx++QQMfuT0DH75BAx+5QYMfvkEDH7lGAx++QQMfuUqDH75BAx+5TwMfvkEDH7lTgx++QQMfuVgDH75BEx+5U4MfvkETH7lPAx+"
    "+QRMfuUqDH75BEx+5RgMfvkETH7lBgx++QRMfuT0DH75BEx+5OIMfvkEAAaGqQB/fuVyDH75GAx+5YQMfvkYDH7llgx++RgMfuWo"
    "DH75GAx+5boMfvkYDH7lzAx++RgMfuXeDH75GAx+5fAMfvkYDH7mAgx++RhMfuXwDH75GEx+5d4MfvkYTH7lzAx++RhMfuW6DH75"
    "GEx+5agMfvkYTH7llgx++RhMfuWEDH75GAAGhzEAf37mFAx++SwMfuYmDH75LAx+5jgMfvksDH7mSgx++SwMfuZcDH75LAx+5m4M"
    "fvksDH7mgAx++SwMfuaSDH75LAx+5qQMfvksTH7mkgx++SxMfuaADH75LEx+5m4MfvksTH7mXAx++SxMfuZKDH75LEx+5jgMfvks"
    "TH7mJgx++SwABo4lAX9+79IMfqvgDH7v9Ax+rGQMfvAWDH6s6Ax+8DgMfq1sDH7wWgx+rfAMfvB8DH6udAx+8J4Mfq74DH7wwAx+"
    "r3wMfvDiDH6wAAx+8QQMfrCEDH7xJgx+sQgMfvFIDH6xjAx+8WoMfrIQDH7xjAx+spQMfvGuDH6zGAx+8dAMfrOcDH7x8gx+tCAM"
    "fvIUDH60pAx+8jYMfrUoDH7yWAx+tawMfvJ6DH62MAx+8pwMfra0DH7yvgx+tzgMfvLgDH63vAx+8wIMfrhADH7zJAx+uMQMfvNG"
    "DH65SAx+82gMfrnMDH7zigx+ulAMfvOsDH661Ax+884MfrtYDH7z8Ax+u9wMfvQSDH68YAx+9DQMfrzkDH70Vgx+vWgMfvR4DH69"
    "7Ax+9JoMfr5wDH70vAx+vvQMfvTeDH6/eAx+9QAMfr/8DH71Igx+wIAMfvVEDH7BBAx+9WYMfsGIDH71iAx+wgwMfvWqDH7CkAx+"
    "9cwMfsMUDH717gx+w5gMfvYQDH7EHAAGkYUAA37mwAAGkZUAA37nSAAGkaUAA37n0AAGkbUAA37oWAAGkcUAA37o4AAGkdUAA37p"
    "aAAGkeUAA37p8AAGkfUAA37qeAAGkgUAA37rAAAGkhUAA37riAAGkiUAA37sEAAGkjUAA37smAAGkkUAA37tIAAGklUAA37tqAAG"
    "kmUAA37uMAAGknUAA37uuAAGkoUAA37vQAAGkpUAA372NAAGksAAwgbjBuQG5QbmBucG6AbpBuoG6wbsBu0G7gbvBvAG8QbyBvMG"
    "9Ab1BvYG9wb4BvkG+gb7BvwG/Qb+Bv8HAAcBBwIG4gcDBwgHBAcFBwYHBwcJBwoHCwcQBwwHDQcOBw8HEQcSBxMG3wbgBuEHFAcV"
    "BxYHFwcYBxkO4w7kDuUO5g7nDugO6Q7qDusO7A7tDu4O7w7wDvEO8g7zDvQO9Q72DvcO+A75DvoO+w78Dv0O/g7/DwAPAQ8CDwcP"
    "Dw7fDuAO4Q7iAAaTkQUvC+AAAAvgAZAKYUMBBwga0AQ4DJAFAQcJGtADAAs5DADMAMgMfXAADEt8nGCSKAJhg3FEYpNyRGAhIQHR"
    "DzGskBoCnGMQISAyOJAWA4wzLAg00QvSC+MCYBIiAlAXEgZQGBIHkAYxDJAFQxCP9DIMAAsACQJMArgAqACwDH4JAAxRCygMfyoQ"
    "UIAZAFCCGQNQgxkEUIgZB1CHGQhQixkLUIwZDFCNGQ1QjhkOUI8ZD1CKGQlQgYgEiwZQgnAnGQNQiiAIiQAZCVCBiBmLBlCCcCwZ"
    "A1CKIAiJABkJUIGIGosGUIJwMRkDUIogCIkAGQlQgYgriwZQgnA2GQNQiiAIiQAZCWGDcUBik3JAYBIiAoUScgQiAZASAYxx1mEe"
    "QRGJAdEKYRCQCwkUkAoBjZAJCRWQCAGMkAcJFAALAAkAxADAAJoAkgCwAKgACQxRXBgACwAJ0TagAQAJ0TYvhi+WL6ZPImpDLxa/"
    "TgAJv14ACb/uAAnQLUALAAm1ZQAJYfZQgYgEiwjQIDEAiQLRIKAnAAnRHqAkAAlQgYgZiwjQGjEAiQLRHKAbAAnRGqAYAAlQgYga"
    "iwjQFDEAiQLRGKAPAAnRFqAMAAlQgYgriwjQDjEAiQLRFKADAAnREqAAAAlBC2SjkAwBjNIGMqwiEL9LAAmwgwAJTyZq9mn2AAto"
    "9gCwAAkMfgkADH9L4Ax/l2CMfyIADH6EYIx/HjAMfoRgjH8eMAx+jIAMfpBwDH4KGAx/S+AMfz0wTyLQB0ALAAnQBkALAAnQBkAL"
    "AAnQBUALAAlPJgALAAkMfzCADH+UYAx+ibAMforgL4Yvli+mL7ZPItAXQAvkVSAIiSLRG+AkIQHRG2AR0RshAdAUQAsACdATQAsA"
    "CdATQAsACdASQAsACb9VAAnQFEALAAkgCIkIsCQACdEH4AAhAtEHIQKgAeAB4ABPJmv2avZp9gALaPYMBsBADFEJDIx/ANAMfzCA"
    "DH+UYAx+ibAMforgDH7ZAAxIUZYMfoMiDH87MC+GL5Yvpi+2TyLRPmoSKqiJYeAAIQLbPGSyvndksuBVGQJQghkDUIMZBFCBiASL"
    "BlCCcCcZA1CKIAiJABkJUIGIGYsGUIJwLBkDUIogCIkAGQlQgYgaiwZQgnAxGQNQiiAIiQAZCVCBiCuLBlCCcDYZA1CKIAiJABkJ"
    "0CRAC2SyUIGIBIsB0BsZClCBiBmLAdAZGQpQgYgaiwHQGBkKUIGIK4sB0BYZCtAZQAtkspAaAY2QFgkWkBcBjZATCRaQE5ETCRWQ"
    "EwGM0glgsgIUvl17BEoQi6BPJmv2avZp9gALaPYAgACEAJAAkgEAAMsAsAx+CQAMfxReDH8Ubgx/FI4MfxSujH8A1Ix/ANgMCCwA"
    "DAgtQE8iL0a/cgAJZPLQE0ALAAlk9iAIiRnREdIRYxYiMXIC1gxgYnABJgJACDBsIDKQDwMHAxrQCzMM5TPgACMCRRCP/HMERBCL"
    "6OABTyYACwAJAMwACYx/ANQMCCFgDEwk7Ax+2RIMfXAAkBAEBwEa0AgxDFISQghCCFAUMgxxRIUnIQFQIREBUCIACxECAMwACQx9"
    "cADgTjQAiwrRIGASIAiLN+ABIQJPIrC6ZOJPJuROkAU0AIsIlAPQAkArAAkAZToAAAkMfgowkAU0AIsIlAPQAkArAAkAbDoBAAkM"
    "fgowkAU0AIsIlAPQAkArAAkAaEkuAAkMfgow0QdgFCAIiQg0AI0CYBSv+AAJZAPQPkArAAkACwAJAAmMfwG8jH8A0AAGmagDagwI"
    "jMAuTE5xLUtMPCxKSUFKPkhASz0AAC+GL5ZPIrznAAngDC8G0A4vBuB0LwZVi1aM5wDQCUAL5AB/DE8mafYAC2j2TyIvRtADQAsA"
    "Cb/jZPZPJgALAAkMfz0wDA2/oAwQLyAvhi+WL6Yvti/GL9Yv5k8iXfhc+WhDaVNqY2tzbsUv1mSDZZNmo9AkQAtns38EIAiJN9Ei"
    "YRIvFmDFQBhgDy8GYMVAGGAPLwbQHVXxQAtksy8G0BxV8UALZLNh9jEIQQgvFtAXZdNAC2SzYfYwHFLyEg7QFFXxQAtksy8G0BBV"
    "8UALZLNh9jEMQQgvFtANZdNAC2SzYfYwHFLyEg9/DE4Qi71PJm72bfZs9mv2avZp9mj2AAvgAQAJDA1D0Axj/PgMBpJQDAaR8NNJ"
    "oHUACdNJoHIACdNLoG8ACdNIoGwACdNHoGkACdMvoGYACS9GL1YvZi92TyLQD0AL5AhPJmf2ZvZl9mT2IAiLAQALAAlPIlDzLwZQ"
    "8y8GUPMvBi92Z2NmU2VD0ARAC+QIfxBPJgALAAkACQwNn+AMDUyQL4Yvli+mL7Yvxi/WTyJoQ2lTamNrc1z3bcVmxTasZm9kg2WT"
    "Z7PQEUALAAlNEIv0TyZt9mz2a/Zq9mn2aPYAC+ABL4Yvli9GTyLQCUALAAlU8bv9AAngACgCKQJPJmT2afYAC2j2AAkMDTNADA1K"
    "wAwIVODTFaABAAnTENAIMFzRCDAWiQrRCGESYGMwGNEHMBzRBzAWiQFDKwAJAAvgAP+AAAAAwAAADFPt4P/4AAAA4AAADA0qQAwN"
    "K0AMDUTwDA00sAwNPlCMfwIcDA1D0E8iL4Yvli+mL7bQKtQrQAsACdEr4AEhAtAqQAvkANAqQAvkLiAIiT3QKEAL5AQgCIk42yfZ"
    "J+oEZLbheAQXCBrQJzgMYJYoAuAuGAFglhgCYJYYA9AjQAsACdAdYAJhg3FkIQJglhgLGA1glhgMGA5glhgPYYNxQOAHIQBxCBgZ"
    "4AAhAhEB4H9xECEAcQZgliEBShCL0NEI4AEhANAO1A9ACwAJa/Zq9mn2aPZPJgAL4AEACQwIb9AMUVw4QAAAAAxRCQwMBf7YDAbC"
    "IAwIDjAMTCTsjH8FEAx+CgAAADW9DFK2SAwIDDDAAAAAAAAAAQAAAAEA8AAAAKAABp0bAAlAwAAAAAAAAAEABp0yAA7//wAAAADA"
    "AAAAAAAAAwAGnUwACQIHAAAAAAAAwAAGnXAEFE8iL4Yvli+makPheAQXCBrQXDgMUIKIAYtSUIOIAYtP0BJACwAJUI0YC9FXYBJA"
    "KUAYQBhRjjAcGAxhg3F0YBBig3JIiACJE4gBiR+IAokYiAOJHmAicPAiAhIBIAiLJtEBIQCgKQAJDFFcOAx+CgRgInAQIgISAZOA"
    "MDCJFKAWAAmEEcgBiQ+gEQAJ4wGgAQAJ4wKEE3ABgBOIHosH4ACAE4QRIDuAEWAQcAEhAGr2afZo9k8mAAsACeAAr/coAtAyQAtk"
    "o0ARi/fheAAXCRrQLDkMUJsYC1CcGAxhg3FIYpNySGAiIQJQIREBcSxyLWODcz5QgiAIiTaIAYsbYBAgCIsIYCDIAYnRkDhjg3M8"
    "IwGvyQAJYDBgDOUQMFaLBHDwIwCAMa/CAAlgIOX+IFkiAK/CAAlgECAIiwRgIMgCiRCvsQAJiAGLDGAwcBAjAGAMlRUwUosFYCDl"
    "/SBZIgCvogAJr6MACVCDcAPhDyAZGAPQB0ALZKOvmQAJAQACBADAAAkMUrZIDFPt4AwIDVAMCAzgZFNlY+ZKZ/JQ8U8iLwbQA0AL"
    "AAl/BE8mAAsACQwNCqAvhi+WL6Yvti/GL9ZPImhDaVNqY2tzXPhtxVD3LwZnxTe8ZINlk9AHQAtmo00Qj/R/BE8mbfZs9mv2avZp"
    "9mj2AAvgAQwNQ9BPIi9GL1YvZi92u4kACWf2ZvZl9mT2dtZQ8S8G0A9ACwAJfwQgCIkU0A1ACwAJ4Q8gGXABYgPRC2ES4GQwDAEH"
    "ARrQCTEMkAcBJOAATyYACwAJTyYAC+ABAKoACQwM/2AMBrRQDEwk7AxLfJzRHGAS0hxjIjMAiSsiAtQblSpgQiAIiSFQQogBix5Q"
    "Q4hAiRuQIQFMUkTjBCEYiQpx/wQUIRiJBDIziw/iAKANFCSgAhQ0MjOLCJAPAU6SDgIXARpBGUEJQQkEFpAIRRCP1zQMAAsACQDA"
    "AKoAnA98AMgACQxIV8SMfwhoDEt8nAAAAABQ8XDWHwHQAUArAAkMDZhwTyIvdnbWL2ZmU2VD5ADQBUAL5wB/CE8mAAsACdACQCt2"
    "1gAJDA2KUAwNnyBPIruB5AFPJiAIiQnRBmERkAgBBwEa0AUxDNAFIBLgAQALAAkAzAAJDH7ZEgx9cAAMftmQTyLQCEAL5AEgCIkI"
    "0QbSB+MMYBYiAkMQj/tyBOABTyYACwAJDA2bgAxRXNwMftmgL4Yvlk8iL1a6wgAJ0Qa5RWQRZJNl9uYB1wTQBUALAAlPJmn2AAto"
    "9gx+2RIAQMBADA2W0GNDc1hgMXAB4QswF4sA4AAjAUAIcwgzDGMyYELhECAZYTIhC9AJIQsjEhNYE2kTemDyEwvgABME0AUTDJAE"
    "AExw1nNYAAsjAADEAAlAAAAAAgDAwAAGoiEAA31wAAAGosEAA31wAAAGoxEAB376wAx9cAAABqNBABN/lGAMflrUDH5azgx/l2CM"
    "fyIAAAajXQADflrIAAak0AAEjH8DmgAGpPAABIx/A5oABqVpAAN+Wy4ABqV9AAN+WygABqXQAASMfyIAAAal4QATfomwDH6BtAx+"
    "frAMfoRgjH8eMAAGpf0AF35+qAwIgOAMfoG0DH5+xAx+hGCMfx4wAAamHQADfn6oAAanMAAEjH8iAAAGp0EAH38wgAx+o7gMfpEI"
    "DH9L4Ax/PTAMfzswDH87MAx+kQAABqghABN+iuAMfvmUDH73zgx+jIAMfpBwAAaoPQADfvfEAAasUAACBwMABqxgABIHCAcEBwUH"
    "BgcHBwkHCgcLDwcABqyAABIHEAcMBw0HDgcPBxEHEgcTDw8ABqygABwG3wbgBuEG4g7fDuAO4Q7iBxQHFQcWBxcHGAcZAAaxoQAD"
    "flqQAAayLQADflqQAAazJQADflqQAAazXQADfXAAAAazmQADfXAAAAa0IQAHfwrQDH5bQgAGtHEAA31wAAAGtMUAA31wAAAGtREA"
    "A31wAAAGtXkAA35akAAGtdkAA35akAAGtggADIx/ItAMfoMMDH6DMAAGto0AD31wACAAAACMfxtwjH8ARAAGtzEAC31wAAx/CtAM"
    "fltCAAa3tQAPfXAADH8qEAQAAAAMflpcAAa4UQADflqQAAa44QADflqQAAa5XQAPDc7+DH5ZwAx9cAAMfvrAAAa5pQADfXAAAAa5"
    "5QADfXAAAAa6NQAHfXAADA1/wAAGun0AAw4TIAAGurQABIx/ItAABrrlAAMcMygABrsYAASMfxpAAAbKtQBXflf8DH+eQIx/HZAM"
    "flkcjH8V8Ax+NhSMfx0wDH46lAx+PqQMflC4DH5SIAx+lpAMfk8QDH5QMAx+MOAMfjFwDH6WRAx+L8AMfjBQDH6YIAx+n8gMfhQI"
    "AAbOSACgjH8dMAx+kYwMfhQIDH4WbAx+FJgMfha0DH4XBAx+FToMfpHADH6gBIx/FfAMfheUDH4Z1Ax+oPQMfhrcjH8ZMAx+mDSM"
    "fx/gDH4fpAx+G34MfiCsDH4csAx+IbwMfh3iDH4iBAx+HnIMfiVIDH+eQIx/HZAMfiWYDH6YSAx+R6QMfkf0DH6h8Ax+JeAMficA"
    "DH6iXAx+KBAMfiwADH6ejAAG0bQAZIx/HTAMfigQDH4vMAx+K3AMfphsDH6isIx/FfAMfkiEjH8gcAx+StgMfpZ8DH6ivwx+MbgM"
    "fjQMDH6WaAx+oswMfkzgDH5OAAx+ozwMflNwDH5V1Ix/GTAMflb0DH5Uogx+o54ABtLtABt+IwyMfxkwDH4kQAAFAAAMflzwDH5c"
    "wAx+PqQABtTdAD9+2QAMDaeEjH7/sAx+2RIMfXAA4LCBBIx/HrABgAAADH6QoIx/ABgABAAADH6mLMAAAQAMDVQ0DFPuFAxT7hUA"
    "BtVpAAN9cAAABtdxAC9/g6AMfqpMDH1wAIx/BCgMfqqEDH4KHAwNgsAMflzwDH5cwAwNf8BAAAAAjH8JoAAG2AQACIx/CaAMfXAA"
    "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"
    "AAN9cAAAByHVAAN9cAAAByIRAAt++sAMfXBYDFFcOAAHItAABAx/izAAByLgAAQMf4uwAAcjAAAEDH+LwAAHIyAAmAx/i8gMflqQ"
    "DH+L2gx+WpAMf4vsDH5akAx/i/4MflqQDH+MEAx+WpAMf4wiDH5akAx/jDQMflqQDH+MRgx+WpAMf4xYDH5akAx/jGoMflqQDH+M"
    "fAx+WpAMf4yODH5akAx/jKAMflqQDH+Msgx+WpAMf4zEDH5akAx/jNYMflqQDH+M6Ax+WpAMf4zyDH5akAx/jPwMflqQAAck2QAB"
    "BQAHJOMAAQUAByTtAAEDAAck+AAMBmAGYQZiBn8GqwclAAcl0ABkDH4WbAABhqAAACcQAAABkAx+FrQAAYagAAAnEAAAAZAMfhcE"
    "AAGGoAAAJxAAAAGQDH6fTAABhqAAACcQAAAAyAx+H6QAAYagAAAnEAAAAMgMfiCsAAGGoAAAJxAAAADIDH4hvAAHJkAABAx+IgQA"
    "ByZQAAQMfiRAAAcmYAAEDH4Z1AAHJnAABAx+R/QAByaAAAQMfkg8AAcmkAADDH4nAAcmoAAEDH4niAAHJrAABAx+JZgABybAAAQM"
    "fiyIAAcm0AADDH4sAAcm4AAEDH4tEAAHJvAABAx+LzAABycAAAQMfi4gAAcnEAAEDH4tmAAHJyAABAx+LqgABycwAAQMfi94AAcn"
    "QAAEDH4wUAAHJ1AABAx+MJgABydgAAQMfjFwAAcncAAEDH40DAAHJ4AABAx+StgAByeQAAQMfjqUAAcnoAAEDH48nAAHJ7AAAwx+"
    "TgAHJ8AABAx+TogAByfQAAQMflIgAAcn4AAEDH5SyAAHJ/AABAx+UDAABygAAAQMflXUAAcoEAAEDH5WZAAHKCAABAx+VvQABygw"
    "AAQMflkcAAcoQABkDH5jJAAAAGQAAABkAAAAAQx+ZSwAAABkAAAAZAAAAAEMfmc0AAAAZAAAAGQAAAABDH5pPAAAAGQAAABkAAAA"
    "AQx+a0QAAABkAAAAZAAAAAEMfsU4AAAnEAAAA+gAAAADDH7KgAAHKLAABAx+z8gAByjAAAQMftDQAAco0AAEDH7R2AAHKOAAFAx+"
    "xTgAACcQAAAD6AAAAAMMfsqAAAcpAAAEDH7PyAAHKRAABAx+0NAABykgAAQMftHYAAcpMAEUDH7mwAAAE4gAAAH0AAAABQx+50gA"
    "ABOIAAAB9AAAAAUMfufQAAATiAAAAfQAAAAFDH7oWAAAE4gAAAH0AAAABQx+6OAAABOIAAAB9AAAAAUMfuloAAATiAAAAfQAAAAF"
    "DH7p8AAAE4gAAAH0AAAABQx+6ngAABOIAAAB9AAAAAUMfusAAAATiAAAAfQAAAAFDH7riAAAE4gAAAH0AAAABQx+7BAAABOIAAAB"
    "9AAAAAUMfuyYAAATiAAAAfQAAAAFDH7tIAAAE4gAAAH0AAAABQx+7agAABOIAAAB9AAAAAUMfu4wAAATiAAAAfQAAAAFDH7uuAAA"
    "E4gAAAH0AAAABQx+70AAABOIAAAB9AAAAAUMfvY0AActUQATfl0oDH5bYIx/IwAMfmMkDH5tTAAHLW0AB35c8Ax+XMAABy7wAAOM"
    "fwsABy79AANT7eAABy8JAD8Np4SMfwiojH8I3Ax+2ZCMfxuwwLAAAIx/IlAMflzwDH5cwIx/ItAMftmgjH8JDABAwEAMDZowjH8A"
    "RIx/IqAABzDdABp9cACMfx9QDH8qEAwGk3CMfxyQDH5c8Ix/CwAHMQEAB35cwAxT7eAABzEQAAyMfyLQAAwAAIx/CUAABzHJABd+"
    "+sCMfyLQDH1wAAx+XPAMflzADA1/wAAHMokAF376wIx/ItAMfXAADH5c8Ax+XMAMDYLAAAczSQAXfvrAjH8i0Ax9cAAMflzwDH5c"
    "wAwNgpAABzQJABd++sCMfyLQDH1wAAx+XPAMflzADA2CkAAHNIgACIx/IqAMfXAAAAc1eQAXfXAADAaTcIx/CzAAAQAADH+KRAx+"
    "2yAABzXhAAd9cAAMDhMgAAc2JQADfXAAAAc36QADflqQ")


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
    ap = argparse.ArgumentParser(description="Patch Muchi Muchi Pork u4 into matsuri_u4 (Secret Matsuri, build 105)")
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

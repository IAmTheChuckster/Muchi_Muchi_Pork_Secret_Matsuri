#!/usr/bin/env python3
"""
Muchi Muchi Pork! Secret Matsuri (Cave CV1000) - patch build 100

Usage (GOD = your Xbox 360 Muchi Muchi Pork! Games-on-Demand package as a .zip or .7z, any name; required):
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip              -> writes matsuri_u4 next to the zip
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --zip        -> also writes mmporkmat.zip (the set with u4, u2 and u23 replaced)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --mra        -> also writes "Muchi Muchi Pork! Secret Matsuri.mra" (MiSTer)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip -o OUT       -> writes the patched matsuri_u4 to OUT
    python3 patch.py u4 --god GOD --pink pinkswts.zip                      -> a loose original u4 works too (no --zip)

The MATSURI ARRANGE FEVER counter digits are cut from the GOD package, and the extra bosses of MATSURI and MATSURI ARRANGE (code, pictures and voices) from
your Pink Sweets romset, pinkswts.zip (required); nothing of either game is stored here. The bosses' pictures go into
u2 and their voices into u23, so MATSURI and MATSURI ARRANGE need matsuri_u2 and matsuri_u23 from --zip as well.

The original u4 must have CRC32 d06cfa42; the result is checked to be 25c81265.
Only the Python standard library is used.
"""
import argparse, base64, os, sys, zipfile, zlib

ORIG_CRC = 0xD06CFA42
PATCHED_CRC = 0x25C81265
U2_PATCHED_CRC = 0x20A11971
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
    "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"
    "1HTbYOVcNUJgCCA4iUFQIDA1i0TgTQMRQwCJAOOxYA1gBjMAizErYOAIQL0GbWY1CzY2Dotk1mJg"
    "sDAEiWTQAmAIIAaLsiZi1h7gOCMAiwDgAiZPhANmc2mUYP+IHIlgMPqLhYUNYAggAolCZggmE4kB"
    "cVbWYmAIIA6LDaCyJgDmYStg4AhAZQtP1mJgsDADiwDgAiZO1gImAntk4AwwDDQQRbCLGCEGi6ZQ"
    "p1IAMgSJAOQ7oADlplAHGkPWYmmYKQGLQtZiaQDjAOIA5JgpF4mRYi1iYOAIQJ0DPWMoIg+JM2EI"
    "QQhBCEFA5SIxA4soMQF0EEX5i0gkAos4IwCJAeQy1mJgADkEiZgpAok21Q2gCQA01Q/gBjMIizHV"
    "M2AMMCYwA4ss1SIzAIks1SXWCOcg4BVEBYsI4RM0Ao0X4ENgD3BbIAImBHb4dBBH8Isn1wHgAicV"
    "2gHgAxomT/Zr9mr2afZoCwAJABLRQ2IeIhoBKUEJQQFBE2AIQBwwDDBDYggyE2QLACNgGdALIRIm"
    "CyIhFgsjMhYLJEMWCyVUFgHgCwACJ0sMnHwEDBDgBAwA+AAAq6oAAM3MSAzYS04MwK1IDGhLSAxc"
    "SwQMmPgEDJz4BAyg+AQMAP2AIAAgQCAAgICAAAAggAAQcCAAgE4MuK2AgACAfQwAcAQMVM9IDMRX"
    "Cgwg35gAtAAAAAAA/wAQDv8N////////AAAAAP//////////AAAAAP//////////AAAAAP//////"
    "////AAAAAP//////////CwzwEpgAtAAAAAAA/wAQDv8A////////AAAAAP//////////AAAAAP//"
    "////////AAAAAP//////////AAAAAP//////////Cwzwn5gAtAAAAAAAAQAwKv8A////////AAAA"
    "AP//////////AAAAAP//////////AAAAAP//////////AAAAAP//////////Cwww01QAtAAAAAAA"
    "AQCkHzMy////////AwAwKiMiJST/////BQAgHP8F////////AAAAAP//////////AAAAAP//////"
    "////DAywHJgAtAAAAAAAAQAwKv8A////////AQEgHP8B////////AAAAAP//////////AAAAAP//"
    "////////AAAAAP//////////DAywZ1QAtAAAAAAAAQCkH/8+////////AwAwKv8w////////BQAg"
    "HP8A////////AAAAAP//////////AAAAAP//////////DAyguZgAtAAAAAAAAQAQDv84////////"
    "AwAwKv8a////////BQAwKv8A////////AiowKv8q////////AAAAAP//////////CgzA+ZgAtAAB"
    "AAAAAQAFDP8A////////AAAAAP//////////AAAAAP//////////AAAAAP//////////AAAAAP//"
    "////////CwxwL5gAtAABAACAAQASDP8A////////AAAAAP//////////AAAAAP//////////AAAA"
    "AP//////////AAAAAP//////////CwxQS5gAtAABAAAAAQBQCv8A////////AAAAAP//////////"
    "AAAAAP//////////AAAAAP//////////AAAAAP//////////CwxQgJgAtwABAAAAAQAeD/8A////"
    "////AAAAAP//////////AAAAAP//////////AAAAAP//////////AAAAAP//////////CwyQaJgA"
    "tAABAAAAAQAmFv8A////////AAAAAP//////////AAAAAP//////////AAAAAP//////////AAAA"
    "AP//////////fgzgkaAAuAACAAAAAQEQDv8B////////AwEYFf8B////////AAAAAP//////////"
    "AAAAAP//////////AAAAAP//////////fwz4i1gAuAACAAAAAQCkH/8A////////AwAgHP8A////"
    "////AAAAAP//////////AAAAAP//////////AAAAAP//////////f4wkN6AAuAACAAAAAQAgHP8A"
    "////////AwAwKv8A////////AAAAAP//////////AAAAAP//////////AAAAAP//////////f4xU"
    "DKAAuAACAAAAAQAQDv8A////////AwAgHP8A////////BQAwKv8A////////AAAAAP//////////"
    "AAAAAP//////////fgzEUqAAuAACAAAAAQAYFf8A////////AwAgHP8A////////AAAAAP//////"
    "////AAAAAP//////////AAAAAP//////////fowczqAAuAACAAAAAQAQDv8A////////AwAgHP8A"
    "////////BQAwKv8A////////AAAAAP//////////AAAAAP//////////foz0/KAAuAACAAAAAQQw"
    "Kv8E////////AwQQDv8E////////Af4gHAEA/wL/////A/4wKgEA/wL/////AAAAAP//////////"
    "AAAAAEhUU0lQIE9SRUpUQ0kgAFMAAAAAAAAAAAAAAABwIACATlVGT0lGSUNMQUEgRE5JICBTT04A"
    "VAAAAAAAAHAgAIBGQUlGSUxUQURFVyBUSSxIRSBETlJPRVMARAAAcCAAgFlCICxST0EgVFVPSElS"
    "RVogRFlCAAAAAAAAAABwIACAQUNFViAuTEEgTElSSEdTVFQgIE9IVABFAAAAAHAgAIBST0dJTklM"
    "QUcgTUEgRU5BIERUSQBTAAAAAAAAcCAAgFNBT1NJQ1RBREVJIFROTEVFTFRDQVUATAAAAABwIACA"
    "UlBQT1JFWVRSIE1FSUEgTklXSFQAAAAAAAAAAHAgAIBIVElFIFJFUlBTQ0VJVEVWUiBHSVRIAFMA"
    "AAAAcCAAgE9IRExSRS5TAAAAAAAAAAAAAAAAAAAAAAAAAABwIACAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAHAgAIAgICAgICBBSEVWRiBOVSEhICEgICAgICAAAAAAIHAAEDAyNjIxLy8yOTJT"
    "IENFRVIgVEFNU1RSVSBJMUIwMAAAAAAAAE9OIFRPRiBSQVNFTAAAAAAGDEz8BgxwEAQMtMgGDJzS"
    "BgxwEAQMmMAGDETQBwzQewQM/MEGDATPE4tO2hOLAdAGDAjPoGAzyStACQAGDAzPAYgCjwQMtMAJ"
    "DCgIEH8BcRB/B9AJDCwIHWBoiCtACQAJDEgICQAJAAQMtMIHDMhqMmIoIh3UK0QHDMxqEI/zbvNu"
    "CQAHDEBrUQxMXAQMjMMJDMBlDNMwYgzTK0MJDMRlKCILiwkAC4sJDPRlUQxMXAQMPMQHDIQBBwzQ"
    "ewQMjMQGDKh6DgykCQQMbOUGDLR6DQxY9gQM7OYGDNR5NtgF5jbYAOYGDMR6DgwkCwQMDOcGDNR5"
    "NtgF5jbYBOYGDCB6KNQQ5ijUD+YGDDjQDgyoDwQMEOcHDKiFTAETYEwBc9MHDKyFIMkIICtDE2AH"
    "DHiHCQAJAAQM5MIODCQrCAzg+AQMMMMODEQrCAwA/AQMNsMODGQrCAzA/AQMPMMODIQrCAwg/wQM"
    "QsMODMQrCQwAAAQMeNQHDACDc2BAyXNgKtAHDASDCCBJiStAc2AHDKyDCQAJAAQMLNQHDJhFBwzw"
    "3QQM1NMGDBz1BwxAzwQMCM0GDDANBQxkFwQMfMkHDPxIBwzw3QQM1NMGDEgnBgzQFgQMtM8IDMBt"
    "gVUBegLVAXoIDMxtCQAJAAQM1MENDMRJCAyAcgQM7MENDASgXEx8DFxMZAwNDAigbHx8DGx8ZAwN"
    "DGigCQAJAPuvI+QJDKRcCQyQcAQMuMEJDLRmeOUY1XjlGNIJDLhmAOMmlwtCCQAJDLxm8OQX0ggg"
    "FYkJDMBmAOAB5njgX6EJDMRmXgmYKQcICQAJDBhnUQwoCwQMuMENDCh1Tgw8rAQMiPgGDNyaAAhL"
    "BgAIJwcGDIi//+JU4f/iVeEHDHgIAXpU4wF6VeMIDHgaVOM2MVXjNjEGDLi//+It4f/iLuEHDBQJ"
    "AXot5AF6LuQHDLT7LeM2Mi7jNjIHDBT8LeImNi7iJjYODAQiBwygcX4MXA0JDMRXBwygbH4MMA0I"
    "DOwgAR+TrwEfiVEIDPAgOFEJABJhIOAIDPQgCQAJAAIxAIkIDPggCQAJAANhja8IDPwgCQAJAAkA"
    "CQANDNzuAAA6AQAA8BsNDFTsAABqCwAA4BANDKTsAAB8AQAAeAsNDKjsAABkAwAA+AwNDODuAACK"
    "AQAAuBQNDMTsAAAsAgAA8A8NDMzsAAAoAgAA+A8NDOjsAACYAAAAxAsNDOTuAACKAQAAsA4NDETt"
    "AAACAwAAQg8NDEjtAAAMAwAA+BANDEztAAAkAwAALBYNDOjuAACIAQAAYBINDIztAAB6BwAASBQN"
    "DJDtAADiAAAAnAwNDJjtAABGAQAAfAkNDOzuAAA6AQAAPhsNDKztAADiAwAA1hQNDPTuAACKAQAA"
    "xg4NDADvAAA6AgAA0BENDPDuAACKAQAAUBgNDBDvAADQAgAAuBMNDBTvAAACAwAALhMNDBjvAAA2"
    "AwAA/A8NDPjuAACKAQAAOB0NDITv///4/wAAfA4NDODv///4/wAAeA8NDOTv///4/wAA2BYNDBDs"
    "AACCAgAAggYNDCjtAADqBwAAXAQNDLzsAAA+AgAA5gYNDAjsAAAuBgAASgcNDATs///4/wAAogkA"
    "AAAA")),
]


# MiSTer MRA (the matsuri_u4 CRC is filled in from PATCHED_CRC when written)
MRA_TEMPLATE = """<!--
  ikacore_CV1k MRA - Muchi Muchi Pork! Secret Matsuri (2026/12/29 B100).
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
    <name>Muchi Muchi Pork! Secret Matsuri (2026/12/29 B100)</name>
    <setname>mmporkmat</setname>
    <year>2026</year>
    <manufacturer>Cave</manufacturer>
    <category>Shooter</category>
    <rbf>ikacore_CV1k</rbf>

    <rom index="1" address="0x34400000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u2" crc="20a11971"/>
    </rom>

    <rom index="2" address="0x3C800000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u23" crc="2474a2f0"/>
        <part repeat="0x400000">00</part>
        <part name="u24" crc="ce83d07b"/>
        <part repeat="0x400000">00</part>
    </rom>

    <nvram index="3" size="135680"/>

    <rom index="0" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u4" crc="25c81265"/>
        <part name="matsuri_u4" crc="25c81265"/>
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
               0xae, 0xaf, *range(0xb0, 0xb6), *range(0x49, 0x4e), 1]])   # the shield's ball (five) and its meter (last); before them what the bosses say, as text (Japanese AE-B1, English B2-B5), and their small portraits (on B1)
PS_SHEETS_CRC = 0x747C9FB6
PS_TABLE_ROUTINES = [0x0C0A4710, 0x0C0A6B40, 0x0C094700, 0x0C0B73B0, 0x0C0AA6A0, 0x0C0B31F0, 0x0C0C73D0, 0x0C0AE830, 0x0C0DBD70, 0x0C0DAE60, 0x0C0BB770, 0x0C0DA250, 0x0C09A030]    # build the sprite tables: robot, tank, portraits, stage 3 bosses
U2_SIZE = 0x8400000
U2_ORIG_CRC = 0x1EE961B8
FIRST_SHEET = 0x64C
TALK_SHEET = FIRST_SHEET + len(PS_SHEETS) - 14    # what the bosses say, and the shield's ball: the last 14 sheets become one per stage and two (picture memory is tight)
TALK_SHEETS = 7
BALL_SHEET = TALK_SHEET + 5     # 16 frames of the full ball; 16 of the growing one, with the meter between them (empty at column 56, full at 64)
ROSE_SHEET = TALK_SHEET - 7
# cut-outs: sheet (of the 8), row, column, rows, columns -> sheet (of the 5), row, column. Text: 12 columns (the screen is turned); portraits: 32
TALK_COPIES = [7, 0, 244, 256, 12, 0, 0, 0, 2, 0, 4, 256, 12, 0, 0, 12, 2, 0, 16, 256, 12, 0, 0, 24, 6, 0, 52, 256, 12, 0, 0, 36,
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
SHEET_COUNT = len(PS_SHEETS) - 14 + TALK_SHEETS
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
    text, s = s[-14:], s[:-14]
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
    "AAhXQAAAAHAAA5TQAAhZMAAAAFAAA4jwAAhaIAAAAUAAA4yQAAhcYAAAARAAA5JQAAhzUAAAAIAAA3fgAAh0MAAABpAAA35wAAh6"
    "4AAABQAAA5LQAAiAYAAAAIAAA6zAAAsx8AAAP+AAA2/wAAxssAAAB/AAA42gAAx1IAAAAQAAA5WAAA9FkAAAADAAA49gAA9GQAAA"
    "ALAAA4owAA9HoAAAAUAAAybQABBiwAAAAIAAAydQAA9tYAAAAoAAAynQABHOgAAAIhgAA+ygADJ6wAAAS7AAA0vwAA9ksAAABBAA"
    "A1AAAA9pAAAAAJAAA1CQAA9v4AAABiAAA1awABJJQAAAASAAA1fQADOdIAAABeAAA12wABCUAAAABGAAA55oABEL0gAAABIAA556"
    "ABEL5AAAABIAA56MABEL9gAAABIAA56eABEMCAAAABIAA56wABEMGgAAABIAA57CABEMLAAAABIAA57UABEMPgAAABIAA57mABEM"
    "UAAAABIAA574ABEMYgAAABIAA58KABEMdAAAABIAA58cABEMhgAAABIAA58uABEMmAAAABIAA59AABEMqgAAABIAA59SABEMvAAA"
    "ABIAA59kABEMzgAAABIAA592ABEM4AAAABIAA5+IAC+IAAAAAAoAA5+SAC+ICgAAAAoAA5+cABEOKAAAAAoABR9AAAYqgAAAADAA"
    "BQ1AAAanQAAAAiAABRFwAAa+kAAAAgAABRNwAAbCkAAAAWAABR/QAAbKMAAAACAABR9wAAbKkAAAADAABR1AAAbK4AAAAGAABRTQ"
    "AAbLkAAAAVAABR2gAAbNQAAAAGAABRmwAAbX0AAAAMAABRvAAAbg8AAAAJAABR4AAAeVEAAAAGAABR5gAAhUcAAAAFAABRsgAAhW"
    "cAAAAKAABRzQAAhXQAAAAHAABR6wAAhZMAAAAFAABRYgAAhaIAAAAUAABRigAAhcYAAAARAABRxQAAhzUAAAAIAABPzAAAh0MAAA"
    "BpAABQdwAAh64AAAAwAABQ9gAAh+EAAAAhAABR8AAAiAYAAAAEAABWQAAAroMAAAR4AABQNQAA2wAAAABCAABQpwAA29cAAAAtAA"
    "BR+gAA9FkAAAADAABRpwAA9GQAAAALAABRdgAA9HoAAAAUAABDhQABBiwAAAAIAABDjQAA9tYAAAAoAABDtQABGrIAAAI2AABF6w"
    "ADIloAAAVSAABLPQABKmcAAAAwAABLbQADVNIAAAK3AABOJAAGMQYAAACRAABOtQAA9ksAAABBAABO9gAA9pAAAAAJAABR/wAA9v"
    "4AAABiAABO/wABKseAAAADgABSYQADWFAAAAAbAABSfAABCSYAAAAeAABTI4ABEL0gAAABIABTJKABEL5AAAABIABTJcABEL9gAA"
    "ABIABTJuABEMCAAAABIABTKAABEMGgAAABIABTKSABEMLAAAABIABTKkABEMPgAAABIABTK2ABEMUAAAABIABTLIABEMYgAAABIA"
    "BTLaABEMdAAAABIABTLsABEMhgAAABIABTL+ABEMmAAAABIABTMQABEMqgAAABIABTMiABEMvAAAABIABTM0ABEMzgAAABIABTNG"
    "ABEM4AAAABIABTNYAC+IFAAAAAoABTNiAC+IHgAAAAoABTNsABEOKAAAAAoABrmQAAYqgAAAADAABnFQAAanQAAAAiAABfLgAAa7"
    "wAAAAWAABqzgAAa+kAAAAgAABzWwAAbCkAAAAWAABrEwAAbIMAAAAQAABqKwAAbKMAAAACAABrnAAAbKkAAAADAABfRAAAbK4AAA"
    "AGAABrZAAAbMUAAAAJAABrQgAAbX0AAAAMAABrbQAAbckAAAAJAABrnwAAbgkAAAADAABrdgAAbg8AAAAJAABrAgAAbicAAAARAA"
    "BiggAAeVEAAAAGAABqJgAAhUcAAAAFAABrWgAAhWcAAAAKAABrIwAAhXQAAAAQAABrMwAAhY4AAAAPAABqEgAAhaIAAAAUAABrjw"
    "AAhxoAAAAFAABrlAAAhykAAAAFAABrfwAAhzUAAAAIAABxsgAAh0MAAABpAABzCgAAh64AAAAwAABzOgAAh+EAAAAhAABrhwAAiA"
    "YAAAAIAABhqwAAmZsAAAB7AABrTgAAmhoAAAAMAABsgAAAu3cAAAUyAABq7gAAyBAAAAAUAABzcQAAyEkAAAAGAAByvQAA2iUAAA"
    "BNAABiJgAA2uYAAABcAAByGwAA9GQAAAALAABauAADMC0AAARbAABfSgADUkYAAAIYAABiiAABIH4AAAGuAABkNgADVf0AAAGMAA"
    "BlwgADCT0AAADkAABnNwADVNIAAACsQABn5AAGMQYAAACRAABodQADVX5AAAB+wABmpgAA9v4AAABiAABqLQABCPQAAABQAABhYg"
    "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"
    "jH7VkAAABkwAPAwRYe4MfhNygBWrgAAAYvwMfhQADA47wAwOO2AMfhGcjH792Ax/jeAMfvrQjH789Ix+/PqMfv4IjH7+CAAABpAA"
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
    "AFUCAAAA/wsAAP8EADwAAP8WAAD/BQAAAAD/BgAA/wB//wAACiUAA34bMAAAC10AF31wAAx+i3AEAAAADH5RvAAIAAAMBpNwAAAM"
    "PQAHfXAADAaTcAAAEVUAAxwzKAAAEYUAA359+AAAEb0AA359+AAAEjUAD31wAAx+i3AEAAAADH5RvAAAEqkAA35R8AAAEwkAA35R"
    "8AAAE1kAC31wAAx+iOIMfhswAAATsQAHfpDwDH1wAAAAFFEAC31wAAx+gZAMfojSAAAUjQADfXAAAAAUyQADfXAAAAAVYQADfXAA"
    "AAAWAQADfXAAAAAXEQADfXAAAAAXjQAPDc7+DH6CEAx9cAAMfpDwAAAX4QADfXAAAAAYMQAHfpDwDH1wAAAAGG0AB36Q8Ax9cAAA"
    "ABixAAd9cAAMfpDwAAAY7QAHfpDwDH1wAAAAGUEAC36Q8Ax9cAAMfolMAAAZxQATfXAADH6Q8Ax+iQAMZA9ADH4bEAAAGlUAE31w"
    "AAx+kPAMfpDgDH4bEAx+iQAAABqNAAd+kPAMfpPQAAAbEQAPfXAADH6Q8Ax+iQAMfhsQAAAb7QAPfXAADH6Q8Ax+iQAMfhsQAAAc"
    "NQAHfpDwDH1wAAAAHKEAC36Q8Ax9cAAMfhQAAAAc2QADfXAAAAAdCQADfXAAAAAdQQAHfXAADH6Q8AAAHW0AA31wAAAAHYUAA1Pu"
    "FQAAHbUAA31wAAAAHeUAA31wAAAAHiEAC36Q8Ax9cFgMUVw4AAAe2QAXfpDwDH4bMAx9cAAMfhuQDH4bYAwNf8AAAB+ZABd+kPAM"
    "fhswDH1wAAx+G5AMfhtgDA2CwAAAIFkAF36Q8Ax+GzAMfXAADH4bkAx+G2AMDYKQAAAhGQAXfpDwDH4bMAx9cAAMfhuQDH4bYAwN"
    "gpAAACGZAAd+FAAMfXAAAAAiiQAXfXAADAaTcAx+GxAAAQAADH5RBAx+FYAAACLxAAd9cAAMDhMgAAAjNQADfXAAAAAm9QCHfmOs"
    "DH5qrAx+F7AMfhxQDH5VsAx+atAMfmO0DH5q8Ax+bUQMflW4DH5kXAx+FlAMfm5UDH5wlAx+VdwMfmUkDH5xHAx+b3QMflocDH5x"
    "pAx+csQMflpgDH5lbAx+c9QMfnc0DH5i7Ax+ZpIMfhmwDH56ZAx+HLAMfnsEDH5mpgx+e4wMfnzYAAApMQAXfojwDH6RBAx+kzwM"
    "fotCDH1wAAx+HcAAAClRABt+HRAMfpOkAAQAAAx+Z6TAAAEADFPuFAxT7hUAACm9AAN9cAAAACtNAB9+IaAMfpbgDH5olAx+ChwM"
    "fh7QDH1wAAwNf8AMDYLAAAAsYQALfXAADH4UAAx+aRAAACypAAN9cAAAACzlAAN9cAAAAC5VABN9cAAMfhuQDH4bYAx+ChAMfpEA"
    "AAAucQADfgoMAAAwWQAnfXAAAAC//wx+LQAMfiugDH4UAAx+aRQMfiswDH41gAx+CggMfpEAAAAxuQAjfXAAAAD//wx+LQAMfgoU"
    "//4AAAxT7hUMU+4UDH6RBAx+kQAAADIZAAN9cAAAADN9ACt9cAAMfjZwDH6RAAx+aRgMfiygAB4AAAx+aUgMfhswDH6Wigx+ISAM"
    "fpPQAAA1SQAHfh7QDH1wAAAANVkAI34bMAx+FAAMfmlQ//oAAAwNgWAMfhuQDH4bYAAgAAAMfmlgAAA3fQALfXAADH5paAx+LKAA"
    "ADeRAAt+laIMfoZEDH6T0AAAN6kAA34zcAAAOCkAB34gEAx9cAAAADn1AC99cAAMfh5gDH4bwAx+FDAMfiygDH5pbAx+G5AMfhtg"
    "//YAAAx+aawMfpWcDH5psAAAO/EAE35pqAx+LKAMfpPQABwAAAx9cAAAADwNAAN+H3AAADwZAAd+LQAMfh5gAAA91QATfi0ADH4e"
    "kAx+k9AMfh9wDH1wAAAAPfEAH34eYAx+LKAAJAAADH4bkP/TAAAMfhtgAAUAAAx+mcAAAD+ZAAt+HpAMfh7QDH1wAAAAP60AB35p"
    "tQx+k9AAAEFBAAt+LQAMfXAADH4e0AAAQVUAC35ptgx+abQMfh6QAABDAQAHfh7QDH1wAAAAQxEAG35ptQx+HpAMfh5gDH4soAAQ"
    "AAAMfhuQDH4bYAAAQzUAA36ZwAAARQUAI34e0Ax9cAAMfhuQDH4bYAx+HmAMfhQAAAHAAAx+abwMfpWiAABGzQALfXAADH4soAx+"
    "HtAAAEblAAd+UQQMfhQAAABLsQAHflU4DH5VjAAAWO0Av35coAx+XOQMfl0oDH5dbAx+XbAMfl30DH5eOAx+XnwMfl58DH5eOAx+"
    "XfQMfl2wDH5dbAx+XSgMflzkDH5coAx+XKAMfl7ADH5fBAx+X0gMfl+MDH5f0Ax+YCQMfmBoDH5grAx+YQAMfmFkDH5hmAx+YdwM"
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
    "DH91fAx/OLQMf3ZMDH7hsAAAgAAMf1IsDH84bAx/XMwMfzMgDH9l1AAAtVkAF3+CsAx/iuQMf41YDH+FAgx9cAAMfubwAAC1eQAj"
    "fuZADH+NwAx/gwwAAgAADH88uMAAAQAMf480DFPuFAxT7hUAALXpAAN9cAAAALhNAB9/kUwMfgocDA1/wAx9cAAMf44IDA2CwAAk"
    "AAAMfuhQAAC4sQADfXAAAAC6AQAbfXAADH7j0Ax+46AMfgoQDH+K4N////8MfgoMAAC8AQAffXAADH7cAAx/P4gMfvPgAAD//wx+"
    "9FAMfvWwDH8/jAAAvMkACn1wAAx+CggMf4oAAL5ZABt9cAAMftwADH8/kAAA//8MfvWwDH70UAx/P5QAAL9lABZ9cAAMfgoUDFPu"
    "FQxT7hQMf4rkDH+KAAC/uQADfXAAAADB3QAjfXAADH+K4AxkD0AMfueQDH+CwP/dAAAMDbSwDH8/wAwNsYAAAMIJAAdT7hUMfwEw"
    "AADD1QAHfuhQDH1wAAAAw+UAN1FcOAx/jxIMU+4VDH7jcAx+49AAGAAADH7joAARAAAMftwADH8/sP/6AAAMDYFgDH71UAx/P8QA"
    "AMQlAAMNc5AAAMW1AAd+6FAMfXAAAADFyQADfv5gAADGjQAHfuhQDH1wAAAAyC0AA31wAAAAyDkAD371UAAIAAAMfuPQDH+OCAAA"
    "ydEAG31wAAx+9VAABQAADH9/qgx/kA4AAQAADH7oUAAAypkAB37pkAx9cAAAAMsFAAN9cAAAAMydAAt9cAAMDVNwDH+OCAAAzZkA"
    "D31wAP//AAAMfujwDH7nkAAAzpUADw1TcAx9cAAMfuhQDH7nkAAA0BUAB37oUAx9cAAAANAlAAt+9bAMfvVQDH7cAAAA0VkAB37o"
    "UAx9cAAAANFpAAt+9bAMfueQDH+OCAAA0xEAB37oUAx9cAAAANMhACN+43AMfuPQABgAAAx+46AAEQAADH7cAAx/P+j/+gAADH71"
    "sAAA1I0AI38/1ACwAAQMf44I/0//+wx+55AMfvWwDH7cAAx/P9wMfufAAADWXQAHfuhQDH1wAAAA1m0AH371sAx+43AMfuPQABgA"
    "AAx+46AAEQAADH7cAAx/P+gAANgJAAd+6FAMfXAAAADYGQAHfuNwDH7j0AAA2CkAH37joAx+3AAMfz/oDH71sAx+55AMfvVQ/7gA"
    "AAwNdAAAANntACd/QHgMf5D2DH8xCAx9cAAMfvVQDH8/+Ax/kBoMfzGWAAMAAAx+58AAANsxAAd+6FAMfXAAAADbQQALfvWwDH7n"
    "wAx/jggAANx5AAd+6FAMfXAAAADciQATfuQADH7cMAx+6AAMfueQDH7nwAAA3lkAK37kAAx+3DAMfugADH9AqAx+49AMf0CqDH7j"
    "oAx/kCAABQAADH1wAAx+6FAAAN6NAAd/P5gMfvWwAADfxQAHfuhQDH1wAAAA39UAA38/mAAA4S0AG37kAAx+3DAMfueQDH71UAx9"
    "cAAMfuPQDH7joAAA4VUAA3+QFAAA4z0AB37oUAx9cAAAAONNAAN+58AAAONZAAd+49AMfuOgAADlIQATfuNQDH7jMAx+6FAMfXAA"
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
    "AAiMfntQDH1wAAABkGgAJIx+dlCMfnAgjH6JIIx+diAAFAAAjH518AADAACMfztojH6JgAABkcwAEIx+iYCMfnrADH1wAIx+e1AA"
    "AZHkAASMfnqQAAGR8AAEjH85KAABk7wACIx+e1AMfXAAAAGTzAAMjH56kIx+iSCMfnYgAAGT4AAMjH518AADAAAMDSpAAAGVUAAI"
    "jH57UAx9cAAAAZVoAASMfnqQAAGXCQAbfXAAjH85KIx+b/CMfokgjH6Z4L////+MfomAAAGXMAAEjH58kAABmEgAFIx+iYAMfXAA"
    "jH58kIx+orCMfntQAAGZrAAgjH52UIx+cCCMfnsAjH6JIAx9cAAMfuXAjH52IIx+dfAAAZnZAAcKU4CMfomAAAGbSAAIjH57UAx9"
    "cAAAAZtYAAyMfnqQjH85KIx+iYAAAZ0cAAiMfntQDH1wAAABncQABIx+epAAAZ85ABd9cACMfokgjH6bcAABgACMfomAjH57UAAB"
    "oQAACIx+e1AMfXAAAAGifAAIjH57UAx9cAAAAaKMAByMfomAjH56wIx/OSiMfm/wDH7mXP/6AAAMDYFgAAGjjAAIjH57UAx9cAAA"
    "AaOcAASMfnsAAAGlPQAbfXAAjH52UIx+cCCMfokgDA1ggIx+iYCMfnrAAAGnCAAIjH57UAx9cAAAAacYABCMfomAjH56kIx+fJAM"
    "fuYMAAGotAAEjH51oAABqMEAB31wAIx+fJAAAaokAAyMfnyQDH1wAIx+daAAAao5AANT7eAAAapQAAiMfnYgjH518AABqxwAGIx+"
    "e1AMfXAAjH52IIx+dfAABAAAjH56kAABt8kAB37YpAx+zWQAAbfpAAd+2MQMfs90AAG4CQAHftjkDH7PiAABuE0AE37ZKAx+2QQA"
    "AAAATH7ZKAx+2QQAAbitABN+2YgMftlUAAAAAEx+2YgMftlUAAG9PQADfti4AAG9TQADftjYAAG9XQADfuqAAAG9bQADfuz4AAG9"
    "fQADftj4AAG9jQADfvSUAAG9nQADfvTUAAG9rQADfvUUAAG9vQADfvVUAAG9zQADfvWUAAG93QADfvXUAAG97QADfvYUAAG9/QAD"
    "fufAAAG+DQADfvbkAAG+HQADfvjwAAG+LQADfvl4AAG+PQADfv1oAAG+TQADfv3wAAG+XQADfv54AAG+bQADfv+gAAG+fQADfwPQ"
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
    "4AACH1AABAx/QPAAAh9wAJgMf0D4DH7NMAx/QQoMfs0wDH9BHAx+zTAMf0EuDH7NMAx/QUAMfs0wDH9BUgx+zTAMf0FkDH7NMAx/"
    "QXYMfs0wDH9BiAx+zTAMf0GaDH7NMAx/QawMfs0wDH9Bvgx+zTAMf0HQDH7NMAx/QeIMfs0wDH9B9Ax+zTAMf0IGDH7NMAx/QhgM"
    "fs0wDH9CIgx+zTAMf0IsDH7NMAACISkAAQQAAiEzAAEEAAIhPQABAwACIUgADAZgBmEGYgaUBqsHIwACIkQABIx+GdAAAiN9ABd9"
    "cAAMfwXABAAAAAx+cAwACAAADAaTcAACJF0AB31wAAwGk3AAAigVAAMcMygAAihFAAN+9+gAAih9AAN+9+gAAikhABccMyhBxk5t"
    "DH8FwAQAAAAMfXAADH5wRAACKbUAD31wAAx/BcAEAAAADH5wDAACKh0AC31wAAx/BcAMBpNwAAIqiQADfnBAAAIq6QADfnBAAAIr"
    "cQADfnBAAAIsAQADfnBAAAIskQADfnBAAAItIQADfnBAAAIteQALfXAADH8C0ox+GdAAAi3RAAd/C0AMfXAAAAIucQALfXAADH8C"
    "YAx/AsIAAi6tAAN9cAAAAi7pAAN9cAAAAi81AAN9cAAAAi/RAAN9cAAAAjBxAAN9cAAAAjDtAA8Nzv4MfvwADH1wAAx/C0AAAjFB"
    "AAN9cAAAAjGRAAd/C0AMfXAAAAIxzQAHfwtADH1wAAACMhEAB31wAAx/C0AAAjJNAAd/C0AMfXAAAAIyoQALfwtADH1wAAx/AzwA"
    "AjMlABN9cAAMfwtADH8C8AxkD0CMfhmwAAIztQATfXAADH8LQAx/CzCMfhmwDH8C8AACM+0AB38LQIx/DnQAAjRxAA99cAAMfwtA"
    "DH8C8Ix+GbAAAjVNAA99cAAMfwtADH8C8Ix+GbAAAjWVAAd/C0AMfXAAAAI2AQALfwtADH1wAIx+FAAAAjY5AAN9cAAAAjZpAAN9"
    "cAAAAjahAAd9cAAMfwtAAAI2zQADfXAAAAI25QADU+4VAAI3FQADfXAAAAI3RQADfXAAAAI3gQALfwtADH1wWAxRXDgAAjg5ABd/"
    "C0CMfhnQDH1wAIx+GjCMfhoADA1/wAACOPkAF38LQIx+GdAMfXAAjH4aMIx+GgAMDYLAAAI5uQAXfwtAjH4Z0Ax9cACMfhowjH4a"
    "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"
    "IGAMfXA+AAJ8HAAEjH5usAACgdEAf37VUAx+c5gMftVaDH5zmAx+1WQMfnOYDH7Vbgx+c5gMftV4DH5zmAx+1YIMfnOYDH7VjAx+"
    "c5gMftWWDH5zmEx+1ZYMfnOYTH7VjAx+c5hMftWCDH5zmEx+1XgMfnOYTH7Vbgx+c5hMftVkDH5zmEx+1VoMfnOYTH7VUAx+c5gA"
    "Aod5AAN+hKAAAoeJAAN+hVAAAoeZAAN+hvgAAoepAAN+idwAAoe5AAN+iCwAAofJAAN+jmwAAofZAAN+ltwAAofpAAN+nXAAAof5"
    "AAN+s8AAAogJAAN+t8gAAogZAAN+u9AAAogpAAN+v9gAAog5AAN+x0AAAohJAAN+yMgAAohZAAN+ymQAAohpAAN+ynQAAoh5AAN+"
    "yoQAAoiJAAN+ypQAAoiZAAN+kEAAAoipAAN+irQAAoi5AAN+i5wAAojJAAN+jMQAAojZAAN+yrgAAojpAAN+ysgAAoj5AAN+ytgA"
    "AokJAAN+yugAAokZAAN+zWQAAokpAAN+zZQAAok5AAN+zcQAAolJAAN+zuQAAolZAAN+0AQAAolpAAN+ziQAAol5AAN+z0QAAomJ"
    "AAN+0EwAAomZAAN+zoQAAompAAN+z6QAAom5AAN+0JQAAonJAAN+1zgAAonZAAN+14AAAonpAAN+1aAAAon5AAN+18gAAooJAAN+"
    "1igAAooZAAN+2dAAAoopAAN+1rAAAoo5AAN+c7AAAopJAAN+3CAAAopZAAN+3KgAApLBAAd+hIwMfnM8AAKTcQB/foSwDH5wQAx+"
    "hLoMfnBADH6ExAx+cEAMfoTODH5wQAx+hNgMfnBADH6E4gx+cEAMfoTsDH5wQAx+hPYMfnBADH6FAAx+cEAMfoUKDH5wQAx+hRQM"
    "fnBADH6FHgx+cEAMfoUoDH5wQAx+hTIMfnBADH6FPAx+cEAMfoVGDH5wQAAClRkAf36F2Ax+c2AMfoXqDH5zYAx+hfwMfnNgDH6G"
    "Dgx+c2AMfoYgDH5zYAx+hjIMfnNgDH6GRAx+c2AMfoZWDH5zYAx+hmgMfnNgDH6Gegx+c2AMfoaMDH5zYAx+hp4MfnNgDH6GsAx+"
    "c2AMfobCDH5zYAx+htQMfnNgDH6G5gx+c2AAApZNAQd+h4AMfnOEDH6Higx+c4QMfoeUDH5zhAx+h54MfnOEDH6HqAx+c4QMfoey"
    "DH5zhAx+h7wMfnOEDH6Hxgx+c4QMfofQDH5zhAx+h9oMfnOEDH6H5Ax+c4QMfofuDH5zhAx+h/gMfnOEDH6IAgx+c4QMfogMDH5z"
    "hAx+iBYMfnOEDH6IIAx+c4RMfogWDH5zhEx+iAwMfnOETH6IAgx+c4RMfof4DH5zhEx+h+4MfnOETH6H5Ax+c4RMfofaDH5zhEx+"
    "h9AMfnOETH6Hxgx+c4RMfoe8DH5zhEx+h7IMfnOETH6HqAx+c4RMfoeeDH5zhEx+h5QMfnOETH6Higx+c4RMfoeADH5zhAACl/0A"
    "f36JPAx+cEAMfolGDH5wQAx+iVAMfnBADH6JWgx+cEAMfolkDH5wQAx+iW4MfnBADH6JeAx+cEAMfomCDH5wQAx+iYwMfnBADH6J"
    "lgx+cEAMfomgDH5wQAx+iaoMfnBADH6JtAx+cEAMfom+DH5wQAx+icgMfnBADH6J0gx+cEAAApjVAD9+imQMfnBADH6Kbgx+cEAM"
    "fop4DH5wQAx+ioIMfnBADH6KjAx+cEAMfoqWDH5wQAx+iqAMfnBADH6Kqgx+cEAAApm9AH9+ivwMfnBADH6LBgx+cEAMfosQDH5w"
    "QAx+ixoMfnBADH6LJAx+cEAMfosuDH5wQAx+izgMfnBADH6LQgx+cEAMfotMDH5wQAx+i1YMfnBADH6LYAx+cEAMfotqDH5wQAx+"
    "i3QMfnBADH6Lfgx+cEAMfouIDH5wQAx+i5IMfnBAAAKa5QB/fowkDH5wQAx+jC4MfnBADH6MOAx+cEAMfoxCDH5wQAx+jEwMfnBA"
    "DH6MVgx+cEAMfoxgDH5wQAx+jGoMfnBADH6MdAx+cEAMfox+DH5wQAx+jIgMfnBADH6Mkgx+cEAMfoycDH5wQAx+jKYMfnBADH6M"
    "sAx+cEAMfoy6DH5wQAACnI0Af36NTAx+cEAMfo1eDH5wQAx+jXAMfnBADH6Nggx+cEAMfo2UDH5wQAx+jaYMfnBADH6NuAx+cEAM"
    "fo3KDH5wQAx+jdwMfnBADH6N7gx+cEAMfo4ADH5wQAx+jhIMfnBADH6OJAx+cEAMfo42DH5wQAx+jkgMfnBADH6OWgx+cEAAAp5h"
    "Af9+jvQMfu94DH6O/gx+75wMfo8IDH7vwAx+jxIMfu/kDH6PHAx+8AgMfo8mDH7wLAx+jzAMfvBQDH6POgx+8HQMfo9EDH7wmAx+"
    "j04MfvC8DH6PWAx+8OAMfo9iDH7xBAx+j2wMfvEoDH6Pdgx+8UwMfo+ADH7xcAx+j4oMfvGUDH6PlAx+8bgMfo+eDH7x3Ax+j6gM"
    "fvIADH6Psgx+8iQMfo+8DH7ySAx+j8YMfvJsDH6P0Ax+8pAMfo/aDH7ytAx+j+QMfvLYDH6P7gx+8vwMfo/4DH7zIAx+kAIMfvNE"
    "DH6QDAx+82gMfpAWDH7zjAx+kCAMfvOwDH6QKgx+89QMfpA0DH7z+Ex+kCoMfvPUTH6QIAx+87BMfpAWDH7zjEx+kAwMfvNoTH6Q"
    "Agx+80RMfo/4DH7zIEx+j+4MfvL8TH6P5Ax+8thMfo/aDH7ytEx+j9AMfvKQTH6Pxgx+8mxMfo+8DH7ySEx+j7IMfvIkTH6PqAx+"
    "8gBMfo+eDH7x3Ex+j5QMfvG4TH6Pigx+8ZRMfo+ADH7xcEx+j3YMfvFMTH6PbAx+8ShMfo9iDH7xBEx+j1gMfvDgTH6PTgx+8LxM"
    "fo9EDH7wmEx+jzoMfvB0TH6PMAx+8FBMfo8mDH7wLEx+jxwMfvAITH6PEgx+7+RMfo8IDH7vwEx+jv4Mfu+cAAKk/QP/fpJIDH5w"
    "QAx+kloMfnBADH6SbAx+cEAMfpJ+DH5wQAx+kpAMfnBADH6Sogx+cEAMfpK0DH5wQAx+ksYMfnBADH6S2Ax+cEAMfpLqDH5wQAx+"
    "kvwMfnBADH6TDgx+cEAMfpMgDH5wQAx+kzIMfnBADH6TRAx+cEAMfpNWDH5wQAx+k2gMfnBADH6Tegx+cEAMfpOMDH5wQAx+k54M"
    "fnBADH6TsAx+cEAMfpPCDH5wQAx+k9QMfnBADH6T5gx+cEAMfpP4DH5wQAx+lAoMfnBADH6UHAx+cEAMfpQuDH5wQAx+lEAMfnBA"
    "DH6UUgx+cEAMfpRkDH5wQAx+lHYMfnBADH6UiAx+cEAMfpSaDH5wQAx+lKwMfnBADH6Uvgx+cEAMfpTQDH5wQAx+lOIMfnBADH6U"
    "9Ax+cEAMfpUGDH5wQAx+lRgMfnBADH6VKgx+cEAMfpU8DH5wQAx+lU4MfnBADH6VYAx+cEAMfpVyDH5wQAx+lYQMfnBADH6Vlgx+"
    "cEAMfpWoDH5wQAx+lboMfnBADH6VzAx+cEAMfpXeDH5wQAx+lfAMfnBADH6WAgx+cEAMfpYUDH5wQAx+liYMfnBADH6WOAx+cEAM"
    "fpZKDH5wQAx+llwMfnBADH6Wbgx+cEAMfpaADH5wQAx+lpIMfnBADH6WpAx+cEAMfpa2DH5wQAx+lsgMfnBATH6Wtgx+cEBMfpak"
    "DH5wQEx+lpIMfnBATH6WgAx+cEBMfpZuDH5wQEx+llwMfnBATH6WSgx+cEBMfpY4DH5wQEx+liYMfnBATH6WFAx+cEBMfpYCDH5w"
    "QEx+lfAMfnBATH6V3gx+cEBMfpXMDH5wQEx+lboMfnBATH6VqAx+cEBMfpWWDH5wQEx+lYQMfnBATH6Vcgx+cEBMfpVgDH5wQEx+"
    "lU4MfnBATH6VPAx+cEBMfpUqDH5wQEx+lRgMfnBATH6VBgx+cEBMfpT0DH5wQEx+lOIMfnBATH6U0Ax+cEBMfpS+DH5wQEx+lKwM"
    "fnBATH6Umgx+cEBMfpSIDH5wQEx+lHYMfnBATH6UZAx+cEBMfpRSDH5wQEx+lEAMfnBATH6ULgx+cEBMfpQcDH5wQEx+lAoMfnBA"
    "TH6T+Ax+cEBMfpPmDH5wQEx+k9QMfnBATH6Twgx+cEBMfpOwDH5wQEx+k54MfnBATH6TjAx+cEBMfpN6DH5wQEx+k2gMfnBATH6T"
    "Vgx+cEBMfpNEDH5wQEx+kzIMfnBATH6TIAx+cEBMfpMODH5wQEx+kvwMfnBATH6S6gx+cEBMfpLYDH5wQEx+ksYMfnBATH6StAx+"
    "cEBMfpKiDH5wQEx+kpAMfnBATH6Sfgx+cEBMfpJsDH5wQEx+kloMfnBAAAKrkQP/fprkDH7dMAx+mu4Mft1UDH6a+Ax+3XgMfpsC"
    "DH7dnAx+mwwMft3ADH6bFgx+3eQMfpsgDH7eCAx+myoMft4sDH6bNAx+3lAMfps+DH7edAx+m0gMft6YDH6bUgx+3rwMfptcDH7e"
    "4Ax+m2YMft8EDH6bcAx+3ygMfpt6DH7fTAx+m4QMft9wDH6bjgx+35QMfpuYDH7fuAx+m6IMft/cDH6brAx+4AAMfpu2DH7gJAx+"
    "m8AMfuBIDH6bygx+4GwMfpvUDH7gkAx+m94MfuC0DH6b6Ax+4NgMfpvyDH7g/Ax+m/wMfuEgDH6cBgx+4UQMfpwQDH7haAx+nBoM"
    "fuGMDH6cJAx+4bAMfpwuDH7h1Ax+nDgMfuH4DH6cQgx+4hwMfpxMDH7iQAx+nFYMfuJkDH6cYAx+4ogMfpxqDH7irAx+nHQMfuLQ"
    "DH6cfgx+4vQMfpyIDH7jGAx+nJIMfuM8DH6cnAx+42AMfpymDH7jhAx+nLAMfuOoDH6cugx+48wMfpzEDH7j8Ax+nM4MfuQUDH6c"
    "2Ax+5DgMfpziDH7kXAx+nOwMfuSADH6c9gx+5KQMfp0ADH7kyAx+nQoMfuTsDH6dFAx+5RAMfp0eDH7lNAx+nSgMfuVYDH6dMgx+"
    "5XwMfp08DH7loAx+nUYMfuXEDH6dUAx+5egMfp1aDH7mDAx+nWQMfuYwTH6dWgx+5gxMfp1QDH7l6Ex+nUYMfuXETH6dPAx+5aBM"
    "fp0yDH7lfEx+nSgMfuVYTH6dHgx+5TRMfp0UDH7lEEx+nQoMfuTsTH6dAAx+5MhMfpz2DH7kpEx+nOwMfuSATH6c4gx+5FxMfpzY"
    "DH7kOEx+nM4MfuQUTH6cxAx+4/BMfpy6DH7jzEx+nLAMfuOoTH6cpgx+44RMfpycDH7jYEx+nJIMfuM8TH6ciAx+4xhMfpx+DH7i"
    "9Ex+nHQMfuLQTH6cagx+4qxMfpxgDH7iiEx+nFYMfuJkTH6cTAx+4kBMfpxCDH7iHEx+nDgMfuH4TH6cLgx+4dRMfpwkDH7hsEx+"
    "nBoMfuGMTH6cEAx+4WhMfpwGDH7hREx+m/wMfuEgTH6b8gx+4PxMfpvoDH7g2Ex+m94MfuC0TH6b1Ax+4JBMfpvKDH7gbEx+m8AM"
    "fuBITH6btgx+4CRMfpusDH7gAEx+m6IMft/cTH6bmAx+37hMfpuODH7flEx+m4QMft9wTH6begx+30xMfptwDH7fKEx+m2YMft8E"
    "TH6bXAx+3uBMfptSDH7evEx+m0gMft6YTH6bPgx+3nRMfps0DH7eUEx+myoMft4sTH6bIAx+3ghMfpsWDH7d5Ex+mwwMft3ATH6b"
    "Agx+3ZxMfpr4DH7deEx+mu4Mft1UAALB4QP/fqF4DH7mVAx+oYoMfuZ4DH6hnAx+5pwMfqGuDH7mwAx+ocAMfubkDH6h0gx+5wgM"
    "fqHkDH7nLAx+ofYMfudQDH6iCAx+53QMfqIaDH7nmAx+oiwMfue8DH6iPgx+5+AMfqJQDH7oBAx+omIMfugoDH6idAx+6EwMfqKG"
    "DH7ocAx+opgMfuiUDH6iqgx+6LgMfqK8DH7o3Ax+os4MfukADH6i4Ax+6SQMfqLyDH7pSAx+owQMfulsDH6jFgx+6ZAMfqMoDH7p"
    "tAx+ozoMfunYDH6jTAx+6fwMfqNeDH7qIAx+o3AMfupEDH6jggx+6mgMfqOUDH7qjAx+o6YMfuqwDH6juAx+6tQMfqPKDH7q+Ax+"
    "o9wMfuscDH6j7gx+60AMfqQADH7rZAx+pBIMfuuIDH6kJAx+66wMfqQ2DH7r0Ax+pEgMfuv0DH6kWgx+7BgMfqRsDH7sPAx+pH4M"
    "fuxgDH6kkAx+7IQMfqSiDH7sqAx+pLQMfuzMDH6kxgx+7PAMfqTYDH7tFAx+pOoMfu04DH6k/Ax+7VwMfqUODH7tgAx+pSAMfu2k"
    "DH6lMgx+7cgMfqVEDH7t7Ax+pVYMfu4QDH6laAx+7jQMfqV6DH7uWAx+pYwMfu58DH6lngx+7qAMfqWwDH7uxAx+pcIMfu7oDH6l"
    "1Ax+7wwMfqXmDH7vMAx+pfgMfu9UTH6l5gx+7zBMfqXUDH7vDEx+pcIMfu7oTH6lsAx+7sRMfqWeDH7uoEx+pYwMfu58TH6legx+"
    "7lhMfqVoDH7uNEx+pVYMfu4QTH6lRAx+7exMfqUyDH7tyEx+pSAMfu2kTH6lDgx+7YBMfqT8DH7tXEx+pOoMfu04TH6k2Ax+7RRM"
    "fqTGDH7s8Ex+pLQMfuzMTH6kogx+7KhMfqSQDH7shEx+pH4MfuxgTH6kbAx+7DxMfqRaDH7sGEx+pEgMfuv0TH6kNgx+69BMfqQk"
    "DH7rrEx+pBIMfuuITH6kAAx+62RMfqPuDH7rQEx+o9wMfuscTH6jygx+6vhMfqO4DH7q1Ex+o6YMfuqwTH6jlAx+6oxMfqOCDH7q"
    "aEx+o3AMfupETH6jXgx+6iBMfqNMDH7p/Ex+ozoMfunYTH6jKAx+6bRMfqMWDH7pkEx+owQMfulsTH6i8gx+6UhMfqLgDH7pJEx+"
    "os4MfukATH6ivAx+6NxMfqKqDH7ouEx+opgMfuiUTH6ihgx+6HBMfqJ0DH7oTEx+omIMfugoTH6iUAx+6ARMfqI+DH7n4Ex+oiwM"
    "fue8TH6iGgx+55hMfqIIDH7ndEx+ofYMfudQTH6h5Ax+5yxMfqHSDH7nCEx+ocAMfubkTH6hrgx+5sBMfqGcDH7mnEx+oYoMfuZ4"
    "AALF6QP/fqYKDH7mVAx+phwMfuZ4DH6mLgx+5pwMfqZADH7mwAx+plIMfubkDH6mZAx+5wgMfqZ2DH7nLAx+pogMfudQDH6mmgx+"
    "53QMfqasDH7nmAx+pr4Mfue8DH6m0Ax+5+AMfqbiDH7oBAx+pvQMfugoDH6nBgx+6EwMfqcYDH7ocAx+pyoMfuiUDH6nPAx+6LgM"
    "fqdODH7o3Ax+p2AMfukADH6ncgx+6SQMfqeEDH7pSAx+p5YMfulsDH6nqAx+6ZAMfqe6DH7ptAx+p8wMfunYDH6n3gx+6fwMfqfw"
    "DH7qIAx+qAIMfupEDH6oFAx+6mgMfqgmDH7qjAx+qDgMfuqwDH6oSgx+6tQMfqhcDH7q+Ax+qG4MfuscDH6ogAx+60AMfqiSDH7r"
    "ZAx+qKQMfuuIDH6otgx+66wMfqjIDH7r0Ax+qNoMfuv0DH6o7Ax+7BgMfqj+DH7sPAx+qRAMfuxgDH6pIgx+7IQMfqk0DH7sqAx+"
    "qUYMfuzMDH6pWAx+7PAMfqlqDH7tFAx+qXwMfu04DH6pjgx+7VwMfqmgDH7tgAx+qbIMfu2kDH6pxAx+7cgMfqnWDH7t7Ax+qegM"
    "fu4QDH6p+gx+7jQMfqoMDH7uWAx+qh4Mfu58DH6qMAx+7qAMfqpCDH7uxAx+qlQMfu7oDH6qZgx+7wwMfqp4DH7vMAx+qooMfu9U"
    "TH6qeAx+7zBMfqpmDH7vDEx+qlQMfu7oTH6qQgx+7sRMfqowDH7uoEx+qh4Mfu58TH6qDAx+7lhMfqn6DH7uNEx+qegMfu4QTH6p"
    "1gx+7exMfqnEDH7tyEx+qbIMfu2kTH6poAx+7YBMfqmODH7tXEx+qXwMfu04TH6pagx+7RRMfqlYDH7s8Ex+qUYMfuzMTH6pNAx+"
    "7KhMfqkiDH7shEx+qRAMfuxgTH6o/gx+7DxMfqjsDH7sGEx+qNoMfuv0TH6oyAx+69BMfqi2DH7rrEx+qKQMfuuITH6okgx+62RM"
    "fqiADH7rQEx+qG4MfuscTH6oXAx+6vhMfqhKDH7q1Ex+qDgMfuqwTH6oJgx+6oxMfqgUDH7qaEx+qAIMfupETH6n8Ax+6iBMfqfe"
    "DH7p/Ex+p8wMfunYTH6nugx+6bRMfqeoDH7pkEx+p5YMfulsTH6nhAx+6UhMfqdyDH7pJEx+p2AMfukATH6nTgx+6NxMfqc8DH7o"
    "uEx+pyoMfuiUTH6nGAx+6HBMfqcGDH7oTEx+pvQMfugoTH6m4gx+6ARMfqbQDH7n4Ex+pr4Mfue8TH6mrAx+55hMfqaaDH7ndEx+"
    "pogMfudQTH6mdgx+5yxMfqZkDH7nCEx+plIMfubkTH6mQAx+5sBMfqYuDH7mnEx+phwMfuZ4AALJ8QP/fqqcDH7mVAx+qq4MfuZ4"
    "DH6qwAx+5pwMfqrSDH7mwAx+quQMfubkDH6q9gx+5wgMfqsIDH7nLAx+qxoMfudQDH6rLAx+53QMfqs+DH7nmAx+q1AMfue8DH6r"
    "Ygx+5+AMfqt0DH7oBAx+q4YMfugoDH6rmAx+6EwMfquqDH7ocAx+q7wMfuiUDH6rzgx+6LgMfqvgDH7o3Ax+q/IMfukADH6sBAx+"
    "6SQMfqwWDH7pSAx+rCgMfulsDH6sOgx+6ZAMfqxMDH7ptAx+rF4MfunYDH6scAx+6fwMfqyCDH7qIAx+rJQMfupEDH6spgx+6mgM"
    "fqy4DH7qjAx+rMoMfuqwDH6s3Ax+6tQMfqzuDH7q+Ax+rQAMfuscDH6tEgx+60AMfq0kDH7rZAx+rTYMfuuIDH6tSAx+66wMfq1a"
    "DH7r0Ax+rWwMfuv0DH6tfgx+7BgMfq2QDH7sPAx+raIMfuxgDH6ttAx+7IQMfq3GDH7sqAx+rdgMfuzMDH6t6gx+7PAMfq38DH7t"
    "FAx+rg4Mfu04DH6uIAx+7VwMfq4yDH7tgAx+rkQMfu2kDH6uVgx+7cgMfq5oDH7t7Ax+rnoMfu4QDH6ujAx+7jQMfq6eDH7uWAx+"
    "rrAMfu58DH6uwgx+7qAMfq7UDH7uxAx+ruYMfu7oDH6u+Ax+7wwMfq8KDH7vMAx+rxwMfu9UTH6vCgx+7zBMfq74DH7vDEx+ruYM"
    "fu7oTH6u1Ax+7sRMfq7CDH7uoEx+rrAMfu58TH6ungx+7lhMfq6MDH7uNEx+rnoMfu4QTH6uaAx+7exMfq5WDH7tyEx+rkQMfu2k"
    "TH6uMgx+7YBMfq4gDH7tXEx+rg4Mfu04TH6t/Ax+7RRMfq3qDH7s8Ex+rdgMfuzMTH6txgx+7KhMfq20DH7shEx+raIMfuxgTH6t"
    "kAx+7DxMfq1+DH7sGEx+rWwMfuv0TH6tWgx+69BMfq1IDH7rrEx+rTYMfuuITH6tJAx+62RMfq0SDH7rQEx+rQAMfuscTH6s7gx+"
    "6vhMfqzcDH7q1Ex+rMoMfuqwTH6suAx+6oxMfqymDH7qaEx+rJQMfupETH6sggx+6iBMfqxwDH7p/Ex+rF4MfunYTH6sTAx+6bRM"
    "fqw6DH7pkEx+rCgMfulsTH6sFgx+6UhMfqwEDH7pJEx+q/IMfukATH6r4Ax+6NxMfqvODH7ouEx+q7wMfuiUTH6rqgx+6HBMfquY"
    "DH7oTEx+q4YMfugoTH6rdAx+6ARMfqtiDH7n4Ex+q1AMfue8TH6rPgx+55hMfqssDH7ndEx+qxoMfudQTH6rCAx+5yxMfqr2DH7n"
    "CEx+quQMfubkTH6q0gx+5sBMfqrADH7mnEx+qq4MfuZ4AALN+QP/fq8uDH7mVAx+r0AMfuZ4DH6vUgx+5pwMfq9kDH7mwAx+r3YM"
    "fubkDH6viAx+5wgMfq+aDH7nLAx+r6wMfudQDH6vvgx+53QMfq/QDH7nmAx+r+IMfue8DH6v9Ax+5+AMfrAGDH7oBAx+sBgMfugo"
    "DH6wKgx+6EwMfrA8DH7ocAx+sE4MfuiUDH6wYAx+6LgMfrByDH7o3Ax+sIQMfukADH6wlgx+6SQMfrCoDH7pSAx+sLoMfulsDH6w"
    "zAx+6ZAMfrDeDH7ptAx+sPAMfunYDH6xAgx+6fwMfrEUDH7qIAx+sSYMfupEDH6xOAx+6mgMfrFKDH7qjAx+sVwMfuqwDH6xbgx+"
    "6tQMfrGADH7q+Ax+sZIMfuscDH6xpAx+60AMfrG2DH7rZAx+scgMfuuIDH6x2gx+66wMfrHsDH7r0Ax+sf4Mfuv0DH6yEAx+7BgM"
    "frIiDH7sPAx+sjQMfuxgDH6yRgx+7IQMfrJYDH7sqAx+smoMfuzMDH6yfAx+7PAMfrKODH7tFAx+sqAMfu04DH6ysgx+7VwMfrLE"
    "DH7tgAx+stYMfu2kDH6y6Ax+7cgMfrL6DH7t7Ax+swwMfu4QDH6zHgx+7jQMfrMwDH7uWAx+s0IMfu58DH6zVAx+7qAMfrNmDH7u"
    "xAx+s3gMfu7oDH6zigx+7wwMfrOcDH7vMAx+s64Mfu9UTH6znAx+7zBMfrOKDH7vDEx+s3gMfu7oTH6zZgx+7sRMfrNUDH7uoEx+"
    "s0IMfu58TH6zMAx+7lhMfrMeDH7uNEx+swwMfu4QTH6y+gx+7exMfrLoDH7tyEx+stYMfu2kTH6yxAx+7YBMfrKyDH7tXEx+sqAM"
    "fu04TH6yjgx+7RRMfrJ8DH7s8Ex+smoMfuzMTH6yWAx+7KhMfrJGDH7shEx+sjQMfuxgTH6yIgx+7DxMfrIQDH7sGEx+sf4Mfuv0"
    "TH6x7Ax+69BMfrHaDH7rrEx+scgMfuuITH6xtgx+62RMfrGkDH7rQEx+sZIMfuscTH6xgAx+6vhMfrFuDH7q1Ex+sVwMfuqwTH6x"
    "Sgx+6oxMfrE4DH7qaEx+sSYMfupETH6xFAx+6iBMfrECDH7p/Ex+sPAMfunYTH6w3gx+6bRMfrDMDH7pkEx+sLoMfulsTH6wqAx+"
    "6UhMfrCWDH7pJEx+sIQMfukATH6wcgx+6NxMfrBgDH7ouEx+sE4MfuiUTH6wPAx+6HBMfrAqDH7oTEx+sBgMfugoTH6wBgx+6ARM"
    "fq/0DH7n4Ex+r+IMfue8TH6v0Ax+55hMfq++DH7ndEx+r6wMfudQTH6vmgx+5yxMfq+IDH7nCEx+r3YMfubkTH6vZAx+5sBMfq9S"
    "DH7mnEx+r0AMfuZ4AALVYQF/fsPgDH70HAx+w/IMfvQwDH7EBAx+9EQMfsQWDH70WAx+xCgMfvRsDH7EOgx+9IAMfsRMDH70lAx+"
    "xF4MfvSoDH7EcAx+9LwMfsSCDH700Ax+xJQMfvTkDH7Epgx+9PgMfsS4DH71DAx+xMoMfvUgDH7E3Ax+9TQMfsTuDH71SAx+xQAM"
    "fvVcDH7FEgx+9XAMfsUkDH71hAx+xTYMfvWYDH7FSAx+9awMfsVaDH71wAx+xWwMfvXUDH7Ffgx+9egMfsWQDH71/Ax+xaIMfvYQ"
    "DH7FtAx+9iQMfsXGDH72OAx+xdgMfvZMDH7F6gx+9mAMfsX8DH72dAx+xg4MfvaIDH7GIAx+9pwMfsYyDH72sAx+xkQMfvbEDH7G"
    "Vgx+9tgMfsZoDH727Ax+xnoMfvcADH7GjAx+9xQMfsaeDH73KAx+xrAMfvc8DH7Gwgx+91AMfsbUDH73ZAx+xuYMfvd4DH7G+Ax+"
    "94wMfscKDH73oAx+xxwMfve0DH7HLgx+98gAAtbpAX9+w+AMfvQcTH7D8gx+9DBMfsQEDH70REx+xBYMfvRYTH7EKAx+9GxMfsQ6"
    "DH70gEx+xEwMfvSUTH7EXgx+9KhMfsRwDH70vEx+xIIMfvTQTH7ElAx+9ORMfsSmDH70+Ex+xLgMfvUMTH7Eygx+9SBMfsTcDH71"
    "NEx+xO4MfvVITH7FAAx+9VxMfsUSDH71cEx+xSQMfvWETH7FNgx+9ZhMfsVIDH71rEx+xVoMfvXATH7FbAx+9dRMfsV+DH716Ex+"
    "xZAMfvX8TH7Fogx+9hBMfsW0DH72JEx+xcYMfvY4TH7F2Ax+9kxMfsXqDH72YEx+xfwMfvZ0TH7GDgx+9ohMfsYgDH72nEx+xjIM"
    "fvawTH7GRAx+9sRMfsZWDH722Ex+xmgMfvbsTH7Gegx+9wBMfsaMDH73FEx+xp4MfvcoTH7GsAx+9zxMfsbCDH73UEx+xtQMfvdk"
    "TH7G5gx+93hMfsb4DH73jEx+xwoMfvegTH7HHAx+97RMfscuDH73yAAC2IUAB37KUAx+cEAAAtiVAAd+ylAMfnBAAALYpQAHfspa"
    "DH5wQAAC2LUAB37KWgx+cEAAAtjZAAd+yqQMfnBAAALY6QAHfsqkDH5wQAAC2PkAB37Krgx+cEAAAtkJAAd+yq4MfnBAAALbhQAn"
    "fsr4DH5znAx+ywIMfnOcDH7LDAx+c5wMfssWDH5znAx+yyAMfnOcAALbtQAnfsr4DH5znEx+ywIMfnOcTH7LDAx+c5xMfssWDH5z"
    "nEx+yyAMfnOcAALb5QBXfssqDH5znAx+yzQMfnOcDH7LPgx+c5wMfstIDH5znAx+y1IMfnOcDH7LXAx+c5wMfstmDH5znAx+y3AM"
    "fnOcDH7Legx+c5wMfsuEDH5znAx+y44MfnOcAALcRQBXfsuYDH5znAx+y6IMfnOcDH7LrAx+c5wMfsu2DH5znAx+y8AMfnOcDH7L"
    "ygx+c5wMfsvUDH5znAx+y94MfnOcDH7L6Ax+c5wMfsvyDH5znAx+y/wMfnOcAALcpQBXfswGDH5znAx+zBAMfnOcDH7MGgx+c5wM"
    "fswkDH5znAx+zC4MfnOcDH7MOAx+c5wMfsxCDH5znAx+zEwMfnOcDH7MVgx+c5wMfsxgDH5znAx+zGoMfnOcAALdBQBXfssqDH5z"
    "nEx+yzQMfnOcTH7LPgx+c5xMfstIDH5znEx+y1IMfnOcTH7LXAx+c5xMfstmDH5znEx+y3AMfnOcTH7Legx+c5xMfsuEDH5znEx+"
    "y44MfnOcAALdZQBXfsuYDH5znEx+y6IMfnOcTH7LrAx+c5xMfsu2DH5znEx+y8AMfnOcTH7Lygx+c5xMfsvUDH5znEx+y94MfnOc"
    "TH7L6Ax+c5xMfsvyDH5znEx+y/wMfnOcAALdxQBXfswGDH5znEx+zBAMfnOcTH7MGgx+c5xMfswkDH5znEx+zC4MfnOcTH7MOAx+"
    "c5xMfsxCDH5znEx+zEwMfnOcTH7MVgx+c5xMfsxgDH5znEx+zGoMfnOcAALeJQA/fsx0DH5wQAx+zH4MfnBADH7MiAx+cEAMfsyS"
    "DH5wQAx+zJwMfnBADH7Mpgx+cEAMfsywDH5wQAx+zLoMfnBAAALebQA/fszEDH5wQAx+zM4MfnBADH7M2Ax+cEAMfsziDH5wQAx+"
    "zOwMfnBADH7M9gx+cEAMfs0ADH5wQAx+zQoMfnBAAALetQA/fs0UDH5wQAx+zR4MfnBADH7NKAx+cEAMfs0yDH5wQAx+zTwMfnBA"
    "DH7NRgx+cEAMfs1QDH5wQAx+zVoMfnBAAALjwQB/ftF8DH5zmAx+0YYMfnOYDH7RkAx+c5gMftGaDH5zmAx+0aQMfnOYDH7Rrgx+"
    "c5gMftG4DH5zmAx+0cIMfnOYDH7RzAx+c5gMftHWDH5zmAx+0eAMfnOYDH7R6gx+c5gMftH0DH5zmAx+0f4MfnOYDH7SCAx+c5gM"
    "ftISDH5zmAAC5EkAf37TZgx+c5gMftNwDH5zmAx+03oMfnOYDH7ThAx+c5gMftOODH5zmAx+05gMfnOYDH7Togx+c5gMftOsDH5z"
    "mAx+07YMfnOYDH7TwAx+c5gMftPKDH5zmAx+09QMfnOYDH7T3gx+c5gMftPoDH5zmAx+0/IMfnOYDH7T/Ax+c5gAAuTRAH9+1LAM"
    "fnOYDH7Uugx+c5gMftTEDH5zmAx+1M4MfnOYDH7U2Ax+c5gMftTiDH5zmAx+1OwMfnOYDH7U9gx+c5gMftUADH5zmAx+1QoMfnOY"
    "DH7VFAx+c5gMftUeDH5zmAx+1SgMfnOYDH7VMgx+c5gMftU8DH5zmAx+1UYMfnOYAALlWQA/ftDcDH5zmAx+0OYMfnOYDH7Q8Ax+"
    "c5gMftD6DH5zmAx+0QQMfnOYDH7RDgx+c5gMftEYDH5zmAx+0SIMfnOYAALloQA/ftEsDH5zmAx+0TYMfnOYDH7RQAx+c5gMftFK"
    "DH5zmAx+0VQMfnOYDH7RXgx+c5gMftFoDH5zmAx+0XIMfnOYAALl6QH/ftIcDH5zmAx+0iYMfnOYDH7SMAx+c5gMftI6DH5zmAx+"
    "0kQMfnOYDH7STgx+c5gMftJYDH5zmAx+0mIMfnOYDH7SbAx+c5gMftJ2DH5zmAx+0oAMfnOYDH7Sigx+c5gMftKUDH5zmAx+0p4M"
    "fnOYDH7SqAx+c5gMftKyDH5zmAx+0rwMfnOYDH7Sxgx+c5gMftLQDH5zmAx+0toMfnOYDH7S5Ax+c5gMftLuDH5zmAx+0vgMfnOY"
    "DH7TAgx+c5gMftMMDH5zmAx+0xYMfnOYDH7TIAx+c5gMftMqDH5zmAx+0zQMfnOYDH7TPgx+c5gMftNIDH5zmAx+01IMfnOYDH7T"
    "XAx+c5hMftNSDH5zmEx+00gMfnOYTH7TPgx+c5hMftM0DH5zmEx+0yoMfnOYTH7TIAx+c5hMftMWDH5zmEx+0wwMfnOYTH7TAgx+"
    "c5hMftL4DH5zmEx+0u4MfnOYTH7S5Ax+c5hMftLaDH5zmEx+0tAMfnOYTH7Sxgx+c5hMftK8DH5zmEx+0rIMfnOYTH7SqAx+c5hM"
    "ftKeDH5zmEx+0pQMfnOYTH7Sigx+c5hMftKADH5zmEx+0nYMfnOYTH7SbAx+c5hMftJiDH5zmEx+0lgMfnOYTH7STgx+c5hMftJE"
    "DH5zmEx+0joMfnOYTH7SMAx+c5hMftImDH5zmAAC5/EBB37UBgx+c5gMftQQDH5zmAx+1BoMfnOYDH7UJAx+c5gMftQuDH5zmAx+"
    "1DgMfnOYDH7UQgx+c5gMftRMDH5zmAx+1FYMfnOYDH7UYAx+c5gMftRqDH5zmAx+1HQMfnOYDH7Ufgx+c5gMftSIDH5zmAx+1JIM"
    "fnOYDH7UnAx+c5gMftSmDH5zmEx+1JwMfnOYTH7Ukgx+c5hMftSIDH5zmEx+1H4MfnOYTH7UdAx+c5hMftRqDH5zmEx+1GAMfnOY"
    "TH7UVgx+c5hMftRMDH5zmEx+1EIMfnOYTH7UOAx+c5hMftQuDH5zmEx+1CQMfnOYTH7UGgx+c5hMftQQDH5zmEx+1AYMfnOYAALq"
    "QQB/ftrgDH5wQAx+2uoMfnBADH7a9Ax+cEAMftr+DH5wQAx+2wgMfnBADH7bEgx+cEAMftscDH5wQAx+2yYMfnBADH7bMAx+cEAM"
    "fts6DH5wQAx+20QMfnBADH7bTgx+cEAMfttYDH5wQAx+22IMfnBADH7bbAx+cEAMftt2DH5wQAAC6skAf37bgAx+cEAMftuKDH5w"
    "QAx+25QMfnBADH7bngx+cEAMftuoDH5wQAx+27IMfnBADH7bvAx+cEAMftvGDH5wQAx+29AMfnBADH7b2gx+cEAMftvkDH5wQAx+"
    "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"
    "ZCECYJYYCxgNYJYYDBgOYJYYD2GDcUDgByEAcQgYGeAAIQIRAeB/cRAhAHEGYJYhAUoQi9DRB+ABIQDQDdQNQAsACWv2avZp9mj2"
    "TyYAC+ABDAhv0AxRXDhAAAAADFEJDAwGwiAMCA4wDEwk7Ix/EzwMfgoAAABBuQxStkgMCAwwwAAAAAAAAAEAAAABAPAAAACgAAMh"
    "dwAJQMAAAAAAAAABAAMhjgAO//8AAAAAwAAAAAAAAAMAAyGoAAkCBwAAAAAAAMAAAyHMAfZPIi+GL5YvpmpD4XgEFwga0Fw4DFCC"
    "iAGLUlCDiAGLT9ASQAsACVCNGAvRV2ASQClAGEAYUY4wHBgMYYNxdGAQYoNySIgAiROIAYkfiAKJGIgDiR5gInDwIgISASAIiybR"
    "ASEAoCkACQxRXDgMfgoEYCJwECICEgGTgDAwiRSgFgAJhBHIAYkPoBEACeMBoAEACeMChBNwAYATiB6LB+AAgBOEESA7gBFgEHAB"
    "IQBq9mn2aPZPJgALAAngAK/3KALQMkALZKNAEYv34XgAFwka0Cw5DFCbGAtQnBgMYYNxSGKTckhgIiECUCERAXEsci1jg3M+UIIg"
    "CIk2iAGLG2AQIAiLCGAgyAGJ0ZA4Y4NzPCMBr8kACWAwYAzlEDBWiwRw8CMAgDGvwgAJYCDl/iBZIgCvwgAJYBAgCIsEYCDIAokQ"
    "r7EACYgBiwxgMHAQIwBgDJUVMFKLBWAg5f0gWSIAr6IACa+jAAlQg3AD4Q8gGRgD0AdAC2Sjr5kACQEAAgQAwAAJDFK2SAxT7eAM"
    "CA1QDAgM4GRTZWPmSmfyUPFPIi8G0ANACwAJfwRPJgALAAkMDQqgBpUGlgaXBpgGmQaaBpsGnAadBp4GnwagBqEGogajBqQGpQam"
    "BqcGqAapBqoOlQ6WDpgOnA6dDp4Onw6gDqEOog6jAAMj0AADDH8WAAMj4AAEDH8WgAADJAAABAx/FpAAAyQgAJgMfxaYDH5wQAx/"
    "FqoMfnBADH8WvAx+cEAMfxbODH5wQAx/FuAMfnBADH8W8gx+cEAMfxcEDH5wQAx/FxYMfnBADH8XKAx+cEAMfxc6DH5wQAx/F0wM"
    "fnBADH8XXgx+cEAMfxdwDH5wQAx/F4IMfnBADH8XlAx+cEAMfxemDH5wQAx/F7gMfnBADH8Xwgx+cEAMfxfMDH5wQAADJdkAAQUA"
    "AyXjAAEFAAMl7QABAwADJfgADAZgBmEGYgaUBqsHIwADQHEAB34tjAx+LXgAA0CNAAd+LbAMfi2sAANAwQB/fi3cDH4tyAAAAAAM"
    "fuhwDH4trAx+6HoMfi2sDH7omAx+LawMfuisDH4trAx+6LYMfi2sDH7owAx+LawMfujKDH4trAAAAAAMfuiEDH4trAx+6I4Mfi2s"
    "DH7oogx+LaxMfuisDH4trEx+6LYMfi2sTH7owAx+LaxMfujKDH4trAADQx0AE37zVAANAAAMfhdwAA0AAAx+GnwAA0QVABN+GrAA"
    "CQAADH4c8AARAAAMfiEwAANF7QADfi2gAANF/QADfi28AANGDQADfi3wAANGHQADfuPkAANGLQADfuYEAANGPQADfuT0AANGTQAD"
    "fvAkAANGXQADfvCsAANGbQADfvE0AANGfQADfvG8AANGjQADfvJEAANGnQADfvLMAANGrQADfvn0AANGvQADfvp8AANGzQADfvsE"
    "AANG3QADfvuMAANG7QADfvwUAANG/QADfvycAANHDQADfw8QAANHHQADfv4UAANHLQADfv6cAANHPQADfwAkAANHTQADfwCsAANH"
    "XQADfwIwAANHbQADfwK4AANHfQADfuoUAANHjQADfurkAANHnQADfi38AANHrQADfi44AANHvQADfuu0AANHzQADfwa8AANH3QAD"
    "fwdEAANH7QADfyKsAANH/QADfxaUAANIDQADfxikAANIHQADfxq0AANILQADfxzEAANIPQADfx7UAANITQADfyGEAANIXQADfyR0"
    "AANLrQAHfkGWDH5CbAADUBEAb35lYAx+ZXAMfmYwDH5mwAx+aBAMfmlwDH5qgAx+asAMfmsADH5rMAx+a2AMflGkDH5q4Ax+a6AM"
    "foGwDH5RpAx+bGAMfm0gDH5t4Ax+aiAMfmpQDH5ooAx+ZbAMfmdQDH5n4Ax+ZfAMfmZwDH5psAADVzUAG35EUAx+Q/gAAAAADH5E"
    "Wgx+RBwAAAAADH5F7AADV10AA35FpAADV20AA35ItAADV30AA35JvAADV40AA35EZAADV50AA35EcAADWHUAP35FBAx+FFAMfkUO"
    "DH4UUAx+RRgMfhRQDH5FIgx+FFAMfkUsDH4UUAx+RTYMfhRQDH5FQAx+FFAMfkVKDH4UUAADWL0AP35FVAx+FFAMfkVeDH4UUAx+"
    "RWgMfhRQDH5Fcgx+FFAMfkV8DH4UUAx+RYYMfhRQDH5FkAx+FFAMfkWaDH4UUAADW4UA/35GNAx+FFAMfkY+DH4UUAx+RkgMfhRQ"
    "DH5GUgx+FFAMfkZcDH4UUAx+RmYMfhRQDH5GcAx+FFAMfkZ6DH4UUAx+RoQMfhRQDH5Gjgx+FFAMfkaYDH4UUAx+RqIMfhRQDH5G"
    "rAx+FFAMfka2DH4UUAx+RsAMfhRQDH5Gygx+FFAMfkbUDH4UUAx+Rt4MfhRQDH5G6Ax+FFAMfkbyDH4UUAx+RvwMfhRQDH5HBgx+"
    "FFAMfkcQDH4UUAx+RxoMfhRQDH5HJAx+FFAMfkcuDH4UUAx+RzgMfhRQDH5HQgx+FFAMfkdMDH4UUAx+R1YMfhRQDH5HYAx+FFAM"
    "fkdqDH4UUAADXI0A/35HdAx+FFAMfkd+DH4UUAx+R4gMfhRQDH5Hkgx+FFAMfkecDH4UUAx+R6YMfhRQDH5HsAx+FFAMfke6DH4U"
    "UAx+R8QMfhRQDH5Hzgx+FFAMfkfYDH4UUAx+R+IMfhRQDH5H7Ax+FFAMfkf2DH4UUAx+SAAMfhRQDH5ICgx+FFAMfkgUDH4UUAx+"
    "SB4MfhRQDH5IKAx+FFAMfkgyDH4UUAx+SDwMfhRQDH5IRgx+FFAMfkhQDH4UUAx+SFoMfhRQDH5IZAx+FFAMfkhuDH4UUAx+SHgM"
    "fhRQDH5Iggx+FFAMfkiMDH4UUAx+SJYMfhRQDH5IoAx+FFAMfkiqDH4UUAADXbEAH36Z8Ax+MxwMfhcQDH6xEAx+psAMfqTADH6k"
    "wAx+FwgAA17BAAN+V9IAA1/BAAN+V9IAA2HxABN+ZEAMfkR8DH5D6gx+XuAMfnswAANiDQADfkPgAANisABoBqwGrQauBq8GsAax"
    "BrIGswa0BrUGtga3BrgGuQa6BrsGvAa9Br4GvwbABsEGwgbDBsQGxQ6sDq0Org6vDrAOsQ6yDrMOtA61DrYOtw67DrwOvQ6+Dr8O"
    "wA7BDsIGxgbHBsgGyQbKBssAA2MgAAwGxgbHBsgGyQbKBssAA2RxA8cL4AAAC+ABkAphQwEHCBrQBDgMkAUBBwka0AMACzkMAMwA"
    "yAx9cAAMS3ycYJIoAmGDcURik3JEYCEhAdEPMayQGgKcYxAhIDI4kBYDjDMsCDTRC9IL4wJgEiICUBcSBlAYEgeQBjEMkAVDEI/0"
    "MgwACwAJAkwCuACoALAMfgkADFELKAx+hUBQgBkAUIIZA1CDGQRQiBkHUIcZCFCLGQtQjBkMUI0ZDVCOGQ5QjxkPUIoZCVCBiEyL"
    "BlCCcCgZA1CKIAiJABkJYYNxQGKTckBgEiIChRJyBCIBkBcBjHHWYR5BEYkB0QxhEJAQCRTRCmEQcSrSCSIQkAoBjZAJCRWQCAGM"
    "kAcJFAALAAkAxADAAJoAkgCwAKgMUVwYDH5PwAALAAnRHaABAAnRHS+GL5Yvpk8iakMvFr9mAAm/dgAJv+4ACdAUQAsACWH2UIGI"
    "TIsI0A4xAIkC0Q6gAwAJ0QygAAAJQQtko5AMAYzSBjKsIhC/iQAJsGMACU8mavZp9gALaPYAsAAJDH4JAAx+sRAMfl7gDH57MAx+"
    "ChgMfrEQDH6mwE8i0ARACwAJ0ANACwAJTyYACwAJDH6Z8Ax+ZEAvhi+WL6Yvtk8i0BRAC+RVIAiJHNEW4CohAdEWYBHRFiEB0BFA"
    "CwAJ0BBACwAJv5cACdASQAsACSAIiQiwIAAJ0QfgACEC0QchAqAB4AHgAE8ma/Zq9mn2AAto9gwGwEAMUQkMDH5VaAx+mfAMfmRA"
    "DH5PcAxIUZYMfk9iDH6kwC+GL5Yvpi+2TyLRJWoSKqiJNOAAIQLbI2SyvtVksuBVGQJQghkDUIMZBFCBiEyLBlCCcCgZA1CKIAiJ"
    "ABkJ0BpAC2SyUIGITIsB0BQZCtAXQAtkspAaAY2QFgkWkBcBjZATCRaQE5ETCRWQEwGM0gpgsgIUvuh7BEoQi81PJmv2avZp9gAL"
    "aPYAgACEAJAAkgEAAMsAsAAJDH4JAAx+UE4MflVsDH5VcAwILAAMCC1ATyIvRr+kAAlk8tATQAsACWT2IAiJGdER0hFjFiIxcgLW"
    "DGBicAEmAkAIMGwgMpAPAwcDGtALMwzlM+AAIwJFEI/8cwREEIvo4AFPJgALAAkAzAAJDH5VbAwIIWAMTCTsDH5Pggx9cACQEAQH"
    "ARrQCDEMUhJCCEIIUBQyDHFEhSchAVAhEQFQIgALEQIAzAAJDH1wAOBONACLCtEOYBIgCIsT4AEhAk8isGBk4k8m5E7RB2AUIAiJ"
    "CDQAjQJgFK/4AAlkA9AjQCsACQALAAkACQx+VegMflVoAANotANqDAiMwC5MTnEtS0w8LEpJQUo+SEBLPQAAL4Yvlk8ivdEACeAM"
    "LwbQDi8G4HQvBlWLVoznANAJQAvkAH8MTyZp9gALaPZPIi9G0ANACwAJv+Nk9k8mAAsACQx+psAMDb+gDBAvINABQCt0/gAJDAbA"
    "4C+GL5Yvpi+2L8Yv1i/mTyJd+Fz5aENpU2pja3NuxS/WZINlk2aj0CRAC2ezfwQgCIk30SJhEi8WYMVAGGAPLwZgxUAYYA8vBtAd"
    "VfFAC2SzLwbQHFXxQAtks2H2MQhBCC8W0Bdl00ALZLNh9jAcUvISDtAUVfFAC2SzLwbQEFXxQAtks2H2MQxBCC8W0A1l00ALZLNh"
    "9jAcUvISD38MThCLvU8mbvZt9mz2a/Zq9mn2aPYAC+ABAAkMDUPQDGP8+AwGklAMBpHw00mgdQAJ00mgcgAJ00ugbwAJ00igbAAJ"
    "00egaQAJ0y+gZgAJL0YvVi9mL3ZPItAPQAvkCE8mZ/Zm9mX2ZPYgCIsBAAsACU8iUPMvBlDzLwZQ8y8GL3ZnY2ZTZUPQBEAL5Ah/"
    "EE8mAAsACQAJDA2f4AwNTJAvhi+WL6Yvti/GL9ZPImhDaVNqY2tzXPdtxWbFNqxmb2SDZZNns9ARQAsACU0Qi/RPJm32bPZr9mr2"
    "afZo9gAL4AEvhi+WL0ZPItAJQAsACVTxvOEACeAAKAIpAk8mZPZp9gALaPYACQwNM0AMDUrADAhU4NMVoAEACdMQ0AgwXNEIMBaJ"
    "CtEIYRJgYzAY0QcwHNEHMBaJAUMrAAkAC+AA/4AAAADAAAAMU+3g//gAAADgAAAMDSpADA0rQAwNRPAMDTSwDA0+UAx+VlQMDUPQ"
    "TyIvhi+WL6YvttAo1ClACwAJ0SngASEC0ChAC+QuIAiJPdAnQAvkBCAIiTjbJdkm6gRktuF4BBcIGtAmOAxgligC4C4YAWCWGAJg"
    "lhgD0CJACwAJ0BtgAmGDcWQhAmCWGAsYDWCWGAwYDmCWGA9hg3FA4AchAHEIGBngACECEQHgf3EQIQBxBmCWIQFKEIvQ0QfgASEA"
    "0A3UDUALAAlr9mr2afZo9k8mAAvgAQwIb9AMUVw4QAAAAAxRCQwMBsIgDAgOMAxMJOwMflk8DH4KAAAAWroMUrZIDAgMMMAAAAAA"
    "AAABAAAAAQDwAAAAoAADbCcACUDAAAAAAAAAAQADbD4ADv//AAAAAMAAAAAAAAADAANsWAAJAgcAAAAAAADAAANsfAG0TyIvhi+W"
    "L6ZqQ+F4BBcIGtBcOAxQgogBi1JQg4gBi0/QEkALAAlQjRgL0VdgEkApQBhAGFGOMBwYDGGDcXRgEGKDckiIAIkTiAGJH4gCiRiI"
    "A4keYCJw8CICEgEgCIsm0QEhAKApAAkMUVw4DH4KBGAicBAiAhIBk4AwMIkUoBYACYQRyAGJD6ARAAnjAaABAAnjAoQTcAGAE4ge"
    "iwfgAIAThBEgO4ARYBBwASEAavZp9mj2TyYACwAJ4ACv9ygC0DJAC2SjQBGL9+F4ABcJGtAsOQxQmxgLUJwYDGGDcUhik3JIYCIh"
    "AlAhEQFxLHItY4NzPlCCIAiJNogBixtgECAIiwhgIMgBidGQOGODczwjAa/JAAlgMGAM5RAwVosEcPAjAIAxr8IACWAg5f4gWSIA"
    "r8IACWAQIAiLBGAgyAKJEK+xAAmIAYsMYDBwECMAYAyVFTBSiwVgIOX9IFkiAK+iAAmvowAJUINwA+EPIBkYA9AHQAtko6+ZAAkB"
    "AAIEAMAACQxStkgMU+3gDAgNUAwIDOBkU2Vj5kpn8lDxTyIvBtADQAsACX8ETyYACwAJDA0KoAADcYEAJ35RpAx+VJAMfk+CDH1w"
    "AAx+fUDAAAAADH5U+Ax9cGDAAEAADH5VJAADceUAA31wAAADc40AI31wAAx+dsAMfoEgDH6A8AAwAAAMflUkDA1/wAwNgsAMfoCw"
    "AAN1XQADfoLgAAN1aQADU+3gAAN1eQAXfk/ADH52IAx9cAAMfoCwDH6AgAx+hUAAA3bWAC6TcAx+gSAAAQAADH6A8Ax+guAMB36Q"
    "DAd9wAwH01AMB9MgDH1wAAx+ecAMfoAAAAN3wQAXfkY0DH50wAx+RQQMfnwwDH5ItAx+RaQAA3ghAAN9cAAAA3hxAAd+T9AMfXAA"
    "AAN4rQAHfk/QDH1wAAADePEAB31wAAx+T9AAA3ktAAd+T9AMfXAAAAN5gQALfk/QDH1wAAx+g0wAA3oFABN9cAAMfk/QDH6DAAxk"
    "D0AMfoLgAAN6lQATfXAADH5P0Ax+T7AMfoLgDH6DAAADes0AB35P0Ax+VSQAA3tRAA99cAAMfk/QDH6DAAx+guAAA3wtAA99cAAM"
    "fk/QDH6DAAx+guAAA3x1AAd+T9AMfXAAAAN84QALfk/QDH1wAAx+glAAA30ZAAN9cAAAA31JAAN9cAAAA32BAAd9cAAMfk/QAAN9"
    "rQADfXAAAAN9xQADU+4VAAN99QADfXAAAAN+JQADfXAAAAN+YQALfk/QDH1wWAxRXDgAA38ZABd+T9AMfoKADH1wAAx+gSAMfoDw"
    "DA1/wAADf9kAF35P0Ax+goAMfXAADH6BIAx+gPAMDYLAAAOAmQAXfk/QDH6CgAx9cAAMfoEgDH6A8AwNgpAAA4FZABd+T9AMfoKA"
    "DH1wAAx+gSAMfoDwDA2CkAADgZ0AA31wAAADggkAB36CUAx9cAAAA4L5ABd9cAAMBpNwDH6C4AABAAAMfnykDH5x8AADg2EAB31w"
    "AAwOEyAAA4SdABd9cAAMfoVABAAAAAx+FBwACAAADAaTcAADhX0AB31wAAwGk3AAA4mBAAN9cAAAA4ohAAN9cAAAA4vxAAN+FFAA"
    "A4yBAAN+FFAAA42RAAN9cAAAA43xAAt+goAMfkToDH5dIAADjokAC31wAAwNf8AMDYLAAAOO+QADfhRQAAOPWQADfhRQAAOQoQAL"
    "fXAADH5FoAx+T0IAA5ElAA99cAAMfoVABAAAAAx+FBwAA5HBAAN+FFAAA5JNAAN+FFAAA5K9AA8Nzv4Mfj1ADH1wAAx+T9AAA5MF"
    "AAN9cAAAA5NFAAN9cAAAA5N9AAN9cAAAA5O5AAN9cAAAA5PlAAN+OSgAA5QdAAN+OSgAA5RpAAt9cAAMfk9iDH6CgAADlMEAB35P"
    "0Ax9cAAAA5UVAAN9cAAAA5VFAAN+goAAA5V1AAMcMygAA5WtAAN+d2AAA52AAAMMfosAA52QAAQMfouAAAOdsAAEDH6LkAADndAA"
    "mAx+i5gMfhRQDH6Lqgx+FFAMfou8DH4UUAx+i84MfhRQDH6L4Ax+FFAMfovyDH4UUAx+jAQMfhRQDH6MFgx+FFAMfowoDH4UUAx+"
    "jDoMfhRQDH6MTAx+FFAMfoxeDH4UUAx+jHAMfhRQDH6Mggx+FFAMfoyUDH4UUAx+jKYMfhRQDH6MuAx+FFAMfozCDH4UUAx+jMwM"
    "fhRQAAOfiQABBAADn5MAAQQAA5+dAAEDAAOfqAAMBmAGYQZiBn8GlAckAAOggAA0DH4toAABhqAAACcQAAABLAx+LbwAAYagAAAn"
    "EAAAASwMfi3wAAGGoAAAJxAAAAEsDH7j5AADoMAABAx+5gQAA6DQAAQMfuT0AAOg4ABkDH7wJAAAJxAAACcQAAAAZAx+8KwAACcQ"
    "AAAnEAAAAGQMfvE0AAAnEAAAJxAAAABkDH7xvAAAJxAAACcQAAAAZAx+8kQAACcQAAAnEAAAAGQMfvLMAAAnEAAAJxAAAABkDH75"
    "9AADoVAABAx++nwAA6FgAAQMfvsEAAOhcAAEDH77jAADoYAABAx+/BQAA6GQAAQMfvycAAOhoAAEDH8PEAADobAABAx+/hQAA6HA"
    "AAQMfv6cAAOh0AAEDH8AJAADoeAABAx/AKwAA6HwAAQMfwIwAAOiAAAEDH8CuAADohAABAx+6hQAA6IgAAQMfurkAAOiMAAEDH4t"
    "/AADokAABAx+LjgAA6JQAAQMfuu0AAOiYAAEDH8GvAADonAABAx/B0QAA6KAAAQMfyKsAAOikAAEDH8WlAADoqAABAx/GKQAA6Kw"
    "AAQMfxq0AAOiwAAEDH8cxAADotAABAx/HtQAA6LgAAQMfyGEAAOi8AAEDH8kdAADowAABAx+RewAA6MPAAUFDH5FpAADox8ABQUM"
    "fki0AAOjLwAFBQx+SbwAA6M/AAUFDH5EZAADo08ABQUMfkRwAAOjXwABBQADrsUAV38iDAx+dMAMfnwwDH8irAx+LnQMfnLADH7g"
    "hAx+eKAMftngDH7j5Ax+4rIMfuT0DH570Ax+4bYMfuYEDH7gIAx+LzwMfoEgDH6A8P/4AAAMfi9ODH7mfAADsQkAS358MAx+6hQM"
    "fuZ8DH7q5Ax+53YMfuu0DH7o1Ax+L8wMfnLADH7sxAx+e9AMfjBMDH7wJAx+MGQMfvOEDH4XcAx+81QMfjCEDH72lAADs0kAT357"
    "0Ax+MUQMfvn0DH72lAx+/SQMfnTADH58MAx+J3AMfv4UDH7+nAx+/cQMfjFcDH5ywAx/A0gMfwa8DH4sOAx+fnAMfwlMDH8EaAx/"
    "B0QAA7OhAAt+gSAMfoDwDH4x4wADtZUAW37+5Ax+fDAMfwAkDH4nlAx/AKwMfv+EDH4p1Ax+MgYMfnTADH8BNAx+fwAMfwIwDH4p"
    "+Ax+LBQMfwK4DH8B1Ax+Mh4MfnLADH8N8Ax+e9AMfw8QDH4yPgx+grAAA7dhACt/ECAMfxaUDH55MAx+MvYMfnTADH8g5Ax+fDAM"
    "fyGEDH4zAgx/IzQMfyR0AAO5TQBDfk9wDH5RpAx+VJAMfk+CDH1wAOCwgQQMfn1AAcAAAAx+gVAMflT4AAQAAAx+NaDAAAEADFPu"
    "FAxT7hUMflZIDH6AgAADuckAA31wAAADur0AH35lEAx+N4AMflhgDH4KHAwNgsAMfXAADA2CkAwNf8AAA7sdAAN9cAAAA7yFABN9"
    "cAAMfoEgDH6A8Ax+ChAMflGgAAO8oQADfgoMAAO+iQAbfXAADH5u0AAA//8Mfm9ADH4KCAx+gAAMfm6gAAO/fQAHfXAADH5RoAAD"
    "wSkAF31wAAx+ChQMU+4VDFPuFAx+UaQMflGgAAPBbQADfXAAAAPBwQAHfXAADH43ugADwmkAC31wAAx+N/oMfjg6AAPDwQALfXAA"
    "ABwAAAx+VSQAA8QVAAN9cAAAA8SpAAZ9cAAMfqgAA8YdABN9cAAMflGgDA1VcAwNVfAMfoAAAAPHdQAvfn+ADH6AAAx+goAMfoEg"
    "DH6CUAx+gPAMfjic//oAAAwNgWAMflUkDH52IAx9cAAAA8j1AAt9cAAAHAAADH5VJAADyQkAAn6mAAPKrQAHfnYgDH1wAAADyr0A"
    "A35wQAADyskAG35PUAx+ONwMDStADH52wACwAAAMfq+wDH6AgAADzHkAEn594Ax+cKAMfoCwDH1wAAx+dgADzJkAB36vsAx+gAAA"
    "A82hAA9+gLAMflUkDH52wAx9cAAAA829AAJ+rwADz1UAE31wAAx+gAAMDVVwDA1V8Ax+gLAAA9CBAAd+diAMfXAAAAPQlQAPfoAA"
    "DH6AsAx+VSQMfoCAAAPR8QAHfnYgDH1wAAAD0gUAB36AAAx+gLAAA9L9AAd+diAMfXAAAAPTEQAHfoAADH6AgAAD1B0AB352IAx9"
    "cAAAA9QtABd+rnAAsAAADH6AAAx+gLAMflUkDH6AgAAD1ZEAB352IAx9cAAAA9WhAA9+rnAAsAAADH6AAAx+gLAAA9bRAAd+diAM"
    "fXAAAAPW4QAbfq5wALAAAAx+gAAMfnBAAAMAAAx+etAMfoCAAAPYRQAHfnYgDH1wAAAD2FkAA36AAAAD2b0AF31wAP/gAAAMfoJQ"
    "DH44oAx+gLAMfoAAAAPbhQAGfXAADH52AAPblQAnfoCADH6AQAx+cEAAGAAADH6BIAx+gPAABQAADH4UgAwKVKAMfoCwAAPcYQAH"
    "fnYgDH1wAAAD3g0AA31wAAAD3hkABn6AAAx+dgAD3ikAC36AgAwNW6AMfoCwAAPfBQALfoAADH52IAx9cAAAA+DlAAN9cAAAA+Dx"
    "AAZ+gAAMfnYAA+EBAB9+gIAMfoDwABAAAAx+cEAMfjikDH44pgAEAAAMflccAAPh6QATfXAADH6AsAx+gEAMfn3gDH5woAAD4z0A"
    "B355wAx9cAAAA+NRAAt+gIAMfoCwDH5VJAAD5JEAB355wAx9cAAAA+SlAAd+gAAMfoCwAAPmLQAHfnnADH1wAAAD5kEAF36AAAx+"
    "gLAMfoCADH52IAx+gSAMfoDwAAPoGQAffoAADH6AsAx9cAAMfnYgDH6BIAx+gPAACAAADH6CAAAD6aEAK3594Ax+cKAMfoIADH5w"
    "QAAcAAAMfoDwDH5bQAx+ORAABAAADH52IAx9cAAAA+nZAAN+gAAAA+t9AAd+diAMfXAAAAPrkQAffoAADH45CAx+gLAMfoEgAB8A"
    "AAx+gPD/+AAADH6AgAAD7HkAB352IAx9cAAAA+yVAAd+gLAMfoEgAAP2tQEHfuCEDH7Z4Ax+4JYMftpEDH7gqAx+2qgMfuC6DH7b"
    "DAx+4MwMfttwDH7g3gx+29QMfuDwDH7cOAx+4QIMftycDH7hFAx+3QAMfuEmDH7dZAx+4TgMft3IDH7hSgx+3iwMfuFcDH7ekAx+"
    "4W4Mft70DH7hgAx+31gMfuGSDH7fvAx+4aQMfuAgTH7hkgx+37xMfuGADH7fWEx+4W4Mft70TH7hXAx+3pBMfuFKDH7eLEx+4TgM"
    "ft3ITH7hJgx+3WRMfuEUDH7dAEx+4QIMftycTH7g8Ax+3DhMfuDeDH7b1Ex+4MwMfttwTH7gugx+2wxMfuCoDH7aqEx+4JYMftpE"
    "TH7ghAx+2eAAA/fFAQd+4rIMftngDH7ixAx+2kQMfuLWDH7aqAx+4ugMftsMDH7i+gx+23AMfuMMDH7b1Ax+4x4Mftw4DH7jMAx+"
    "3JwMfuNCDH7dAAx+41QMft1kDH7jZgx+3cgMfuN4DH7eLAx+44oMft6QDH7jnAx+3vQMfuOuDH7fWAx+48AMft+8DH7j0gx+4CBM"
    "fuPADH7fvEx+464Mft9YTH7jnAx+3vRMfuOKDH7ekEx+43gMft4sTH7jZgx+3chMfuNUDH7dZEx+40IMft0ATH7jMAx+3JxMfuMe"
    "DH7cOEx+4wwMftvUTH7i+gx+23BMfuLoDH7bDEx+4tYMftqoTH7ixAx+2kRMfuKyDH7Z4AAD+NUAb37htgx+4CAMfuHIDH7gIAx+"
    "4doMfuAgDH7h7Ax+4CAMfuH+DH7gIAx+4hAMfuAgDH7iIgx+4CAMfuI0DH7gIAx+4kYMfuAgDH7iWAx+4CAMfuJqDH7gIAx+4nwM"
    "fuAgDH7ijgx+4CAMfuKgDH7gIAAD/OUAx37mfAx+FFAMfuaGDH4UUAx+5pAMfhRQDH7mmgx+FFAMfuakDH4UUAx+5q4MfhRQDH7m"
    "uAx+FFAMfubCDH4UUAx+5swMfhRQDH7m1gx+FFAMfubgDH4UUAx+5uoMfhRQDH7m9Ax+FFAMfub+DH4UUAx+5wgMfhRQDH7nEgx+"
    "FFAMfuccDH4UUAx+5yYMfhRQDH7nMAx+FFAMfuc6DH4UUAx+50QMfhRQDH7nTgx+FFAMfudYDH4UUAx+52IMfhRQDH7nbAx+FFAA"
    "A/21AMd+53YMfhRQDH7ngAx+FFAMfueKDH4UUAx+55QMfhRQDH7nngx+FFAMfueoDH4UUAx+57IMfhRQDH7nvAx+FFAMfufGDH4U"
    "UAx+59AMfhRQDH7n2gx+FFAMfufkDH4UUAx+5+4MfhRQDH7n+Ax+FFAMfugCDH4UUAx+6AwMfhRQDH7oFgx+FFAMfuggDH4UUAx+"
    "6CoMfhRQDH7oNAx+FFAMfug+DH4UUAx+6EgMfhRQDH7oUgx+FFAMfuhcDH4UUAx+6GYMfhRQAAP+hQD/fujUDH4UUAx+6N4MfhRQ"
    "DH7o6Ax+FFAMfujyDH4UUAx+6PwMfhRQDH7pBgx+FFAMfukQDH4UUAx+6RoMfhRQDH7pJAx+FFAMfukuDH4UUAx+6TgMfhRQDH7p"
    "Qgx+FFAMfulMDH4UUAx+6VYMfhRQDH7pYAx+FFAMfulqDH4UUAx+6XQMfhRQDH7pfgx+FFAMfumIDH4UUAx+6ZIMfhRQDH7pnAx+"
    "FFAMfummDH4UUAx+6bAMfhRQDH7pugx+FFAMfunEDH4UUAx+6c4MfhRQDH7p2Ax+FFAMfuniDH4UUAx+6ewMfhRQDH7p9gx+FFAM"
    "fuoADH4UUAx+6goMfhRQAAQC9QB/fuzEDH7zVAx+7NYMfvOIDH7s6Ax+87wMfuz6DH7z8Ax+7QwMfvQkDH7tHgx+9FgMfu0wDH70"
    "jAx+7UIMfvTADH7tVAx+9PQMfu1mDH71KAx+7XgMfvVcDH7tigx+9ZAMfu2cDH71xAx+7a4MfvX4DH7twAx+9iwMfu3SDH72YAAE"
    "A30Af37t5Ax+F3AMfu32DH4XpAx+7ggMfhfYDH7uGgx+GAwMfu4sDH4YQAx+7j4Mfhh0DH7uUAx+GKgMfu5iDH4Y3Ax+7nQMfhkQ"
    "DH7uhgx+GUQMfu6YDH4ZeAx+7qoMfhmsDH7uvAx+GeAMfu7ODH4aFAx+7uAMfhpIDH7u8gx+GnwABAQFAH9+7wQMfhp8DH7vFgx+"
    "GnwMfu8oDH4afAx+7zoMfhp8DH7vTAx+GnwMfu9eDH4afAx+73AMfhp8DH7vggx+GnwMfu+UDH4afAx+76YMfhp8DH7vuAx+GnwM"
    "fu/KDH4afAx+79wMfhp8DH7v7gx+GnwMfvAADH4afAx+8BIMfhp8AAQEjQB/fuzEDH7zVEx+7NYMfvOITH7s6Ax+87xMfuz6DH7z"
    "8Ex+7QwMfvQkTH7tHgx+9FhMfu0wDH70jEx+7UIMfvTATH7tVAx+9PRMfu1mDH71KEx+7XgMfvVcTH7tigx+9ZBMfu2cDH71xEx+"
    "7a4MfvX4TH7twAx+9ixMfu3SDH72YAAEBRUAf37t5Ax+F3BMfu32DH4XpEx+7ggMfhfYTH7uGgx+GAxMfu4sDH4YQEx+7j4Mfhh0"
    "TH7uUAx+GKhMfu5iDH4Y3Ex+7nQMfhkQTH7uhgx+GURMfu6YDH4ZeEx+7qoMfhmsTH7uvAx+GeBMfu7ODH4aFEx+7uAMfhpITH7u"
    "8gx+GnwABAWdAH9+7wQMfhp8TH7vFgx+GnxMfu8oDH4afEx+7zoMfhp8TH7vTAx+GnxMfu9eDH4afEx+73AMfhp8TH7vggx+GnxM"
    "fu+UDH4afEx+76YMfhp8TH7vuAx+GnxMfu/KDH4afEx+79wMfhp8TH7v7gx+GnxMfvAADH4afEx+8BIMfhp8AAQMxQB/fvaUDH4a"
    "sAx+9qYMfhrUDH72uAx+GvgMfvbKDH4bHAx+9twMfhtADH727gx+G2QMfvcADH4biAx+9xIMfhusDH73JAx+G9AMfvc2DH4b9Ax+"
    "90gMfhwYDH73Wgx+HDwMfvdsDH4cYAx+934MfhyEDH73kAx+HKgMfveiDH4czAAEDU0Af373tAx+HPAMfvfGDH4dNAx+99gMfh14"
    "DH736gx+HbwMfvf8DH4eAAx++A4Mfh5EDH74IAx+HogMfvgyDH4ezAx++EQMfh8QDH74Vgx+H1QMfvhoDH4fmAx++HoMfh/cDH74"
    "jAx+ICAMfvieDH4gZAx++LAMfiCoDH74wgx+IOwABA3VAH9++NQMfiEwDH745gx+IZQMfvj4DH4h+Ax++QoMfiJcDH75HAx+IsAM"
    "fvkuDH4jJAx++UAMfiOIDH75Ugx+I+wMfvlkDH4kUAx++XYMfiS0DH75iAx+JRgMfvmaDH4lfAx++awMfiXgDH75vgx+JkQMfvnQ"
    "DH4mqAx++eIMficMAAQOXQB/fvaUDH4asEx+9qYMfhrUTH72uAx+GvhMfvbKDH4bHEx+9twMfhtATH727gx+G2RMfvcADH4biEx+"
    "9xIMfhusTH73JAx+G9BMfvc2DH4b9Ex+90gMfhwYTH73Wgx+HDxMfvdsDH4cYEx+934MfhyETH73kAx+HKhMfveiDH4czAAEDuUA"
    "f373tAx+HPBMfvfGDH4dNEx+99gMfh14TH736gx+HbxMfvf8DH4eAEx++A4Mfh5ETH74IAx+HohMfvgyDH4ezEx++EQMfh8QTH74"
    "Vgx+H1RMfvhoDH4fmEx++HoMfh/cTH74jAx+ICBMfvieDH4gZEx++LAMfiCoTH74wgx+IOwABA9tAH9++NQMfiEwTH745gx+IZRM"
    "fvj4DH4h+Ex++QoMfiJcTH75HAx+IsBMfvkuDH4jJEx++UAMfiOITH75Ugx+I+xMfvlkDH4kUEx++XYMfiS0TH75iAx+JRhMfvma"
    "DH4lfEx++awMfiXgTH75vgx+JkRMfvnQDH4mqEx++eIMficMAAQQ5QB/fv0kDH4ncAx+/S4MfidwDH79OAx+J3AMfv1CDH4ncAx+"
    "/UwMfidwDH79Vgx+J3AMfv1gDH4ncAx+/WoMfidwDH79dAx+J3AMfv1+DH4ncAx+/YgMfidwDH79kgx+J3AMfv2cDH4ncAx+/aYM"
    "fidwDH79sAx+J3AMfv26DH4ncAAEEW0AP379xAx+J3AMfv3ODH4ncAx+/dgMfidwDH794gx+J3AMfv3sDH4ncAx+/fYMfidwDH7+"
    "AAx+J3AMfv4KDH4ncAAEEvUAf37+5Ax+J5QMfv7uDH4nuAx+/vgMfifcDH7/Agx+KAAMfv8MDH4oJAx+/xYMfihIDH7/IAx+KGwM"
    "fv8qDH4okAx+/zQMfii0DH7/Pgx+KNgMfv9IDH4o/Ax+/1IMfikgDH7/XAx+KUQMfv9mDH4paAx+/3AMfimMDH7/egx+KbAABBN9"
    "AH9+/4QMfinUDH7/jgx+KdQMfv+YDH4p1Ax+/6IMfinUDH7/rAx+KdQMfv+2DH4p1Ax+/8AMfinUDH7/ygx+KdQMfv/UDH4p1Ax+"
    "/94MfinUDH7/6Ax+KdQMfv/yDH4p1Ax+//wMfinUDH8ABgx+KdQMfwAQDH4p1Ax/ABoMfinUAAQVAQB/fwE0DH4p+Ax/AT4Mfioc"
    "DH8BSAx+KkAMfwFSDH4qZAx/AVwMfiqIDH8BZgx+KqwMfwFwDH4q0Ax/AXoMfir0DH8BhAx+KxgMfwGODH4rPAx/AZgMfitgDH8B"
    "ogx+K4QMfwGsDH4rqAx/AbYMfivMDH8BwAx+K/AMfwHKDH4sFAAEFYkAh38B1Ax+LBQMfwHeDH4sFAx/AegMfiwUDH8B8gx+LBQM"
    "fwH8DH4sFAx/AgYMfiwUDH8CEAx+LBQMfwIaDH4sFAx/AiQMfiwUTH8CGgx+LBRMfwIQDH4sFEx/AgYMfiwUTH8B/Ax+LBRMfwHy"
    "DH4sFEx/AegMfiwUTH8B3gx+LBRMfwHUDH4sFAAEGY0Af38DSAx+LDgMfwNaDH4sTAx/A2wMfixgDH8Dfgx+LHQMfwOQDH4siAx/"
    "A6IMfiycDH8DtAx+LLAMfwPGDH4sxAx/A9gMfizYDH8D6gx+LOwMfwP8DH4tAAx/BA4Mfi0UDH8EIAx+LSgMfwQyDH4tPAx/BEQM"
    "fi1QDH8EVgx+LWQABBoVAf9/BGgMfwlMDH8Eegx/CXAMfwSMDH8JlAx/BJ4Mfwm4DH8EsAx/CdwMfwTCDH8KAAx/BNQMfwokDH8E"
    "5gx/CkgMfwT4DH8KbAx/BQoMfwqQDH8FHAx/CrQMfwUuDH8K2Ax/BUAMfwr8DH8FUgx/CyAMfwVkDH8LRAx/BXYMfwtoDH8FiAx/"
    "C4wMfwWaDH8LsAx/BawMfwvUDH8Fvgx/C/gMfwXQDH8MHAx/BeIMfwxADH8F9Ax/DGQMfwYGDH8MiAx/BhgMfwysDH8GKgx/DNAM"
    "fwY8DH8M9Ax/Bk4Mfw0YDH8GYAx/DTwMfwZyDH8NYAx/BoQMfw2EDH8Glgx/DagMfwaoDH8NzEx/BpYMfw2oTH8GhAx/DYRMfwZy"
    "DH8NYEx/BmAMfw08TH8GTgx/DRhMfwY8DH8M9Ex/BioMfwzQTH8GGAx/DKxMfwYGDH8MiEx/BfQMfwxkTH8F4gx/DEBMfwXQDH8M"
    "HEx/Bb4Mfwv4TH8FrAx/C9RMfwWaDH8LsEx/BYgMfwuMTH8Fdgx/C2hMfwVkDH8LREx/BVIMfwsgTH8FQAx/CvxMfwUuDH8K2Ex/"
    "BRwMfwq0TH8FCgx/CpBMfwT4DH8KbEx/BOYMfwpITH8E1Ax/CiRMfwTCDH8KAEx/BLAMfwncTH8Engx/CbhMfwSMDH8JlEx/BHoM"
    "fwlwAAQh4QB/fw3wDH4UUAx/DgIMfhRQDH8OFAx+FFAMfw4mDH4UUAx/DjgMfhRQDH8OSgx+FFAMfw5cDH4UUAx/Dm4MfhRQDH8O"
    "gAx+FFAMfw6SDH4UUAx/DqQMfhRQDH8Otgx+FFAMfw7IDH4UUAx/DtoMfhRQDH8O7Ax+FFAMfw7+DH4UUAAEKWUCB38QIAx+FFAM"
    "fxAqDH4UUAx/EDQMfhRQDH8QPgx+FFAMfxBIDH4UUAx/EFIMfhRQDH8QXAx+FFAMfxBmDH4UUAx/EHAMfhRQDH8Qegx+FFAMfxCE"
    "DH4UUAx/EI4MfhRQDH8QmAx+FFAMfxCiDH4UUAx/EKwMfhRQDH8Qtgx+FFAMfxDADH4UUAx/EMoMfhRQDH8Q1Ax+FFAMfxDeDH4U"
    "UAx/EOgMfhRQDH8Q8gx+FFAMfxD8DH4UUAx/EQYMfhRQDH8REAx+FFAMfxEaDH4UUAx/ESQMfhRQDH8RLgx+FFAMfxE4DH4UUAx/"
    "EUIMfhRQDH8RTAx+FFAMfxFWDH4UUAx/EWAMfhRQTH8RVgx+FFBMfxFMDH4UUEx/EUIMfhRQTH8ROAx+FFBMfxEuDH4UUEx/ESQM"
    "fhRQTH8RGgx+FFBMfxEQDH4UUEx/EQYMfhRQTH8Q/Ax+FFBMfxDyDH4UUEx/EOgMfhRQTH8Q3gx+FFBMfxDUDH4UUEx/EMoMfhRQ"
    "TH8QwAx+FFBMfxC2DH4UUEx/EKwMfhRQTH8Qogx+FFBMfxCYDH4UUEx/EI4MfhRQTH8QhAx+FFBMfxB6DH4UUEx/EHAMfhRQTH8Q"
    "Zgx+FFBMfxBcDH4UUEx/EFIMfhRQTH8QSAx+FFBMfxA+DH4UUEx/EDQMfhRQTH8QKgx+FFBMfxAgDH4UUAAEK3UCB38Ragx+FFAM"
    "fxF0DH4UUAx/EX4MfhRQDH8RiAx+FFAMfxGSDH4UUAx/EZwMfhRQDH8Rpgx+FFAMfxGwDH4UUAx/EboMfhRQDH8RxAx+FFAMfxHO"
    "DH4UUAx/EdgMfhRQDH8R4gx+FFAMfxHsDH4UUAx/EfYMfhRQDH8SAAx+FFAMfxIKDH4UUAx/EhQMfhRQDH8SHgx+FFAMfxIoDH4U"
    "UAx/EjIMfhRQDH8SPAx+FFAMfxJGDH4UUAx/ElAMfhRQDH8SWgx+FFAMfxJkDH4UUAx/Em4MfhRQDH8SeAx+FFAMfxKCDH4UUAx/"
    "EowMfhRQDH8Slgx+FFAMfxKgDH4UUAx/EqoMfhRQTH8SoAx+FFBMfxKWDH4UUEx/EowMfhRQTH8Sggx+FFBMfxJ4DH4UUEx/Em4M"
    "fhRQTH8SZAx+FFBMfxJaDH4UUEx/ElAMfhRQTH8SRgx+FFBMfxI8DH4UUEx/EjIMfhRQTH8SKAx+FFBMfxIeDH4UUEx/EhQMfhRQ"
    "TH8SCgx+FFBMfxIADH4UUEx/EfYMfhRQTH8R7Ax+FFBMfxHiDH4UUEx/EdgMfhRQTH8Rzgx+FFBMfxHEDH4UUEx/EboMfhRQTH8R"
    "sAx+FFBMfxGmDH4UUEx/EZwMfhRQTH8Rkgx+FFBMfxGIDH4UUEx/EX4MfhRQTH8RdAx+FFBMfxFqDH4UUAAELYUCB38StAx+FFAM"
    "fxK+DH4UUAx/EsgMfhRQDH8S0gx+FFAMfxLcDH4UUAx/EuYMfhRQDH8S8Ax+FFAMfxL6DH4UUAx/EwQMfhRQDH8TDgx+FFAMfxMY"
    "DH4UUAx/EyIMfhRQDH8TLAx+FFAMfxM2DH4UUAx/E0AMfhRQDH8TSgx+FFAMfxNUDH4UUAx/E14MfhRQDH8TaAx+FFAMfxNyDH4U"
    "UAx/E3wMfhRQDH8Thgx+FFAMfxOQDH4UUAx/E5oMfhRQDH8TpAx+FFAMfxOuDH4UUAx/E7gMfhRQDH8Twgx+FFAMfxPMDH4UUAx/"
    "E9YMfhRQDH8T4Ax+FFAMfxPqDH4UUAx/E/QMfhRQTH8T6gx+FFBMfxPgDH4UUEx/E9YMfhRQTH8TzAx+FFBMfxPCDH4UUEx/E7gM"
    "fhRQTH8Trgx+FFBMfxOkDH4UUEx/E5oMfhRQTH8TkAx+FFBMfxOGDH4UUEx/E3wMfhRQTH8Tcgx+FFBMfxNoDH4UUEx/E14MfhRQ"
    "TH8TVAx+FFBMfxNKDH4UUEx/E0AMfhRQTH8TNgx+FFBMfxMsDH4UUEx/EyIMfhRQTH8TGAx+FFBMfxMODH4UUEx/EwQMfhRQTH8S"
    "+gx+FFBMfxLwDH4UUEx/EuYMfhRQTH8S3Ax+FFBMfxLSDH4UUEx/EsgMfhRQTH8Svgx+FFBMfxK0DH4UUAAEL5UCB38T/gx+FFAM"
    "fxQIDH4UUAx/FBIMfhRQDH8UHAx+FFAMfxQmDH4UUAx/FDAMfhRQDH8UOgx+FFAMfxREDH4UUAx/FE4MfhRQDH8UWAx+FFAMfxRi"
    "DH4UUAx/FGwMfhRQDH8Udgx+FFAMfxSADH4UUAx/FIoMfhRQDH8UlAx+FFAMfxSeDH4UUAx/FKgMfhRQDH8Usgx+FFAMfxS8DH4U"
    "UAx/FMYMfhRQDH8U0Ax+FFAMfxTaDH4UUAx/FOQMfhRQDH8U7gx+FFAMfxT4DH4UUAx/FQIMfhRQDH8VDAx+FFAMfxUWDH4UUAx/"
    "FSAMfhRQDH8VKgx+FFAMfxU0DH4UUAx/FT4MfhRQTH8VNAx+FFBMfxUqDH4UUEx/FSAMfhRQTH8VFgx+FFBMfxUMDH4UUEx/FQIM"
    "fhRQTH8U+Ax+FFBMfxTuDH4UUEx/FOQMfhRQTH8U2gx+FFBMfxTQDH4UUEx/FMYMfhRQTH8UvAx+FFBMfxSyDH4UUEx/FKgMfhRQ"
    "TH8Ungx+FFBMfxSUDH4UUEx/FIoMfhRQTH8UgAx+FFBMfxR2DH4UUEx/FGwMfhRQTH8UYgx+FFBMfxRYDH4UUEx/FE4MfhRQTH8U"
    "RAx+FFBMfxQ6DH4UUEx/FDAMfhRQTH8UJgx+FFBMfxQcDH4UUEx/FBIMfhRQTH8UCAx+FFBMfxP+DH4UUAAEMaUCB38VSAx+FFAM"
    "fxVSDH4UUAx/FVwMfhRQDH8VZgx+FFAMfxVwDH4UUAx/FXoMfhRQDH8VhAx+FFAMfxWODH4UUAx/FZgMfhRQDH8Vogx+FFAMfxWs"
    "DH4UUAx/FbYMfhRQDH8VwAx+FFAMfxXKDH4UUAx/FdQMfhRQDH8V3gx+FFAMfxXoDH4UUAx/FfIMfhRQDH8V/Ax+FFAMfxYGDH4U"
    "UAx/FhAMfhRQDH8WGgx+FFAMfxYkDH4UUAx/Fi4MfhRQDH8WOAx+FFAMfxZCDH4UUAx/FkwMfhRQDH8WVgx+FFAMfxZgDH4UUAx/"
    "FmoMfhRQDH8WdAx+FFAMfxZ+DH4UUAx/FogMfhRQTH8Wfgx+FFBMfxZ0DH4UUEx/FmoMfhRQTH8WYAx+FFBMfxZWDH4UUEx/FkwM"
    "fhRQTH8WQgx+FFBMfxY4DH4UUEx/Fi4MfhRQTH8WJAx+FFBMfxYaDH4UUEx/FhAMfhRQTH8WBgx+FFBMfxX8DH4UUEx/FfIMfhRQ"
    "TH8V6Ax+FFBMfxXeDH4UUEx/FdQMfhRQTH8Vygx+FFBMfxXADH4UUEx/FbYMfhRQTH8VrAx+FFBMfxWiDH4UUEx/FZgMfhRQTH8V"
    "jgx+FFBMfxWEDH4UUEx/FXoMfhRQTH8VcAx+FFBMfxVmDH4UUEx/FVwMfhRQTH8VUgx+FFBMfxVIDH4UUAAENFUAf38g5Ax+FFAM"
    "fyDuDH4UUAx/IPgMfhRQDH8hAgx+FFAMfyEMDH4UUAx/IRYMfhRQDH8hIAx+FFAMfyEqDH4UUAx/ITQMfhRQDH8hPgx+FFAMfyFI"
    "DH4UUAx/IVIMfhRQDH8hXAx+FFAMfyFmDH4UUAx/IXAMfhRQDH8hegx+FFAABDV9AH9/IgwMfhRQDH8iFgx+FFAMfyIgDH4UUAx/"
    "IioMfhRQDH8iNAx+FFAMfyI+DH4UUAx/IkgMfhRQDH8iUgx+FFAMfyJcDH4UUAx/ImYMfhRQDH8icAx+FFAMfyJ6DH4UUAx/IoQM"
    "fhRQDH8ijgx+FFAMfyKYDH4UUAx/IqIMfhRQAAQ3RQD/fyM0DH4UUAx/Iz4MfhRQDH8jSAx+FFAMfyNSDH4UUAx/I1wMfhRQDH8j"
    "Zgx+FFAMfyNwDH4UUAx/I3oMfhRQDH8jhAx+FFAMfyOODH4UUAx/I5gMfhRQDH8jogx+FFAMfyOsDH4UUAx/I7YMfhRQDH8jwAx+"
    "FFAMfyPKDH4UUAx/I9QMfhRQDH8j3gx+FFAMfyPoDH4UUAx/I/IMfhRQDH8j/Ax+FFAMfyQGDH4UUAx/JBAMfhRQDH8kGgx+FFAM"
    "fyQkDH4UUAx/JC4MfhRQDH8kOAx+FFAMfyRCDH4UUAx/JEwMfhRQDH8kVgx+FFAMfyRgDH4UUAx/JGoMfhRQAAQ8AQALfhdoDH4X"
    "jAx+F2QABFV5ACt+f7QAAAAFDH6CSAAAAAUMfoTcAAAACQx+hNwAAAAJDH6E3AAAAAkMfoTcAARYXQADfjqkAARYbQADfjwMAARY"
    "fQADfj20AARYjQADfjskAARYnQADfopIAARYrQADforQAARYvQADfo14AARYzQADfjq0AARY3QADfjrEAARY7QADfkEwAARY/QAD"
    "fkTIAARZDQADfkVQAARZHQADfkXYAARZLQADfkaAAARZPQADfl9IAARZTQADflooAARZXQADflq4AARZbQADflM4AARZfQADflRA"
    "AARZjQADflVIAARZnQADflZQAARZrQADfk+YAARZvQADflCgAARZzQADflGoAARZ3QADflJwAARZ7QADfmEEAARZ/QADfmGUAARa"
    "DQADfnOEAARaHQADfnWMAARaLQADfneUAARaPQADfnmcAARaTQADfnukAARaXQADfn2sAARabQADfj9cAARafQADfr3wAARe9QAH"
    "fjpsDH4XaAAEXwUAB346fgx+F4wABF8VAAd+OpAMfhdkAARfdQA/fjrUDH4UUAx+Ot4MfhRQDH466Ax+FFAMfjryDH4UUAx+OvwM"
    "fhRQDH47Bgx+FFAMfjsQDH4UUAx+OxoMfhRQAARgXQB/fjtsDH4UUAx+O3YMfhRQDH47gAx+FFAMfjuKDH4UUAx+O5QMfhRQDH47"
    "ngx+FFAMfjuoDH4UUAx+O7IMfhRQDH47vAx+FFAMfjvGDH4UUAx+O9AMfhRQDH472gx+FFAMfjvkDH4UUAx+O+4MfhRQDH47+Ax+"
    "FFAMfjwCDH4UUAAEYgUAf348lAx+FFAMfjyeDH4UUAx+PKgMfhRQDH48sgx+FFAMfjy8DH4UUAx+PMYMfhRQDH480Ax+FFAMfjza"
    "DH4UUAx+POQMfhRQDH487gx+FFAMfjz4DH4UUAx+PQIMfhRQDH49DAx+FFAMfj0WDH4UUAx+PSAMfhRQDH49Kgx+FFAABGOtAH9+"
    "PjwMfhRQDH4+Rgx+FFAMfj5QDH4UUAx+PloMfhRQDH4+ZAx+FFAMfj5uDH4UUAx+PngMfhRQDH4+ggx+FFAMfj6MDH4UUAx+PpYM"
    "fhRQDH4+oAx+FFAMfj6qDH4UUAx+PrQMfhRQDH4+vgx+FFAMfj7IDH4UUAx+PtIMfhRQAARlgQEHfj/kDH4XvAx+P+4Mfhe8DH4/"
    "+Ax+F7wMfkACDH4XvAx+QAwMfhe8DH5AFgx+F7wMfkAgDH4XvAx+QCoMfhe8DH5ANAx+F7wMfkA+DH4XvAx+QEgMfhe8DH5AUgx+"
    "F7wMfkBcDH4XvAx+QGYMfhe8DH5AcAx+F7wMfkB6DH4XvAx+QIQMfhe8DH5Ajgx+F7wMfkCYDH4XvAx+QKIMfhe8DH5ArAx+F7wM"
    "fkC2DH4XvAx+QMAMfhe8DH5Aygx+F7wMfkDUDH4XvAx+QN4Mfhe8DH5A6Ax+F7wMfkDyDH4XvAx+QPwMfhe8DH5BBgx+F7wMfkEQ"
    "DH4XvAx+QRoMfhe8DH5BJAx+F7wABGkZAH9+QkAMfipwDH5CUgx+KoQMfkJkDH4qmAx+QnYMfiqsDH5CiAx+KsAMfkKaDH4q1Ax+"
    "QqwMfiroDH5Cvgx+KvwMfkLQDH4rEAx+QuIMfiskDH5C9Ax+KzgMfkMGDH4rTAx+QxgMfitgDH5DKgx+K3QMfkM8DH4riAx+Q04M"
    "fiucAARpoQB/fkJADH4qcEx+QlIMfiqETH5CZAx+KphMfkJ2DH4qrEx+QogMfirATH5Cmgx+KtRMfkKsDH4q6Ex+Qr4Mfir8TH5C"
    "0Ax+KxBMfkLiDH4rJEx+QvQMfis4TH5DBgx+K0xMfkMYDH4rYEx+QyoMfit0TH5DPAx+K4hMfkNODH4rnAAEaikAn35DYAx+K7AM"
    "fkNyDH4r1Ax+Q4QMfiv4DH5Dlgx+LBwMfkOoDH4sQAx+Q7oMfixkDH5DzAx+LIgMfkPeDH4srAx+Q/AMfizQDH5EAgx+LPQMfkQU"
    "DH4tGAx+RCYMfi08DH5EOAx+LWAMfkRKDH4thAx+RFwMfi2oDH5Ebgx+LcwMfkSADH4t8Ax+RJIMfi4UDH5EpAx+LjgMfkS2DH4u"
    "XAAEatEAn35DYAx+K7BMfkNyDH4r1Ex+Q4QMfiv4TH5Dlgx+LBxMfkOoDH4sQEx+Q7oMfixkTH5DzAx+LIhMfkPeDH4srEx+Q/AM"
    "fizQTH5EAgx+LPRMfkQUDH4tGEx+RCYMfi08TH5EOAx+LWBMfkRKDH4thEx+RFwMfi2oTH5Ebgx+LcxMfkSADH4t8Ex+RJIMfi4U"
    "TH5EpAx+LjhMfkS2DH4uXAAEc+kA/35LqAx+H5AMfku6DH4ftAx+S8wMfh/YDH5L3gx+H/wMfkvwDH4gIAx+TAIMfiBEDH5MFAx+"
    "IGgMfkwmDH4gjAx+TDgMfiCwDH5MSgx+INQMfkxcDH4g+Ax+TG4MfiEcDH5MgAx+IUAMfkySDH4hZAx+TKQMfiGIDH5Mtgx+IawM"
    "fkzIDH4h0Ax+TNoMfiH0DH5M7Ax+IhgMfkz+DH4iPAx+TRAMfiJgDH5NIgx+IoQMfk00DH4iqAx+TUYMfiLMDH5NWAx+IvAMfk1q"
    "DH4jFAx+TXwMfiM4DH5Njgx+I1wMfk2gDH4jgAx+TbIMfiOkDH5NxAx+I8gMfk3WDH4j7AAEdPEA/35LqAx+H5BMfku6DH4ftEx+"
    "S8wMfh/YTH5L3gx+H/xMfkvwDH4gIEx+TAIMfiBETH5MFAx+IGhMfkwmDH4gjEx+TDgMfiCwTH5MSgx+INRMfkxcDH4g+Ex+TG4M"
    "fiEcTH5MgAx+IUBMfkySDH4hZEx+TKQMfiGITH5Mtgx+IaxMfkzIDH4h0Ex+TNoMfiH0TH5M7Ax+IhhMfkz+DH4iPEx+TRAMfiJg"
    "TH5NIgx+IoRMfk00DH4iqEx+TUYMfiLMTH5NWAx+IvBMfk1qDH4jFEx+TXwMfiM4TH5Njgx+I1xMfk2gDH4jgEx+TbIMfiOkTH5N"
    "xAx+I8hMfk3WDH4j7AAEdfkAv35N6Ax+JBAMfk36DH4kVAx+TgwMfiSYDH5OHgx+JNwMfk4wDH4lIAx+TkIMfiVkDH5OVAx+JagM"
    "fk5mDH4l7Ax+TngMfiYwDH5Oigx+JnQMfk6cDH4muAx+Tq4Mfib8DH5OwAx+J0AMfk7SDH4nhAx+TuQMfifIDH5O9gx+KAwMfk8I"
    "DH4oUAx+TxoMfiiUDH5PLAx+KNgMfk8+DH4pHAx+T1AMfilgDH5PYgx+KaQMfk90DH4p6Ax+T4YMfiosAAR2wQC/fk3oDH4kEEx+"
    "TfoMfiRUTH5ODAx+JJhMfk4eDH4k3Ex+TjAMfiUgTH5OQgx+JWRMfk5UDH4lqEx+TmYMfiXsTH5OeAx+JjBMfk6KDH4mdEx+TpwM"
    "fia4TH5Orgx+JvxMfk7ADH4nQEx+TtIMfieETH5O5Ax+J8hMfk72DH4oDEx+TwgMfihQTH5PGgx+KJRMfk8sDH4o2Ex+Tz4Mfikc"
    "TH5PUAx+KWBMfk9iDH4ppEx+T3QMfinoTH5Phgx+KiwABHeJAP9+RygMfldYDH5HOgx+V2wMfkdMDH5XgAx+R14MfleUDH5HcAx+"
    "V6gMfkeCDH5XvAx+R5QMflfQDH5Hpgx+V+QMfke4DH5X+Ax+R8oMflgMDH5H3Ax+WCAMfkfuDH5YNAx+SAAMflhIDH5IEgx+WFwM"
    "fkgkDH5YcAx+SDYMfliEDH5ISAx+WJgMfkhaDH5YrAx+SGwMfljADH5Ifgx+WNQMfkiQDH5Y6Ax+SKIMflj8DH5ItAx+WRAMfkjG"
    "DH5ZJAx+SNgMflk4DH5I6gx+WUwMfkj8DH5ZYAx+SQ4Mfll0DH5JIAx+WYgMfkkyDH5ZnAx+SUQMflmwDH5JVgx+WcQABHiRAP9+"
    "RygMfldYTH5HOgx+V2xMfkdMDH5XgEx+R14MfleUTH5HcAx+V6hMfkeCDH5XvEx+R5QMflfQTH5Hpgx+V+RMfke4DH5X+Ex+R8oM"
    "flgMTH5H3Ax+WCBMfkfuDH5YNEx+SAAMflhITH5IEgx+WFxMfkgkDH5YcEx+SDYMfliETH5ISAx+WJhMfkhaDH5YrEx+SGwMfljA"
    "TH5Ifgx+WNRMfkiQDH5Y6Ex+SKIMflj8TH5ItAx+WRBMfkjGDH5ZJEx+SNgMflk4TH5I6gx+WUxMfkj8DH5ZYEx+SQ4Mfll0TH5J"
    "IAx+WYhMfkkyDH5ZnEx+SUQMflmwTH5JVgx+WcQABHmZAP9+SWgMfhkQDH5Jegx+GUQMfkmMDH4ZeAx+SZ4MfhmsDH5JsAx+GeAM"
    "fknCDH4aFAx+SdQMfhpIDH5J5gx+GnwMfkn4DH4asAx+SgoMfhrkDH5KHAx+GxgMfkouDH4bTAx+SkAMfhuADH5KUgx+G7QMfkpk"
    "DH4b6Ax+SnYMfhwcDH5KiAx+HFAMfkqaDH4chAx+SqwMfhy4DH5Kvgx+HOwMfkrQDH4dIAx+SuIMfh1UDH5K9Ax+HYgMfksGDH4d"
    "vAx+SxgMfh3wDH5LKgx+HiQMfks8DH4eWAx+S04Mfh6MDH5LYAx+HsAMfktyDH4e9Ax+S4QMfh8oDH5Llgx+H1wABHqhAP9+SWgM"
    "fhkQTH5Jegx+GURMfkmMDH4ZeEx+SZ4MfhmsTH5JsAx+GeBMfknCDH4aFEx+SdQMfhpITH5J5gx+GnxMfkn4DH4asEx+SgoMfhrk"
    "TH5KHAx+GxhMfkouDH4bTEx+SkAMfhuATH5KUgx+G7RMfkpkDH4b6Ex+SnYMfhwcTH5KiAx+HFBMfkqaDH4chEx+SqwMfhy4TH5K"
    "vgx+HOxMfkrQDH4dIEx+SuIMfh1UTH5K9Ax+HYhMfksGDH4dvEx+SxgMfh3wTH5LKgx+HiRMfks8DH4eWEx+S04Mfh6MTH5LYAx+"
    "HsBMfktyDH4e9Ex+S4QMfh8oTH5Llgx+H1wABH55AD9+WdgMfhRQDH5Z4gx+FFAMflnsDH4UUAx+WfYMfhRQDH5aAAx+FFAMfloK"
    "DH4UUAx+WhQMfhRQDH5aHgx+FFAABH8JAD9+WdgMfhRQTH5Z4gx+FFBMflnsDH4UUEx+WfYMfhRQTH5aAAx+FFBMfloKDH4UUEx+"
    "WhQMfhRQTH5aHgx+FFAABIOZAH9+XqgMfhfQDH5esgx+F+QMfl68DH4X+Ax+XsYMfhgMDH5e0Ax+GCAMfl7aDH4YNAx+XuQMfhhI"
    "DH5e7gx+GFwMfl74DH4YcAx+XwIMfhiEDH5fDAx+GJgMfl8WDH4YrAx+XyAMfhjADH5fKgx+GNQMfl80DH4Y6Ax+Xz4Mfhj8AASF"
    "VQCHfl/QDH5iJAx+X+IMfmJYDH5f9Ax+YowMfmAGDH5iwAx+YBgMfmL0DH5gKgx+YygMfmA8DH5jXAx+YE4MfmOQDH5gYAx+Y8QM"
    "fmByDH5j+Ax+YIQMfmQsDH5glgx+ZGAMfmCoDH5klAx+YLoMfmTIDH5gzAx+ZPwMfmDeDH5lMAx+YPAMfmVkAASF5QCHfl/QDH5i"
    "JEx+X+IMfmJYTH5f9Ax+YoxMfmAGDH5iwEx+YBgMfmL0TH5gKgx+YyhMfmA8DH5jXEx+YE4MfmOQTH5gYAx+Y8RMfmByDH5j+Ex+"
    "YIQMfmQsTH5glgx+ZGBMfmCoDH5klEx+YLoMfmTITH5gzAx+ZPxMfmDeDH5lMEx+YPAMfmVkAASX1QH/fmWYDH5/tAx+ZaoMfn/I"
    "DH5lvAx+f9wMfmXODH5/8Ax+ZeAMfoAEDH5l8gx+gBgMfmYEDH6ALAx+ZhYMfoBADH5mKAx+gFQMfmY6DH6AaAx+ZkwMfoB8DH5m"
    "Xgx+gJAMfmZwDH6ApAx+ZoIMfoC4DH5mlAx+gMwMfmamDH6A4Ax+ZrgMfoD0DH5mygx+gQgMfmbcDH6BHAx+Zu4MfoEwDH5nAAx+"
    "gUQMfmcSDH6BWAx+ZyQMfoFsDH5nNgx+gYAMfmdIDH6BlAx+Z1oMfoGoDH5nbAx+gbwMfmd+DH6B0Ax+Z5AMfoHkDH5nogx+gfgM"
    "fme0DH6CDAx+Z8YMfoIgDH5n2Ax+gjRMfmfGDH6CIEx+Z7QMfoIMTH5nogx+gfhMfmeQDH6B5Ex+Z34MfoHQTH5nbAx+gbxMfmda"
    "DH6BqEx+Z0gMfoGUTH5nNgx+gYBMfmckDH6BbEx+ZxIMfoFYTH5nAAx+gURMfmbuDH6BMEx+ZtwMfoEcTH5mygx+gQhMfma4DH6A"
    "9Ex+ZqYMfoDgTH5mlAx+gMxMfmaCDH6AuEx+ZnAMfoCkTH5mXgx+gJBMfmZMDH6AfEx+ZjoMfoBoTH5mKAx+gFRMfmYWDH6AQEx+"
    "ZgQMfoAsTH5l8gx+gBhMfmXgDH6ABEx+Zc4Mfn/wTH5lvAx+f9xMfmWqDH5/yAAEmd0B/35n6gx+gkgMfmf8DH6CXAx+aA4MfoJw"
    "DH5oIAx+goQMfmgyDH6CmAx+aEQMfoKsDH5oVgx+gsAMfmhoDH6C1Ax+aHoMfoLoDH5ojAx+gvwMfmieDH6DEAx+aLAMfoMkDH5o"
    "wgx+gzgMfmjUDH6DTAx+aOYMfoNgDH5o+Ax+g3QMfmkKDH6DiAx+aRwMfoOcDH5pLgx+g7AMfmlADH6DxAx+aVIMfoPYDH5pZAx+"
    "g+wMfml2DH6EAAx+aYgMfoQUDH5pmgx+hCgMfmmsDH6EPAx+ab4MfoRQDH5p0Ax+hGQMfmniDH6EeAx+afQMfoSMDH5qBgx+hKAM"
    "fmoYDH6EtAx+aioMfoTITH5qGAx+hLRMfmoGDH6EoEx+afQMfoSMTH5p4gx+hHhMfmnQDH6EZEx+ab4MfoRQTH5prAx+hDxMfmma"
    "DH6EKEx+aYgMfoQUTH5pdgx+hABMfmlkDH6D7Ex+aVIMfoPYTH5pQAx+g8RMfmkuDH6DsEx+aRwMfoOcTH5pCgx+g4hMfmj4DH6D"
    "dEx+aOYMfoNgTH5o1Ax+g0xMfmjCDH6DOEx+aLAMfoMkTH5ongx+gxBMfmiMDH6C/Ex+aHoMfoLoTH5oaAx+gtRMfmhWDH6CwEx+"
    "aEQMfoKsTH5oMgx+gphMfmggDH6ChEx+aA4MfoJwTH5n/Ax+glwABJvlAf9+ajwMfoTcDH5qTgx+hQAMfmpgDH6FJAx+anIMfoVI"
    "DH5qhAx+hWwMfmqWDH6FkAx+aqgMfoW0DH5qugx+hdgMfmrMDH6F/Ax+at4MfoYgDH5q8Ax+hkQMfmsCDH6GaAx+axQMfoaMDH5r"
    "Jgx+hrAMfms4DH6G1Ax+a0oMfob4DH5rXAx+hxwMfmtuDH6HQAx+a4AMfodkDH5rkgx+h4gMfmukDH6HrAx+a7YMfofQDH5ryAx+"
    "h/QMfmvaDH6IGAx+a+wMfog8DH5r/gx+iGAMfmwQDH6IhAx+bCIMfoioDH5sNAx+iMwMfmxGDH6I8Ax+bFgMfokUDH5sagx+iTgM"
    "fmx8DH6JXEx+bGoMfok4TH5sWAx+iRRMfmxGDH6I8Ex+bDQMfojMTH5sIgx+iKhMfmwQDH6IhEx+a/4MfohgTH5r7Ax+iDxMfmva"
    "DH6IGEx+a8gMfof0TH5rtgx+h9BMfmukDH6HrEx+a5IMfoeITH5rgAx+h2RMfmtuDH6HQEx+a1wMfoccTH5rSgx+hvhMfms4DH6G"
    "1Ex+ayYMfoawTH5rFAx+hoxMfmsCDH6GaEx+avAMfoZETH5q3gx+hiBMfmrMDH6F/Ex+aroMfoXYTH5qqAx+hbRMfmqWDH6FkEx+"
    "aoQMfoVsTH5qcgx+hUhMfmpgDH6FJEx+ak4MfoUAAASd7QH/fmyODH6E3Ax+bKAMfoUADH5ssgx+hSQMfmzEDH6FSAx+bNYMfoVs"
    "DH5s6Ax+hZAMfmz6DH6FtAx+bQwMfoXYDH5tHgx+hfwMfm0wDH6GIAx+bUIMfoZEDH5tVAx+hmgMfm1mDH6GjAx+bXgMfoawDH5t"
    "igx+htQMfm2cDH6G+Ax+ba4MfoccDH5twAx+h0AMfm3SDH6HZAx+beQMfoeIDH5t9gx+h6wMfm4IDH6H0Ax+bhoMfof0DH5uLAx+"
    "iBgMfm4+DH6IPAx+blAMfohgDH5uYgx+iIQMfm50DH6IqAx+boYMfojMDH5umAx+iPAMfm6qDH6JFAx+brwMfok4DH5uzgx+iVxM"
    "fm68DH6JOEx+bqoMfokUTH5umAx+iPBMfm6GDH6IzEx+bnQMfoioTH5uYgx+iIRMfm5QDH6IYEx+bj4Mfog8TH5uLAx+iBhMfm4a"
    "DH6H9Ex+bggMfofQTH5t9gx+h6xMfm3kDH6HiEx+bdIMfodkTH5twAx+h0BMfm2uDH6HHEx+bZwMfob4TH5tigx+htRMfm14DH6G"
    "sEx+bWYMfoaMTH5tVAx+hmhMfm1CDH6GREx+bTAMfoYgTH5tHgx+hfxMfm0MDH6F2Ex+bPoMfoW0TH5s6Ax+hZBMfmzWDH6FbEx+"
    "bMQMfoVITH5ssgx+hSRMfmygDH6FAAAEn/UB/35u4Ax+hNwMfm7yDH6FAAx+bwQMfoUkDH5vFgx+hUgMfm8oDH6FbAx+bzoMfoWQ"
    "DH5vTAx+hbQMfm9eDH6F2Ax+b3AMfoX8DH5vggx+hiAMfm+UDH6GRAx+b6YMfoZoDH5vuAx+howMfm/KDH6GsAx+b9wMfobUDH5v"
    "7gx+hvgMfnAADH6HHAx+cBIMfodADH5wJAx+h2QMfnA2DH6HiAx+cEgMfoesDH5wWgx+h9AMfnBsDH6H9Ax+cH4MfogYDH5wkAx+"
    "iDwMfnCiDH6IYAx+cLQMfoiEDH5wxgx+iKgMfnDYDH6IzAx+cOoMfojwDH5w/Ax+iRQMfnEODH6JOAx+cSAMfolcTH5xDgx+iThM"
    "fnD8DH6JFEx+cOoMfojwTH5w2Ax+iMxMfnDGDH6IqEx+cLQMfoiETH5wogx+iGBMfnCQDH6IPEx+cH4MfogYTH5wbAx+h/RMfnBa"
    "DH6H0Ex+cEgMfoesTH5wNgx+h4hMfnAkDH6HZEx+cBIMfodATH5wAAx+hxxMfm/uDH6G+Ex+b9wMfobUTH5vygx+hrBMfm+4DH6G"
    "jEx+b6YMfoZoTH5vlAx+hkRMfm+CDH6GIEx+b3AMfoX8TH5vXgx+hdhMfm9MDH6FtEx+bzoMfoWQTH5vKAx+hWxMfm8WDH6FSEx+"
    "bwQMfoUkTH5u8gx+hQAABKH9Af9+cTIMfoTcDH5xRAx+hQAMfnFWDH6FJAx+cWgMfoVIDH5xegx+hWwMfnGMDH6FkAx+cZ4MfoW0"
    "DH5xsAx+hdgMfnHCDH6F/Ax+cdQMfoYgDH5x5gx+hkQMfnH4DH6GaAx+cgoMfoaMDH5yHAx+hrAMfnIuDH6G1Ax+ckAMfob4DH5y"
    "Ugx+hxwMfnJkDH6HQAx+cnYMfodkDH5yiAx+h4gMfnKaDH6HrAx+cqwMfofQDH5yvgx+h/QMfnLQDH6IGAx+cuIMfog8DH5y9Ax+"
    "iGAMfnMGDH6IhAx+cxgMfoioDH5zKgx+iMwMfnM8DH6I8Ax+c04MfokUDH5zYAx+iTgMfnNyDH6JXEx+c2AMfok4TH5zTgx+iRRM"
    "fnM8DH6I8Ex+cyoMfojMTH5zGAx+iKhMfnMGDH6IhEx+cvQMfohgTH5y4gx+iDxMfnLQDH6IGEx+cr4Mfof0TH5yrAx+h9BMfnKa"
    "DH6HrEx+cogMfoeITH5ydgx+h2RMfnJkDH6HQEx+clIMfoccTH5yQAx+hvhMfnIuDH6G1Ex+chwMfoawTH5yCgx+hoxMfnH4DH6G"
    "aEx+ceYMfoZETH5x1Ax+hiBMfnHCDH6F/Ex+cbAMfoXYTH5xngx+hbRMfnGMDH6FkEx+cXoMfoVsTH5xaAx+hUhMfnFWDH6FJEx+"
    "cUQMfoUAAASumQB/fomADH4UUAx+iYoMfhRQDH6JlAx+FFAMfomeDH4UUAx+iagMfhRQDH6Jsgx+FFAMfom8DH4UUAx+icYMfhRQ"
    "DH6J0Ax+FFAMfonaDH4UUAx+ieQMfhRQDH6J7gx+FFAMfon4DH4UUAx+igIMfhRQDH6KDAx+FFAMfooWDH4UUAAEryEAH36KIAx+"
    "FFAMfooqDH4UUAx+ijQMfhRQDH6KPgx+FFAABLHJAf9+ivgMfhRQDH6LAgx+FFAMfosMDH4UUAx+ixYMfhRQDH6LIAx+FFAMfosq"
    "DH4UUAx+izQMfhRQDH6LPgx+FFAMfotIDH4UUAx+i1IMfhRQDH6LXAx+FFAMfotmDH4UUAx+i3AMfhRQDH6Legx+FFAMfouEDH4U"
    "UAx+i44MfhRQDH6LmAx+FFAMfouiDH4UUAx+i6wMfhRQDH6Ltgx+FFAMfovADH4UUAx+i8oMfhRQDH6L1Ax+FFAMfoveDH4UUAx+"
    "i+gMfhRQDH6L8gx+FFAMfov8DH4UUAx+jAYMfhRQDH6MEAx+FFAMfowaDH4UUAx+jCQMfhRQDH6MLgx+FFAMfow4DH4UUAx+jEIM"
    "fhRQDH6MTAx+FFAMfoxWDH4UUAx+jGAMfhRQDH6Magx+FFAMfox0DH4UUAx+jH4MfhRQDH6MiAx+FFAMfoySDH4UUAx+jJwMfhRQ"
    "DH6Mpgx+FFAMfoywDH4UUAx+jLoMfhRQDH6MxAx+FFAMfozODH4UUAx+jNgMfhRQDH6M4gx+FFAMfozsDH4UUAx+jPYMfhRQDH6N"
    "AAx+FFAMfo0KDH4UUAx+jRQMfhRQDH6NHgx+FFAMfo0oDH4UUAx+jTIMfhRQDH6NPAx+FFAMfo1GDH4UUAx+jVAMfhRQDH6NWgx+"
    "FFAMfo1kDH4UUAx+jW4MfhRQAAS1pQADfr3wAAS1tQADfr54AAS1xQADfr8AAAS11QADfr+IAAS15QADfsAQAAS19QADfsCYAAS2"
    "BQADfsEgAAS2FQADfsGoAAS2JQADfsIwAAS2NQADfsK4AAS2RQADfsNAAAS2VQADfsPIAAS2ZQADfsRQAAS2dQADfsTYAAS2hQAD"
    "fsVgAAS2lQADfsXoAAS2pQADfsZwAAS2tQADfqOoAATH+QF/fp1GDH6lMAx+nWgMfqW0DH6digx+pjgMfp2sDH6mvAx+nc4MfqdA"
    "DH6d8Ax+p8QMfp4SDH6oSAx+njQMfqjMDH6eVgx+qVAMfp54DH6p1Ax+npoMfqpYDH6evAx+qtwMfp7eDH6rYAx+nwAMfqvkDH6f"
    "Igx+rGgMfp9EDH6s7Ax+n2YMfq1wDH6fiAx+rfQMfp+qDH6ueAx+n8wMfq78DH6f7gx+r4AMfqAQDH6wBAx+oDIMfrCIDH6gVAx+"
    "sQwMfqB2DH6xkAx+oJgMfrIUDH6gugx+spgMfqDcDH6zHAx+oP4MfrOgDH6hIAx+tCQMfqFCDH60qAx+oWQMfrUsDH6hhgx+tbAM"
    "fqGoDH62NAx+ocoMfra4DH6h7Ax+tzwMfqIODH63wAx+ojAMfrhEDH6iUgx+uMgMfqJ0DH65TAx+opYMfrnQDH6iuAx+ulQMfqLa"
    "DH662Ax+ovwMfrtcDH6jHgx+u+AMfqNADH68ZAx+o2IMfrzoDH6jhAx+vWwABOJBAH9+koQMfo+sDH6Slgx+j6wMfpKoDH6PrAx+"
    "kroMfo+sDH6SzAx+j6wMfpLeDH6PrAx+kvAMfo+sDH6TAgx+j6wMfpMUDH6PrEx+kwIMfo+sTH6S8Ax+j6xMfpLeDH6PrEx+kswM"
    "fo+sTH6Sugx+j6xMfpKoDH6PrEx+kpYMfo+sAATiyQB/fpMmDH6PwAx+kzgMfo/ADH6TSgx+j8AMfpNcDH6PwAx+k24Mfo/ADH6T"
    "gAx+j8AMfpOSDH6PwAx+k6QMfo/ADH6Ttgx+j8BMfpOkDH6PwEx+k5IMfo/ATH6TgAx+j8BMfpNuDH6PwEx+k1wMfo/ATH6TSgx+"
    "j8BMfpM4DH6PwAAE41EAf36TyAx+j9QMfpPaDH6P1Ax+k+wMfo/UDH6T/gx+j9QMfpQQDH6P1Ax+lCIMfo/UDH6UNAx+j9QMfpRG"
    "DH6P1Ax+lFgMfo/UTH6URgx+j9RMfpQ0DH6P1Ex+lCIMfo/UTH6UEAx+j9RMfpP+DH6P1Ex+k+wMfo/UTH6T2gx+j9QABOPZAH9+"
    "lGoMfo/oDH6UfAx+j+gMfpSODH6P6Ax+lKAMfo/oDH6Usgx+j+gMfpTEDH6P6Ax+lNYMfo/oDH6U6Ax+j+gMfpT6DH6P6Ex+lOgM"
    "fo/oTH6U1gx+j+hMfpTEDH6P6Ex+lLIMfo/oTH6UoAx+j+hMfpSODH6P6Ex+lHwMfo/oAATkYQB/fpUMDH6P/Ax+lR4Mfo/8DH6V"
    "MAx+j/wMfpVCDH6P/Ax+lVQMfo/8DH6VZgx+j/wMfpV4DH6P/Ax+lYoMfo/8DH6VnAx+j/xMfpWKDH6P/Ex+lXgMfo/8TH6VZgx+"
    "j/xMfpVUDH6P/Ex+lUIMfo/8TH6VMAx+j/xMfpUeDH6P/AAE5OkAf36Vrgx+kBAMfpXADH6QEAx+ldIMfpAQDH6V5Ax+kBAMfpX2"
    "DH6QEAx+lggMfpAQDH6WGgx+kBAMfpYsDH6QEAx+lj4MfpAQTH6WLAx+kBBMfpYaDH6QEEx+lggMfpAQTH6V9gx+kBBMfpXkDH6Q"
    "EEx+ldIMfpAQTH6VwAx+kBAABOVxAH9+llAMfpAkDH6WYgx+kCQMfpZ0DH6QJAx+loYMfpAkDH6WmAx+kCQMfpaqDH6QJAx+lrwM"
    "fpAkDH6Wzgx+kCQMfpbgDH6QJEx+ls4MfpAkTH6WvAx+kCRMfpaqDH6QJEx+lpgMfpAkTH6Whgx+kCRMfpZ0DH6QJEx+lmIMfpAk"
    "AATl+QB/fpbyDH6QOAx+lwQMfpA4DH6XFgx+kDgMfpcoDH6QOAx+lzoMfpA4DH6XTAx+kDgMfpdeDH6QOAx+l3AMfpA4DH6Xggx+"
    "kDhMfpdwDH6QOEx+l14MfpA4TH6XTAx+kDhMfpc6DH6QOEx+lygMfpA4TH6XFgx+kDhMfpcEDH6QOAAE5oEAf36XlAx+kEwMfpem"
    "DH6QTAx+l7gMfpBMDH6Xygx+kEwMfpfcDH6QTAx+l+4MfpBMDH6YAAx+kEwMfpgSDH6QTAx+mCQMfpBMTH6YEgx+kExMfpgADH6Q"
    "TEx+l+4MfpBMTH6X3Ax+kExMfpfKDH6QTEx+l7gMfpBMTH6Xpgx+kEwABOcJAH9+mDYMfpBgDH6YSAx+kGAMfphaDH6QYAx+mGwM"
    "fpBgDH6Yfgx+kGAMfpiQDH6QYAx+mKIMfpBgDH6YtAx+kGAMfpjGDH6QYEx+mLQMfpBgTH6Yogx+kGBMfpiQDH6QYEx+mH4MfpBg"
    "TH6YbAx+kGBMfphaDH6QYEx+mEgMfpBgAATnkQB/fpjYDH6QdAx+mOoMfpB0DH6Y/Ax+kHQMfpkODH6QdAx+mSAMfpB0DH6ZMgx+"
    "kHQMfplEDH6QdAx+mVYMfpB0DH6ZaAx+kHRMfplWDH6QdEx+mUQMfpB0TH6ZMgx+kHRMfpkgDH6QdEx+mQ4MfpB0TH6Y/Ax+kHRM"
    "fpjqDH6QdAAE6BkAf36Zegx+kIgMfpmMDH6QiAx+mZ4MfpCIDH6ZsAx+kIgMfpnCDH6QiAx+mdQMfpCIDH6Z5gx+kIgMfpn4DH6Q"
    "iAx+mgoMfpCITH6Z+Ax+kIhMfpnmDH6QiEx+mdQMfpCITH6Zwgx+kIhMfpmwDH6QiEx+mZ4MfpCITH6ZjAx+kIgABOihAH9+mhwM"
    "fpCcDH6aLgx+kJwMfppADH6QnAx+mlIMfpCcDH6aZAx+kJwMfpp2DH6QnAx+mogMfpCcDH6amgx+kJwMfpqsDH6QnEx+mpoMfpCc"
    "TH6aiAx+kJxMfpp2DH6QnEx+mmQMfpCcTH6aUgx+kJxMfppADH6QnEx+mi4MfpCcAATpKQB/fpq+DH6QsAx+mtAMfpCwDH6a4gx+"
    "kLAMfpr0DH6QsAx+mwYMfpCwDH6bGAx+kLAMfpsqDH6QsAx+mzwMfpCwDH6bTgx+kLBMfps8DH6QsEx+myoMfpCwTH6bGAx+kLBM"
    "fpsGDH6QsEx+mvQMfpCwTH6a4gx+kLBMfprQDH6QsAAE6bEAf36bYAx+kMQMfptyDH6QxAx+m4QMfpDEDH6blgx+kMQMfpuoDH6Q"
    "xAx+m7oMfpDEDH6bzAx+kMQMfpveDH6QxAx+m/AMfpDETH6b3gx+kMRMfpvMDH6QxEx+m7oMfpDETH6bqAx+kMRMfpuWDH6QxEx+"
    "m4QMfpDETH6bcgx+kMQABOo5AH9+nAIMfpDYDH6cFAx+kNgMfpwmDH6Q2Ax+nDgMfpDYDH6cSgx+kNgMfpxcDH6Q2Ax+nG4MfpDY"
    "DH6cgAx+kNgMfpySDH6Q2Ex+nIAMfpDYTH6cbgx+kNhMfpxcDH6Q2Ex+nEoMfpDYTH6cOAx+kNhMfpwmDH6Q2Ex+nBQMfpDYAATq"
    "wQB/fpykDH6Q7Ax+nLYMfpDsDH6cyAx+kOwMfpzaDH6Q7Ax+nOwMfpDsDH6c/gx+kOwMfp0QDH6Q7Ax+nSIMfpDsDH6dNAx+kOxM"
    "fp0iDH6Q7Ex+nRAMfpDsTH6c/gx+kOxMfpzsDH6Q7Ex+nNoMfpDsTH6cyAx+kOxMfpy2DH6Q7AAE73AAcIx+2MCMftjQjH7ZkIx+"
    "2iCMfttwjH7c0Ix+3eCMft4gjH7eYIx+3pCMft7AjH7M9Ix+3kCMfuMgjH76EIx+zPSMfuPgjH7koIx+5WCMft2AjH7dsIx+3ACM"
    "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"
    "jQAHfsxwDH1wAAAE/dEAB31wAAx+zHAABP4NAAd+zHAMfXAAAAT+YQALfsxwDH1wAAx/BZwABP7lABN9cAAMfsxwDH8FUAxkD0CM"
    "fvuAAAT/dQATfXAADH7McAx+zGCMfvuADH8FUAAE/60AB37McIx+0LwABQAxAA99cAAMfsxwDH8FUIx++4AABQENAA99cAAMfsxw"
    "DH8FUIx++4AABQFVAAd+zHAMfXAAAAUBwQALfsxwDH1wAIx++vAABQH5AAN9cAAABQIpAAN9cAAABQJhAAd9cAAMfsxwAAUCjQAD"
    "fXAAAAUCpQADU+4VAAUC1QADfXAAAAUDBQADfXAAAAUDQQALfsxwDH1wWAxRXDgABQTlAB99cACMfvqwjH75IIx++PD/YAAAjH77"
    "gAC4AAAMU+3gAAUFDAAIjH74sIx++IAABQXgACyMfviAjH76sIx+7IAMfXAAIAAAAIx++LCMftC8DH7L8Ax+/6gABAAAjH7XRAAF"
    "BxgAKIx+zPSMftAoDH7MIgx9cADAsAEEjH720Ix+0JCMfvkgjH748Ix+0LwABQdpAAd9cACMftO2AAUIGQAXfsxwjH77IAx9cACM"
    "fvkgjH748AwNf8AABQjZABd+zHCMfvsgDH1wAIx++SCMfvjwDA2CwAAFCZkAF37McIx++yAMfXAAjH75IIx++PAMDYKQAAUKWQAX"
    "fsxwjH77IAx9cACMfvkgjH748AwNgpAABQq9ABN/AcCMfu0gjH71YAx/AuAMfsusAAULmAAwjH7M9Ix+0CgMfswiDH1wAIx+9tDA"
    "sAAEjH7QkIx++SCMfvjwjH7QvADAQMAMDZowAAUMeAAgjH77IAx+y/AMfXAADH7/OgwNNLAAAoAADA2ygIx+0LwABQ0ZAAd9cACM"
    "fvuAAAUNKQADU+3gAAUNNAAEjH74gAAFDm0AF31wAAx/B5AEAAAADH4UHAAIAAAMBpNwAAUPTQAHfXAADAaTcAAFD8gACIx++vAM"
    "fXAAAAUQuQAXfXAADAaTcIx++4AAAQAAjH72NIx+6kAABREhAAd9cAAMDhMgAAURZQADfXAAAAUVcQAXHDMoQcZObQx/B5AEAAAA"
    "DH1wAAx+FFQABRYFAA99cAAMfweQBAAAAAx+FBwABRaxAAN9cAAABRdRAAN9cAAABRmhAAN9cAAABRoJAAN+FFAABRppAAN+FFAA"
    "BRuxAAt9cAAMfv/QDH7L4gAFHEEAA34UUAAFHL0ADw3O/gx+yyAMfXAADH7McAAFHP0AA31wAAAFHTkAA31wAAAFHWUAA37HCAAF"
    "HZ0AA37HCAAFHe0AC31wAAx/B5AMBpNwAAUeSQALfXAADH7MAox++yAABR6hAAd+zHAMfXAAAAUe9QADfXAAAAUfNQADfXAAAAUf"
    "ZAAEjH77IAAFH5UAAxwzKAAFH8wABIx+8xAABScxAH9/AcAMfsusDH8B0gx+y6wMfwHkDH7LrAx/AfYMfsusDH8CCAx+y6wMfwIa"
    "DH7LrAx/AiwMfsusDH8CPgx+y6wMfwJQDH7LrAx/AmIMfsusDH8CdAx+y6wMfwKGDH7LrAx/ApgMfsusDH8Cqgx+y6wMfwK8DH7L"
    "rAx/As4MfsusAAUnwAAUjH7mIAx+y8AMfsumjH7oUIx+54AABSfdAAN+y6AABSkAACCMfz+wDH40DAx+FwiMf1pQjH9N0Ix/S+CM"
    "f0vgDH4XAAAFKYUADn6RVAx+j46Mft8AjH7iAAUpnQADfo+EAAUxUAAEDH8NUAAFMWAABAx/DdAABTGAAAQMfw3gAAUxoACYDH8N"
    "6Ax+FFAMfw36DH4UUAx/DgwMfhRQDH8OHgx+FFAMfw4wDH4UUAx/DkIMfhRQDH8OVAx+FFAMfw5mDH4UUAx/DngMfhRQDH8Oigx+"
    "FFAMfw6cDH4UUAx/Dq4MfhRQDH8OwAx+FFAMfw7SDH4UUAx/DuQMfhRQDH8O9gx+FFAMfw8IDH4UUAx/DxIMfhRQDH8PHAx+FFAA"
    "BTNZAAEFAAUzYwABBQAFM20AAQMABTN4AAwGYAZhBmIGfwaUByQABTRQAAQGzw7PAAU0YAA0Bt8G4AbhBuIO3w7gDuEO4gcUBxUH"
    "FgcXBxgHGQAAAAAMfjqkAAGGoAAAJxAAAADIDH48DAAFNKAABAx+PbQABTSwAAQMfjskAAU0wAAEDH6KSAAFNNAABAx+itAABTTg"
    "AAQMfo14AAU08AAkDH46tAAAw1AAABOIAAAAZAx+OsQAAMNQAAATiAAAAGQMfkEwAAU1IAAEDH5EyAAFNTAABAx+RVAABTVAAAQM"
    "fkXYAAU1UAAEDH5GgAAFNWAABAx+X0gABTVwAAQMflooAAU1gAAEDH5auAAFNZAABAx+UzgABTWgAAQMflRAAAU1sAAEDH5VSAAF"
    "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"
    "vAAFmlEAD31wAIx++SAABgAAjH748AAFnBwACIx+8dAMfXAAAAWcLAAIjH74gIx+8nAABZ3pAA99cACMfviwjH7QvIx+8nAABZ/A"
    "ABiMfuzgDH1wAAx+OcSMftMkjH7sgIx+0+gABZ/gAASMftC8AAWh0AAIjH7x0Ax9cAAABaHoABSMfvqwjH74gIx++SAACgAAjH74"
    "8AAFogQABIx+0LwABaKkAAiMfvJwDH1wAAAFpJEAC31wAIx++SCMfvjwAAWkqAAYjH77gL////+MfvpgjH768Ax+OfSMfviwAAWm"
    "aAAsjH7xQIx+6PAMfXAAjH7sgAAYAAAMfjn6jH75IIx++PAAAoAADApTgAx+OhQABaglACN9cACMfviwjH7xQIx+6PCMfuyADH46"
    "Pox++SCMfvjwjH7TAAAFqaEAJ31wAIx+8dCMfvkgjH748Ix++ICMfuyAjH768AAEAAAMfvwYjH7TEgAFq0gACIx+8dAMfXAAAAWr"
    "WAAUjH74gIx+7ICMfuHAAAGAAIx+0LwABa3tAD9+FAgMfpGMDH4UGgx+kYwMfhQsDH6RjAx+FD4MfpGMDH4UUAx+kYwMfhRiDH6R"
    "jAx+FHQMfpGMDH4Uhgx+kYwABa41AEd+FJgMfpGMDH4Uqgx+kYwMfhS8DH6RjAx+FM4MfpGMDH4U4Ax+kYwMfhTyDH6RjAx+FQQM"
    "fpGMDH4VFgx+kYwMfhUoDH6RjAAFroUAh34VOgx+kcAMfhVMDH6SBAx+FV4MfpJIDH4VcAx+kowMfhWCDH6S0Ax+FZQMfpMUDH4V"
    "pgx+k1gMfhW4DH6TnAx+FcoMfpPgDH4V3Ax+lCQMfhXuDH6UaAx+FgAMfpSsDH4WEgx+lPAMfhYkDH6VNAx+FjYMfpV4DH4WSAx+"
    "lbwMfhZaDH6WAAAFsVUA/34XlAx+WpAMfhemDH5akAx+F7gMflqQDH4Xygx+WpAMfhfcDH5akAx+F+4MflqQDH4YAAx+WpAMfhgS"
    "DH5akAx+GCQMflqQDH4YNgx+WpAMfhhIDH5akAx+GFoMflqQDH4YbAx+WpAMfhh+DH5akAx+GJAMflqQDH4Yogx+WpAMfhi0DH5a"
    "kAx+GMYMflqQDH4Y2Ax+WpAMfhjqDH5akAx+GPwMflqQDH4ZDgx+WpAMfhkgDH5akAx+GTIMflqQDH4ZRAx+WpAMfhlWDH5akAx+"
    "GWgMflqQDH4Zegx+WpAMfhmMDH5akAx+GZ4MflqQDH4ZsAx+WpAMfhnCDH5akAAFtyUA/34bfgx+mDQMfhuQDH6YNAx+G6IMfpg0"
    "DH4btAx+mDQMfhvGDH6YNAx+G9gMfpg0DH4b6gx+mDQMfhv8DH6YNAx+HA4Mfpg0DH4cIAx+mDQMfhwyDH6YNAx+HEQMfpg0DH4c"
    "Vgx+mDQMfhxoDH6YNAx+HHoMfpg0DH4cjAx+mDQMfhyeDH6YNEx+HIwMfpg0TH4cegx+mDRMfhxoDH6YNEx+HFYMfpg0TH4cRAx+"
    "mDRMfhwyDH6YNEx+HCAMfpg0TH4cDgx+mDRMfhv8DH6YNEx+G+oMfpg0TH4b2Ax+mDRMfhvGDH6YNEx+G7QMfpg0TH4bogx+mDRM"
    "fhuQDH6YNAAFuC0BB34csAx+mDQMfhzCDH6YNAx+HNQMfpg0DH4c5gx+mDQMfhz4DH6YNAx+HQoMfpg0DH4dHAx+mDQMfh0uDH6Y"
    "NAx+HUAMfpg0DH4dUgx+mDQMfh1kDH6YNAx+HXYMfpg0DH4diAx+mDQMfh2aDH6YNAx+HawMfpg0DH4dvgx+mDQMfh3QDH6YNEx+"
    "Hb4Mfpg0TH4drAx+mDRMfh2aDH6YNEx+HYgMfpg0TH4ddgx+mDRMfh1kDH6YNEx+HVIMfpg0TH4dQAx+mDRMfh0uDH6YNEx+HRwM"
    "fpg0TH4dCgx+mDRMfhz4DH6YNEx+HOYMfpg0TH4c1Ax+mDRMfhzCDH6YNEx+HLAMfpg0AAW5PQA/fh3iDH5akAx+HfQMflqQDH4e"
    "Bgx+WpAMfh4YDH5akAx+HioMflqQDH4ePAx+WpAMfh5ODH5akAx+HmAMflqQAAW5hQD/fh5yDH5akAx+HoQMflqQDH4elgx+WpAM"
    "fh6oDH5akAx+HroMflqQDH4ezAx+WpAMfh7eDH5akAx+HvAMflqQDH4fAgx+WpAMfh8UDH5akAx+HyYMflqQDH4fOAx+WpAMfh9K"
    "DH5akAx+H1wMflqQDH4fbgx+WpAMfh+ADH5akAx+H5IMflqQTH4fgAx+WpBMfh9uDH5akEx+H1wMflqQTH4fSgx+WpBMfh84DH5a"
    "kEx+HyYMflqQTH4fFAx+WpBMfh8CDH5akEx+HvAMflqQTH4e3gx+WpBMfh7MDH5akEx+HroMflqQTH4eqAx+WpBMfh6WDH5akEx+"
    "HoQMflqQAAW7wQD/fiMMDH5akAx+Ix4MflqQDH4jMAx+WpAMfiNCDH5akAx+I1QMflqQDH4jZgx+WpAMfiN4DH5akAx+I4oMflqQ"
    "DH4jnAx+WpAMfiOuDH5akAx+I8AMflqQDH4j0gx+WpAMfiPkDH5akAx+I/YMflqQDH4kCAx+WpAMfiQaDH5akAx+JCwMflqQTH4k"
    "Ggx+WpBMfiQIDH5akEx+I/YMflqQTH4j5Ax+WpBMfiPSDH5akEx+I8AMflqQTH4jrgx+WpBMfiOcDH5akEx+I4oMflqQTH4jeAx+"
    "WpBMfiNmDH5akEx+I1QMflqQTH4jQgx+WpBMfiMwDH5akEx+Ix4MflqQAAW9GQA/fiVIDH6YSAx+JVIMfphIDH4lXAx+mEgMfiVm"
    "DH6YSAx+JXAMfphIDH4legx+mEgMfiWEDH6YSAx+JY4MfphIAAW+gQB/fiXgDH5akAx+JfIMflqQDH4mBAx+WpAMfiYWDH5akAx+"
    "JigMflqQDH4mOgx+WpAMfiZMDH5akAx+Jl4MflqQDH4mcAx+WpAMfiaCDH5akAx+JpQMflqQDH4mpgx+WpAMfia4DH5akAx+JsoM"
    "flqQDH4m3Ax+WpAMfibuDH5akAAFvwkAf34l4Ax+WpBMfiXyDH5akEx+JgQMflqQTH4mFgx+WpBMfiYoDH5akEx+JjoMflqQTH4m"
    "TAx+WpBMfiZeDH5akEx+JnAMflqQTH4mggx+WpBMfiaUDH5akEx+JqYMflqQTH4muAx+WpBMfibKDH5akEx+JtwMflqQTH4m7gx+"
    "WpAABcOBAH9+KBAMfpigDH4oIgx+mwQMfig0DH6bSAx+KEYMfpuMDH4oWAx+m9AMfihqDH6cFAx+KHwMfpxYDH4ojgx+nJwMfiig"
    "DH6c4Ax+KLIMfp0kDH4oxAx+nWgMfijWDH6drAx+KOgMfp3wDH4o+gx+niQMfikMDH6eWAx+KR4Mfp5YAAXECQB/fikwDH6YoAx+"
    "KUIMfpjkDH4pVAx+mSgMfilmDH6ZbAx+KXgMfpmwDH4pigx+mfQMfimcDH6aOAx+Ka4Mfpp8DH4pwAx+msAMfinSDH6afAx+KeQM"
    "fpo4DH4p9gx+mfQMfioIDH6ZsAx+KhoMfplsDH4qLAx+mSgMfio+DH6Y5AAFxJEAf34qUAx+WzQMfipiDH5bNAx+KnQMfls0DH4q"
    "hgx+WzQMfiqYDH5bNAx+KqoMfls0DH4qvAx+WzQMfirODH5bNAx+KuAMfls0DH4q8gx+WzQMfisEDH5bNAx+KxYMfls0DH4rKAx+"
    "WzQMfis6DH5bNAx+K0wMfls0DH4rXgx+WzQABcUZAH9+KBAMfpigTH4oIgx+mwRMfig0DH6bSEx+KEYMfpuMTH4oWAx+m9BMfihq"
    "DH6cFEx+KHwMfpxYTH4ojgx+nJxMfiigDH6c4Ex+KLIMfp0kTH4oxAx+nWhMfijWDH6drEx+KOgMfp3wTH4o+gx+niRMfikMDH6e"
    "WEx+KR4Mfp5YAAXFoQB/fikwDH6YoEx+KUIMfpjkTH4pVAx+mShMfilmDH6ZbEx+KXgMfpmwTH4pigx+mfRMfimcDH6aOEx+Ka4M"
    "fpp8TH4pwAx+msBMfinSDH6afEx+KeQMfpo4TH4p9gx+mfRMfioIDH6ZsEx+KhoMfplsTH4qLAx+mShMfio+DH6Y5AAFxikAf34q"
    "UAx+WzRMfipiDH5bNEx+KnQMfls0TH4qhgx+WzRMfiqYDH5bNEx+KqoMfls0TH4qvAx+WzRMfirODH5bNEx+KuAMfls0TH4q8gx+"
    "WzRMfisEDH5bNEx+KxYMfls0TH4rKAx+WzRMfis6DH5bNEx+K0wMfls0TH4rXgx+WzQABcaxAD9+K3AMfphsDH4rggx+mGwMfiuU"
    "DH6YbAx+K6YMfphsDH4ruAx+mGwMfivKDH6YbAx+K9wMfphsDH4r7gx+mGwABcb5AD9+K3AMfphsTH4rggx+mGxMfiuUDH6YbEx+"
    "K6YMfphsTH4ruAx+mGxMfivKDH6YbEx+K9wMfphsTH4r7gx+mGwABcfRAD9+L8AMfpggDH4v0gx+mCAMfi/kDH6YIAx+L/YMfpgg"
    "DH4wCAx+mCAMfjAaDH6YIAx+MCwMfpggDH4wPgx+mCAABcgZAD9+L8AMfpggTH4v0gx+mCBMfi/kDH6YIEx+L/YMfpggTH4wCAx+"
    "mCBMfjAaDH6YIEx+MCwMfpggTH4wPgx+mCAABcjxAD9+MOAMfpZEDH4w8gx+lkQMfjEEDH6WRAx+MRYMfpZEDH4xKAx+lkQMfjE6"
    "DH6WRAx+MUwMfpZEDH4xXgx+lkQABcuNAf9+MbgMfpZoDH4xygx+lmgMfjHcDH6WaAx+Me4MfpZoDH4yAAx+lmgMfjISDH6WaAx+"
    "MiQMfpZoDH4yNgx+lmgMfjJIDH6WaAx+MloMfpZoDH4ybAx+lmgMfjJ+DH6WaAx+MpAMfpZoDH4yogx+lmgMfjK0DH6WaAx+MsYM"
    "fpZoDH4y2Ax+lmgMfjLqDH6WaAx+MvwMfpZoDH4zDgx+lmgMfjMgDH6WaAx+MzIMfpZoDH4zRAx+lmgMfjNWDH6WaAx+M2gMfpZo"
    "DH4zegx+lmgMfjOMDH6WaAx+M54MfpZoDH4zsAx+lmgMfjPCDH6WaAx+M9QMfpZoDH4z5gx+lmgMfjP4DH6WaEx+M+YMfpZoTH4z"
    "1Ax+lmhMfjPCDH6WaEx+M7AMfpZoTH4zngx+lmhMfjOMDH6WaEx+M3oMfpZoTH4zaAx+lmhMfjNWDH6WaEx+M0QMfpZoTH4zMgx+"
    "lmhMfjMgDH6WaEx+Mw4MfpZoTH4y/Ax+lmhMfjLqDH6WaEx+MtgMfpZoTH4yxgx+lmhMfjK0DH6WaEx+MqIMfpZoTH4ykAx+lmhM"
    "fjJ+DH6WaEx+MmwMfpZoTH4yWgx+lmhMfjJIDH6WaEx+MjYMfpZoTH4yJAx+lmhMfjISDH6WaEx+MgAMfpZoTH4x7gx+lmhMfjHc"
    "DH6WaEx+McoMfpZoAAXSFQH/fjYUDH4+pAx+NiYMfj7IDH42OAx+PuwMfjZKDH4/EAx+NlwMfj80DH42bgx+P1gMfjaADH4/fAx+"
    "NpIMfj+gDH42pAx+P8QMfja2DH4/6Ax+NsgMfkAMDH422gx+QDAMfjbsDH5AVAx+Nv4MfkB4DH43EAx+QJwMfjciDH5AwAx+NzQM"
    "fkDkDH43Rgx+QQgMfjdYDH5BLAx+N2oMfkFQDH43fAx+QXQMfjeODH5BmAx+N6AMfkG8DH43sgx+QeAMfjfEDH5CBAx+N9YMfkIo"
    "DH436Ax+QkwMfjf6DH5CcAx+OAwMfkKUDH44Hgx+QrgMfjgwDH5C3Ax+OEIMfkMADH44VAx+QyQMfjhmDH5DSAx+OHgMfkNsDH44"
    "igx+Q5AMfjicDH5DtAx+OK4MfkPYDH44wAx+Q/wMfjjSDH5EIAx+OOQMfkREDH449gx+RGgMfjkIDH5EjAx+ORoMfkSwDH45LAx+"
    "RNQMfjk+DH5E+Ax+OVAMfkUcDH45Ygx+RUAMfjl0DH5FZAx+OYYMfkWIDH45mAx+RawMfjmqDH5F0Ax+ObwMfkX0DH45zgx+RhgM"
    "fjngDH5GPAx+OfIMfkZgDH46BAx+RoQMfjoWDH5GqAx+OigMfkbMDH46Ogx+RvAMfjpMDH5HFAx+Ol4Mfkc4DH46cAx+R1wMfjqC"
    "DH5HgAAF1B0B/342FAx+PqRMfjYmDH4+yEx+NjgMfj7sTH42Sgx+PxBMfjZcDH4/NEx+Nm4Mfj9YTH42gAx+P3xMfjaSDH4/oEx+"
    "NqQMfj/ETH42tgx+P+hMfjbIDH5ADEx+NtoMfkAwTH427Ax+QFRMfjb+DH5AeEx+NxAMfkCcTH43Igx+QMBMfjc0DH5A5Ex+N0YM"
    "fkEITH43WAx+QSxMfjdqDH5BUEx+N3wMfkF0TH43jgx+QZhMfjegDH5BvEx+N7IMfkHgTH43xAx+QgRMfjfWDH5CKEx+N+gMfkJM"
    "TH43+gx+QnBMfjgMDH5ClEx+OB4MfkK4TH44MAx+QtxMfjhCDH5DAEx+OFQMfkMkTH44Zgx+Q0hMfjh4DH5DbEx+OIoMfkOQTH44"
    "nAx+Q7RMfjiuDH5D2Ex+OMAMfkP8TH440gx+RCBMfjjkDH5EREx+OPYMfkRoTH45CAx+RIxMfjkaDH5EsEx+OSwMfkTUTH45Pgx+"
    "RPhMfjlQDH5FHEx+OWIMfkVATH45dAx+RWRMfjmGDH5FiEx+OZgMfkWsTH45qgx+RdBMfjm8DH5F9Ex+Oc4MfkYYTH454Ax+RjxM"
    "fjnyDH5GYEx+OgQMfkaETH46Fgx+RqhMfjooDH5GzEx+OjoMfkbwTH46TAx+RxRMfjpeDH5HOEx+OnAMfkdcTH46ggx+R4AABd91"
    "AD9+R6QMflqQDH5Hrgx+WpAMfke4DH5akAx+R8IMflqQDH5HzAx+WpAMfkfWDH5akAx+R+AMflqQDH5H6gx+WpAABd+9AD9+R6QM"
    "flqQTH5Hrgx+WpBMfke4DH5akEx+R8IMflqQTH5HzAx+WpBMfkfWDH5akEx+R+AMflqQTH5H6gx+WpAABeJZAf9+SIQMfpZ8DH5I"
    "lgx+lnwMfkioDH6WfAx+SLoMfpZ8DH5IzAx+lnwMfkjeDH6WfAx+SPAMfpZ8DH5JAgx+lnwMfkkUDH6WfAx+SSYMfpZ8DH5JOAx+"
    "lnwMfklKDH6WfAx+SVwMfpZ8DH5Jbgx+lnwMfkmADH6WfAx+SZIMfpZ8DH5JpAx+lnwMfkm2DH6WfAx+ScgMfpZ8DH5J2gx+lnwM"
    "fknsDH6WfAx+Sf4MfpZ8DH5KEAx+lnwMfkoiDH6WfAx+SjQMfpZ8DH5KRgx+lnwMfkpYDH6WfAx+SmoMfpZ8DH5KfAx+lnwMfkqO"
    "DH6WfAx+SqAMfpZ8DH5Ksgx+lnwMfkrEDH6WfEx+SrIMfpZ8TH5KoAx+lnxMfkqODH6WfEx+SnwMfpZ8TH5Kagx+lnxMfkpYDH6W"
    "fEx+SkYMfpZ8TH5KNAx+lnxMfkoiDH6WfEx+ShAMfpZ8TH5J/gx+lnxMfknsDH6WfEx+SdoMfpZ8TH5JyAx+lnxMfkm2DH6WfEx+"
    "SaQMfpZ8TH5Jkgx+lnxMfkmADH6WfEx+SW4MfpZ8TH5JXAx+lnxMfklKDH6WfEx+STgMfpZ8TH5JJgx+lnxMfkkUDH6WfEx+SQIM"
    "fpZ8TH5I8Ax+lnxMfkjeDH6WfEx+SMwMfpZ8TH5Iugx+lnxMfkioDH6WfEx+SJYMfpZ8AAXlgQB/fkzgDH5akAx+TPIMflqQDH5N"
    "BAx+WpAMfk0WDH5akAx+TSgMflqQDH5NOgx+WpAMfk1MDH5akAx+TV4MflqQDH5NcAx+WpAMfk2CDH5akAx+TZQMflqQDH5Npgx+"
    "WpAMfk24DH5akAx+TcoMflqQDH5N3Ax+WpAMfk3uDH5akAAF5gkAf35M4Ax+WpBMfkzyDH5akEx+TQQMflqQTH5NFgx+WpBMfk0o"
    "DH5akEx+TToMflqQTH5NTAx+WpBMfk1eDH5akEx+TXAMflqQTH5Nggx+WpBMfk2UDH5akEx+TaYMflqQTH5NuAx+WpBMfk3KDH5a"
    "kEx+TdwMflqQTH5N7gx+WpAABeexAH9+TxAMflqQDH5PIgx+WpAMfk80DH5akAx+T0YMflqQDH5PWAx+WpAMfk9qDH5akAx+T3wM"
    "flqQDH5Pjgx+WpAMfk+gDH5akAx+T7IMflqQDH5PxAx+WpAMfk/WDH5akAx+T+gMflqQDH5P+gx+WpAMflAMDH5akAx+UB4MflqQ"
    "AAXpoQCfflC4DH6WkAx+UMoMfpakDH5Q3Ax+lrgMflDuDH6WzAx+UQAMfpbgDH5REgx+lvQMflEkDH6XCAx+UTYMfpccDH5RSAx+"
    "lzAMflFaDH6XRAx+UWwMfpdYDH5Rfgx+l2wMflGQDH6XgAx+UaIMfpeUDH5RtAx+l6gMflHGDH6XvAx+UdgMfpfQDH5R6gx+l+QM"
    "flH8DH6X+Ax+Ug4MfpgMAAXqSQCfflC4DH6WkEx+UMoMfpakTH5Q3Ax+lrhMflDuDH6WzEx+UQAMfpbgTH5REgx+lvRMflEkDH6X"
    "CEx+UTYMfpccTH5RSAx+lzBMflFaDH6XREx+UWwMfpdYTH5Rfgx+l2xMflGQDH6XgEx+UaIMfpeUTH5RtAx+l6hMflHGDH6XvEx+"
    "UdgMfpfQTH5R6gx+l+RMflH8DH6X+Ex+Ug4MfpgMAAXtVQCHflNwDH5akAx+U4IMflqQDH5TlAx+WpAMflOmDH5akAx+U7gMflqQ"
    "DH5Tygx+WpAMflPcDH5akAx+U+4MflqQDH5UAAx+WpAMflQSDH5akAx+VCQMflqQDH5UNgx+WpAMflRIDH5akAx+VFoMflqQDH5U"
    "bAx+WpAMflR+DH5akAx+VJAMflqQAAXt5QCHflNwDH5akEx+U4IMflqQTH5TlAx+WpBMflOmDH5akEx+U7gMflqQTH5Tygx+WpBM"
    "flPcDH5akEx+U+4MflqQTH5UAAx+WpBMflQSDH5akEx+VCQMflqQTH5UNgx+WpBMflRIDH5akEx+VFoMflqQTH5UbAx+WpBMflR+"
    "DH5akEx+VJAMflqQAAXudQD/flSiDH5akAx+VLQMflqQDH5Uxgx+WpAMflTYDH5akAx+VOoMflqQDH5U/Ax+WpAMflUODH5akAx+"
    "VSAMflqQDH5VMgx+WpAMflVEDH5akAx+VVYMflqQDH5VaAx+WpAMflV6DH5akAx+VYwMflqQDH5Vngx+WpAMflWwDH5akAx+VcIM"
    "flqQTH5VsAx+WpBMflWeDH5akEx+VYwMflqQTH5Vegx+WpBMflVoDH5akEx+VVYMflqQTH5VRAx+WpBMflUyDH5akEx+VSAMflqQ"
    "TH5VDgx+WpBMflT8DH5akEx+VOoMflqQTH5U2Ax+WpBMflTGDH5akEx+VLQMflqQAAXwnQB/flf8DH5akAx+WAYMflqQDH5YEAx+"
    "WpAMflgaDH5akAx+WCQMflqQDH5YLgx+WpAMflg4DH5akAx+WEIMflqQDH5YTAx+WpAMflhWDH5akAx+WGAMflqQDH5Yagx+WpAM"
    "flh0DH5akAx+WH4MflqQDH5YiAx+WpAMfliSDH5akAAF8UEAb3+D8Ax/hAAMf4TADH+FUAx/hqAMf4gADH+JEAx/iVAMf4mQDH+J"
    "wAx/ifCMfvukDH+JcAx/mSCMfwrgjH77pAx/meAMf5qgDH+bYAx/iLAMf4jgDH+HMAx/hEAMf4XgDH+GcAx/hIAMf4UADH+IQAAF"
    "8lUAA35jJAAF8mUAA35lLAAF8nUAA35nNAAF8oUAA35pPAAF8pUAA35rRAAF9GUAA38QWAAF9J0AA38QWAAF+qUB/35dKAx+bUwM"
    "fl06DH5tgAx+XUwMfm20DH5dXgx+begMfl1wDH5uHAx+XYIMfm5QDH5dlAx+boQMfl2mDH5uuAx+XbgMfm7sDH5dygx+byAMfl3c"
    "DH5vVAx+Xe4Mfm+IDH5eAAx+b7wMfl4SDH5v8Ax+XiQMfnAkDH5eNgx+cFgMfl5IDH5wjIx+XjYMfnBYjH5eJAx+cCSMfl4SDH5v"
    "8Ix+XgAMfm+8jH5d7gx+b4iMfl3cDH5vVIx+XcoMfm8gjH5duAx+buyMfl2mDH5uuIx+XZQMfm6EjH5dggx+blCMfl1wDH5uHIx+"
    "XV4Mfm3ojH5dTAx+bbSMfl06DH5tgMx+XSgMfm1MzH5dOgx+bYDMfl1MDH5ttMx+XV4Mfm3ozH5dcAx+bhzMfl2CDH5uUMx+XZQM"
    "fm6EzH5dpgx+brjMfl24DH5u7Mx+XcoMfm8gzH5d3Ax+b1TMfl3uDH5viMx+XgAMfm+8zH5eEgx+b/DMfl4kDH5wJMx+XjYMfnBY"
    "zH5eSAx+cIxMfl42DH5wWEx+XiQMfnAkTH5eEgx+b/BMfl4ADH5vvEx+Xe4Mfm+ITH5d3Ax+b1RMfl3KDH5vIEx+XbgMfm7sTH5d"
    "pgx+brhMfl2UDH5uhEx+XYIMfm5QTH5dcAx+bhxMfl1eDH5t6Ex+XUwMfm20TH5dOgx+bYAABfytAf9+XloMfm1MDH5ebAx+bYAM"
    "fl5+DH5ttAx+XpAMfm3oDH5eogx+bhwMfl60DH5uUAx+XsYMfm6EDH5e2Ax+brgMfl7qDH5u7Ax+XvwMfm8gDH5fDgx+b1QMfl8g"
    "DH5viAx+XzIMfm+8DH5fRAx+b/AMfl9WDH5wJAx+X2gMfnBYDH5fegx+cIyMfl9oDH5wWIx+X1YMfnAkjH5fRAx+b/CMfl8yDH5v"
    "vIx+XyAMfm+IjH5fDgx+b1SMfl78DH5vIIx+XuoMfm7sjH5e2Ax+briMfl7GDH5uhIx+XrQMfm5QjH5eogx+bhyMfl6QDH5t6Ix+"
    "Xn4Mfm20jH5ebAx+bYDMfl5aDH5tTMx+XmwMfm2AzH5efgx+bbTMfl6QDH5t6Mx+XqIMfm4czH5etAx+blDMfl7GDH5uhMx+XtgM"
    "fm64zH5e6gx+buzMfl78DH5vIMx+Xw4Mfm9UzH5fIAx+b4jMfl8yDH5vvMx+X0QMfm/wzH5fVgx+cCTMfl9oDH5wWMx+X3oMfnCM"
    "TH5faAx+cFhMfl9WDH5wJEx+X0QMfm/wTH5fMgx+b7xMfl8gDH5viEx+Xw4Mfm9UTH5e/Ax+byBMfl7qDH5u7Ex+XtgMfm64TH5e"
    "xgx+boRMfl60DH5uUEx+XqIMfm4cTH5ekAx+behMfl5+DH5ttEx+XmwMfm2AAAX+tQH/fl+MDH5tTAx+X54Mfm2ADH5fsAx+bbQM"
    "fl/CDH5t6Ax+X9QMfm4cDH5f5gx+blAMfl/4DH5uhAx+YAoMfm64DH5gHAx+buwMfmAuDH5vIAx+YEAMfm9UDH5gUgx+b4gMfmBk"
    "DH5vvAx+YHYMfm/wDH5giAx+cCQMfmCaDH5wWAx+YKwMfnCMjH5gmgx+cFiMfmCIDH5wJIx+YHYMfm/wjH5gZAx+b7yMfmBSDH5v"
    "iIx+YEAMfm9UjH5gLgx+byCMfmAcDH5u7Ix+YAoMfm64jH5f+Ax+boSMfl/mDH5uUIx+X9QMfm4cjH5fwgx+beiMfl+wDH5ttIx+"
    "X54Mfm2AzH5fjAx+bUzMfl+eDH5tgMx+X7AMfm20zH5fwgx+bejMfl/UDH5uHMx+X+YMfm5QzH5f+Ax+boTMfmAKDH5uuMx+YBwM"
    "fm7szH5gLgx+byDMfmBADH5vVMx+YFIMfm+IzH5gZAx+b7zMfmB2DH5v8Mx+YIgMfnAkzH5gmgx+cFjMfmCsDH5wjEx+YJoMfnBY"
    "TH5giAx+cCRMfmB2DH5v8Ex+YGQMfm+8TH5gUgx+b4hMfmBADH5vVEx+YC4Mfm8gTH5gHAx+buxMfmAKDH5uuEx+X/gMfm6ETH5f"
    "5gx+blBMfl/UDH5uHEx+X8IMfm3oTH5fsAx+bbRMfl+eDH5tgAAGAL0B/35gvgx+bUwMfmDQDH5tgAx+YOIMfm20DH5g9Ax+begM"
    "fmEGDH5uHAx+YRgMfm5QDH5hKgx+boQMfmE8DH5uuAx+YU4Mfm7sDH5hYAx+byAMfmFyDH5vVAx+YYQMfm+IDH5hlgx+b7wMfmGo"
    "DH5v8Ax+YboMfnAkDH5hzAx+cFgMfmHeDH5wjIx+YcwMfnBYjH5hugx+cCSMfmGoDH5v8Ix+YZYMfm+8jH5hhAx+b4iMfmFyDH5v"
    "VIx+YWAMfm8gjH5hTgx+buyMfmE8DH5uuIx+YSoMfm6EjH5hGAx+blCMfmEGDH5uHIx+YPQMfm3ojH5g4gx+bbSMfmDQDH5tgMx+"
    "YL4Mfm1MzH5g0Ax+bYDMfmDiDH5ttMx+YPQMfm3ozH5hBgx+bhzMfmEYDH5uUMx+YSoMfm6EzH5hPAx+brjMfmFODH5u7Mx+YWAM"
    "fm8gzH5hcgx+b1TMfmGEDH5viMx+YZYMfm+8zH5hqAx+b/DMfmG6DH5wJMx+YcwMfnBYzH5h3gx+cIxMfmHMDH5wWEx+YboMfnAk"
    "TH5hqAx+b/BMfmGWDH5vvEx+YYQMfm+ITH5hcgx+b1RMfmFgDH5vIEx+YU4Mfm7sTH5hPAx+brhMfmEqDH5uhEx+YRgMfm5QTH5h"
    "Bgx+bhxMfmD0DH5t6Ex+YOIMfm20TH5g0Ax+bYAABgLFAf9+YfAMfm1MDH5iAgx+bYAMfmIUDH5ttAx+YiYMfm3oDH5iOAx+bhwM"
    "fmJKDH5uUAx+YlwMfm6EDH5ibgx+brgMfmKADH5u7Ax+YpIMfm8gDH5ipAx+b1QMfmK2DH5viAx+YsgMfm+8DH5i2gx+b/AMfmLs"
    "DH5wJAx+Yv4MfnBYDH5jEAx+cIyMfmL+DH5wWIx+YuwMfnAkjH5i2gx+b/CMfmLIDH5vvIx+YrYMfm+IjH5ipAx+b1SMfmKSDH5v"
    "IIx+YoAMfm7sjH5ibgx+briMfmJcDH5uhIx+YkoMfm5QjH5iOAx+bhyMfmImDH5t6Ix+YhQMfm20jH5iAgx+bYDMfmHwDH5tTMx+"
    "YgIMfm2AzH5iFAx+bbTMfmImDH5t6Mx+YjgMfm4czH5iSgx+blDMfmJcDH5uhMx+Ym4Mfm64zH5igAx+buzMfmKSDH5vIMx+YqQM"
    "fm9UzH5itgx+b4jMfmLIDH5vvMx+YtoMfm/wzH5i7Ax+cCTMfmL+DH5wWMx+YxAMfnCMTH5i/gx+cFhMfmLsDH5wJEx+YtoMfm/w"
    "TH5iyAx+b7xMfmK2DH5viEx+YqQMfm9UTH5ikgx+byBMfmKADH5u7Ex+Ym4Mfm64TH5iXAx+boRMfmJKDH5uUEx+YjgMfm4cTH5i"
    "Jgx+behMfmIUDH5ttEx+YgIMfm2AAAYZNQADfsU4AAYZRQADfsqAAAYZVQADfs/IAAYZZQADftDQAAYZdQADftHYAAYbtAAgjH77"
    "pIx+/7AMfXAADH7ZEgx+ggjAAAEAjH8eIIx/ABgABhwVAAN9cAAABh3UAByMfwmgDH1wAIx/IPAMfoKMjH8asIx/IhAMflzwAAYd"
    "+QASflzAjH8iQAx+goSMfwhsjH8LAAYgDAAYjH8g8Ix+/7AMftkS4LAAAIx/HiCMfwAYAAYgMQArfXAAIAAAAIx/GuCMfwBE/3//"
    "/4x/GrCMfyIQjH8iQAx+XPAMflzAjH8ImAAGIQQAIIx/GrAMfXAAjH8iQIx/CHwMflzwACAAAAx+XMCMfwpAAAYiDQBPfsSojH8V"
    "YAAAgAWMfxygDH7FOAx+gVgMfsWADH+eMIx/HQAAAIABDH7KgAx+gWwMfs6IAACAAgx+z8gMfoGADH7Q0Ax+ftgMftHYDH6AGAAG"
    "I8kAN375QIx/FWAMftv0jH8ZMAx+5sAMfvfsDH7v0ox/F2AMf5+QDH72NAx+q+AMfvlgDH5c8Ax+XMAABiWVAB99cACMfyDwDH5c"
    "8Ax+XMD/YAAAjH8LMAC4AAAMU+3gAAYlvAAIjH8a4Ix/GrAABiaQACyMfxqwjH8g8Ax/nZAMfXAAIAAAAIx/GuCMfwBEDH5bUAx+"
    "1ugABAAAjH8HNAAGJ8gAKIx++6SMfv+wDH7ZEgx9cADAsAEEjH8eIIx/ABgMflzwDH5cwIx/AEQABigZAAd9cACMfwOmAAYoaQAL"
    "fXAADH6DIox/IkAABjYNATd+mKAMfpsEDH6bSAx+m4wMfpvQDH6cFAx+nFgMfpycDH6c4Ax+nSQMfp1oDH6drAx+nfAMfp4kDH6e"
    "WAx+nlgMfpigDH6Y5Ax+mSgMfplsDH6ZsAx+mfQMfpo4DH6afAx+msAMfpp8DH6aOAx+mfQMfpmwDH6ZbAx+mSgMfpjkDH5bNAx+"
    "WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+GtwMfpg0DH4a7gx+mDQM"
    "fhsADH6YNAx+GxIMfpg0DH4bJAx+mDQMfhs2DH6YNAx+G0gMfpg0DH4bWgx+mDQMfhtsDH6YNAx+G1oMfpg0DH4bSAx+mDQMfhs2"
    "DH6YNAx+GyQMfpg0DH4bEgx+mDQMfhsADH6YNAAGOzkAA34WbAAGO0kAA34WtAAGO1kAA34XBAAGO2kAA36fTAAGO3kAA34fpAAG"
    "O4kAA34grAAGO5kAA34hvAAGO6kAA34iBAAGO7kAA34kQAAGO8kAA34Z1AAGO9kAA35H9AAGO+kAA35IPAAGO/kAA34nAAAGPAkA"
    "A34niAAGPBkAA34lmAAGPCkAA34siAAGPDkAA34sAAAGPEkAA34tEAAGPFkAA34vMAAGPGkAA34uIAAGPHkAA34tmAAGPIkAA34u"
    "qAAGPJkAA34veAAGPKkAA34wUAAGPLkAA34wmAAGPMkAA34xcAAGPNkAA340DAAGPOkAA35K2AAGPPkAA346lAAGPQkAA348nAAG"
    "PRkAA35OAAAGPSkAA35OiAAGPTkAA35SIAAGPUkAA35SyAAGPVkAA35QMAAGPWkAA35V1AAGPXkAA35WZAAGPYkAA35W9AAGPZkA"
    "A35ZHAAGXLkAP37EqAx+gVgMfsS6DH6BWAx+xMwMfoFYDH7E3gx+gVgMfsTwDH6BWAx+xQIMfoFYDH7FFAx+gVgMfsUmDH6BWAAG"
    "YgED/37FgAx+gWwMfsWKDH6BbAx+xZQMfoFsDH7Fngx+gWwMfsWoDH6BbAx+xbIMfoFsDH7FvAx+gWwMfsXGDH6BbAx+xdAMfoFs"
    "DH7F2gx+gWwMfsXkDH6BbAx+xe4MfoFsDH7F+Ax+gWwMfsYCDH6BbAx+xgwMfoFsDH7GFgx+gWwMfsYgDH6BbAx+xioMfoFsDH7G"
    "NAx+gWwMfsY+DH6BbAx+xkgMfoFsDH7GUgx+gWwMfsZcDH6BbAx+xmYMfoFsDH7GcAx+gWwMfsZ6DH6BbAx+xoQMfoFsDH7Gjgx+"
    "gWwMfsaYDH6BbAx+xqIMfoFsDH7GrAx+gWwMfsa2DH6BbAx+xsAMfoFsDH7Gygx+gWwMfsbUDH6BbAx+xt4MfoFsDH7G6Ax+gWwM"
    "fsbyDH6BbAx+xvwMfoFsDH7HBgx+gWwMfscQDH6BbAx+xxoMfoFsDH7HJAx+gWwMfscuDH6BbAx+xzgMfoFsDH7HQgx+gWwMfsdM"
    "DH6BbAx+x1YMfoFsDH7HYAx+gWwMfsdqDH6BbAx+x3QMfoFsDH7Hfgx+gWwMfseIDH6BbAx+x5IMfoFsDH7HnAx+gWwMfsemDH6B"
    "bAx+x7AMfoFsDH7Hugx+gWwMfsfEDH6BbAx+x84MfoFsDH7H2Ax+gWwMfsfiDH6BbAx+x+wMfoFsDH7H9gx+gWwMfsgADH6BbAx+"
    "yAoMfoFsDH7IFAx+gWwMfsgeDH6BbAx+yCgMfoFsDH7IMgx+gWwMfsg8DH6BbAx+yEYMfoFsDH7IUAx+gWwMfshaDH6BbAx+yGQM"
    "foFsDH7Ibgx+gWwMfsh4DH6BbAx+yIIMfoFsDH7IjAx+gWwMfsiWDH6BbAx+yKAMfoFsDH7Iqgx+gWwMfsi0DH6BbAx+yL4MfoFs"
    "DH7IyAx+gWwMfsjSDH6BbAx+yNwMfoFsDH7I5gx+gWwMfsjwDH6BbAx+yPoMfoFsDH7JBAx+gWwMfskODH6BbAx+yRgMfoFsDH7J"
    "Igx+gWwMfsksDH6BbAx+yTYMfoFsDH7JQAx+gWwMfslKDH6BbAx+yVQMfoFsDH7JXgx+gWwMfsloDH6BbAx+yXIMfoFsDH7JfAx+"
    "gWwMfsmGDH6BbAx+yZAMfoFsDH7Jmgx+gWwMfsmkDH6BbAx+ya4MfoFsDH7JuAx+gWwMfsnCDH6BbAx+ycwMfoFsDH7J1gx+gWwM"
    "fsngDH6BbAx+yeoMfoFsDH7J9Ax+gWwMfsn+DH6BbAx+yggMfoFsDH7KEgx+gWwMfsocDH6BbAx+yiYMfoFsDH7KMAx+gWwMfso6"
    "DH6BbAx+ykQMfoFsDH7KTgx+gWwMfspYDH6BbAx+ymIMfoFsDH7KbAx+gWwMfsp2DH6BbAAGZ0kA/37OiAx+gYAMfs6SDH6BgAx+"
    "zpwMfoGADH7Opgx+gYAMfs6wDH6BgAx+zroMfoGADH7OxAx+gYAMfs7ODH6BgAx+ztgMfoGADH7O4gx+gYAMfs7sDH6BgAx+zvYM"
    "foGADH7PAAx+gYAMfs8KDH6BgAx+zxQMfoGADH7PHgx+gYAMfs8oDH6BgAx+zzIMfoGADH7PPAx+gYAMfs9GDH6BgAx+z1AMfoGA"
    "DH7PWgx+gYAMfs9kDH6BgAx+z24MfoGADH7PeAx+gYAMfs+CDH6BgAx+z4wMfoGADH7Plgx+gYAMfs+gDH6BgAx+z6oMfoGADH7P"
    "tAx+gYAMfs++DH6BgAAGaFEA/35+2Ax+WpAMfn7iDH5akAx+fuwMflqQDH5+9gx+WpAMfn8ADH5akAx+fwoMflqQDH5/FAx+WpAM"
    "fn8eDH5akAx+fygMflqQDH5/Mgx+WpAMfn88DH5akAx+f0YMflqQDH5/UAx+WpAMfn9aDH5akAx+f2QMflqQDH5/bgx+WpAMfn94"
    "DH5akAx+f4IMflqQDH5/jAx+WpAMfn+WDH5akAx+f6AMflqQDH5/qgx+WpAMfn+0DH5akAx+f74MflqQDH5/yAx+WpAMfn/SDH5a"
    "kAx+f9wMflqQDH5/5gx+WpAMfn/wDH5akAx+f/oMflqQDH6ABAx+WpAMfoAODH5akAAGaVkA/36AGAx+WpAMfoAiDH5akAx+gCwM"
    "flqQDH6ANgx+WpAMfoBADH5akAx+gEoMflqQDH6AVAx+WpAMfoBeDH5akAx+gGgMflqQDH6Acgx+WpAMfoB8DH5akAx+gIYMflqQ"
    "DH6AkAx+WpAMfoCaDH5akAx+gKQMflqQDH6Argx+WpAMfoC4DH5akAx+gMIMflqQDH6AzAx+WpAMfoDWDH5akAx+gOAMflqQDH6A"
    "6gx+WpAMfoD0DH5akAx+gP4MflqQDH6BCAx+WpAMfoESDH5akAx+gRwMflqQDH6BJgx+WpAMfoEwDH5akAx+gToMflqQDH6BRAx+"
    "WpAMfoFODH5akAAGcn0AF31wAAx/KYAEAAAADH5aXAAIAAAMBpNwAAZzXQAHfXAADAaTcAAGfkEAf37b9Ax+9+wMftwGDH737Ax+"
    "3BgMfvfsDH7cKgx+9+wMftw8DH737Ax+3E4MfvfsDH7cYAx+9+wMftxyDH737Ax+3IQMfvfsTH7ccgx+9+xMftxgDH737Ex+3E4M"
    "fvfsTH7cPAx+9+xMftwqDH737Ex+3BgMfvfsTH7cBgx+9+wABn7JAH9+3JYMfvgADH7cqAx++AAMfty6DH74AAx+3MwMfvgADH7c"
    "3gx++AAMftzwDH74AAx+3QIMfvgADH7dFAx++AAMft0mDH74AEx+3RQMfvgATH7dAgx++ABMftzwDH74AEx+3N4MfvgATH7czAx+"
    "+ABMfty6DH74AEx+3KgMfvgAAAZ/UQB/ft04DH74FAx+3UoMfvgUDH7dXAx++BQMft1uDH74FAx+3YAMfvgUDH7dkgx++BQMft2k"
    "DH74FAx+3bYMfvgUDH7dyAx++BRMft22DH74FEx+3aQMfvgUTH7dkgx++BRMft2ADH74FEx+3W4MfvgUTH7dXAx++BRMft1KDH74"
    "FAAGf9kAf37d2gx++CgMft3sDH74KAx+3f4MfvgoDH7eEAx++CgMft4iDH74KAx+3jQMfvgoDH7eRgx++CgMft5YDH74KAx+3moM"
    "fvgoTH7eWAx++ChMft5GDH74KEx+3jQMfvgoTH7eIgx++ChMft4QDH74KEx+3f4MfvgoTH7d7Ax++CgABoBhAH9+3nwMfvg8DH7e"
    "jgx++DwMft6gDH74PAx+3rIMfvg8DH7exAx++DwMft7WDH74PAx+3ugMfvg8DH7e+gx++DwMft8MDH74PEx+3voMfvg8TH7e6Ax+"
    "+DxMft7WDH74PEx+3sQMfvg8TH7esgx++DxMft6gDH74PEx+3o4Mfvg8AAaA6QB/ft8eDH74UAx+3zAMfvhQDH7fQgx++FAMft9U"
    "DH74UAx+32YMfvhQDH7feAx++FAMft+KDH74UAx+35wMfvhQDH7frgx++FBMft+cDH74UEx+34oMfvhQTH7feAx++FBMft9mDH74"
    "UEx+31QMfvhQTH7fQgx++FBMft8wDH74UAAGgXEAf37fwAx++GQMft/SDH74ZAx+3+QMfvhkDH7f9gx++GQMfuAIDH74ZAx+4BoM"
    "fvhkDH7gLAx++GQMfuA+DH74ZAx+4FAMfvhkTH7gPgx++GRMfuAsDH74ZEx+4BoMfvhkTH7gCAx++GRMft/2DH74ZEx+3+QMfvhk"
    "TH7f0gx++GQABoH5AH9+4GIMfvh4DH7gdAx++HgMfuCGDH74eAx+4JgMfvh4DH7gqgx++HgMfuC8DH74eAx+4M4Mfvh4DH7g4Ax+"
    "+HgMfuDyDH74eEx+4OAMfvh4TH7gzgx++HhMfuC8DH74eEx+4KoMfvh4TH7gmAx++HhMfuCGDH74eEx+4HQMfvh4AAaCgQB/fuEE"
    "DH74jAx+4RYMfviMDH7hKAx++IwMfuE6DH74jAx+4UwMfviMDH7hXgx++IwMfuFwDH74jAx+4YIMfviMDH7hlAx++IxMfuGCDH74"
    "jEx+4XAMfviMTH7hXgx++IxMfuFMDH74jEx+4ToMfviMTH7hKAx++IxMfuEWDH74jAAGgwkAf37hpgx++KAMfuG4DH74oAx+4coM"
    "fvigDH7h3Ax++KAMfuHuDH74oAx+4gAMfvigDH7iEgx++KAMfuIkDH74oAx+4jYMfvigTH7iJAx++KBMfuISDH74oEx+4gAMfvig"
    "TH7h7gx++KBMfuHcDH74oEx+4coMfvigTH7huAx++KAABoORAH9+4kgMfvi0DH7iWgx++LQMfuJsDH74tAx+4n4Mfvi0DH7ikAx+"
    "+LQMfuKiDH74tAx+4rQMfvi0DH7ixgx++LQMfuLYDH74tEx+4sYMfvi0TH7itAx++LRMfuKiDH74tEx+4pAMfvi0TH7ifgx++LRM"
    "fuJsDH74tEx+4loMfvi0AAaEGQB/fuLqDH74yAx+4vwMfvjIDH7jDgx++MgMfuMgDH74yAx+4zIMfvjIDH7jRAx++MgMfuNWDH74"
    "yAx+42gMfvjIDH7jegx++MhMfuNoDH74yEx+41YMfvjITH7jRAx++MhMfuMyDH74yEx+4yAMfvjITH7jDgx++MhMfuL8DH74yAAG"
    "hKEAf37jjAx++NwMfuOeDH743Ax+47AMfvjcDH7jwgx++NwMfuPUDH743Ax+4+YMfvjcDH7j+Ax++NwMfuQKDH743Ax+5BwMfvjc"
    "TH7kCgx++NxMfuP4DH743Ex+4+YMfvjcTH7j1Ax++NxMfuPCDH743Ex+47AMfvjcTH7jngx++NwABoUpAH9+5C4MfvjwDH7kQAx+"
    "+PAMfuRSDH748Ax+5GQMfvjwDH7kdgx++PAMfuSIDH748Ax+5JoMfvjwDH7krAx++PAMfuS+DH748Ex+5KwMfvjwTH7kmgx++PBM"
    "fuSIDH748Ex+5HYMfvjwTH7kZAx++PBMfuRSDH748Ex+5EAMfvjwAAaFsQB/fuTQDH75BAx+5OIMfvkEDH7k9Ax++QQMfuUGDH75"
    "BAx+5RgMfvkEDH7lKgx++QQMfuU8DH75BAx+5U4MfvkEDH7lYAx++QRMfuVODH75BEx+5TwMfvkETH7lKgx++QRMfuUYDH75BEx+"
    "5QYMfvkETH7k9Ax++QRMfuTiDH75BAAGhjkAf37lcgx++RgMfuWEDH75GAx+5ZYMfvkYDH7lqAx++RgMfuW6DH75GAx+5cwMfvkY"
    "DH7l3gx++RgMfuXwDH75GAx+5gIMfvkYTH7l8Ax++RhMfuXeDH75GEx+5cwMfvkYTH7lugx++RhMfuWoDH75GEx+5ZYMfvkYTH7l"
    "hAx++RgABobBAH9+5hQMfvksDH7mJgx++SwMfuY4DH75LAx+5koMfvksDH7mXAx++SwMfuZuDH75LAx+5oAMfvksDH7mkgx++SwM"
    "fuakDH75LEx+5pIMfvksTH7mgAx++SxMfuZuDH75LEx+5lwMfvksTH7mSgx++SxMfuY4DH75LEx+5iYMfvksAAaNtQF/fu/SDH6r"
    "4Ax+7/QMfqxkDH7wFgx+rOgMfvA4DH6tbAx+8FoMfq3wDH7wfAx+rnQMfvCeDH6u+Ax+8MAMfq98DH7w4gx+sAAMfvEEDH6whAx+"
    "8SYMfrEIDH7xSAx+sYwMfvFqDH6yEAx+8YwMfrKUDH7xrgx+sxgMfvHQDH6znAx+8fIMfrQgDH7yFAx+tKQMfvI2DH61KAx+8lgM"
    "frWsDH7yegx+tjAMfvKcDH62tAx+8r4Mfrc4DH7y4Ax+t7wMfvMCDH64QAx+8yQMfrjEDH7zRgx+uUgMfvNoDH65zAx+84oMfrpQ"
    "DH7zrAx+utQMfvPODH67WAx+8/AMfrvcDH70Egx+vGAMfvQ0DH685Ax+9FYMfr1oDH70eAx+vewMfvSaDH6+cAx+9LwMfr70DH70"
    "3gx+v3gMfvUADH6//Ax+9SIMfsCADH71RAx+wQQMfvVmDH7BiAx+9YgMfsIMDH71qgx+wpAMfvXMDH7DFAx+9e4MfsOYDH72EAx+"
    "xBwABpEVAAN+5sAABpElAAN+50gABpE1AAN+59AABpFFAAN+6FgABpFVAAN+6OAABpFlAAN+6WgABpF1AAN+6fAABpGFAAN+6ngA"
    "BpGVAAN+6wAABpGlAAN+64gABpG1AAN+7BAABpHFAAN+7JgABpHVAAN+7SAABpHlAAN+7agABpH1AAN+7jAABpIFAAN+7rgABpIV"
    "AAN+70AABpIlAAN+9jQABpJQAMIG4wbkBuUG5gbnBugG6QbqBusG7AbtBu4G7wbwBvEG8gbzBvQG9Qb2BvcG+Ab5BvoG+wb8Bv0G"
    "/gb/BwAHAQcCBuIHAwcIBwQHBQcGBwcHCQcKBwsHEAcMBw0HDgcPBxEHEgcTBt8G4AbhBxQHFQcWBxcHGAcZDuMO5A7lDuYO5w7o"
    "DukO6g7rDuwO7Q7uDu8O8A7xDvIO8w70DvUO9g73DvgO+Q76DvsO/A79Dv4O/w8ADwEPAg8HDw8O3w7gDuEO4gAGkyEFLwvgAAAL"
    "4AGQCmFDAQcIGtAEOAyQBQEHCRrQAwALOQwAzADIDH1wAAxLfJxgkigCYYNxRGKTckRgISEB0Q8xrJAaApxjECEgMjiQFgOMMywI"
    "NNEL0gvjAmASIgJQFxIGUBgSB5AGMQyQBUMQj/QyDAALAAkCTAK4AKgAsAx+CQAMUQsoDH8pgFCAGQBQghkDUIMZBFCIGQdQhxkI"
    "UIsZC1CMGQxQjRkNUI4ZDlCPGQ9QihkJUIGIBIsGUIJwJxkDUIogCIkAGQlQgYgZiwZQgnAsGQNQiiAIiQAZCVCBiBqLBlCCcDEZ"
    "A1CKIAiJABkJUIGIK4sGUIJwNhkDUIogCIkAGQlhg3FAYpNyQGASIgKFEnIEIgGQEgGMcdZhHkERiQHRCmEQkAsJFJAKAY2QCQkV"
    "kAgBjJAHCRQACwAJAMQAwACaAJIAsACoAAkMUVwYAAsACdE2oAEACdE2L4Yvli+mTyJqQy8Wv04ACb9eAAm/7gAJ0C1ACwAJtWUA"
    "CWH2UIGIBIsI0CAxAIkC0SCgJwAJ0R6gJAAJUIGIGYsI0BoxAIkC0RygGwAJ0RqgGAAJUIGIGosI0BQxAIkC0RigDwAJ0RagDAAJ"
    "UIGIK4sI0A4xAIkC0RSgAwAJ0RKgAAAJQQtko5AMAYzSBjKsIhC/SwAJsIMACU8mavZp9gALaPYAsAAJDH4JAAx/S+AMf5dQjH8h"
    "cAx+hGCMfx2gDH6EYIx/HaAMfoyADH6QcAx+ChgMf0vgDH89ME8i0AdACwAJ0AZACwAJ0AZACwAJ0AVACwAJTyYACwAJDH8wgAx/"
    "lFAMfomwDH6K4C+GL5Yvpi+2TyLQF0AL5FUgCIki0RvgJCEB0RtgEdEbIQHQFEALAAnQE0ALAAnQE0ALAAnQEkALAAm/VQAJ0BRA"
    "CwAJIAiJCLAkAAnRB+AAIQLRByECoAHgAeAATyZr9mr2afYAC2j2DAbAQAxRCQyMfwDQDH8wgAx/lFAMfomwDH6K4Ax+2QAMSFGW"
    "DH6DIgx/OzAvhi+WL6Yvtk8i0T5qEiqoiWHgACEC2zxksr53ZLLgVRkCUIIZA1CDGQRQgYgEiwZQgnAnGQNQiiAIiQAZCVCBiBmL"
    "BlCCcCwZA1CKIAiJABkJUIGIGosGUIJwMRkDUIogCIkAGQlQgYgriwZQgnA2GQNQiiAIiQAZCdAkQAtkslCBiASLAdAbGQpQgYgZ"
    "iwHQGRkKUIGIGosB0BgZClCBiCuLAdAWGQrQGUALZLKQGgGNkBYJFpAXAY2QEwkWkBOREwkVkBMBjNIJYLICFL5dewRKEIugTyZr"
    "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"
    "flqQDH+MEAx+WpAMf4wiDH5akAx/jDQMflqQDH+MRgx+WpAMf4xYDH5akAx/jGoMflqQDH+MfAx+WpAMf4yODH5akAx/jKAMflqQ"
    "DH+Msgx+WpAMf4zEDH5akAx/jNYMflqQDH+M6Ax+WpAMf4zyDH5akAx/jPwMflqQAAckaQABBQAHJHMAAQUAByR9AAEDAAckiAAM"
    "BmAGYQZiBn8GqwclAAclYABkDH4WbAABhqAAACcQAAABkAx+FrQAAYagAAAnEAAAAZAMfhcEAAGGoAAAJxAAAAGQDH6fTAABhqAA"
    "ACcQAAAAyAx+H6QAAYagAAAnEAAAAMgMfiCsAAGGoAAAJxAAAADIDH4hvAAHJdAABAx+IgQAByXgAAQMfiRAAAcl8AAEDH4Z1AAH"
    "JgAABAx+R/QAByYQAAQMfkg8AAcmIAADDH4nAAcmMAAEDH4niAAHJkAABAx+JZgAByZQAAQMfiyIAAcmYAADDH4sAAcmcAAEDH4t"
    "EAAHJoAABAx+LzAAByaQAAQMfi4gAAcmoAAEDH4tmAAHJrAABAx+LqgABybAAAQMfi94AAcm0AAEDH4wUAAHJuAABAx+MJgABybw"
    "AAQMfjFwAAcnAAAEDH40DAAHJxAABAx+StgABycgAAQMfjqUAAcnMAAEDH48nAAHJ0AAAwx+TgAHJ1AABAx+TogABydgAAQMflIg"
    "AAcncAAEDH5SyAAHJ4AABAx+UDAAByeQAAQMflXUAAcnoAAEDH5WZAAHJ7AABAx+VvQAByfAAAQMflkcAAcn0ABkDH5jJAAAAGQA"
    "AABkAAAAAQx+ZSwAAABkAAAAZAAAAAEMfmc0AAAAZAAAAGQAAAABDH5pPAAAAGQAAABkAAAAAQx+a0QAAABkAAAAZAAAAAEMfsU4"
    "AAAnEAAAA+gAAAADDH7KgAAHKEAABAx+z8gAByhQAAQMftDQAAcoYAAEDH7R2AAHKHAAFAx+xTgAACcQAAAD6AAAAAMMfsqAAAco"
    "kAAEDH7PyAAHKKAABAx+0NAAByiwAAQMftHYAAcowAEUDH7mwAAAE4gAAAH0AAAABQx+50gAABOIAAAB9AAAAAUMfufQAAATiAAA"
    "AfQAAAAFDH7oWAAAE4gAAAH0AAAABQx+6OAAABOIAAAB9AAAAAUMfuloAAATiAAAAfQAAAAFDH7p8AAAE4gAAAH0AAAABQx+6ngA"
    "ABOIAAAB9AAAAAUMfusAAAATiAAAAfQAAAAFDH7riAAAE4gAAAH0AAAABQx+7BAAABOIAAAB9AAAAAUMfuyYAAATiAAAAfQAAAAF"
    "DH7tIAAAE4gAAAH0AAAABQx+7agAABOIAAAB9AAAAAUMfu4wAAATiAAAAfQAAAAFDH7uuAAAE4gAAAH0AAAABQx+70AAABOIAAAB"
    "9AAAAAUMfvY0AAcs0QATfl0oDH5bYIx/InAMfmMkDH5tTAAHLO0AB35c8Ax+XMAABy5wAAOMfwsABy59AANT7eAABy6IAECMfvuk"
    "jH8IqIx/CNwMftmQjH8bIMCwAACMfyHADH5c8Ax+XMCMfyJADH7ZoIx/CQwAQMBADA2aMIx/AESMfyIQAAcwXQAafXAAjH8ewAx/"
    "KYAMBpNwjH8cAAx+XPCMfwsABzCBAAd+XMAMU+3gAAcwkAAMjH8iQAAMAACMfwlAAAcxSQAXfvrAjH8iQAx9cAAMflzwDH5cwAwN"
    "f8AABzIJABd++sCMfyJADH1wAAx+XPAMflzADA2CwAAHMskAF376wIx/IkAMfXAADH5c8Ax+XMAMDYKQAAcziQAXfvrAjH8iQAx9"
    "cAAMflzwDH5cwAwNgpAABzQIAAiMfyIQDH1wAAAHNPkAF31wAAwGk3CMfwswAAEAAAx/ikQMftsgAAc1YQAHfXAADA4TIAAHNaUA"
    "A31wAAAHN2kAA35akA==")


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
    ap = argparse.ArgumentParser(description="Patch Muchi Muchi Pork u4 into matsuri_u4 (Secret Matsuri, build 100)")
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

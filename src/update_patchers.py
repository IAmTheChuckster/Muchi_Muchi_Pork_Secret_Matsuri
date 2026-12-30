"""Copy a new build into the two patchers (../index.html, ../patch.py) and the MiSTer .mra.

Usage:
    python3 update_patchers.py ORIGINAL_mmpork.zip PATCHED.zip

The build number is the one in ../index.html plus 1. build.py puts it on the warning screen and it is read back
from there, so every run needs a fresh PATCHED.zip and counts as a new build.

PATCHED.zip must be built with --god and --pink (build.py, which also writes boss_recipe.bin: how the patchers put the
MATSURI bosses together from the user's Pink Sweets romset), so it holds the FEVER counter digits. Diffs the two u4 files,
checks the change is only ROM 0x1C4-0x1C7, the code block from 0x1F0000 and the glyph area, then writes the
code bytes (never the digits: those come from the user's GOD package at patch time), the new CRC (with the
digits) and the build number into both patchers, and copies god_glyphs.py into patch.py. The warning screen
date, which build.py takes from the system date, is read back from PATCHED.zip and written everywhere it is
shown (both patchers, the .mra and the READMEs). Feature text is edited by hand.
"""
import sys, os, re, zipfile, zlib, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import god_glyphs, pink_sweets
GLYPH_OFF = god_glyphs.GLYPH_FILE_OFF

orig_zip, new_zip = sys.argv[1], sys.argv[2]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
o = zipfile.ZipFile(orig_zip).read('u4')
p = zipfile.ZipFile(new_zip).read('u4')
u2crc = zipfile.ZipFile(new_zip).getinfo('u2').CRC
u23crc = zipfile.ZipFile(new_zip).getinfo('u23').CRC
recipe = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boss_recipe.bin'), 'rb').read()   # made by build.py
BLOB = pink_sweets.BLOB_ROM
BLOB_END = BLOB + int.from_bytes(recipe[:4], 'big')
assert zlib.crc32(o) == 0xD06CFA42, 'original u4 CRC is not d06cfa42'
crc = zlib.crc32(p)
diff = [i for i in range(len(o)) if o[i] != p[i]]
assert all(0x1C4 <= i < 0x1C8 or 0x1F0000 <= i < 0x200000 or BLOB <= i < BLOB_END for i in diff), 'unexpected changes'
assert any(GLYPH_OFF <= i < GLYPH_OFF + god_glyphs.GLYPH_BYTES for i in diff), 'PATCHED.zip has no digits (build with --god)'
end = (max(i for i in diff if i < GLYPH_OFF) + 4) // 4 * 4
be = bytearray(end - 0x1F0000); be[0::2] = p[0x1F0001:end:2]; be[1::2] = p[0x1F0000:end:2]   # u4 is stored byte-swapped
dates = re.findall(rb'(\d{4}/\d\d/\d\d) SECRET MATSURI B(\d+)', bytes(be))
assert len(dates) == 1, 'warning screen date and build number not found in PATCHED.zip'
date, build = (x.decode() for x in dates[0])        # the number the game itself shows
cur = int(re.search(r'build (\d+)', open(os.path.join(root, 'index.html')).read()).group(1))
assert int(build) == cur + 1, 'PATCHED.zip is build %s but the next one is %d: run build.py again' % (build, cur + 1)
FOOT = r'\d{4}/\d\d/\d\d (?:IBERICO SECRETO|SECRET MATSURI B\d+)'
set_date = lambda t: re.sub(r'\d{4}/\d\d/\d\d(?= IBERICO)', date, re.sub(FOOT, '%s SECRET MATSURI B%s' % (date, build), t))
b1 = base64.b64encode(p[0x1C4:0x1C8]).decode()
b2 = base64.b64encode(p[0x1F0000:end]).decode()

# the MiSTer file first: it is the master copy of its text, both patchers embed it as it is
MRA_NAME = 'Muchi Muchi Pork! Secret Matsuri.mra'
mra = os.path.join(root, 'mister', MRA_NAME)
if not os.path.exists(mra):
    mra = os.path.join(root, MRA_NAME)
MRA = open(mra, encoding='utf8').read()
MRA, n = re.subn(r'\d{4}/\d\d/\d\d B\d+(?=\))', '%s B%s' % (date, build), MRA)
assert n == 2, 'the .mra should show the date and build number twice'
MRA = re.sub(r'<part name="(u2|u23)"', r'<part name="matsuri_\1"', MRA)
for part, c in (('matsuri_u4', crc), ('matsuri_u2', u2crc), ('matsuri_u23', u23crc)):
    MRA, n = re.subn(r'(<part name="%s" crc=")[0-9a-f]{8}' % part, lambda x: x.group(1) + '%08x' % c, MRA)
    assert n, part + ' is not in the .mra'
# the names the .mra asks for are the names the patchers save
def names(t):
    return (t.replace('mmporkibc', 'mmporkmat').replace('iberico_u4', 'matsuri_u4')
             .replace('Muchi Muchi Pork! Iberico Secreto.mra', MRA_NAME))

py = os.path.join(root, 'patch.py')
s = names(open(py, encoding='utf8').read())
i = s.index('MRA_TEMPLATE = """') + len('MRA_TEMPLATE = """')
s = s[:i] + MRA + s[s.index('"""', i):]
s = re.sub(r'PATCHED_CRC = 0x[0-9A-Fa-f]{8}', 'PATCHED_CRC = 0x%08X' % crc, s)
s = re.sub(r'checked to be [0-9a-f]{8}', 'checked to be %08x' % crc, s)
s = re.sub(r'build \d+', 'build %s' % build, s)
s = re.sub(r'(<part name="matsuri_u4" crc=")[0-9a-f]{8}', lambda m: m.group(1) + '%08x' % crc, s)
s = set_date(s)
i = s.index('PATCHES = ['); j = s.index(']', s.index('(0x1F0000', i))
lines = '\n'.join('    "%s"' % b2[k:k + 76] for k in range(0, len(b2), 76))
s = s[:i] + 'PATCHES = [\n    (0x1C4, base64.b64decode("%s")),\n    (0x1F0000, base64.b64decode(\n%s)),\n' % (b1, lines) + s[j:]
g = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'god_glyphs.py'), encoding='utf8').read()
i, j = s.index('# --- god_glyphs: begin'), s.index('# --- god_glyphs: end ---') + len('# --- god_glyphs: end ---' + chr(10))
s = s[:i] + g + s[j:]
g = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pink_sweets.py'), encoding='utf8').read()
i, j = s.index('# --- pink_sweets: begin'), s.index('# --- pink_sweets: end ---') + len('# --- pink_sweets: end ---' + chr(10))
s = s[:i] + g + s[j:]
rb = base64.b64encode(recipe).decode()
s = re.sub(r'U2_PATCHED_CRC = 0x[0-9A-Fa-f]{8}', 'U2_PATCHED_CRC = 0x%08X' % u2crc, s)
s = re.sub(r'U23_PATCHED_CRC = 0x[0-9A-Fa-f]{8}', 'U23_PATCHED_CRC = 0x%08X' % u23crc, s)
i = s.index('BOSS_RECIPE = base64'); j = s.index(')', i)
s = s[:i] + 'BOSS_RECIPE = base64.b64decode(\n' + '\n'.join('    "%s"' % rb[k:k + 100] for k in range(0, len(rb), 100)) + s[j:]
s = re.sub(r'(<part name="matsuri_u2" crc=")[0-9a-f]{8}', lambda m: m.group(1) + '%08x' % u2crc, s)
open(py, 'w', encoding='utf8', newline=chr(10)).write(s)

ht = os.path.join(root, 'index.html')
h = names(open(ht).read())
import json
h, n = re.subn(r'(const MRA = )"(?:[^"\\]|\\.)*";', lambda m: m.group(1) + json.dumps(MRA) + ';', h); assert n == 1, 'const MRA'
old = re.search(r'PATCHED_CRC = 0x([0-9a-f]{8})', h).group(1)
h = h.replace(old, '%08x' % crc)
h = re.sub(r'build \d+', 'build %s' % build, h)
h = re.sub(r'\[0x1C4, "[^"]*"\]', '[0x1C4, "%s"]' % b1, h)
h = re.sub(r'\[0x1F0000, "[^"]*"\]', '[0x1F0000, "%s"]' % b2, h)
h = set_date(h)
if 'TEXT_SHEETS' not in h:        # pages before build 103 had the number written out
    h = h.replace('const TALK_COPIES = [', 'const TEXT_SHEETS = 0, TALK_COPIES = [').replace('all.slice(-14)', 'all.slice(-TEXT_SHEETS)').replace('all.slice(0, -14)', 'all.slice(0, -TEXT_SHEETS)').replace('the last 14 sheets hold', 'the last sheets hold').replace('its meter (two sheets)', 'its meter (two sheets); the ring bullets go to the one of stage 3')
# the page's own copies of pink_sweets.py's constants
for a, b in ((r'TEXT_SHEETS = \d+', 'TEXT_SHEETS = %d' % pink_sweets.TEXT_SHEETS),
             (r'PINK_SHEETS = \[[^\]]*\]', 'PINK_SHEETS = [%s]' % ', '.join(map(str, pink_sweets.PS_SHEETS))),
             (r'PINK_CRC = 0x[0-9a-f]+', 'PINK_CRC = 0x%08x' % pink_sweets.PS_SHEETS_CRC),
             (r'TALK_COPIES = \[[^\]]*\], TALK_SHEETS = \d+', 'TALK_COPIES = [%s], TALK_SHEETS = %d' % (', '.join(map(str, pink_sweets.TALK_COPIES)), pink_sweets.TALK_SHEETS)),
             (r'PS_TABLE_ROUTINES = \[[^\]]*\]', 'PS_TABLE_ROUTINES = [%s]' % ', '.join('0x%08x' % x for x in pink_sweets.PS_TABLE_ROUTINES)),
             (r'const VOICES = \[.*?\], SHORT_LISTS = \[[^\]]*\], LIST_WAITS = \d+, PS_SOUND_CRCS = \[[^\]]*\]', 'const VOICES = [%s], SHORT_LISTS = [%s], LIST_WAITS = %d, PS_SOUND_CRCS = [%s]' % (
                 ', '.join('[0x%x, 0x%x]' % v[:2] for v in pink_sweets.VOICES), ', '.join(map(hex, pink_sweets.SHORT_LISTS)), pink_sweets.LIST_WAITS, ', '.join('0x%08x' % x for x in pink_sweets.PS_SOUND_CRCS))),
             (r'BLOB_ROM = 0x[0-9a-f]+', 'BLOB_ROM = 0x%x' % BLOB)):
    h, n = re.subn(a, b, h); assert n == 1, a
oldu2 = re.search(r'U2_PATCHED_CRC = 0x([0-9a-f]{8})', h).group(1)
h = h.replace(oldu2, '%08x' % u2crc)
oldu23 = re.search(r'U23_PATCHED_CRC = 0x([0-9a-f]{8})', h).group(1)
h = h.replace(oldu23, '%08x' % u23crc)
h = re.sub(r'BOSS_RECIPE = "[^"]*"', 'BOSS_RECIPE = "%s"' % rb, h)
h = re.sub(r'(<part name=\\"matsuri_u2\\" crc=\\")[0-9a-f]{8}', lambda m: m.group(1) + '%08x' % u2crc, h)
open(ht, 'w').write(h)
open(mra, 'w', newline='\n', encoding='utf8').write(MRA)
print('build', build, 'date', date, 'u4 CRC %08x' % crc, '(%d bytes at 0x1F0000)' % (end - 0x1F0000))

for f in (os.path.join(root, 'README.md'), os.path.join(root, 'src', 'README.md')):
    t = names(open(f, encoding='utf8').read())
    t = set_date(t).replace(old, '%08x' % crc).replace(oldu2, '%08x' % u2crc).replace(oldu23, '%08x' % u23crc)
    t = re.sub(r'Build \d+ gives', 'Build %s gives' % build, t)
    open(f, 'w', encoding='utf8').write(t)

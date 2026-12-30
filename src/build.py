"""Build the patched Muchi Muchi Pork u4 (Smoked Bacon).

Usage:
    python3 build.py ORIGINAL_mmpork.zip OUT.zip [RAM_DUMP.bin] --god GOD_PACKAGE(.zip|.7z) --pink pinkswts.zip

ORIGINAL_mmpork.zip must contain the original u4 (CRC d06cfa42). OUT.zip is the same set with u4 replaced.
RAM_DUMP.bin is optional: a dump of main RAM 0C000000-0C1FFFFF taken after boot (from MAME). When given,
every patch site's original value is checked at build time. The patcher in the ROM checks them again at
boot either way, and skips any site that does not match.

No ROM or RAM data is stored in this repository.
"""
import sys, os, struct, re, zipfile, zlib, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shasm import Asm
import god_glyphs, pink_sweets, boss_port

_args = sys.argv[1:]
GOD = None
if '--god' in _args:
    i = _args.index('--god')
    GOD = _args[i + 1]
    del _args[i:i + 2]
PINK = None
if '--pink' in _args:       # Pink Sweets (pinkswts.zip): the MATSURI bosses
    i = _args.index('--pink')
    PINK = _args[i + 1]
    del _args[i:i + 2]
ORIG_ZIP = _args[0] if _args else None
OUT_ZIP = _args[1] if len(_args) > 1 else None
RAM_DUMP = _args[2] if len(_args) > 2 else None

BUILD_DATE = datetime.date.today().strftime('%Y/%m/%d')   # warning screen date: the system date (YYYY/MM/DD) at build time
def next_build():
    # the number update_patchers.py will give this build: the one in index.html plus 1
    import re
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html'), encoding='utf8') as f:
        return int(re.search(r'build (\d+)', f.read()).group(1)) + 1
FOOTER = '%s SECRET MATSURI B%d' % (BUILD_DATE, next_build())     # warning screen bottom line; update_patchers.py reads both back
assert len(FOOTER) <= 30, 'the warning screen is 30 characters wide'
ROM_OFF = 0x1F0000            # blank (0xFF) area in the program ROM where the patch is stored
ROM_ADDR = 0x80000000 | ROM_OFF   # its address as seen by the CPU
RUN_BASE = 0x0C04C000         # the patch runs from RAM here (unused by the game; 0C04F800+ is the patch's own RAM)
RUN_LIMIT = 0x0C04F800
TEXT_RENDER = 0x0C061070      # game's text-layer redraw routine
MAIN = 0x0C0603D0             # game main, original target of boot literal at 0x1C4

# timed enemies: (update routine at slot+4, timer field offset, section limits in frames)
ANY = -1
# (update routine at slot+4, timer field, sub-state byte offset, mode,
#  rules[(part # slot+0x0C, sub-state, frames, [parts whose health (slot+0x44) is summed])])
# mode 2: a Pink Sweets boss: timer field and phase are in its private record, and the timer stays at 0.0 (it finishes
# its attack first); part -2 = parts 0 to 2.
# mode 0: remaining = frames - timer field.  mode 1: remaining = frames - game frames since the rule first matched.
ENEMIES = [
    (0x0C0ADF20, 0x98, 0xB4, 0, [(0, ANY, 3600, [13])]),                                   # stage 1 midboss
    (0x0C0B12F0, 0x98, 0xB4, 0, [(0, ANY, 3600, [0])]),                                    # stage 2 midboss
    (0x0C0B9FF0, 0x98, 0xB4, 0, [(0, 1, 10800, [0])]),                                     # stage 1 boss
    (0x0C0BD330, 0x54, 0xB4, 0, [(0, 1, 8100, [50, 51]), (0, 3, 10800, [34, 35, 36, 37]), (0, 5, 7200, [5])]),  # stage 2 boss (section 3 core is part 5; part 0 can't be hurt)
    (0x0C0C1CB0, 0x98, 0xB4, 0, [(0, 1, 10800, [0]), (1, 1, 7200, [1])]),                  # stage 3 boss
    (0x0C0C67B0, 0x54, 0xB4, 0, [(0, 1, 8100, [62]), (0, 3, 10800, [48]), (0, 5, 7200, [0])]),  # stage 4 boss
    (0x0C0CB9A0, 0x98, 0xB4, 0, [(0, 1, 3600, [56]), (0, 3, 10800, [26]), (0, 5, 10800, [0]), (42, 2, 10800, [42])]),  # stage 5 boss
    (0x0C0AF9C0, 0x98, 0xB4, 1, [(0, 1, 3077, [0])]),                                      # stage 3 midboss (exit varies 49-53.5s)
    (0x0C0B2F70, 0x98, 0xB4, 1, [(0, 1, 3090, [0])]),                                      # stage 4 midboss A (scroll exit, +-1s)
    (0x0C0B4B50, 0x98, 0xB4, 1, [(0, 1, 2640, [0])]),                                      # stage 4 midboss B
    (0x0C0B8050, 0x98, 0xB7, 1, [(0, 1, 3870, [0])]),                                      # stage 5 midboss A
    (0x0C0B6890, 0x98, 0xB4, 1, [(0, 1, 5670, [0])]),                                      # stage 5 midboss B
]
# health only counts slots whose header (slot+0) has these bits set (0 = no requirement)
HPMASK = {0x0C0B2F70: 0x8000}   # stage 4 midboss A: skip the undamageable second part-0 object

def table_src():
    s = 'enemy_table:\n'
    for h, f, sub, mode, rules in ENEMIES:
        assert len(rules) <= 5
        s += f'  .long 0x{h:08x}\n  .word 0x{f:x}, 0x{sub:x}, {mode}, 0x{HPMASK.get(h, 0):x}\n'
        for st, sb, lim, hp in rules + [(0, 0, 0, [])] * (5 - len(rules)):
            assert len(hp) <= 7   # list must end with an 0xFF terminator
            h = [x & 0xff for x in hp] + [0xff] * (8 - len(hp))
            s += f'  .word 0x{(st & 0xff) << 8 | (sb & 0xff):04x}, {lim}, ' + ', '.join(f'0x{h[i] << 8 | h[i + 1]:04x}' for i in range(0, 8, 2)) + '\n'
    s += '  .long 0\n'
    return s

def warn_src():
    import textwrap
    disc = ('This project is unofficial and is not affiliated with, endorsed by, or authorized by CAVE. '
            'All rights to the original game and its associated intellectual property remain with their '
            'respective rights holders.').upper()
    lines = textwrap.wrap(disc, 25)                 # 10 lines, cyan (25 chars fits, as tested in build 14)
    assert len(lines) == 10
    lines += ['', 'HAVE FUN!!!'.center(24)]          # blank line, then HAVE FUN!!! in red
    colors = [0x20708000] * 12
    colors[11] = 0x70201000                         # red, same as the original JAPAN line
    out = '  .align 4\nwarntable:\n'
    for t, c in zip(lines, colors):
        b = t.encode('ascii').ljust(28, b'\0')
        out += '  .long ' + ', '.join('0x%08x' % int.from_bytes(b[i:i + 4], 'big') for i in range(0, 28, 4)) + ', 0x%08x\n' % c
    for name, text in (('datestr', FOOTER), ('verstr', ''), ('nfsstr', 'NOT FOR SALE')):
        b = text.encode('ascii') + b'\0'
        b = b.ljust((len(b) + 3) // 4 * 4, b'\0')
        out += name + ':\n  .long ' + ', '.join('0x%08x' % int.from_bytes(b[i:i + 4], 'big') for i in range(0, len(b), 4)) + '\n'
    return out

def patch_sites(ram):
    # (RAM address, expected original long, new long) patches applied to the unpacked program at boot
    rd = lambda a: struct.unpack('>I', ram[a - 0x0C000000:a - 0x0C000000 + 4])[0]
    sites = [
        (0x0C06FC4C, TEXT_RENDER, 'wrapper'),    # gameplay screen text redraw call -> timer/health
        (0x0C06D29C, TEXT_RENDER, 'unlock'),     # title screen text redraw call -> unlock Harahara/Manpuku
        (0x0C06D044, 0x0C077BD0, 'menudraw'),    # title mode-name draw -> 3-line menu
        (0x0C06CF04, 0x8B13DA4E, '0x8B13D001'),  # 0C06CF06: mov.l @(0C06CF0C),r0
        (0x0C06CF08, 0x60A0C933, '0x402B0009'),  # 0C06CF08: jmp @r0 / nop
        (0x0C06CF0C, 0x88018F02, 'menu'),        # literal: menu routine
        (0x0C090828, 0x7F107101, '0x7F10D007'),  # pig pickup: 0C09082A mov.l @(0C090848),r0
        (0x0C09082C, 0x601D8868, '0x402B0009'),  #   jmp @r0 / nop
        (0x0C090848, 0x00090009, 'lardadd'),     #   literal in unused padding
        (0x0C076AC8, 0x62322228, '0xD41D442B'),  # end-of-loop decision: mov.l @(0C076B40),r4 / jmp @r4
        (0x0C076ACC, 0x8F106EF3, '0x6EF30009'),  #   delay slot keeps mov r15,r14
        (0x0C076B40, 0x0C515C4C, 'loopchk'),     #   literal -> loopchk
        (0x0C0965C0, 0xD30C6230, '0xD30C432B'),  # stage-side loop check: jmp @r3 (r3 = literal 0C0965F4)
        (0x0C0965C4, 0x22288B0B, '0x00098B0B'),  #   nop
        (0x0C0965F4, 0x0C515C4C, 'loopchk2'),    #   literal -> loopchk2
        (0x0C070184, 0x0C077BD0, 'modelabel'),   # in-game mode name (column 37) -> nothing (timer moved there)
        (0x0C067AA8, 0x0C0E09A4, 'warntable'),   # warning screen: 12-line text table -> CAVE OWNS!!!
        (0x0C067AB4, 0x0C0DF658, 'datestr'),     # warning screen: date string -> the whole bottom line
        (0x0C0679D4, 0xD836E605, '0x%08X' % (0xD836E600 + (30 - len(FOOTER)) // 2)),  #   bottom line's first column (was 5): centred in 30
        (0x0C067AC4, 0x0C0E0B24, 'verstr'),      # warning screen: MASTER VER. -> empty (the whole line is in datestr)
        (0x0C0679D4, 0xD836E605, '0xD836E604'),  #   (old entry, never applies: the entry above already changed this long)
        (0x0C067A20, 0xD428E610, '0xD428E60F'),
        (0x0C06D038, 0x0C0E0FA8, 'nfsstr'),      # title screen: SALE BY AMI -> NOT FOR SALE (same row 9, centred)
        (0x0C0785A8, 0x014C6013, '0x014CD373'),  # lard: button check when not firing -> mov.l @(0C078778),r3
        (0x0C0785AC, 0xC9202008, '0x432B6013'),  #   jmp @r3 / mov r1,r0
        (0x0C078778, 0x00090009, 'hookB'),       #   literal in unreachable padding
        (0x0C0E2B24, 0x0C08F8E0, 'dbl_sp'),      # item type table: small power-up collect
        (0x0C0E2B44, 0x0C08FC00, 'dbl_bp'),      #   big power-up collect
        (0x0C0E2B64, 0x0C08FCC0, 'dbl_sb'),      #   small bomb collect
        (0x0C0E2B84, 0x0C08FF20, 'dbl_bb'),      #   big bomb collect
        (0x0C0E2BC4, 0x0C090000, 'medcol'),      # ARRANGE: medal collect -> FEVER counter
        (0x0C078300, 0x6073C940, '0x6073D02A'),  # bomb check: mov r7,r0 / mov.l @(0C0783AC),r0
        (0x0C078304, 0x20088949, '0x402B6073'),  #   jmp @r0 / mov r7,r0 (delay: r0 = buttons)
        (0x0C0783AC, 0x00090009, 'bombhook'),    #   literal in unreachable padding after rts
        (0x0C074598, 0x0C07DDF0, 'hithook'),     # ARRANGE+: player-hit call (tail jump) -> a hit in Fever ends Fever instead
        (0x0C06F51C, 0x0C07CF40, 'shlayer'),     # drawing of the players -> the shield first
        (0x0C060D30, 0x0C051764, 'vwait'),       # end of a frame: the wait for the next screen refresh -> two of them during a rose
        (0x0C0748FC, 0x0C07DDF0, 'hithook'),     #   second player-hit call
        (0x0C062748, 0x0C0616D0, 'fevnum'),      # list close: call before padding -> FEVER counter (build 66)
        (0x0C086DC0, 0x55817A01, '0xD5027A01'),  # bullet loop: the bullet's routine is called through bguard
        (0x0C086DCC, 0x00090009, 'bguard'),      #   literal in unreachable padding
        (0x0C0D4A84, 0x00090009, 0xD001402B), (0x0C0D4A8C, 0x00090009, 'ringupd'), (0x0C0D48D4, 0x00090009, 0xD001402B), (0x0C0D48DC, 0x00090009, 'plasupd'), (0x0C0D38C4, 0x00090009, 0xD001402B), (0x0C0D38CC, 0x00090009, 'knupd'),    # ring bullets: a way in from the bullet code (padding)
        (0x0C0D49C4, 0x0C087280, 'dir63'),       # needles (bullet kind 4): picture by direction, wrapped to a full circle
        (0x0C0DA004, 0x4C5C0C7C, '0x4C5C0C64'),  # laser kinds 10 and 14: the loader fetched hit picture 45, their code draws 46 (a white square)
        (0x0C0DA008, 0x7C6C0C7C, '0x7C6C0C64'),
        (0x0C0DA068, 0x00090009, '0xAFFBE423'),  #   in padding: flash 35, then on to 'hit picture 46'
        # in padding: the Pink Sweets bosses' ways to preload (weapons: kinds are two higher there; effects: +100)
        (0x0C0D5434, 0x00090009, 0xD001402B), (0x0C0D5438, 0x00090009, 0x74FE0009), (0x0C0D543C, 0x00090009, 'preload'),
        (0x0C0DA784, 0x00090009, 0xD001402B), (0x0C0DA788, 0x00090009, 0x74640009), (0x0C0DA78C, 0x00090009, 'preload'),
        (0x0C095CA4, 0x0C097090, 'noskip'),       # regular boss's end card and dialogue: a held button skips it -> not in MATSURI
        (0x0C0966B4, 0xE578D518, '0xE578D218'),  # finish strip: its own button check -> mov.l @(0C096718),r2
        (0x0C0966B8, 0xE3009726, '0x420B0009'),  #   jsr @r2 / nop
        (0x0C0966BC, 0xE4F0D217, '0x20088915'),  #   tst r0,r0 / bt 0C0966EC (goes on)
        (0x0C0966C0, 0xE000E601, '0xE078A15F'),  #   mov #120,r0 / bra 0C096984 (skipped)
        (0x0C0966C4, 0x095E2998, '0x08070009'),  #   mul.l r0,r8
        (0x0C096718, 0x0C510B28, 'noskip'),
        (0x0C0D7528, 0x0C4EAC3C, '0x0C04F888'),  # revenge-bullet routine 0C0D74E0: its "mode == Manpuku" test reads our flag    #   literal in padding after the literal pool  #   second part starts at row 15 (was 16)
    ]
    # MATSURI bosses (Pink Sweets), code at BOSS['org']: enemy type 55, picture type 2E, stage command FF0B
    L = lambda v: '0x%08X' % v
    sites += [
        (0x0C069ADC, 0x0800064B, '0x%08X' % (0x08000000 + pink_sweets.FIRST_SHEET + pink_sweets.SHEET_COUNT - 1)),   # highest picture sheet: 64B -> the last one added
        (0x0C06BF88, 0xE2FFE154, '0xE2FFE155'),   # highest enemy type: 54 -> 55 (three checks)
        (0x0C070878, 0x7A01E354, '0x7A01E355'),
        (0x0C081A78, 0xE3543136, '0xE3553136'),
        (0x0C06BFB8, 0xE2FFE12D, '0xE2FFE12E'),       # highest picture type: 2D -> 2E (four checks)
        (0x0C070914, 0x7A01E42D, '0x7A01E42E'),
        (0x0C07FBB4, 0xE32D3236, '0xE32E3236'),
        (0x0C07FC14, 0xE22D3626, '0xE22E3626'),
        (0x0C0E2204, 0x0C0771A0, L(BOSS['bosswait'])),        # stage command FF0B (wait for the boss): MATSURI goes on to our ending
        (0x0C0E222C, 0x0C076CC0, 'cardhold'),                  # script command FF15 (a boss's opening): the boss waits for a card held back
        (0x0C0E21E0, 0x0C092930, 'bd_make'), (0x0C0D8150, 0x0C088CC0, 'boomsnd'),                   # script command FF02 (final COMPLETE board): notes that it is up
        # start of the explosion maker: none while that board is up (three words of code: load, jump, our address)
        (0x0C0D7FC0, 0x2F86E00C, 0xD001402B), (0x0C0D7FC4, 0x2F966863, 0x00090009), (0x0C0D7FC8, 0x2FA60507, 'boardhush'),
        (0x0C0957C4, 0x0C076CA0, L(BOSS['cardmus'])),         # end card of a boss: no music fade when a Pink Sweets boss follows
        # hit flash of a scaled enemy: its scale comes through the picture's own scale pointer (+24), as in the normal drawing, and is
        # never below 1/8. The game reads it from the enemy's record (+60), which the Pink Sweets bosses don't use: whatever was left
        # there made a flash of random size, drawn over the pictures in video memory
        (0x0C0820EC, 0x1F01AF93, '0x1F015189'),
        (0x0C0820F0, 0x51380009, '0x6112E020'),
        (0x0C0820F4, 0x00090009, '0x31028900'),
        (0x0C0820F8, 0x00090009, '0x6103AF8D'),
        (0x0C0820FC, 0x00090009, '0x00090009'),
    ]
    # the bosses' voices: how long each sound number keeps its channel
    was = {0xB6: 0x0000013A, 0xB7: 0x0000018A, 0xB8: 0x0000018A, 0xB9: 0x00000188, 0xBA: 0x0000013A, 0xBB: 0x0000018A, 0xBD: 0x0000018A, 0x14: 0x00000B6A, 0x28: 0x0000017C, 0x29: 0x00000364, 0x2E: 0x0000023E, 0x30: 0x0000022C, 0x32: 0x00000228, 0x39: 0x00000098, 0x49: 0x000007EA, 0x50: 0x00000302, 0x51: 0x0000030C, 0x52: 0x00000324, 0x53: 0x0000025E, 0x62: 0x0000077A, 0x63: 0x000000E2, 0x65: 0x00000146, 0x69: 0x000001D0, 0x6A: 0x000003E2, 0xBC: 0x0000018A, 0xBF: 0x0000023A, 0xC1: 0x00000266, 0xC3: 0x000002D0, 0xC4: 0x00000302, 0xC5: 0x00000336, 0x00: 0xFFFFFFF8, 0x01: 0x0000062E, 0x03: 0x00000282, 0xDF: 0x000000E6, 0xE0: 0xFFFFFFF8, 0xF7: 0xFFFFFFF8, 0xF8: 0xFFFFFFF8, 0xF9: 0xFFFFFFF8}
    sites += [(0x0C0DEC04 + 4 * here, was[here], L(ms)) for _, here, ms, _ in pink_sweets.VOICES]
    if ram is not None:
        for a, old, _ in sites:
            assert rd(a) == old, hex(a)
    return sites

# ---- FEVER counter (build 66): the 360 version's digits, cut from the user's GOD package at patch time ----
GLYPH_OFF = god_glyphs.GLYPH_FILE_OFF   # glyph pixels in the u4 (big-endian view); not shipped, written by the patchers
GLYPH_ADDR = 0x80000000 | GLYPH_OFF
FN_VX, FN_VBASE = 7000, 3856    # VRAM cache: digit d at (7000, 3856 + 16d), its glow at (7024, 3856 + 22d). A clean
                                # survey over 60,000 frames of ARRANGE+ found x 5888-8191, y 3840-4095 never uploaded
                                # to, drawn from or drawn onto. (The framebuffer gap used before is drawn onto by
                                # sprites at the screen edges, which spoiled cached digits.)
FN_XC, FN_YC = 290, 201         # counter in the framebuffer: top right, where the credit text was (centre y 29 from the top);
                                # right-aligned, five digits from x 166 to 235 (FN_YC - 5 slots * 14 / 2)
FN_TINT_ORANGE = (0xC0, 0x68, 0x20)   # blitter tint (0x80 = unchanged)
FN_TINT_GOLD = (0xA0, 0x98, 0x58)
MENU_COL = 23   # top line of the menu (text-layer column; game draws the mode name at column 20, row 11)
MENU_ROW = 7    # first column: the longest line, arrow included, is 17 of the screen's 30
ARROW = 0x3E
SRC = r'''
; ---------- patcher: runs once after boot unpacks the program ----------
patcher:
; clear the patch's own RAM (0C04F800-0C04FFFF) on every boot and reset: a reset (test button) or a MiSTer
; power-on can leave old values there, MAME starts with zeros
  mov.l LP_RAM,r1
  mov.w LP_RAMN,r2
  mov #0,r0
pclr:
  mov.l r0,@r1
  dt r2
  bf/s pclr
  add #4,r1
; the MATSURI bosses' memory (their records and the mode flag): cleared too, then the resident part of their
; code copied from the ROM, which puts the first boss in place
  mov.l LP_BREC,r1
  mov.w LP_BRECN,r2
pclr2:
  mov.l r0,@r1
  dt r2
  bf/s pclr2
  add #4,r1
  mov.l LP_BSRC,r1
  mov.l LP_BDST,r2
  mov.l LP_BLEN,r3
pcpy:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s pcpy
  add #4,r2
  mov.l LP_LOAD,r0
  jsr @r0
  mov #0,r4
  mov.l LP_SITES,r4
ploop:
  mov.l @r4+,r1
  tst r1,r1
  bt pdone
  mov.l @r4+,r5
  mov.l @r4+,r6
  mov.l @r1,r2
  cmp/eq r5,r2
  bf ploop
  bra ploop
  mov.l r6,@r1
pdone:
  mov.l LP_MAIN,r0
  jmp @r0
  nop
  .align 4
LP_SITES: .long sites
LP_BREC: .long BOSSRAM
LP_BSRC: .long BLOBSRC
LP_BDST: .long BLOBDST
LP_BLEN: .long BLOBLONGS
LP_LOAD: .long BLOBLOAD
LP_MAIN: .long 0x0C0603D0
LP_RAM: .long 0x0C04F800
LP_RAMN: .word 512
LP_BRECN: .word BOSSRAMN
  .align 4

; ---------- unlock: title screen hook, marks both hidden modes as unlocked (as if the codes were entered) ----------
unlock:
  mov #1,r0
  mov.l LU_HARA,r1
  mov.l r0,@r1
  mov.l LU_MANP,r1
  mov.l r0,@r1
  mov.l LU_ORIG,r0
  jmp @r0
  nop
  .align 4
LU_HARA: .long 0x0C4824AC
LU_MANP: .long 0x0C4EAC40
LU_ORIG: .long 0x0C061070

; ---------- menu: replaces the title's hold-Up/Down mode check (jumped to from 0C06CF06, only reached with credits) ----------
; selection 0 = ARCADE, 1 = HARAHARA, 2 = V1.01+, 3 = MATSURI, 4 = MATSURI ARRANGE; Up/Down presses (edge byte 0C481F3C) move the arrow
menu:
  mov.l LM_SEL,r1
  mov.l @r1,r3
  mov r3,r5
  mov.l LM_EDGE,r2
  mov.b @r2,r0
  mov r0,r2
  tst #1,r0
  bt m_noup
  add #-1,r3
  cmp/pz r3
  bt m_noup
  mov #0,r3
m_noup:
  mov r2,r0
  tst #2,r0
  bt m_nodn
  add #1,r3
  mov #4,r0
  cmp/gt r0,r3
  bf m_nodn
  mov #4,r3
m_nodn:
  mov.l r3,@r1
; V1.01 flag and drain-rate table pointers follow the selection
  mov #0,r2
  mov.l LM_DRAIN0,r6
  mov.l LM_MED0,r7
  mov r3,r0
  cmp/eq #2,r0
  bt m_isv
  cmp/eq #3,r0
  bt m_isv
  cmp/eq #4,r0
  bf m_notv
m_isv:
; V1.01+, and ARRANGE and MATSURI, which both start as V1.01+
  mov #1,r2
  mov.l LM_DRAIN2,r6
  mov.l LM_MED2,r7
m_notv:
; V1.01+: the every-40th-kill medal (8th step of the small-enemy drop list) becomes a power-up like the other steps
  mov.l LM_MLIT,r0
  mov.l r7,@r0
  mov.l LM_FLAG,r0
  mov.l r2,@r0
  mov #0,r2
  mov.l r2,@(4,r0)
; ARRANGE flag (0C04F830) = selection 4
  mov r3,r0
  cmp/eq #4,r0
  movt r2
  mov.l LM_ARR,r0
  mov.l r2,@r0
; Pink Sweets bosses flag (next to the bosses' records) = selection 3 or 4: ARRANGE has them too; the selection itself is
; cleared once play begins
  mov #2,r0
  cmp/gt r0,r3
  movt r2
  mov.l LM_MATS,r0
  mov.l r2,@r0
  mov.l LM_DLIT1,r0
  mov.l r6,@r0
  mov.l LM_DLIT2,r0
  mov.l r6,@r0
  cmp/eq r3,r5
  bt m_go
  mov.l LM_SOUND,r0
  jsr @r0
  mov #37,r4
m_go:
; new game from the title menu: clear the ARRANGE+ FEVER state (0C04F834..0C04F87F); a continue never comes here
  mov.l LM_FST,r1
  mov #19,r2
  mov #0,r0
m_clr:
  mov.l r0,@r1
  dt r2
  bf/s m_clr
  add #4,r1
  mov.l LM_HELD,r10
  mov.l LM_SEL,r1
  mov.l @r1,r0
  cmp/eq #1,r0
  bt m_hara
; MANPUKU is off the menu (build 80): 5 is never selected, so m_manp is kept but not reached
; MATSURI (3) starts the Arcade game with the V1.01+ flag; its own flag adds the Pink Sweets bosses
  cmp/eq #5,r0
  bt m_manp
  mov.l LM_ARCADE,r0
  jmp @r0
  nop
m_hara:
  mov.l LM_HARA,r0
  jmp @r0
  nop
m_manp:
  mov.l LM_MANP,r0
  jmp @r0
  nop
  .align 4
LM_SEL: .long 0x0C04F824
LM_EDGE: .long 0x0C481F3C
LM_HELD: .long 0x0C481EFC
LM_SOUND: .long 0x0C088CC0
LM_ARCADE: .long 0x0C06CF1C
LM_HARA: .long 0x0C06D720
LM_MANP: .long 0x0C06D770
LM_FLAG: .long 0x0C04F828
LM_DRAIN0: .long 0x0C0E27B8
LM_DRAIN2: .long drain2
LM_DLIT1: .long 0x0C078648
LM_DLIT2: .long 0x0C078818
drain2: .long 0x0A0E0C00, 0x10160707, 0x50000000, 0x01020102
LM_MLIT: .long 0x0C080B30
LM_ARR: .long 0x0C04F830
LM_MATS: .long MATSFLAG
LM_FST: .long 0x0C04F834
LM_MED0: .long 0x0C0E3110
LM_MED2: .long nomedal
nomedal: .long 0x00000000, 0x00000000

; ---------- noskip: "is a button held?" (0C097090), asked by the end card of a regular boss and by the finish strip. With the
; Pink Sweets bosses (MATSURI, MATSURI ARRANGE) the answer is always no: the sequence plays through ----------
noskip:
  mov.l NS_MATS,r1
  mov.l @r1,r0
  tst r0,r0
  bf ns_no
  mov.l NS_ORIG,r0
  jmp @r0
  nop
ns_no:
  rts
  mov #0,r0
  .align 4
NS_MATS: .long MATSFLAG
NS_ORIG: .long 0x0C097090

; ---------- bguard: the bullet loop's call of a bullet's routine (r4 = bullet, 0C086DC0). A routine outside the bullet
; code (0C0Dxxxx) would crash the game: such a bullet is removed instead ----------
bguard:
  mov.l @(4,r4),r5
  mov r5,r0
  shlr16 r0
  mov.w BG_HI,r1
  cmp/eq r1,r0
  bf bg_off
  jmp @r5
  nop
bg_off:
  mov #0,r0
  rts
  mov.l r0,@r4
BG_HI: .word 0x0C0D
  .align 4

; ---------- ringupd: the ring bullets of the second Pink Sweets boss of stage 3 (r4 = bullet): this game's bullet 4, with the
; 16 ring frames of Pink Sweets, one per step, once its flash is over ----------
plasupd:                   ; the same for its plasma balls: 8 frames
  bra rg0
  mov #7,r7
ringupd:
  mov #15,r7
rg0:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  sts.l pr,@-r15
  mov r4,r8
  mov r7,r10
  mov.l @(12,r4),r9
  mov.l RGO,r0
  jsr @r0
  nop
  mov.l @r8,r0
  tst r0,r0
  bt rg9
  mov.l @(12,r8),r0
  tst r0,r0
  bf rg9
  tst r9,r9
  bf rg1                    ; the first step after the flash: frame 0
  mov.l @(20,r8),r0
  add #1,r0
  and r10,r0
rg1:
  mov.l r0,@(20,r8)
  mov r0,r1
  shll2 r1
  add r0,r1
  add r1,r1
  mov.l RGF,r0
  add r0,r1
  mov.l RGH,r0
  mov #15,r2
  cmp/eq r2,r10
  bt rg2
  add #80,r1                ; past the 16 ring frames
  add #80,r1
  add #20,r0
rg2:
  mov.l r1,@(32,r8)
  mov.l r0,@(36,r8)
  mov.l RGS,r0
  add #-2,r0
  mov.l r0,@(44,r8)
rg9:
  lds.l @r15+,pr
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
RGO: .long 0x0C0D4920
RGF: .long ringfr
RGH: .long ringhit
RGS: .long ringsh
ringsh: .word RINGSHEET, 0
ringhit: .word 4, 0, 4, 0, 0, 0, 0, 0, 0, 0      ; half height, half width, two offsets, the next box (none): size of the part that hits, as in Pink Sweets (0C12E858)
  .word 3, 0, 3, 0, 0, 0, 0, 0, 0, 0      ; the plasma ball's (0C12E72C)
ringfr: .word RINGFRAMES
  .align 4

; ---------- knupd: the knives of the stage 2 Pink Sweets boss (r4 = one of the three pieces of this game's bullet 2, kind 2).
; Once the flash is over the piece gets the picture of Pink Sweets' knife: both games have 17 pictures per piece, in the
; same order and turned the same way. The first piece leaves the pink streak, a puff per step as in Pink Sweets ----------
knupd:
  mov.l r8,@-r15
  mov.l r9,@-r15
  sts.l pr,@-r15
  mov.l KNO,r0
  jsr @r0
  mov r4,r8
  mov.l @r8,r0
  mov.l KNA,r1
  tst r1,r0
  bt kn9
  mov.l @(8,r8),r0
  cmp/eq #2,r0
  bf kn9
  mov.l @(12,r8),r9
  add #-6,r9
  mov #2,r0
  cmp/hi r0,r9
  bt kn9                    ; still the flash
  mov.l KNS,r1
  add #-2,r1
  mov.l @(44,r8),r0
  cmp/eq r1,r0
  bt kn1
  mov.l r1,@(44,r8)
  mov.w KNW,r0
  .word 0x0907              ; mul.l r0,r9
  .word 0x011A              ; sts macl,r1
  mov.l @(32,r8),r0
  add r1,r0
  mov.l KNG,r1
  sub r1,r0
  mov.l KNF,r1
  add r1,r0
  mov.l r0,@(32,r8)
kn1:
  tst r9,r9
  bf kn9
  mov.l KNT,r0
  mov.l r0,@(4,r8)
  mov.l KNC,r0
  mov.l r0,@-r15
  mov.l @(60,r8),r0
  .word 0x4021              ; shar r0
  mov.l @(52,r8),r7
  sub r0,r7
  .word 0x4021              ; shar r0
  neg r0,r0
  mov.l r0,@-r15
  mov.l @(56,r8),r0
  .word 0x4021              ; shar r0
  mov.l @(48,r8),r6
  sub r0,r6
  .word 0x4021              ; shar r0
  neg r0,r0
  mov.l r0,@-r15
  mov #116,r0
  mov.l r0,@-r15
  mov #0,r0
  mov.l r0,@-r15
  mov.l @r8,r4
  mov.l KNP,r0
  jsr @r0
  mov #1,r5
  add #20,r15
  tst r0,r0
  bt kn9
  mov.l KNL,r1
  mov.l @r1,r1
  mov #KNSTEP,r0            ; the game's puff lasts 15 steps, Pink Sweets' 8
  mov.l r0,@(16,r1)
  add #50,r1
  mov.w KNFADE,r0
  mov.w r0,@r1
kn9:
  lds.l @r15+,pr
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
KNW: .word 850              ; the game's pieces are 680 bytes apart, going down; these 170, going up
KNFADE: .word KNALPHA
  .align 4
KNO: .long 0x0C0D37E0
KNA: .long 0x40000000
KNS: .long knsh
KNG: .long 0x0C43AB9C
KNF: .long knfr
KNT: .long 0x0C0D38C4
KNC: .long 0x00800080
KNP: .long 0x0C0D9A30
KNL: .long 0x0C515CDC
knsh: .word KNIFESHEET, 0
knfr: .word KNIFEFRAMES
  .align 4

; ---------- dir63: kind 4 needles turn into their long form (r4 = bullet, 0C0D496E). The game works out the picture
; (@20) from the direction without wrapping it; Pink Sweets fires past a full circle, which read past the 64 pictures:
; garbage on the screen and a bad hit box address (a crash on the real hardware) ----------
dir63:
  mov.l @(20,r4),r0
  mov.l D63_SET,r1
  .word 0xC93F          ; and #63,r0
  jmp @r1
  mov.l r0,@(20,r4)
  .align 4
D63_SET: .long 0x0C087280

; ---------- menudraw: replaces the title's mode-name draw (0C077BD0); draws the 5-line menu with an arrow ----------
menudraw:
  mov.l LD_SEL,r1
  mov.l @r1,r3
  mova MENU_TXT,r0
  mov r0,r5
  mov.l LD_CELL,r2
  mov #0,r4
d_line:
; build 65: the selected line is gold, the others white
  mov.l LD_COLOR,r7
  cmp/eq r3,r4
  bt d_gold
  mov.l LD_WHITE,r7
d_gold:
  mov #32,r0
  cmp/eq r3,r4
  bf d_noarrow
  mov #ARROW,r0
d_noarrow:
  or r7,r0
  mov.l r0,@r2
  mov #32,r0
  or r7,r0
  mov.l r0,@(4,r2)
  mov r2,r6
  add #8,r6
  mov #16,r1
d_ch:
  mov.b @r5+,r0
  or r7,r0
  mov.l r0,@r6
  dt r1
  bf/s d_ch
  add #4,r6
  add #-120,r2
  add #1,r4
  mov r4,r0
  cmp/eq #5,r0
  bf d_line
  mov.l LD_DIRTY,r2
  mov #1,r0
  mov.l r0,@r2
  mov.l r0,@(8,r2)
  mov.l r0,@(16,r2)
  mov.l r0,@(24,r2)
  rts
  mov.l r0,@(32,r2)
  .align 4
LD_SEL: .long 0x0C04F824
LD_CELL: .long CELL_TOP
LD_COLOR: .long 0x80800000
LD_WHITE: .long 0x80808000
LD_DIRTY: .long DIRTY_BOTTOM
MENU_TXT: .long 0x41524341, 0x44452020, 0x20202020, 0x20202020, 0x48415241, 0x48415241, 0x20202020, 0x20202020, 0x56312E30, 0x312B2020, 0x20202020, 0x20202020, 0x4D415453, 0x55524920, 0x20202020, 0x20202020, 0x4D415453, 0x55524920, 0x41525241, 0x4E474520

; ---------- V1.01: lard pickup (jumped to from 0C09082A; r1 = meter, r12 = meter address) ----------
lardadd:
  mov.l LA_FLAG,r0
  mov.l @r0,r0
  tst r0,r0
  bt la_one
  add #1,r1
la_one:
  add #1,r1
  mov #104,r0
  cmp/ge r0,r1
  bt la_full
  mov.w r1,@r12
  mov.l LA_RET,r0
  jmp @r0
  nop
la_full:
  mov r0,r1
  mov.w r1,@r12
  mov.l LA_FULL,r0
  jmp @r0
  nop
  .align 4
LA_FLAG: .long 0x0C04F828
LA_RET: .long 0x0C090834
LA_FULL: .long 0x0C090850

; ---------- V1.01+: releasing B leaves lard form and keeps the meter (jumped to from 0C0785AC via r3; r0 = r1 = held buttons, r4 = player struct) ----------
; returns to 0C0785BE with r3 = 1 to take the game's own "leave lard form" path (normally pressing A)
hookB:
  tst #32,r0
  bf hb_zero
  mov.l HB_FLAG,r2
  mov.l @r2,r2
  tst r2,r2
  bt hb_orig
  mov.l @r4,r2
  mov.w HB_MECH,r3
  tst r3,r2
  bf hb_exit
; not in lard form yet (options still moving, or an empty-meter lard shot): stop as well if the lard shot is on
  mov.w HB_FIRE,r0
  mov.b @(r0,r4),r2
  tst r2,r2
  bt hb_orig
hb_exit:
  mov.w HB_LARD,r0
  mov.w @(r0,r4),r2
  mov.w HB_KEEP,r0
  mov.w r2,@(r0,r4)
  bra hb_back
  mov #1,r3
hb_orig:
  mov r1,r0
  tst #16,r0
  mov #0,r3
  bt hb_back
  bra hb_back
  mov #1,r3
hb_zero:
  mov #0,r3
hb_back:
  mov.l HB_RET,r2
  jmp @r2
  nop
  .align 4
HB_FLAG: .long 0x0C04F828
HB_RET: .long 0x0C0785BE
HB_MECH: .word 0x2000
HB_LARD: .word 0x020E
HB_KEEP: .word 0x0212
HB_FIRE: .word 0x020A

; ---------- V1.01+: power-up and bomb pickups count twice (item collect handlers in the type table point here) ----------
dbl_sp:
  mov.l DB_SP,r0
  bra dbl
  nop
dbl_bp:
  mov.l DB_BP,r0
  bra dbl
  nop
dbl_sb:
  mov.l DB_SB,r0
  bra dbl
  nop
dbl_bb:
  mov.l DB_BB,r0
  bra dbl
  nop
dbl:
  mov.l DB_FLAG,r1
  mov.l @r1,r1
  tst r1,r1
  bf dbl_go
  jmp @r0
  nop
dbl_go:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  sts.l pr,@-r15
  mov r4,r8
  mov r5,r9
  mov r0,r10
  jsr @r10
  nop
  mov r8,r4
  jsr @r10
  mov r9,r5
  lds.l @r15+,pr
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
DB_FLAG: .long 0x0C04F828
DB_SP: .long 0x0C08F8E0
DB_BP: .long 0x0C08FC00
DB_SB: .long 0x0C08FCC0
DB_BB: .long 0x0C08FF20

; ---------- V1.01+: end-of-loop decision (jumped to from 0C076ACA via r4; r3 = 0C48201C loop counter, r0 = 0, r14 already set) ----------
; V1.01+ loop index (0C04F82C): 0 = loop 1, 1 = loop 2, 2 = loop 3 (Manpuku rules)
loopchk:
  mov.l LC_FLAG,r2
  mov.l @r2,r2
  tst r2,r2
  bf lc_v101
  mov.l @r3,r2
  tst r2,r2
  bf lc_end
  mov.l LC_MISS,r4
  mov.b @r4,r2
  tst r2,r2
  bf lc_end
  mov.l LC_CONT,r2
  jmp @r2
  nop
lc_end:
  mov.l LC_END,r2
  jmp @r2
  nop
lc_v101:
; V1.01+ is two loops, ARRANGE+ one: after that the ending
  mov.l LC_ARR,r6
  mov.l @r6,r0
  tst r0,r0
  bf lc_end
  mov.l LC_IDX,r6
  mov.l @r6,r0
  cmp/eq #0,r0
  bt lc_l2
  bra lc_end
  nop
; after loop 3: put the mode back to Arcade (score goes to the same ranking as the rest of V1.01+), then ending
  mov #0,r0
  mov.l LC_MODE1,r2
  mov.l r0,@r2
  mov.l LC_MODE2,r2
  mov.b r0,@r2
  mov.l LC_MODE3,r2
  mov.b r0,@r2
  bra lc_end
  nop
lc_l2:
  mov #1,r0
  mov.l r0,@r6
  mov.l @r3,r5
  bra lc_next
  add #1,r5
  mov #2,r0
  mov.l r0,@r6
  mov #1,r0
  mov.l LC_MODE1,r2
  mov.l r0,@r2
  mov.l LC_MODE2,r2
  mov.b r0,@r2
  mov.l LC_MODE3,r2
  mov.b r0,@r2
  mov #0,r5
lc_next:
; same as the game's loop branch (0C076B20) but without setting the extend step to -1
  mov.l LC_LOOP,r4
  mov #-1,r1
  mov #8,r7
  mov.l LC_F598,r6
  mov.l r7,@r6
  mov.l LC_SUB,r0
  jsr @r0
  mov.l r5,@r4
  mov.l LC_TAIL,r0
  jmp @r0
  nop
  .align 4
LC_FLAG: .long 0x0C04F828
LC_IDX: .long 0x0C04F82C
LC_ARR: .long 0x0C04F830
LC_MISS: .long 0x0C515C4C
LC_CONT: .long 0x0C076AD8
LC_END: .long 0x0C076AF0
LC_LOOP: .long 0x0C48201C
LC_F598: .long 0x0C48F598
LC_SUB: .long 0x0C0701B0
LC_TAIL: .long 0x0C076AFA
LC_MODE1: .long 0x0C4EAC3C
LC_MODE2: .long 0x0C48227F
LC_MODE3: .long 0x0C516FDC

; ---------- V1.01+: stage-side copy of the loop check (jumped to from 0C0965C2 via r3; r0 must be kept). Runs before loopchk. ----------
loopchk2:
  mov.l L2_FLAG,r3
  mov.l @r3,r3
  tst r3,r3
  bf l2_v101
  mov.l L2_MISS,r3
  mov.b @r3,r2
  tst r2,r2
  bf l2_end
  mov.l L2_CONT,r3
  jmp @r3
  nop
l2_v101:
  mov.l L2_ARR,r3
  mov.l @r3,r3
  tst r3,r3
  bf l2_end
  mov.l L2_IDX,r3
  mov.l @r3,r3
  mov #1,r2
  cmp/hs r2,r3
  bt l2_end
  mov.l L2_LOOP2,r3
  jmp @r3
  nop
l2_end:
  mov.l L2_END,r3
  jmp @r3
  nop
  .align 4
L2_FLAG: .long 0x0C04F828
L2_IDX: .long 0x0C04F82C
L2_ARR: .long 0x0C04F830
L2_MISS: .long 0x0C515C4C
L2_CONT: .long 0x0C0965C8
L2_END: .long 0x0C0965E0
L2_LOOP2: .long 0x0C0965E4

; ---------- in-game mode label (replaces the call at 0C0700DE to 0C077BD0: r4 = mode, r5 = column, r6 = row) ----------
modelabel:
; in-game mode name (column 37): not drawn in any mode; the timer uses that line
  rts
  nop

; ---------- the Pink Sweets bosses' dialogue window: portrait and two lines of text while a line is heard ----------
; As in Pink Sweets: fades in, waits a second, scrolls the text to its end, stays until the voice ends, fades out.
; The text is picture strips 12 pixels high; 115 pixels of them show. State: value of the line, step (0 closed, 1 fade in,
; 2 wait, 3 scroll, 4 fade out), brightness, wait, scroll, the line's row in the table
talk:
  mov.l TK_W,r1
  mov.l @(4,r1),r2
  mov #0,r7
  tst r2,r2
  bt tk1
  mov #0x38,r0
  .word 0x0207          ; mul.l r0,r2
  sts macl,r3
  mov.l TK_CH,r0
  add r0,r3
  mov.l @r3,r0
  tst r0,r0
  bt tk1
  mov.l @r1,r0
  extu.b r0,r0
  mov.l @(4,r3),r3
  cmp/eq r0,r3
  bf tk1
  mov #1,r7
tk1:
  mov.l TK_S,r6
  mov.l @r1,r1
  mov.l @(4,r6),r0
  tst r7,r7
  bf tk2
  tst r0,r0
  bt tk_ret
  mov #4,r0
  bra tk_step
  mov.l r0,@(4,r6)
tk_ret:
  rts
  nop
tk2:
  tst r0,r0
  bt tk_open
  cmp/eq #4,r0
  bt tk_open
  mov.l @r6,r2
  cmp/eq r1,r2
  bt tk_step
tk_open:
  extu.b r1,r2
  mov.l TK_T,r3
  mov #TALKROWS,r0
tk_f:
  mov.w @r3,r5
  cmp/eq r2,r5
  bt tk_got
  dt r0
  bf/s tk_f
  add #12,r3
  rts
  nop
; not before its picture is loaded: when a boss arrives, picture memory is still full of the last one's
tk_got:
  mov.l r1,@-r15
  mov.l r3,@-r15
  mov.l r6,@-r15
  sts.l pr,@-r15
  mov.b @(4,r3),r0
  extu.b r0,r0
  add r0,r0
  mov.l TK_L,r1
  mov.w @(r0,r1),r0
  mov.l TK_ONE,r4
  mov.w r0,@r4
  mov.l TK_HAVE,r0
  jsr @r0
  nop
  lds.l @r15+,pr
  mov.l @r15+,r6
  mov.l @r15+,r3
  mov.l @r15+,r1
  tst r0,r0
  bf tk_ok
  rts
  nop
tk_ok:
  mov.l r1,@r6
  mov.l r3,@(20,r6)
  mov #0,r1
  mov.l r1,@(8,r6)
  mov.l r1,@(12,r6)
  mov.l r1,@(16,r6)
  mov #1,r0
  mov.l r0,@(4,r6)
tk_step:
  mov.l @(4,r6),r0
  cmp/eq #1,r0
  bf tk4
  mov.l @(8,r6),r1
  add #32,r1
  mov.w TK_E0,r2
  cmp/hs r2,r1
  bf tk3
  mov.w TK_FF,r1
  mov #2,r2
  mov.l r2,@(4,r6)
tk3:
  bra tk_draw
  mov.l r1,@(8,r6)
tk4:
  cmp/eq #2,r0
  bf tk5
  mov.l @(12,r6),r1
  add #1,r1
  mov.l r1,@(12,r6)
  mov #60,r2
  cmp/hs r2,r1
  bf tk_draw
  mov #3,r2
  bra tk_draw
  mov.l r2,@(4,r6)
tk5:
  cmp/eq #3,r0
  bf tk6
  mov.l @(16,r6),r1
  mov.w TK_E0,r2
  cmp/hs r2,r1
  bt tk_draw
  add #1,r1
  bra tk_draw
  mov.l r1,@(16,r6)
tk6:
  mov.l @(8,r6),r1
  mov #33,r2
  cmp/hs r2,r1
  bt tk7
  mov #0,r1
  rts
  mov.l r1,@(4,r6)
tk7:
  add #-32,r1
  mov.l r1,@(8,r6)
tk_draw:
  mov #1,r0
  rts
  mov.l r0,@(24,r6)
; the drawing itself, at the end of the frame's drawing list (from `fevnum`): once per step
talkdraw:
  mov.l TK_S,r6
  mov.l @(24,r6),r0
  tst r0,r0
  bt td_ret
  mov #0,r0
  mov.l r0,@(24,r6)
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov r6,r8
; the drawing origin (right) is left at some layer's: the frame's own for these three
  mov.l TK_OR,r1
  mov.w @r1,r0
  mov.l r0,@-r15
  mov.l TK_OY,r2
  mov.l @r2,r2
  mov.w r2,@r1
; r11: how it's mixed with what is behind (0: not)
  mov.l @(8,r8),r0
  mov #0,r11
  mov.w TK_FF,r1
  cmp/eq r1,r0
  bt td1
  mov r0,r11
  shll8 r11
  add r0,r11
  mov.l TK_MIX,r1
  add r1,r11
td1:
  mov.l @(20,r8),r9
  mov.l TK_P,r10
  mov.b @(4,r9),r0
  mov.w TK_W0,r1
  add r1,r0
  mov.w r0,@r10
  mov.w @(2,r9),r0
  mov.w r0,@(2,r10)
  mov.w TK_W2,r0
  mov.w r0,@(4,r10)
  mov.w TK_W3,r0
  mov.w r0,@(6,r10)
  mov #0,r0
  mov.w r0,@(8,r10)
  mov.l TK_X1,r7
  mov.l TK_Y1,r3
  mov.l TK_C1,r2
  bsr td_one
  nop
  mov.l TK_X2,r7
  bsr td_strip
  add #4,r9
  mov.l TK_X1,r7
  bsr td_strip
  add #4,r9
  mov.l @r15+,r0
  mov.l TK_OR,r1
  mov.w r0,@r1
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
td_ret:
  rts
  nop
; one strip: r9 = sheet, length - 1, place (up, right); r7 = height on the screen
td_strip:
  mov r9,r3
  mov.b @r3+,r4         ; sheet
  mov.b @r3+,r1
  extu.b r1,r1
  mov.b @r3+,r5
  extu.b r5,r5          ; up
  mov.b @r3,r6
  extu.b r6,r6          ; right
  mov #114,r2
  cmp/hi r2,r1
  bf td3
  sub r2,r1             ; how far it can scroll
  mov.l @(16,r8),r0
  cmp/hi r1,r0
  bf td2
  mov r1,r0
td2:
  add r0,r6
  mov r2,r1
td3:
; flags: the cut-out reaches into the next 32 pixels
  mov.w TK_F0,r3
  add r3,r4
  mov r5,r0
  .word 0xc91f          ; and #31,r0
  tst r0,r0
  bt td4
  add #11,r0
  mov #31,r2
  cmp/hi r2,r0
  bf td4
  mov.w TK_F1,r3
  add r3,r4
td4:
  mov r6,r0
  .word 0xc91f          ; and #31,r0
  tst r0,r0
  bt td5
  add r1,r0
  mov #31,r2
  cmp/hi r2,r0
  bf td5
  mov.w TK_F2,r3
  add r3,r4
td5:
  mov.w r4,@r10
  mov r5,r0
  shll8 r0
  add r6,r0
  mov.w r0,@(2,r10)
  mov.w TK_W4,r0
  mov.w r0,@(4,r10)
  mov #11,r0
  shll8 r0
  add r1,r0
  mov.w r0,@(6,r10)
  mov.l TK_Y2,r3
  mov.l TK_C2,r2
; the picture at r10: r7 up, r3 right, r2 colour
td_one:
  sts.l pr,@-r15
  add #-12,r15
  mov.l r3,@r15
  mov.l r2,@(4,r15)
  mov #0,r0
  mov.l r0,@(8,r15)
  mov r10,r4
  mov.l TK_L,r5
  mov.l TK_D,r0
  jsr @r0
  mov r11,r6
  add #12,r15
  lds.l @r15+,pr
  rts
  nop
TK_E0: .word 0xe0
TK_FF: .word 0xff
TK_W0: .word 0x1000
TK_W2: .word 0xf0f0
TK_W3: .word 0x1f1f
TK_W4: .word 0xfac6
TK_F0: .word 0x1000
TK_F1: .word 0x800
TK_F2: .word 0x400
  .align 4
TK_W: .long TALKING
TK_CH: .long 0x0C05F71C
TK_S: .long tk_state
TK_T: .long tk_rows
TK_P: .long tk_pic
TK_L: .long tk_sheets
TK_ONE: .long tk_one
TK_HAVE: .long 0x0C069C60
tk_one: .word 0, 0
TK_D: .long 0x0C079AB0
TK_OR: .long 0x0C4B790E
TK_OY: .long 0x0C4B77B0
TK_MIX: .long 0x02040000
TK_X1: .long 0x1080000
TK_X2: .long 0x1140000
TK_Y1: .long 0x3e0000
TK_Y2: .long 0x880000
TK_C1: .long 0x808080
TK_C2: .long 0x80e080
tk_state: .long 0, 0, 0, 0, 0, 0, 0
tk_pic: .long 0, 0, 0
tk_sheets: .word TALKSHEETS
tk_rows:
TALKTABLE  .align 4

; ---------- wrapper: replaces calls to the text-layer redraw ----------
wrapper:
  mov #0,r0
  mov.l LW_SEL,r1
  mov.l r0,@r1
; ARRANGE+ display and revenge flag only during play: the player state byte is 00 before a game and 80/C0 on
; the start and character select screens, which then run exactly as in V1.01+
  mov.l LW_P1,r1
  mov.b @r1,r0
  tst r0,r0
  bt lw_idle
  cmp/eq #-128,r0
  bt lw_idle
  cmp/eq #-64,r0
  bt lw_idle
; revenge bullets (enemies fire when destroyed): on in Manpuku as in the original, and in ARRANGE+ while the
; FEVER counter is full or Fever is on
  mov.l LW_MODE,r1
  mov.l @r1,r0
  cmp/eq #1,r0
  bt lw_rv1
  mov.l LW_ARR,r1
  mov.l @r1,r0
  tst r0,r0
  bt lw_rv0
  mov.l LW_FEV,r1
  mov.l @r1,r0
  tst r0,r0
  bf lw_rv1
  mov.l LW_CNT,r1
  mov.l @r1,r0
  mov.l LW_MAX,r1
  cmp/hs r1,r0
  bf lw_rv0
lw_rv1:
  bra lw_rvs
  mov #1,r0
lw_rv0:
  mov #0,r0
lw_rvs:
  mov.l LW_RV,r1
  mov.l r0,@r1
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l r5,@-r15
  mov.l r6,@-r15
  mov.l r7,@-r15
  mov.l LW_TIMER,r0
  jsr @r0
  nop
  mov.l LW_TALK,r0
  jsr @r0
  nop
  mov.l LW_SH,r0
  jsr @r0
  nop
  mov.l LW_AHUD,r0
  jsr @r0
  nop
lw_back:
  mov.l @r15+,r7
  mov.l @r15+,r6
  mov.l @r15+,r5
  mov.l @r15+,r4
  lds.l @r15+,pr
  mov.l LW_ORIG,r0
  jmp @r0
  nop
; not playing: boss timer only (as in the other modes)
lw_idle:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l r5,@-r15
  mov.l r6,@-r15
  mov.l r7,@-r15
  mov.l LW_TIMER,r0
  jsr @r0
  nop
  mov.l LW_TALK,r0
  jsr @r0
  nop
  mov.l LW_SH,r0
  jsr @r0
  nop
  bra lw_back
  nop
  .align 4
LW_TIMER: .long timer
LW_TALK: .long talk
LW_SH: .long shtick
LW_AHUD: .long ahud
LW_SEL: .long 0x0C04F824
LW_ORIG: .long 0x0C061070
LW_MODE: .long 0x0C4EAC3C
LW_ARR: .long 0x0C04F830
LW_FEV: .long 0x0C04F838
LW_RV: .long 0x0C04F888
LW_P1: .long 0x0C510B28
LW_CNT: .long 0x0C04F834
LW_MAX: .long 10000

; ---------- end of a frame: the game waits for the next screen refresh here (r4 = 1). While a rose of the shield is out it
; waits until two have passed since the last frame: everything runs at half speed, as when the game slows down by itself ----------
vwait:
  sts.l pr,@-r15
  mov.l VW_WAIT,r0
  jsr @r0
  nop
  mov.l VW_G,r1
  mov.l @r1,r0
  tst r0,r0
  bt vw_ok
  mov.l @(20,r1),r0
  mov.l @(40,r1),r2
  or r2,r0
  tst r0,r0
  bt vw_ok
  mov.l VW_VBL,r0
  mov.l @r0,r0
  mov.l VW_LAST,r1
  mov.l @r1,r1
  sub r1,r0
  mov #2,r1
  cmp/hs r1,r0
  bt vw_ok
  mov.l VW_WAIT,r0
  jsr @r0
  mov #1,r4
vw_ok:
  mov.l VW_VBL,r0
  mov.l @r0,r0
  mov.l VW_LAST,r1
  lds.l @r15+,pr
  rts
  mov.l r0,@r1
  .align 4
VW_WAIT: .long 0x0C051764
VW_G: .long sh_g
VW_VBL: .long 0x0C002310
VW_LAST: .long vw_last
vw_last: .long 0

; r4 = 0: is the stage's script at the arrival of a Pink Sweets boss (the pause before it, or waiting until it's gone)?
; r4 = 1: is it between a stage's first Pink Sweets boss and its second? r0 = 0: no
sh_near:
  mov.l SN_P,r1
  mov.l @r1,r1
  tst r4,r4
  bf sn_two
  mov.l SN_T,r2
  mov #5,r3
sn_a:
  mov.l @r2+,r0
  cmp/hs r0,r1
  bf sn_b
  add #6,r0
  cmp/hi r0,r1
  bf sn_yes
sn_b:
  dt r3
  bf sn_a
; the second one's arrival
  mov.l SN_U,r2
  add #4,r2
  mov #2,r3
sn_c:
  mov.l @r2,r0
  cmp/hs r0,r1
  bf sn_d
  add #6,r0
  cmp/hi r0,r1
  bf sn_yes
sn_d:
  add #8,r2
  dt r3
  bf sn_c
  rts
  mov #0,r0
sn_two:
  mov.l SN_U,r2
  mov #2,r3
sn_e:
  mov.l @r2+,r0
  cmp/hs r0,r1
  mov.l @r2+,r0
  bf sn_f
  cmp/hi r0,r1
  bf sn_yes
sn_f:
  dt r3
  bf sn_e
  rts
  mov #0,r0
sn_yes:
  rts
  mov #1,r0
  .align 4
SN_P: .long 0x0C515338
SN_T: .long sn_t
SN_U: .long sn_u
sn_t: .long SPAWNPLACES
sn_u: .long BETWEENPLACES

; ---------- the shield from Pink Sweets, only while a Pink Sweets boss is being fought (`timer` keeps sh_g going).
; After 20 steps each player gets a ball in front of the ship: it grows for 127 steps and erases the bullets it
; touches. The lard button with the full ball leaves a rose 64 pixels ahead for 124 steps: it erases every bullet
; and damages what it touches. As in the original, but there it only grows while not firing, and the shot sets it off. The pictures are loaded once there's plenty of room and
; given back with the boss gone. They are asked for in the pause before the boss, or they'd queue up behind all of its
; effects; the ball and its meter are there as soon as their own two sheets are, a rose needs them all. Between the two
; bosses of a stage the shield stays on. sh_g: on, pictures (0: none, 1-9: asked for, 10: there), draw; per player:
; steps since the last rose, charge, rose's step, its place ----------
shtick:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov.l SH_G,r8
  mov.l @r8,r0
  tst r0,r0
  bf sh_on
  bsr sh_near
  mov #0,r4
  mov.l SH_HOLD,r3
  tst r0,r0
  bt sh_away
  mov.l @r3,r0
  mov.l SH_900,r1
  cmp/hs r1,r0
  bt sh_off
; the boss is about to come (or has just gone): only the pictures
  add #1,r0
  mov.l r0,@r3
  mov #0,r0
  mov.l r0,@(20,r8)
  mov.l r0,@(40,r8)
  bra sh_load
  mov #0,r10
sh_away:
  mov.l r0,@r3
sh_off:
  mov.l @(4,r8),r0
  tst r0,r0
  bt sh_clr
  mov #0,r4
  mov.l SH_REL,r5
  mov.l SH_FREE,r0
  jsr @r0
  nop
sh_clr:
  mov #0,r0
  mov #13,r1
  mov r8,r2
sh_c1:
  mov.l r0,@r2
  dt r1
  bf/s sh_c1
  add #4,r2
sh_ret:
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
sh_on:
  add #-1,r0
  mov.l r0,@r8
  mov.l SH_HOLD,r9
  tst r0,r0
  bf sh_on1
  bsr sh_near
  mov #1,r4
  tst r0,r0
  bt sh_on2
  mov.l @r9,r0
  mov.l SH_900,r1
  cmp/hs r1,r0
  bt sh_on2
  add #1,r0
  mov.l r0,@r9
  mov #1,r0
  bra sh_on2
  mov.l r0,@r8
sh_on1:
  mov #0,r0
  mov.l r0,@r9
sh_on2:
  mov #1,r10
sh_load:                ; r10: the shield is on
  mov.l @(4,r8),r0
  cmp/eq #10,r0
  bf sh_l1
  tst r10,r10
  bt sh_ret
  bra sh_go
  nop
sh_l1:
  cmp/eq #9,r0
  bf sh_ask
  mov.l SH_LIST,r4
  mov.l SH_HAVE,r0
  jsr @r0
  nop
  tst r0,r0
  bt sh_part
  mov #10,r0
  bra sh_part
  mov.l r0,@(4,r8)
; not all there yet: the ball's own two will do
sh_part:
  tst r10,r10
  bt sh_ret1
  mov.l @(4,r8),r0
  mov #2,r1
  cmp/hs r1,r0
  bf sh_ret1
  mov.l SH_BLIST,r4
  mov.l SH_HAVE,r0
  jsr @r0
  nop
  tst r0,r0
  bt sh_ret1
  bra sh_go
  nop
sh_ret1:
  bra sh_ret
  nop
sh_ask:
  mov r0,r9
  tst r0,r0
  bf sh_a3
; not before 24 places are free: a boss picture that finds none stops the game
  mov.l SH_SLOTS,r1
  mov.w SH_NONE,r5
  mov #0,r3
  mov #32,r2
sh_a1:
  mov #8,r4
  add #8,r1
sh_a2:
  mov.w @r1+,r0
  cmp/eq r5,r0
  bf sh_a4
  add #1,r3
sh_a4:
  dt r4
  bf sh_a2
  add #8,r1
  dt r2
  bf sh_a1
  mov #24,r0
  cmp/hs r0,r3
  bf sh_ret1
sh_a3:
  mov r9,r0
  add r0,r0
  mov.l SH_LIST,r1
  add r0,r1
  mov.w @r1,r4
  mov.l SH_LOAD,r0
  jsr @r0
  nop
  tst r0,r0
  bt sh_part
  add #1,r9
  bra sh_part
  mov.l r9,@(4,r8)
sh_go:
  mov #1,r0
  mov.l r0,@(8,r8)
  mov r8,r11
  add #12,r11
  mov.l SH_P1,r10
  mov #0,r9
sh_pl:
  mov.l @r10,r0
  mov.l SH_ALIVE,r1
  tst r1,r0
  bt sh_zero
  mov.w SH_BTN,r0
  mov.b @(r0,r10),r0
  tst #0x20,r0          ; the lard button, just pressed, sets a full one's rose off (with or without lard); shooting doesn't matter
  bt sh_idle
  mov.l @(4,r11),r1
  mov #127,r2
  cmp/hi r2,r1
  bf sh_idle
  mov.l @(8,r11),r0
  tst r0,r0
  bf sh_idle
  mov #1,r0
  mov.l r0,@(8,r11)
  mov.l @(28,r10),r0
  mov.l SH_64,r1
  add r1,r0
  mov.l r0,@(12,r11)
  mov.l @(32,r10),r0
  mov.l r0,@(16,r11)
  mov #0x6d,r4          ; the big explosion
  mov.l SH_SND,r0
  jsr @r0
  nop
sh_zero:
  mov #0,r0
  mov.l r0,@r11
  bra sh_rose
  mov.l r0,@(4,r11)
sh_idle:
  mov.l @r11,r0
  mov #20,r1
  cmp/hs r1,r0
  bt sh_grow
  add #1,r0
  mov.l r0,@r11
  cmp/eq #20,r0
  bf sh_rose
sh_grow:
  mov.l @(4,r11),r0
  mov #127,r1
  cmp/hi r1,r0
  bt sh_full
  cmp/eq r1,r0
  bf sh_g2
; the last step only with the rose's pictures there
  mov.l @(4,r8),r0
  cmp/eq #10,r0
  mov #127,r0
  bf sh_full
sh_g2:
  add #1,r0
  mov.l r0,@(4,r11)
  cmp/hi r1,r0
  bf sh_full
  mov #0x67,r4          ; full: the game's own "bombs full" sound
  mov.l SH_SND,r0
  jsr @r0
  nop
  mov #127,r1
  mov.l @(4,r11),r0
sh_full:
  mov r0,r6
  shlr2 r6
  shlr r6
  cmp/hi r1,r0
  mov r6,r4
  add #16,r4
  bf/s sh_b1
  add #8,r6
  mov #28,r6
sh_b1:
  mov.w @(28,r10),r0
  add r0,r4
  mov #32,r0
  mov.w @(r0,r10),r5
  mov #0,r7
  bsr sh_erase
  nop
sh_rose:
  mov.l @(8,r11),r0
  tst r0,r0
  bt sh_nx
  add #1,r0
  mov #125,r1
  cmp/hs r1,r0
  bf sh_r1
  mov #0,r0
  bra sh_nx
  mov.l r0,@(8,r11)
sh_r1:
  mov.l r0,@(8,r11)
  tst #1,r0
  bt sh_r2
  bsr sh_dmg
  nop
sh_r2:
  mov.w @(12,r11),r0
  mov r0,r4
  mov.w @(16,r11),r0
  mov r0,r5
  mov #68,r6
  mov.l SH_HITS,r7
  bsr sh_erase
  nop
sh_nx:
  mov.w SH_PLEN,r0
  add r0,r10
  add #20,r11
  add #1,r9
  mov #2,r0
  cmp/hs r0,r9
  bf sh_pl
  bra sh_ret
  nop
; erases the bullets within r6 pixels of r4 (up), r5 (right); r7: the shot's extra flags (08000000: tough ones too)
sh_erase:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  sts.l pr,@-r15
  mov r4,r8
  mov r5,r9
  mulu.w r6,r6
  sts macl,r10
  mov r7,r11
  mov.l SH_BEND,r12
  mov.l @r12,r12
se_l:
  mov.l SH_BTOP,r0
  cmp/hi r0,r12
  bf se_end
  add #-4,r12
  mov.l @r12,r5
  mov.l @r5,r0
  mov.l SH_BSOFT,r1
  tst r1,r0
  bt se_l
  mov.w SH_NONE,r1
  tst r1,r0
  bt se_s
  tst r11,r11
  bt se_l
se_s:
  mov #48,r0
  mov.w @(r0,r5),r1
  sub r8,r1
  .word 0x211f          ; muls.w r1,r1
  sts macl,r2
  mov #52,r0
  mov.w @(r0,r5),r1
  sub r9,r1
  .word 0x211f
  sts macl,r1
  add r2,r1
  cmp/hs r10,r1
  bt se_l
  mov.l SH_BF,r4
  or r11,r4
  mov.l SH_BCNT,r1
  mov.l @r1,r1
  mov.l r1,@-r15
  mov.l SH_BKILL,r0
  jsr @r0
  nop
; 10 points for the player (r10 of the caller) if the game counted it and the bullet is really gone: lasers stay.
; Of linked bullets the first one is erased, the others go a step later
  mov.l @r15+,r2
  mov.l SH_BCNT,r1
  mov.l @r1,r1
  cmp/eq r1,r2
  bt se_l
  mov.l @r12,r5
se_w:
  mov.l @r5,r0
  tst r0,r0
  bt se_p
  mov.w SH_LINK,r1
  tst r1,r0
  bt se_l
  mov #120,r0
  bra se_w
  mov.l @(r0,r5),r5
se_p:
  mov.l @(12,r15),r2
  mov.w SH_SCORE,r0
  mov.l @(r0,r2),r1
  add #10,r1
  mov.l SH_SMAX,r3
  cmp/hi r3,r1
  bt se_l
  mov.l r1,@(r0,r2)
  mov.l @(4,r2),r0
  mov.l SH_SNEW,r1
  or r1,r0
  bra se_l
  mov.l r0,@(4,r2)
se_end:
  lds.l @r15+,pr
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
SH_NONE: .word 0x2000
SH_BTN: .word 0x1f9
SH_PLEN: .word 0x24c
SH_SCORE: .word 0x228
SH_LINK: .word 0x4000
  .align 4
SH_G: .long sh_g
SH_900: .long 900
SH_HOLD: .long sh_hold
SH_BLIST: .long sh_blist
SH_REL: .long sh_rel
SH_FREE: .long 0x0C06A030
SH_LIST: .long sh_list
SH_HAVE: .long 0x0C069C60
SH_LOAD: .long 0x0C069E00
SH_SLOTS: .long 0x0C484D80
SH_P1: .long 0x0C510B28
SH_ALIVE: .long 0x08000000
SH_64: .long 0x400000
SH_HITS: .long 0x08000000
SH_BEND: .long 0x0C48A180
SH_BTOP: .long 0x0C4C12E4
SH_BSOFT: .long 0x00100000
SH_BF: .long 0x04000000
SH_BKILL: .long 0x0C087700
SH_BCNT: .long 0x0C484D14
SH_SMAX: .long 0xEE6B27F6
SH_SNEW: .long 0x10000000
SH_SND: .long 0x0C088CC0
; the rose of the player r9 (state r11) hits every enemy part it touches: 1 every second step
sh_dmg:
  mov.l r8,@-r15
  mov.l r10,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  sts.l pr,@-r15
  mov.l SD_END,r12
  mov.l @r12,r12
sd_l:
  mov.l SD_TOP,r0
  cmp/hi r0,r12
  bf sd_end
  add #-8,r12
  mov.l @(4,r12),r13
  mov.l @r13,r0
  mov.l SD_MASK,r1
  mov r0,r2
  and r1,r2
  cmp/eq r1,r2
  bf sd_l
  mov.l SD_HARD,r1
  tst r1,r0
  bf sd_l
  mov.l @(32,r13),r8
  tst r8,r8
  bt sd_l
sd_box:
  mov.l @r8,r7
  tst r7,r7
  bt sd_l
  mov.l SD_HARD,r1
  tst r1,r7
  bf sd_nb
  mov.l SD_LEN,r1
  and r1,r7
  mov.l @(28,r13),r6
  mov.l @(8,r8),r1
  cmp/pz r6
  bt sd_1
  neg r1,r1
sd_1:
  mov.l @(44,r13),r2
  add r2,r1
  mov.l @(12,r11),r2
  sub r2,r1
  cmp/pz r1
  bt sd_2
  neg r1,r1
sd_2:
  mov.l SD_R,r3
  add r3,r7
  cmp/ge r7,r1
  bt sd_nb
  mov.l @(12,r8),r1
  add r6,r6
  cmp/pz r6
  bt sd_3
  neg r1,r1
sd_3:
  mov.l @(48,r13),r2
  add r2,r1
  mov.l @(16,r11),r2
  sub r2,r1
  cmp/pz r1
  bt sd_4
  neg r1,r1
sd_4:
  mov.l @(4,r8),r7
  add r3,r7
  cmp/ge r7,r1
  bt sd_nb
  mov r9,r4
  mov.l @r12,r5
  mov.l SD_SHOT,r6
  mov #1,r7
  mov.l SD_HIT,r0
  jsr @r0
  nop
  bra sd_l
  nop
sd_nb:
  bra sd_box
  add #16,r8
sd_end:
  lds.l @r15+,pr
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r10
  rts
  mov.l @r15+,r8
  .align 4
SD_END: .long 0x0C515334
SD_TOP: .long 0x0C53EE7C
SD_MASK: .long 0x40100000
SD_HARD: .long 0x20000000
SD_LEN: .long 0x0FFFFFFF
SD_R: .long 0x390000
SD_SHOT: .long 0x08000000
SD_HIT: .long 0x0C082270
; the drawing, once per step: called in place of the drawing of the players (layer 104), which follows. The ships, their
; shots and the enemy's bullets are drawn over it
shlayer:
  sts.l pr,@-r15
  bsr shdraw
  nop
  lds.l @r15+,pr
  mov.l SW_PLD,r0
  jmp @r0
  nop
sw_ret0:
  rts
  nop
shdraw:
  mov.l SW_G,r1
  mov.l @(8,r1),r0
  tst r0,r0
  bt sw_ret0
  mov #0,r0
  mov.l r0,@(8,r1)
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  sts.l pr,@-r15
  mov r1,r8
  add #12,r8
  mov.l SW_OR,r1
  mov.w @r1,r0
  mov.l r0,@-r15
  mov.l SW_OY,r2
  mov.w @r2,r2
  mov.l SW_SCR,r3       ; ships and bullets scroll sideways
  mov.w @r3,r3
  sub r3,r2
  mov.w r2,@r1
  mov.l SW_P1,r9
  mov #2,r10
sw_pl:
  mov.l @r8,r0
  mov #20,r1
  cmp/hs r1,r0
  bf sw_rose
  mov.l @(4,r8),r0
  tst r0,r0
  bt sw_rose
  mov r0,r2
  shlr2 r2
  shlr r2               ; growth 0-15, 16: full
  mov #15,r1
  cmp/hi r1,r2
  bf/s sw_b1
  mov #2,r4
  mov.l SW_STEP,r2
  mov.l @r2,r2
  and r1,r2
  mov #1,r4
sw_b1:
  shlr2 r0
  shlr r0
  mov.l @(28,r9),r7
  add #16,r0
  .word 0x4028          ; shll16 r0
  add r0,r7
  mov.l @(32,r9),r3
  mov #3,r1
  and r2,r1
  shlr2 r2
  shll8 r2
  shll2 r2
  shll2 r2
  shll2 r2
  mov #6,r0
  shad r0,r1
  add r1,r2
  mov.w SW_E0,r5
  mov.w SW_3F,r6
  mov r4,r0
  cmp/eq #2,r0
  bf sw_b2
  mov.w SW_08,r0        ; the growing ones are 48x48 at most: the meter is between them
  add r0,r2
  mov.w SW_E8,r5
  mov.w SW_2F,r6
sw_b2:
  mov.l SW_MB,r0
  bsr sw_one
  nop
sw_rose:
  mov.l @(8,r8),r0
  tst r0,r0
  bt sw_nx
  add #-1,r0            ; step 0-123 -> frame 0-3, 4-19 seven times, 20-27
  mov #4,r1
  cmp/hs r1,r0
  bf sw_r1
  mov #116,r1
  cmp/hs r1,r0
  bt/s sw_r1
  add #-96,r0
  add #92,r0
  .word 0xc90f          ; and #15,r0
  add #4,r0
sw_r1:
  mov r0,r4
  shlr2 r4
  add #3,r4
  mov #0,r2
  tst #2,r0
  bf sw_r2
  mov.w SW_80,r2
sw_r2:
  .word 0xc901          ; and #1,r0
  mov #7,r1
  shad r1,r0
  add r0,r2
  mov.l @(12,r8),r7
  mov.l @(16,r8),r3
  mov.w SW_C0,r5
  mov.w SW_7F,r6
  mov.l SW_MR,r0
  bsr sw_one
  nop
sw_nx:
  mov.w SW_PLEN,r0
  add r0,r9
  dt r10
  bf/s sw_pl
  add #20,r8
; the meters: above the bombs, player 1 left, player 2 right
  mov.l SW_OY,r2
  mov.w @r2,r2
  mov.l SW_OR,r1
  mov.w r2,@r1
  mov.l SW_G,r8
  add #12,r8
  mov.l SW_P1,r9
  mov.l SW_MX1,r10
  bsr sw_meter
  nop
  mov.w SW_PLEN,r0
  add r0,r9
  add #20,r8
  mov.l SW_MX2,r10
  bsr sw_meter
  nop
  mov.l @r15+,r0
  mov.l SW_OR,r1
  mov.w r0,@r1
  lds.l @r15+,pr
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
; r8 the player's shield, r9 the player, r10 its left edge. The bar is 80 long: ring 8, 64 that fill up, rose 8
sw_meter:
  mov.l @r9,r0
  mov.l SW_ALIVE,r1
  tst r1,r0
  bt sw_ret
  sts.l pr,@-r15
  mov.l SW_COL,r1       ; the full part in its own cyan
  mov.l @(4,r8),r0
  mov #127,r2
  cmp/hi r2,r0
  bf/s sm_draw
  shlr r0
; full: it flashes white, in step with the lard meter
  mov.l SW_STEP,r2
  mov.l @r2,r2
  mov #7,r0
  and r2,r0
  shll2 r0
  mov r0,r2
  mova SW_PULSE,r0
  mov.l @(r0,r2),r1
  mov #72,r0
sm_draw:
  mov.l r1,@-r15
  add #8,r0             ; r0 = length of the full part
  mov.l r0,@-r15
  mov.w SW_FULL,r2
  mov r0,r6
  add #-1,r6
  mov.w SW_700,r1
  add r1,r6
  mov #0,r5
  mov #2,r4
  mov.l SW_MY,r7
  mov r10,r3
  mov.l @(4,r15),r1
  mov #0,r0
  bsr sw_tint
  nop
  mov.l @r15+,r0
  mov.l @r15+,r1
  mov.l SW_WHITE,r2
  cmp/eq r2,r1
  bf sm_rest
; white: its light three times more on top, or the vines stay green
  mov #3,r0
sm_white:
  mov.l r0,@-r15
  mov.w SW_FULL,r2
  mov #79,r6
  mov.w SW_700,r0
  add r0,r6
  mov #0,r5
  mov #2,r4
  mov.l SW_MY,r7
  mov r10,r3
  mov.l SW_WHITE,r1
  mov.l SW_ADD,r0
  bsr sw_tint
  nop
  mov.l @r15+,r0
  dt r0
  bf sm_white
  bra sm_end
  nop
sm_rest:
  mov #80,r6
  sub r0,r6
  tst r6,r6
  bt sm_end
  add #-1,r6
  mov.w SW_700,r1
  add r1,r6
  mov.w SW_EMPTY,r2
  add r0,r2
  .word 0x4028          ; shll16 r0
  mov r0,r3
  add r10,r3
  mov #0,r5
  mov #2,r4
  mov.l SW_MY,r7
  mov.l SW_COL,r1
  mov #0,r0
  bsr sw_tint
  nop
sm_end:
  lds.l @r15+,pr
  rts
  nop
sw_ret:
  rts
  nop
; r4 sheet in the list, r2 place on it, r5 centre, r6 size, r0 mix; at r7 up, r3 right
sw_one:
  mov.l SW_COL,r1
sw_tint:                ; r1 colour (0x808080: as it is)
  sts.l pr,@-r15
  add #-12,r15
  mov.l r3,@r15
  mov.l r1,@(4,r15)
  mov #0,r1
  mov.l r1,@(8,r15)
  mov r0,r1
  mov.w SW_10,r0
  add r0,r4
  mov r4,r0
  mov.l SW_PIC,r4
  mov.w r0,@r4
  mov r2,r0
  mov.w r0,@(2,r4)
  mov r5,r0
  mov.w r0,@(4,r4)
  mov r6,r0
  mov.w r0,@(6,r4)
  mov #0,r0
  mov.w r0,@(8,r4)
  mov.l SW_LIST,r5
  mov.l SW_DRAW,r0
  jsr @r0
  mov r1,r6
  add #12,r15
  lds.l @r15+,pr
  rts
  nop
SW_E0: .word 0xe0e0
SW_3F: .word 0x3f3f
SW_C0: .word 0xc0c0
SW_7F: .word 0x7f7f
SW_80: .word 0x8000
SW_10: .word 0x0fff    ; (the list counts from 0)
SW_PLEN: .word 0x24c
SW_08: .word 0x0808
SW_E8: .word 0xe8e8
SW_2F: .word 0x2f2f
SW_FULL: .word 0x4000
SW_EMPTY: .word 0x3800
SW_700: .word 0x0700
  .align 4
SW_G: .long sh_g
SW_P1: .long 0x0C510B28
SW_STEP: .long 0x0C4857C4
SW_ALIVE: .long 0x08000000
SW_MX1: .long 0x00020000
SW_MX2: .long 0x009E0000
SW_MY: .long 0x001C0000
; in the lard meter's rhythm: white while it is bright, its own cyan while it is dark
SW_PULSE:
  .long 0xFFFFFF
  .long 0xFFFFFF
  .long 0xFFFFFF
  .long 0x808080
  .long 0x808080
  .long 0x808080
  .long 0x808080
  .long 0xFFFFFF
SW_WHITE: .long 0xFFFFFF
SW_ADD: .long 0x0200FFFF
SW_OR: .long 0x0C4B790E
SW_OY: .long 0x0C516FC6
SW_SCR: .long 0x0C53EDE0
SW_MB: .long 0x02018080
SW_MR: .long 0x0200F040
SW_COL: .long 0x808080
SW_PIC: .long sh_pic
SW_LIST: .long sh_list
SW_DRAW: .long 0x0C079AB0
SW_PLD: .long 0x0C07CF40
sh_g: .long 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
sh_pic: .long 0, 0, 0
sh_rel: .long 0, 0, sh_list
sh_list: .word SHIELDSHEETS
sh_blist: .word BALLSHEETS
  .align 4
sh_hold: .long 0


; ---------- FEVER counter: called instead of 0C0616D0 just before the frame's blitter list is closed. In
; ARRANGE+ play it appends, for each digit of the FEVER counter (right-aligned, no leading zeros), first its gold
; glow and then the digit itself: an upload from the glyph area in ROM to a VRAM scratch slot and a draw, the
; digit tinted orange below 10000 and gold at 10000 and in Fever. Placed by FN_XC/FN_YC in the frame's
; framebuffer. ----------
fevnum:
  sts.l pr,@-r15
  mov.l FN_ORIG,r0
  jsr @r0
  nop
  mov.l FN_TALK,r0
  jsr @r0
  nop
  lds.l @r15+,pr
  mov.l FN_ARR,r0
  mov.l @r0,r0
  tst r0,r0
  bt fn_off
; only in play: the title menu sets the ARRANGE+ flag while the selector is on ARRANGE+, and drawing there froze
; the MiSTer core; the gameplay HUD (ahud) stamps the vblank count every frame it runs
  mov.l FN_VBL,r0
  mov.l @r0,r0
  mov.l FN_STAMP,r1
  mov.l @r1,r1
  sub r1,r0
  mov #4,r1
  cmp/hs r1,r0
  bf fn_on
fn_off:
  rts
  nop
fn_on:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  mov.l r14,@-r15
  sts.l pr,@-r15
  mov.l FN_CNT,r0
  mov.l @r0,r13
; r10 = tint: orange below 10000, gold at 10000 and in Fever
  mov.l FN_TOR,r10
  mov.l FN_10K,r0
  cmp/hs r0,r13
  bt fn_gold
  mov.l FN_FEV,r0
  mov.l @r0,r0
  tst r0,r0
  bt fn_tint
fn_gold:
  mov.l FN_TGD,r10
fn_tint:
; r12 = digit record (w, h, pixels uploaded = stride*h, stride (24), 10 glyph addresses)
  mov.l FN_SIZES,r12
; r9 = dst x = origin x + FN_XC - w/2
  mov.l FN_ORGX,r0
  mov.l @r0,r9
  mov.l FN_XC,r0
  add r0,r9
  mov.w @r12,r0
  shlr r0
  sub r0,r9
; r14 = dst y of slot 0 = origin y + FN_YC - 5h/2
  mov.l FN_ORGY,r0
  mov.l @r0,r14
  mov.l FN_YC,r0
  add r0,r14
  mov.w @(2,r12),r0
  mov r0,r1
  shll2 r0
  add r1,r0
  shlr r0
  sub r0,r14
  mov.l FN_LPTR,r0
  mov.l @r0,r8
; uploads (build 78): the 10 digits and 10 glows have fixed VRAM slots (FN_VX, FN_VBASE). All 20 are
; uploaded when the counter starts being drawn (first frame, or after 8+ vblanks without it), otherwise one
; image per frame in turn, so a slot that was ever overwritten is repaired within 20 frames. Re-uploading every
; digit and glow every frame left the blitter too much work in busy Fever frames: the MiSTer core showed
; unfinished frames (raw VRAM) for several seconds.
  mov.l FN_VBL,r0
  mov.l @r0,r0
  mov.l FN_LAST,r1
  mov.l @r1,r2
  mov.l r0,@r1
  sub r2,r0
  mov #8,r1
  cmp/hs r1,r0
  bf fn_roll
  mov #0,r3
fn_all:
  bsr upimg
  nop
  add #1,r3
  mov r3,r0
  cmp/eq #20,r0
  bf fn_all
  bra fn_upd
  nop
fn_roll:
  mov.l FN_RI,r1
  mov.l @r1,r3
  mov #20,r0
  cmp/hs r0,r3
  bf fn_rio
  mov #0,r3
fn_rio:
  bsr upimg
  nop
  add #1,r3
  mov.l FN_RI,r1
  mov.l r3,@r1
fn_upd:
; two passes over the digits, r7 = 0: all the glows, r7 = 1: all the digits on top (a glow reaches 3 px past
; its digit, so drawing glow+digit per digit would let the next glow brighten the previous digit's edge)
  mov.l r13,@-r15
  mov.l r14,@-r15
  mov #0,r7
fn_pass:
  mov.l @r15,r14
  mov.l @(4,r15),r13
  mov.l FN_MASK31,r0
  and r0,r10
  mov #0,r11
fn_dig:
  mova FN_POW,r0
  mov r11,r1
  shll2 r1
  mov.l @(r0,r1),r1
  mov #0,r2
fn_div:
  cmp/hs r1,r13
  bf fn_dd
  sub r1,r13
  bra fn_div
  add #1,r2
fn_dd:
  tst r2,r2
  bf fn_draw
  mov r11,r0
  cmp/eq #4,r0
  bt fn_draw
  cmp/pz r10
  bf fn_draw
  bra fn_next
  nop
fn_draw:
  mov.l FN_BIT31,r0
  or r0,r10
  tst r7,r7
  bf fn_dgt
; glow of digit r2, from VRAM (FN_GX, FN_VBASE + d * 22), drawn additively (s + d) 3 px up and left of the digit
  mov r2,r0
  mov #22,r1
  mulu.w r0,r1
  sts macl,r4
  mov.l FN_VBASE,r0
  add r0,r4
  mov.l FN_GATTR,r0
  mov.w r0,@r8
  add #2,r8
  mov #-1,r0
  mov.w r0,@r8
  add #2,r8
  mov.l FN_GX,r0
  mov.w r0,@r8
  add #2,r8
  mov.w r4,@r8
  add #2,r8
  mov r9,r0
  add #-3,r0
  mov.w r0,@r8
  add #2,r8
  mov r14,r0
  add #-3,r0
  mov.w r0,@r8
  add #2,r8
  mov.l FN_GWM1,r0
  mov.w r0,@r8
  add #2,r8
  mov.l FN_GHM1,r0
  mov.w r0,@r8
  add #2,r8
  mov #-128,r0
  extu.b r0,r0
  mov.w r0,@r8
  add #2,r8
  mov.l FN_8080,r0
  mov.w r0,@r8
  add #2,r8
  bra fn_next
  nop
fn_dgt:
; digit r2, from VRAM (FN_VX, FN_VBASE + d * 16): 1100 (transparent, no blend) 0000 srcx srcy dstx dsty w-1 h-1
; tint_r tint_gb
  mov r2,r4
  shll2 r4
  shll2 r4
  mov.l FN_VBASE,r0
  add r0,r4
  mov.l FN_DRAW,r0
  mov.w r0,@r8
  add #2,r8
  mov #0,r0
  mov.w r0,@r8
  add #2,r8
  mov.l FN_VX,r0
  mov.w r0,@r8
  add #2,r8
  mov.w r4,@r8
  add #2,r8
  mov.w r9,@r8
  add #2,r8
  mov.w r14,@r8
  add #2,r8
  mov.w @r12,r0
  add #-1,r0
  mov.w r0,@r8
  add #2,r8
  mov.w @(2,r12),r0
  add #-1,r0
  mov.w r0,@r8
  add #2,r8
  mov r10,r0
  shlr16 r0
  extu.b r0,r0
  mov.w r0,@r8
  add #2,r8
  mov.w r10,@r8
  add #2,r8
fn_next:
  mov.w @(2,r12),r0
  add r0,r14
; leading zeros are not drawn but keep their place, so the number is right-aligned
  add #1,r11
  mov r11,r0
  cmp/eq #5,r0
  bt fn_done
  bra fn_dig
  nop
fn_done:
  tst r7,r7
  bf fn_fin
  bra fn_pass
  mov #1,r7
fn_fin:
  add #8,r15
; new end of list (the game pads and terminates it after this call)
  mov.l FN_LPTR,r0
  mov.l r8,@r0
  mov.l FN_END,r1
  mov.l r1,@r8
  lds.l @r15+,pr
  mov.l @r15+,r14
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
FN_ORIG: .long 0x0C0616D0
FN_TALK: .long talkdraw
FN_ARR: .long 0x0C04F830
FN_CNT: .long 0x0C04F834
FN_FEV: .long 0x0C04F838
FN_VBL: .long 0x0C002310
FN_STAMP: .long 0x0C04F9F4
FN_LAST: .long 0x0C04F9F0
FN_RI: .long 0x0C04F9EC
FN_ORGX: .long 0x0C482010
FN_ORGY: .long 0x0C4B77B0
FN_LPTR: .long 0x0C53EE08
FN_END: .long 0xF0000000
FN_BIT31: .long 0x80000000
FN_MASK31: .long 0x7FFFFFFF
FN_TOR: .long TINTOR
FN_TGD: .long TINTGD
FN_SIZES: .long fn_sizes
FN_POW: .long 10000, 1000, 100, 10, 1
FN_10K: .long 10000
FN_XC: .long XCV
FN_YC: .long YCV
FN_VX: .long VXV
FN_VBASE: .long VBV
FN_DRAW: .long 0x1100
FN_GX: .long GXV
FN_GWM1: .long GWV
FN_GHM1: .long GHV
FN_GATTR: .long 0x1300
FN_8080: .long 0x8080
  .align 4
fn_sizes:
SIZETABLE

; upimg: append an upload of image r3 (0-9: digit, 10-19: glow) to its VRAM slot at r8 (advanced).
; Upload: 2000 0000 9999 9999 x y w-1 h-1 pixels (always 24 px wide). Keeps r2-r4, r7-r14.
upimg:
  mova UI_TAB,r0
  mov r3,r1
  shll2 r1
  mov r1,r6
  add r1,r1
  add r6,r1
  add r0,r1
  mov.l UI_UP,r0
  mov.w r0,@r8
  add #2,r8
  mov #0,r0
  mov.w r0,@r8
  add #2,r8
  mov.l UI_9999,r0
  mov.w r0,@r8
  add #2,r8
  mov.w r0,@r8
  add #2,r8
  mov.w @(4,r1),r0
  mov.w r0,@r8
  add #2,r8
  mov.w @(6,r1),r0
  mov.w r0,@r8
  add #2,r8
  mov #23,r0
  mov.w r0,@r8
  add #2,r8
  mov.w @(8,r1),r0
  mov.w r0,@r8
  add #2,r8
  mov.l @r1,r5
  mov.w @(10,r1),r0
  mov r0,r6
ui_cp:
  mov.w @r5+,r0
  mov.w r0,@r8
  dt r6
  bf/s ui_cp
  add #2,r8
  rts
  nop
  .align 4
UI_UP: .long 0x2000
UI_9999: .long 0x9999
; per image: ROM address of its pixels, then VRAM x, y, height - 1, pixel count
UI_TAB:
IMGTABLE

; ---------- ARRANGE HUD (every gameplay frame, ARRANGE+ only): runs arrfx, tells fevnum the gameplay HUD ran,
; and blanks the top right corner: the 2P label and score, the credit text and the cells under the FEVER counter
; (columns 39 to 35, rows 19-29) ----------
ahud:
  mov.l AH_ARR,r0
  mov.l @r0,r0
  tst r0,r0
  bf ah_on
  rts
  nop
ah_on:
; tell fevnum that the gameplay HUD ran this frame (vblank count -> patch RAM 0C04F9F4); the title menu sets
; the ARRANGE+ flag while the selector is on ARRANGE+, and the counter must not be drawn there
  mov.l AH_VBL,r0
  mov.l @r0,r0
  mov.l AH_STAMP,r1
  mov.l r0,@r1
  sts.l pr,@-r15
  mov.l AH_FX,r0
  jsr @r0
  nop
  lds.l @r15+,pr
  mov.l AH_C35,r2
  mov.l AH_DIRTY35,r3
  mov #5,r5
ah_col:
; r4 = anything there? only then is the column drawn again
  mov #0,r4
  mov #11,r1
  mov #0,r7
ah_cell:
  mov.l @r2,r6
  or r6,r4
  mov.l r7,@r2
  dt r1
  bf/s ah_cell
  add #4,r2
  tst r4,r4
  bt ah_same
  mov #1,r0
  mov.l r0,@r3
ah_same:
  add #8,r3
  add #76,r2
  dt r5
  bf ah_col
  rts
  nop
  .align 4
AH_ARR: .long 0x0C04F830
AH_STAMP: .long 0x0C04F9F4
AH_FX: .long arrfx
AH_VBL: .long 0x0C002310
AH_C35: .long 0x0C484B04   ; column 35, row 19
AH_DIRTY35: .long 0x0C4EADB0

; ---------- ARRANGE+: player hit (tail-jumped to from 0C074486 / 0C074848, r4 = player). During Fever, or with
; the counter full, the hit does not kill: it asks arrfx to end (or start) Fever (same request as the bomb) and gives 90 steps of grace, so the bullet
; or enemy that hit cannot kill straight after. Otherwise the game's hit routine 0C07DDF0 runs as normal. ----------
hithook:
  mov.l HH_ARR,r0
  mov.l @r0,r0
  tst r0,r0
  bt hh_go
  tst r4,r4
  bf hh_go
  mov.l HH_GRACE,r1
  mov.l @r1,r0
  tst r0,r0
  bf hh_skip
  mov.l HH_FEV,r0
  mov.l @r0,r0
  tst r0,r0
  bf hh_req
; not in Fever: with the counter full the hit starts Fever instead
  mov.l HH_CNT,r0
  mov.l @r0,r0
  mov.l HH_MAX,r2
  cmp/hs r2,r0
  bf hh_go
hh_req:
  mov #90,r0
  mov.l r0,@r1
  mov.l HH_REQ,r1
  mov #1,r0
  mov.l r0,@r1
hh_skip:
  rts
  nop
hh_go:
  mov.l HH_HIT,r0
  jmp @r0
  nop
  .align 4
HH_ARR: .long 0x0C04F830
HH_FEV: .long 0x0C04F838
HH_REQ: .long 0x0C04F868
HH_GRACE: .long 0x0C04F86C
HH_HIT: .long 0x0C07DDF0
HH_CNT: .long 0x0C04F834
HH_MAX: .long 10000

; ---------- ARRANGE+: bomb button check (jumped to from 0C078302; r0 = buttons, r8 = player). In ARRANGE+, when the
; FEVER counter is full or Fever is on, C does not bomb: it sets the request flag 0C04F868 for arrfx instead.
; Only r0/r1 are used (the game keeps values in r2-r9 across this check). ----------
bombhook:
  tst #64,r0
  bt bh_none
  mov.l BH_ARR,r1
  mov.l @r1,r1
  tst r1,r1
  bt bh_bomb
  mov.l BH_FEV,r1
  mov.l @r1,r1
  tst r1,r1
  bf bh_req
  mov.l BH_CNT,r1
  mov.l @r1,r0
  mov.l BH_MAX,r1
  cmp/hs r1,r0
  bf bh_bomb
bh_req:
  mov.l BH_REQ,r1
  mov #1,r0
  mov.l r0,@r1
bh_none:
  mov.l BH_NO,r0
  jmp @r0
  nop
bh_bomb:
  mov.l BH_YES,r0
  jmp @r0
  nop
  .align 4
BH_ARR: .long 0x0C04F830
BH_FEV: .long 0x0C04F838
BH_CNT: .long 0x0C04F834
BH_MAX: .long 10000
BH_REQ: .long 0x0C04F868
BH_NO: .long 0x0C07839C
BH_YES: .long 0x0C078308

; ---------- ARRANGE: medal value -> FEVER counter (wraps the medal collect handler 0C090000; r4 = player, r5 = item slot) ----------
medcol:
  mov.l MC_ARR,r0
  mov.l @r0,r0
  tst r0,r0
  bt mc_go
  mov.l MC_FEV,r0
  mov.l @r0,r0
  tst r0,r0
  bf mc_go
  mov #120,r0
  mulu.w r0,r5
  sts macl,r1
  mov.l MC_POOL,r0
  add r0,r1
  mov.l @(8,r1),r1
  mov #18,r0
  cmp/hi r0,r1
  bt mc_go
  shll2 r1
  mova MC_ADD,r0
  add r0,r1
  mov.l @r1,r1
; r1 = tenths of a counter point (0.10% of the medal value); whole points move to the counter
  mov.l MC_FRAC,r3
  mov.l @r3,r0
  add r1,r0
  mov #0,r1
mc_div:
  mov #10,r2
  cmp/hs r2,r0
  bf mc_dd
  sub r2,r0
  bra mc_div
  add #1,r1
mc_dd:
  mov.l r0,@r3
  mov.l MC_CNT,r2
  mov.l @r2,r0
  add r1,r0
  mov.l MC_MAX,r1
  cmp/hi r1,r0
  bf mc_st
  mov r1,r0
mc_st:
  mov.l r0,@r2
mc_go:
  mov.l MC_ORIG,r0
  jmp @r0
  nop
  .align 4
MC_ARR: .long 0x0C04F830
MC_FEV: .long 0x0C04F838
MC_CNT: .long 0x0C04F834
MC_POOL: .long 0x0C52B648
MC_MAX: .long 10000
MC_ORIG: .long 0x0C090000
MC_FRAC: .long 0x0C04F854
MC_ADD: .long 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300

; ---------- ARRANGE per-step effects (called from ahud): Fever start/countdown/end, medal juggling, 10000 medals pulled to the player ----------
; patch RAM: 0C04F834 counter, 0C04F838 fever flag, 0C04F83C last step, 0C04F840 last player state byte, 0C04FA00.. per-item split step (word x 200)
arrfx:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  sts.l pr,@-r15
; bomb pressed during Fever (checked every frame, any bomb stock; the game skips its bomb check, and so
; bombhook, when no bombs are held). Ignored for the first 11 steps of Fever so the starting press can't end it.
  mov.l FX_FEV,r1
  mov.l @r1,r0
  tst r0,r0
  bt fx_ne
  mov.l FX_SWIN,r1
  mov.l @r1,r0
  mov #110,r1
  cmp/hs r1,r0
  bt fx_ne
  mov.l FX_EDGE,r1
  mov.b @r1,r0
  tst #64,r0
  bt fx_ne
  mov.l FX_BREQ,r1
  mov #1,r0
  mov.l r0,@r1
fx_ne:
; only once per game update step (not while paused)
  mov.l FX_STEP,r0
  mov.l @r0,r13
  mov.l FX_LAST,r1
  mov.l @r1,r2
  cmp/eq r13,r2
  bf fx_run
  bra fx_out
  nop
fx_run:
  mov.l r13,@r1
; only while playing: the player state byte is 00 before a game, 80/C0 on the start and character select
; screens (running here then interfered with the select screen, e.g. Rafute's select voice on a fresh boot)
  mov.l FX_P1,r0
  mov.b @r0,r0
  tst r0,r0
  bt fx_idle
  cmp/eq #-128,r0
  bt fx_idle
  cmp/eq #-64,r0
  bf fx_play
fx_idle:
  bra fx_out
  nop
fx_play:
; grace steps after a Fever-ending hit
  mov.l FX_GRACE,r1
  mov.l @r1,r0
  tst r0,r0
  bt fx_g0
  add #-1,r0
  mov.l r0,@r1
fx_g0:
  mov.l FX_P1,r12
; ---- extra bomb on respawn: keep the bombs held at the moment of the hit, give them back +1 (max 4) ----
  mov.b @r12,r0
  extu.b r0,r0
  mov.l FX_RS,r6
  mov.b @r6,r1
  extu.b r1,r1
  mov.b r0,@r6
  mov #-50,r2
  extu.b r2,r2
  cmp/eq r2,r1
  bf fx_rs1
  cmp/eq r2,r0
  bt fx_rsx
; alive -> hit: remember the bombs
  mov.l FX_O214L,r0
  mov.b @(r0,r12),r0
  mov.b r0,@(1,r6)
  mov #1,r0
  bra fx_rsx
  mov.b r0,@(2,r6)
fx_rs1:
  cmp/eq r2,r0
  bf fx_rsx
  mov.b @(2,r6),r0
  tst r0,r0
  bt fx_rsx
; respawned: bombs = remembered + 1, max 4
  mov #0,r0
  mov.b r0,@(2,r6)
  mov.b @(1,r6),r0
  add #1,r0
  mov #4,r1
  cmp/gt r1,r0
  bf fx_rsb
  mov r1,r0
fx_rsb:
  mov.l FX_O214L,r1
  add r12,r1
; never fewer than the game's own respawn bombs
  mov.b @r1,r2
  extu.b r2,r2
  cmp/gt r0,r2
  bt fx_rsx
  mov.b r0,@r1
fx_rsx:
; ---- Fever start: counter full and C pressed this frame ----
  mov.l FX_FEV,r11
  mov.l @r11,r0
  tst r0,r0
  bf fx_infev
  mov.l FX_CNT,r1
  mov.l @r1,r0
  mov.l FX_MAX,r2
  cmp/hs r2,r0
  bf fx_juggle
  mov.l FX_BREQ,r1
  mov.l @r1,r0
  tst r0,r0
  bt fx_juggle
  mov #0,r0
  mov.l r0,@r1
  mov #1,r0
  mov.l r0,@r11
  mov.b @r12,r0
  mov.l FX_PST,r1
  mov.b r0,@r1
; lard meter full
  mov.l FX_LARD,r0
  mov #104,r1
  mov.w r1,@(r0,r12)
; bullets on screen become 10000 medals, then no enemy bullets for 4 seconds (121 steps at Fever's 50%)
  mov.l FX_SWIN,r1
  mov #121,r0
  bra fx_juggle
  mov.l r0,@r1
; ---- during Fever: count down 10 per step; a hit ends it ----
fx_infev:
  mov.b @r12,r0
  mov.l FX_PST,r1
  mov.b @r1,r2
  cmp/eq r0,r2
  bt fx_nohit
  mov.l FX_KIND,r1
  mov #1,r0
  mov.l r0,@r1
  mov.l FX_CNT,r1
  bra fx_fevend
  nop
fx_nohit:
; bomb pressed during Fever (the bomb itself was blocked by bombhook): Fever ends, counter 0, chain restarts
  mov.l FX_BREQ,r1
  mov.l @r1,r0
  tst r0,r0
  bt fx_nobomb
  mov #0,r0
  mov.l r0,@r1
  mov.l FX_KIND,r1
  mov #1,r0
  mov.l r0,@r1
  mov.l FX_CNT,r1
  bra fx_fevend
  nop
fx_nobomb:
  mov.l FX_CNT,r1
  mov.l @r1,r0
  mov #10,r2
  cmp/hi r2,r0
  bt fx_dec
; ran out
  mov.l FX_KIND,r2
  mov #2,r0
  mov.l r0,@r2
fx_fevend:
  mov #0,r0
  mov.l r0,@r1
  mov.l r0,@r11
; Fever over (ran out, bomb or hit): the medal chain starts over at 100; the end window (fxwin) turns the
; bullets into medals and keeps enemies from shooting for 4 seconds (121 steps at 50% after running out,
; 240 steps otherwise); 90 steps of grace
  mov.l FX_CHAIN,r1
  mov.l r0,@r1
  mov.l FX_SWIN,r1
  mov.l r0,@r1
  mov.l FX_EFIRST,r1
  mov #1,r0
  mov.l r0,@r1
  mov.l FX_KIND,r1
  mov.l @r1,r0
  cmp/eq #2,r0
  bt fx_fe2
  mov #120,r0
  bra fx_fe3
  add r0,r0
fx_fe2:
  mov #121,r0
fx_fe3:
  mov.l FX_FADE,r1
  mov.l r0,@r1
  mov.l FX_GRACE,r1
  mov #90,r0
  bra fx_juggle
  mov.l r0,@r1
fx_dec:
  sub r2,r0
  mov.l r0,@r1
; ---- medals: juggling with the lard beam, 10000 medals to the player, Fever makes every medal 10000 ----
fx_juggle:
  bsr fxwin
  nop
; r10 = beam on (lard form and lard shot firing)
  mov #0,r10
  mov.l @r12,r0
  mov.l FX_MECH,r1
  tst r1,r0
  bt fx_nob
  mov.l FX_O214L,r0
  add #-10,r0
  mov.b @(r0,r12),r0
  tst r0,r0
  bt fx_nob
  mov #1,r10
fx_nob:
; count medals on screen -> r9
  mov.l FX_IPOOL,r8
  mov #0,r9
  mov #100,r7
  add #100,r7
fx_cnt:
  mov.l @r8,r0
  tst r0,r0
  bt fx_cn
  mov.l @(4,r8),r0
  cmp/eq #5,r0
  bf fx_cn
  add #1,r9
fx_cn:
  dt r7
  bf/s fx_cnt
  add #120,r8
; walk the medals
  mov.l FX_IPOOL,r8
  mov #0,r11
fx_m:
  mov.l @r8,r0
  tst r0,r0
  bt fx_out_b
  mov.l @(4,r8),r0
  cmp/eq #5,r0
  bf fx_out_b
; Fever, or FEVER counter full: every medal is 10000
  mov.l FX_FEV,r0
  mov.l @r0,r0
  tst r0,r0
  bf fx_all
  mov.l FX_CNT,r0
  mov.l @r0,r0
  mov.l FX_MAX,r1
  cmp/hs r1,r0
  bf fx_nf
fx_all:
  mov.l @(8,r8),r0
  cmp/eq #18,r0
  bt fx_nf
  mov #18,r0
  mov.l r0,@(8,r8)
  bsr medgfx
  nop
fx_nf:
  mov.l @(8,r8),r0
  cmp/eq #18,r0
  bt fx_mn
  tst r10,r10
  bt fx_out_b
; in the beam: above the player and within 40 pixels sideways
  mov.l @(44,r8),r0
  mov.l @(28,r12),r1
  cmp/gt r1,r0
  bf fx_out_b
  mov.l @(48,r8),r0
  mov.l @(32,r12),r1
  sub r1,r0
  mov.l FX_HALFW,r1
  add r1,r0
  add r1,r1
  cmp/hs r1,r0
  bt fx_out_b
; split only when the medal enters the beam: nothing more while the beam stays on it
  mov.l FX_INB,r1
  add r11,r1
  mov.b @r1,r0
  tst r0,r0
  bf fx_mn
  mov #1,r0
  mov.b r0,@r1
  bra fx_inb
  nop
fx_out_b:
  mov.l FX_INB,r1
  add r11,r1
  mov #0,r0
  bra fx_mn
  mov.b r0,@r1
fx_inb:
; cooldown: 8 steps since this medal last split
  mov r11,r0
  add r0,r0
  mov.l FX_CD,r1
  add r0,r1
  mov.w @r1,r2
  mov r13,r3
  sub r2,r3
  extu.w r3,r3
  mov #8,r2
  cmp/hs r2,r3
  bf fx_mn
  mov.w r13,@r1
; one step up
  mov.l @(8,r8),r0
  add #1,r0
  mov.l r0,@(8,r8)
  bsr medgfx
  nop
; split into two while there are fewer than 64 medals
  mov #64,r0
  cmp/hs r0,r9
  bt fx_solo
  bsr medclone
  nop
  bra fx_mn
  nop
; no room to split: the medal still pops up so every value change shows
fx_solo:
  mov r8,r4
  mov #1,r5
  bsr scatter
  and r13,r5
fx_mn:
  add #1,r11
  mov #100,r0
  add #100,r0
  cmp/hs r0,r11
  bf/s fx_m
  add #120,r8
fx_out:
  lds.l @r15+,pr
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8

; medgfx: r8 = medal item; refresh its graphics after a level change (game's item init 0C080B40 keeps the position)
medgfx:
  sts.l pr,@-r15
  mov.l FX_IINIT,r0
  jsr @r0
  mov r8,r4
  lds.l @r15+,pr
  rts
  nop

; medclone: r8 = medal item, r11 = its slot, r13 = step. Copies it into a free slot and sends both flying.
medclone:
  sts.l pr,@-r15
  mov.l FX_ALLOC,r0
  jsr @r0
  mov #1,r4
  tst r0,r0
  bt mcl_solo
  mov.l FX_NEWIX,r0
  mov.l @r0,r5
  mov #120,r0
  mulu.w r0,r5
  sts macl,r6
  mov.l FX_IPOOL,r0
  add r0,r6
  mov r8,r1
  mov r6,r2
  mov #30,r3
mcl_cp:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s mcl_cp
  add #4,r2
  mov r5,r0
  add r0,r0
  mov.l FX_CD,r1
  add r0,r1
  mov.w r13,@r1
  mov.l FX_INB,r1
  add r5,r1
  mov #1,r0
  mov.b r0,@r1
  add #1,r9
  mov.l r6,@-r15
  mov.l FX_IVEL,r0
  jsr @r0
  mov r5,r4
  mov.l FX_IVEL,r0
  jsr @r0
  mov r11,r4
; pop the two halves up toward the top of the screen (2-3 px/frame), one drifting left and one right (0.5-1 px/frame)
  mov.l @r15+,r4
  bsr scatter
  mov #0,r5
  mov r8,r4
  bsr scatter
  mov #1,r5
mcl_out:
  lds.l @r15+,pr
  rts
  nop
; no free item slot: pop the medal itself
mcl_solo:
  mov r8,r4
  mov #1,r5
  bsr scatter
  and r13,r5
  bra mcl_out
  nop

; scatter: r4 = item, r5 = 0 right / 1 left. Random pop-up (+52) and sideways (+56) speed. Keeps r8-r13.
scatter:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l FX_RAND,r0
  jsr @r0
  nop
  mov.l @r15,r4
  mov.l FX_RMASK,r1
  and r1,r0
  mov.l FX_VMIN,r1
  add r1,r0
  mov.l r0,@(52,r4)
  mov.l FX_RAND,r0
  jsr @r0
  nop
  mov.l @r15+,r4
  mov.l FX_HMASK,r1
  and r1,r0
  mov.l FX_HOFF,r1
  add r1,r0
  tst r5,r5
  bt sc_r
  neg r0,r0
sc_r:
  mov.l r0,@(56,r4)
  lds.l @r15+,pr
  rts
  nop

  .align 4
FX_STEP: .long 0x0C4857C4
FX_RS: .long 0x0C04F844
FX_BREQ: .long 0x0C04F868
FX_GRACE: .long 0x0C04F86C
FX_KIND: .long 0x0C04F88C
FX_EFIRST: .long 0x0C04F894
FX_FADE: .long 0x0C04F878
FX_SWIN: .long 0x0C04F87C
FX_CHAIN: .long 0x0C53F4A4
FX_RAND: .long 0x0C06B450
FX_RMASK: .long 0x0000FFFF
FX_VMIN: .long 0x00020000
FX_HOFF: .long 0x00008000
FX_HMASK: .long 0x00007FFF
FX_LARD: .long 0x0000020E
FX_O214L: .long 0x00000214
FX_LAST: .long 0x0C04F83C
FX_PST: .long 0x0C04F840
FX_P1: .long 0x0C510B28
FX_FEV: .long 0x0C04F838
FX_CNT: .long 0x0C04F834
FX_MAX: .long 10000
FX_EDGE: .long 0x0C481F3C
FX_MECH: .long 0x00002000
FX_IPOOL: .long 0x0C52B648
FX_HALFW: .long 0x00280000
FX_CD: .long 0x0C04FA00
FX_INB: .long 0x0C04FB90
FX_IINIT: .long 0x0C080B40
FX_ALLOC: .long 0x0C07F6A0
FX_NEWIX: .long 0x0C4C24EC
FX_IVEL: .long 0x0C081330
  .align 4

; fxwin: the Fever start window (bullets -> pushed-up 10000 medals) and end window (bullets fade out)
fxwin:
  sts.l pr,@-r15
; ---- Fever start window: first step every enemy bullet becomes a 10000 medal bursting out, then for
; 4 seconds any new bullet is removed as soon as it appears (r10 = 1 on the first step); medals float ----
  mov.l W_SWIN,r1
  mov.l @r1,r0
  tst r0,r0
  bt fx_nosw
  add #-1,r0
  mov.l r0,@r1
  mov #0,r10
  cmp/eq #120,r0
  movt r10
; build 76: the medals made from bullets here burst out at half speed (flag read by scatterw)
  mov.l W_HALF,r1
  mov #1,r0
  mov.l r0,@r1
  bsr b2med
  nop
  bsr p2pass
  nop
  mov.l W_HALF,r1
  mov #0,r0
  mov.l r0,@r1
  bsr floatcap
  nop
fx_nosw:
; ---- Fever end window (4 seconds): on the first step every enemy bullet becomes a medal (100 after a hit or
; the bomb, 10000 when the counter ran out), later bullets are removed as soon as they appear. After the
; counter ran out the medals float ----
  mov.l W_FADE,r1
  mov.l @r1,r0
  tst r0,r0
  bt fw_out
  add #-1,r0
  mov.l r0,@r1
  mov.l W_EFIRST,r1
  mov.l @r1,r10
  mov #0,r0
  mov.l r0,@r1
  mov.l W_KIND,r1
  mov.l @r1,r0
  cmp/eq #2,r0
  movt r2
  mov #1,r0
  sub r2,r0
  mov.l W_SMALL,r1
  mov.l r0,@r1
  bsr b2med
  nop
  bsr p2pass
  nop
  mov.l W_SMALL,r1
  mov #0,r0
  mov.l r0,@r1
  mov.l W_KIND,r1
  mov.l @r1,r0
  cmp/eq #2,r0
  bf fw_out
  bsr floatcap
  nop
fw_out:
  lds.l @r15+,pr
  rts
  nop

; b2med: every live bullet in the main list is removed; with r10 = 1 a medal comes out where it was
b2med:
  sts.l pr,@-r15
  mov.l W_BPOOL,r8
  mov.w W_NSLOT,r9
b2_l:
  mov.l @r8,r0
  tst r0,r0
  bt b2_n
  mov #0,r0
  mov.l r0,@r8
  tst r10,r10
  bt b2_n
  mov.l @(32,r8),r4
  mov.l @(36,r8),r5
  bsr spawn10k
  nop
b2_n:
  dt r9
  bf/s b2_l
  add #92,r8
  lds.l @r15+,pr
  rts
  nop

; floatcap: medals fall at most 0.5 px per frame (slow-motion windows)
floatcap:
  mov.l W_IPOOL,r8
  mov.w W_NIT,r9
  mov.l W_FALL,r2
fw_fl:
  mov.l @r8,r0
  tst r0,r0
  bt fw_fn
  mov.l @(4,r8),r0
  cmp/eq #5,r0
  bf fw_fn
  mov.l @(52,r8),r0
  cmp/gt r0,r2
  bf fw_fn
  mov.l r2,@(52,r8)
fw_fn:
  dt r9
  bf/s fw_fl
  add #120,r8
  rts
  nop
  .align 4
W_SWIN: .long 0x0C04F87C
W_HALF: .long 0x0C04F9F8
W_BPOOL: .long 0x0C4C371C
W_FADE: .long 0x0C04F878
W_EFIRST: .long 0x0C04F894
W_KIND: .long 0x0C04F88C
W_SMALL: .long 0x0C04F890
W_NSLOT: .word 1536
W_NIT: .word 200
  .align 4
W_IPOOL: .long 0x0C52B648
W_FALL: .long 0xFFFF8000

; spawn10k: r4/r5 = position (same axes as item +44/+48). New 10000 medal if there is room.
spawn10k:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l r5,@-r15
  mov.l S1_ALLOC,r0
  jsr @r0
  mov #1,r4
  mov.l @r15+,r5
  mov.l @r15+,r4
  tst r0,r0
  bt s10_out
  mov.l S1_NEWIX,r0
  mov.l @r0,r6
  mov.l r6,@-r15
  mov #120,r0
  mulu.w r0,r6
  sts macl,r7
  mov.l S1_IPOOL,r0
  add r0,r7
  mov.l S1_IFLAG,r0
  mov.l r0,@r7
  mov #5,r0
  mov.l r0,@(4,r7)
  mov.l S1_SMALL,r0
  mov.l @r0,r0
  tst r0,r0
  mov #18,r0
  bt s10_lv
  mov #0,r0
s10_lv:
  mov.l r0,@(8,r7)
  mov #0,r0
  mov.l r0,@(12,r7)
  mov.l r4,@(44,r7)
  mov.l r5,@(48,r7)
  mov.l r0,@(52,r7)
  mov.l r0,@(56,r7)
  mov.l r7,@-r15
  mov.l S1_IINIT,r0
  jsr @r0
  mov r7,r4
  mov.l @r15+,r7
  mov.l @r15+,r4
  mov.l r7,@-r15
  mov.l S1_IVEL,r0
  jsr @r0
  nop
; pushed up toward the top of the screen, random side, then it falls like any medal
  mov.l S1_RAND,r0
  jsr @r0
  nop
  mov #1,r5
  and r0,r5
  bsr scatterw
  mov.l @r15+,r4
s10_out:
  lds.l @r15+,pr
  rts
  nop
  .align 4
S1_ALLOC: .long 0x0C07F6A0
S1_IFLAG: .long 0xC0800004
S1_IINIT: .long 0x0C080B40
S1_IPOOL: .long 0x0C52B648
S1_IVEL: .long 0x0C081330
S1_NEWIX: .long 0x0C4C24EC
S1_RAND: .long 0x0C06B450
S1_SMALL: .long 0x0C04F890
  .align 4

; p2pass: the game's second enemy bullet list (0C4EC6F8, 144 bytes each: the green/blue capsule chains).
; Every live record (flag set, handler in 0C0D0000-0C0DFFFF) is removed; with r10 = 1 a 10000 medal
; comes out where it was (+48 vertical, +52 horizontal).
p2pass:
  sts.l pr,@-r15
  mov.l P2_BASE,r8
  mov.w P2_N,r9
p2l:
  mov.l @r8,r0
  tst r0,r0
  bt p2n
  mov.l @(4,r8),r0
  mov.l P2_HLO,r1
  cmp/hs r1,r0
  bf p2n
  mov.l P2_HHI,r1
  cmp/hs r1,r0
  bt p2n
  mov #0,r0
  mov.l r0,@r8
  tst r10,r10
  bt p2n
  mov.l @(48,r8),r4
  mov.l @(52,r8),r5
  bsr spawn10k
  nop
p2n:
  mov.w P2_S,r0
  add r0,r8
  dt r9
  bf p2l
  lds.l @r15+,pr
  rts
  nop
  .align 4
P2_BASE: .long 0x0C4EC6F8
P2_HLO: .long 0x0C0D0000
P2_HHI: .long 0x0C0E0000
P2_N: .word 256
P2_S: .word 144
  .align 4

; scatterw: scatter with a wide sideways push (2-4 px/frame), for the medals that come out of bullets at Fever start
scatterw:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l SW_RAND,r0
  jsr @r0
  nop
  mov.l @r15,r4
  mov.l SW_RMASK,r1
  and r1,r0
  mov.l SW_VMIN,r1
  add r1,r0
; build 76: half speed for the medals from bullets at Fever start
  mov.l SW_HALF,r1
  mov.l @r1,r1
  tst r1,r1
  bt scw_v
  shlr r0
scw_v:
  mov.l r0,@(52,r4)
  mov.l SW_RAND,r0
  jsr @r0
  nop
  mov.l @r15+,r4
  mov.l SW_HMASK,r1
  and r1,r0
  mov.l SW_HOFF,r1
  add r1,r0
  mov.l SW_HALF,r1
  mov.l @r1,r1
  tst r1,r1
  bt scw_h
  shlr r0
scw_h:
  tst r5,r5
  bt scw_r
  neg r0,r0
scw_r:
  mov.l r0,@(56,r4)
  lds.l @r15+,pr
  rts
  nop
  .align 4
SW_RAND: .long 0x0C06B450
SW_RMASK: .long 0x0000FFFF
SW_VMIN: .long 0x00020000
SW_HOFF: .long 0x00020000
SW_HMASK: .long 0x0001FFFF
SW_HALF: .long 0x0C04F9F8

; ---------- timer: find timed boss/midboss, draw seconds remaining ----------
timer:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov.l LT_STATE,r10
  mov #0,r0
  mov.l r0,@(32,r10)
  mov.l LT_ENEMY,r9
  mov #96,r11
  add r11,r11
sloop:
  mov.l @r9,r0
  tst r0,r0
  bt snext
  mov.l @(4,r9),r1
  mov.l LT_TABLE,r8
tloop:
  mov.l @r8,r2
  tst r2,r2
  bt snext
  cmp/eq r1,r2
  bt found
  add #72,r8
  bra tloop
  nop
snext:
  mov #100,r0
  add r0,r0
  add r0,r9
  dt r11
  bf sloop
; nothing timed on screen: clear our cells once
clear:
  mov.l LT_STATE,r10
  mov.l @(32,r10),r0
  tst r0,r0
  bf keep16
  mov.l r0,@(16,r10)
keep16:
  mov #0,r0
  mov.l r0,@(28,r10)
  mov.l @(12,r10),r0
  tst r0,r0
  bf clr_do
  bra tdone
  nop
clr_do:
  mov #0,r0
  mov.l r0,@(12,r10)
; fight over: forget the shown part and all remembered part health
  mov.l LT_HPCUR,r1
  mov.l r0,@r1
  mov.l LT_HPHOLD,r1
  mov.l r0,@r1
  mov.l LT_HPST,r1
  mov #96,r2
  add r2,r2
clr_hp:
  mov.l r0,@r1
  add #4,r1
  dt r2
  bf clr_hp
  mov #32,r1
  mov r1,r2
  mov r1,r3
  mov r1,r4
  mov r1,r5
  mov.l LT_CELL0,r6
  mov.l LT_DIRTY0,r7
  bsr draw
  nop
  mov #32,r1
  mov r1,r2
  mov r1,r3
  mov r1,r4
  mov r1,r5
  mov.l LT_CELLB,r6
  mov.l LT_DIRTY1,r7
  bsr draw
  nop
  mov #32,r1
  mov r1,r2
  mov r1,r3
  mov r1,r4
  mov r1,r5
  mov.l LT_CELLB2,r6
  mov.l LT_DIRTY1,r7
  bsr draw
  nop
  bra tdone
  nop
found:
  mov.l LT_STATE,r10
  mov.l @(16,r10),r0
  cmp/eq r8,r0
  bf f_go
  mov #1,r0
  mov.l r0,@(32,r10)
f_go:
  mov.w @(8,r8),r0
  cmp/eq #2,r0
  bf f_own
; a Pink Sweets boss: its private record, for as long as the main part lives
  mov #96,r1
  add r1,r1
  sub r11,r1
  mov #102,r0
  add r0,r0
  mulu.w r0,r1
  sts macl,r1
  mov.l LT_SHAD,r0
  add r0,r1
  mov #68,r0
  mov.w @(r0,r1),r0
  cmp/pl r0
  bf nomatch
; the players' shield is only there while this fight is on
  mov.l LT_SHON,r2
  mov #3,r0
  mov.l r0,@r2
  mov.w @(4,r8),r0
  extu.w r0,r0
  cmp/eq #88,r0
  mov.l @(r0,r1),r6
  bf f_long
  shlr16 r6
f_long:
  mov.w @(6,r8),r0
  mov.b @(r0,r1),r3
  mov.b @(15,r9),r0
  bra f_rules
  mov r0,r2
f_own:
  mov.w @(4,r8),r0
  extu.w r0,r0
  mov.l @(r0,r9),r6
  mov.b @(15,r9),r0
  mov r0,r2
  mov.w @(6,r8),r0
  mov.b @(r0,r9),r3
f_rules:
  mov r8,r1
  add #12,r1
rloop:
  mov.w @(2,r1),r0
  extu.w r0,r5
  tst r5,r5
  bt nomatch
  mov.b @r1,r0
  cmp/eq #-1,r0
  bt s0ok
  cmp/eq r2,r0
  bt s0ok
  cmp/eq #-2,r0
  bf rnext
  mov #2,r0
  cmp/hs r2,r0
  bf rnext
s0ok:
  mov.b @(1,r1),r0
  cmp/eq #-1,r0
  bt rmatch
  cmp/eq r3,r0
  bt rmatch
rnext:
  add #12,r1
  bra rloop
  nop
nomatch:
  bra snext
  nop
rmatch:
  mov.l LT_STATE,r10
  mov.l r1,@(24,r10)
  mov.w @(8,r8),r0
  cmp/eq #1,r0
  bf mode0
  mov.l LT_STATE,r10
  mov.l LT_FCOUNT,r0
  mov.l @r0,r7
  mov.l @(16,r10),r0
  cmp/eq r8,r0
  bt m1have
  mov.l r8,@(16,r10)
  mov.l r7,@(20,r10)
m1have:
  mov.l @(20,r10),r0
  mov r7,r6
  sub r0,r6
mode0:
  mov r5,r1
  sub r6,r1
  cmp/pz r1
  bt rpos
  mov.w @(8,r8),r0
  tst r0,r0
  bt nomatch
  mov #0,r1
rpos:
  mov.l LT_DIV6,r0
  mulu.w r0,r1
  sts macl,r1
  shlr16 r1
  shlr2 r1
  mov r1,r4
  bsr div10
  nop
  mov r0,r7
  bsr div10
  nop
  mov r0,r6
  bsr div10
  nop
  mov r0,r2
  mov r4,r3
  mov #48,r0
  tst r3,r3
  bt h_sp
  add r0,r3
  bra h_ok
  nop
h_sp:
  mov #32,r3
h_ok:
  mov #32,r1
  cmp/eq r1,r3
  bf t_dig
  tst r2,r2
  bt t_sp
t_dig:
  add r0,r2
  bra t_ok
  nop
t_sp:
  mov #32,r2
t_ok:
  add r0,r6
  add r0,r7
  mov r3,r1
  mov r6,r3
  mov #46,r4
  mov r7,r5
  mov.l LT_CELL0,r6
  mov.l LT_DIRTY0,r7
  bsr draw
  nop
; ---- health bar: one bar for the boss part being hit
; every slot of this enemy keeps its starting health (HPST, word per slot) and last health (HPST+384);
; a slot whose health dropped this frame becomes the shown part (HPCUR); otherwise the first main-body
; part of the list is shown (HPDEF). HPCUR/HPDEF hold the slot's HPST address.
  mov.l LT_STATE,r10
  mov.l @(24,r10),r7
  add #4,r7
  mov.l @r8,r2
  mov #0,r1
  mov.l LT_HPDEF,r6
  mov.l r1,@r6
  mov.l LT_HPHOLD,r6
  mov.l @r6,r0
  tst r0,r0
  bt hhz
  add #-1,r0
  mov.l r0,@r6
hhz:
  mov.l LT_ENEMY,r4
  mov.l LT_HPST,r11
  mov #96,r5
  add r5,r5
hloop:
  mov.l @r4,r0
  tst r0,r0
  bt hclr
  mov.l @(4,r4),r0
  cmp/eq r2,r0
  bf hclr
  mov #68,r0
  mov.w @(r0,r4),r3
  cmp/pz r3
  bt hpos
  mov #0,r3
hpos:
  mov.w @r11,r0
  extu.w r0,r0
  cmp/hi r0,r3
  bf hst_ok
  mov.w r3,@r11
hst_ok:
  mov #96,r0
  shll2 r0
  mov.w @(r0,r11),r6
  extu.w r6,r6
  mov.w r3,@(r0,r11)
  cmp/hi r3,r6
  bf hnohit
; hit: stay on the shown part while it keeps being hit (HPHOLD steps), switch when it rests or is gone
  mov.l LT_HPCUR,r6
  mov.l @r6,r0
  cmp/eq r11,r0
  bt hhold
  mov.l LT_HPHOLD,r0
  mov.l @r0,r0
  tst r0,r0
  bf hnohit
  mov.l r11,@r6
hhold:
  mov.l LT_HPHOLD,r6
  mov #30,r0
  tst r3,r3
  bf hhold2
  mov #0,r0
hhold2:
  mov.l r0,@r6
hnohit:
  mov.b @(15,r4),r0
  mov r0,r6
  mov r7,r9
hcmp:
  mov.b @r9+,r0
  cmp/eq #-1,r0
  bt hnext
  cmp/eq r6,r0
  bf hcmp
  mov.w @(10,r8),r0
  extu.w r0,r0
  tst r0,r0
  bt hok
  mov.l @r4,r6
  tst r0,r6
  bt hnext
hok:
  add #1,r1
  mov.l LT_HPDEF,r6
  mov.l @r6,r0
  tst r0,r0
  bf hnext
  bra hnext
  mov.l r11,@r6
hclr:
; not this enemy: forget the slot
  mov #0,r6
  mov.w r6,@r11
  mov #96,r0
  shll2 r0
  mov.w r6,@(r0,r11)
  mov.l LT_HPCUR,r6
  mov.l @r6,r0
  cmp/eq r11,r0
  bf hnext
  mov #0,r0
  mov.l r0,@r6
  mov.l LT_HPHOLD,r6
  mov.l r0,@r6
hnext:
  add #2,r11
  mov #100,r0
  add r0,r0
  add r0,r4
  dt r5
  bf hloop
  tst r1,r1
  bf hp_have
  mov.l @(24,r10),r0
  mov.l @(28,r10),r2
  cmp/eq r0,r2
  bt hp_bar
; no boss part: blank the 8 bar cells
  mov #0,r4
  bra hp_draw
  mov #0,r5
hp_have:
  mov.l @(24,r10),r0
  mov.l r0,@(28,r10)
hp_bar:
; r9 = shown part (hit part, else main body); r3 health, r2 starting health, r4 = 64 * health / start
  mov.l LT_HPCUR,r6
  mov.l @r6,r9
  tst r9,r9
  bf hp_sel
  mov.l LT_HPDEF,r6
  mov.l @r6,r9
hp_sel:
  mov #0,r3
  mov #0,r2
  mov #0,r4
  tst r9,r9
  bt hp_col
  mov.w @r9,r2
  extu.w r2,r2
  mov #96,r0
  shll2 r0
  mov.w @(r0,r9),r3
  extu.w r3,r3
  tst r2,r2
  bt hp_col
  mov r3,r1
  shll2 r1
  shll2 r1
  shll2 r1
  mov #64,r5
hp_div:
  cmp/hs r2,r1
  bf hp_div_e
  sub r2,r1
  add #1,r4
  dt r5
  bf hp_div
hp_div_e:
  tst r4,r4
  bf hp_col
  tst r3,r3
  bt hp_col
  mov #1,r4
hp_col:
; boss parts other than the main body: always cyan
  mov.l LT_HPDEF,r6
  mov.l @r6,r0
  cmp/eq r0,r9
  bt hp_main
  tst r9,r9
  bt hp_main
  mov.l LT_HCYN,r5
  bra hp_draw
  nop
hp_main:
; red at 15 or less, yellow at half or less, green when full, blue in between
  mov.l LT_HRED,r5
  mov #15,r0
  cmp/hi r0,r3
  bf hp_draw
  mov.l LT_HYEL,r5
  mov r3,r0
  add r0,r0
  cmp/hi r2,r0
  bf hp_draw
  mov.l LT_HGRN,r5
  cmp/hs r2,r3
  bt hp_draw
  mov.l LT_HBLU,r5
hp_draw:
  mov.l LT_CELLB,r6
  mov #8,r7
hp_cell:
  mov #32,r0
  cmp/pl r4
  bf hp_put
  mov #8,r1
  cmp/ge r1,r4
  bt/s hp_put
  mov #23,r0
  mov r4,r0
  add #15,r0
hp_put:
  or r5,r0
  mov.l r0,@r6
  add #4,r6
  add #-8,r4
  dt r7
  bf hp_cell
  mov.l LT_DIRTY1,r7
  mov #1,r0
  mov.l r0,@r7
  mov.l LT_STATE,r10
  mov #1,r0
  mov.l r0,@(12,r10)
tdone:
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  nop

; r4 -> r4 = r4/10, r0 = r4%10   (clobbers r1, r2)
div10:
  mov.l LT_DIV10,r1
  mov r4,r2
  mulu.w r1,r2
  sts macl,r1
  shlr16 r1
  shlr2 r1
  shlr r1
  mov r1,r0
  shll2 r0
  add r1,r0
  add r0,r0
  mov r4,r2
  sub r0,r2
  mov r1,r4
  rts
  mov r2,r0

; draw chars r1..r5 into 5 consecutive text cells at r6, then set the column redraw flag at r7
draw:
  mov.l LT_COLOR,r0
  or r0,r1
  mov.l r1,@r6
  or r0,r2
  mov.l r2,@(4,r6)
  or r0,r3
  mov.l r3,@(8,r6)
  or r0,r4
  mov.l r4,@(12,r6)
  or r0,r5
  mov.l r5,@(16,r6)
  mov #1,r0
  rts
  mov.l r0,@r7

  .align 4
LT_ENEMY: .long 0x0C4B7C9C
LT_TABLE: .long enemy_table
LT_STATE: .long 0x0C04F800
LT_DIV6: .long 0x0000AAAB
LT_DIV10: .long 0x0000CCCD
LT_CELL0: .long 0x0C484BD8   ; timer: column 37 (under the hi-score), rows 12-16
LT_DIRTY0: .long 0x0C4EADC0
LT_CELLB2: .long 0x0C484B68  ; health bar rows 14-18 (clearing)
LT_CELLB: .long 0x0C484B5C   ; health bar: column 36, rows 11-18 (centred under the timer)
LT_HPCUR: .long 0x0C04F898   ; patch RAM: shown boss part (its HPST address), 0 = main body
LT_HPDEF: .long 0x0C04F89C   ; patch RAM: main-body part this frame
LT_HPHOLD: .long 0x0C04F8A0  ; patch RAM: steps left before the bar may switch to another part
LT_HPST: .long 0x0C04FD00    ; patch RAM: starting health per enemy slot (word x 192), last health at +384
LT_HGRN: .long 0x20802000
LT_HBLU: .long 0x20408000
LT_HYEL: .long 0x80800000
LT_HRED: .long 0x80201000
LT_HCYN: .long 0x20708000
LT_DIRTY1: .long 0x0C4EADB8
LT_COLOR: .long 0x80808000
LT_SHAD: .long SHADOWREC
LT_SHON: .long sh_g
LT_FCOUNT: .long 0x0C4857C4   ; gameplay update-step counter (stops while paused); was 0C516FD0
; ---- script command FF15 (opening of a regular boss: villain's card and dialogue). The game holds the card back while medals are on
; the screen (lard makes lots of them), and stage 1's boss, already there, then rose without waiting. In the MATSURI modes a card
; held back counts as an opening under way, so the boss stays parked until the opening is over ----
cardhold:
  sts.l pr,@-r15
  mov.l CHO,r0
  jsr @r0
  nop
  tst r0,r0
  bf ch9
  mov.l CHF,r1
  mov.l @r1,r1
  tst r1,r1
  bt ch9
  mov.l CHW,r1
  mov #1,r2
  mov.b r2,@r1
ch9:
  lds.l @r15+,pr
  rts
  nop
  .align 4
CHO: .long 0x0C076CC0
CHF: .long MATSFLAG
CHW: .long 0x0C4EAC94
; ---- the explosion maker 0C0D7FC0. While the final COMPLETE board is up, the last boss's remains are cleared away in the dark
; with one more explosion, right over the voice: none there, as only the chime and the voice belong to the board ----
boardhush:
  mov.l BHB,r1
  mov.l @r1,r0
  tst r0,r0
  bt bh1
  mov.l BHS,r2
  mov.l @r2,r0
  cmp/eq #10,r0
  bt bh2
  mov #0,r0
  mov.l r0,@r1
bh1:
  mov.l r8,@-r15
  mov #12,r0
  mov.l r9,@-r15
  mov r6,r8
  mov.l r10,@-r15
  mov.l BHO,r1
  jmp @r1
  .word 0x0507            ; mul.l r0,r5
bh2:
  rts
  mov #0,r0
  .align 4
BHB: .long boardup
BHS: .long 0x0C48F598
BHO: .long 0x0C0D7FCC
boardup: .long 0
; the sound of the wreck's explosions (0C0D8090 asks for it on every step): silent while the board is up
; a Pink Sweets boss that arrives asks for the pictures of a weapon (r4 = bullet or laser kind). A laser also needs its muzzle
; flash and its hit; while one of them is missing its shot is dropped (the last boss swept with one laser instead of two)
preload:
  mov #100,r0
  cmp/hs r0,r4
  bf plweap
  mov r4,r0             ; effects: only the missiles (24) have pictures of their own here
  cmp/eq #124,r0
  bf plnone
  mov.l PLM,r0
  jmp @r0
  mov #2,r4
plnone:
  rts
  mov #1,r0
plweap:
  mov.l r4,@-r15
  sts.l pr,@-r15
  mov.l PLB,r0
  jsr @r0
  nop
  mov.l @(4,r15),r0
  add #-7,r0
  mov #7,r1
  cmp/hi r1,r0
  bt plchain
  mov r0,r1
  mova PLF,r0
  mov.b @(r0,r1),r4
  mov.l PLE,r0
  jsr @r0
  nop
  mov.l @(4,r15),r0
  tst #1,r0
  mov #45,r4
  bf plload
  bra plload
  mov #46,r4
plchain:
  add #-8,r0
  mov #3,r1
  cmp/hi r1,r0
  bt plend
  mov.l @(4,r15),r4
  add #24,r4
plload:
  mov.l PLE,r0
  jsr @r0
  nop
plend:
  lds.l @r15+,pr
  rts
  add #4,r15
  .align 4
PLM: .long 0x0C06C040
PLB: .long 0x0C06C0E0
PLE: .long 0x0C06C180
PLF: .long 0x21222523, 0x23242523
boomsnd:
  mov.l BMB,r1
  mov.l @r1,r0
  tst r0,r0
  bt bm1
  mov.l BMS,r2
  mov.l @r2,r0
  cmp/eq #10,r0
  bt bm2
bm1:
  mov.l BMO,r0
  jmp @r0
  nop
bm2:
  rts
  mov #0,r0
  .align 4
BMB: .long boardup
BMS: .long 0x0C48F598
BMO: .long 0x0C088CC0
; ---- script command FF02 (the COMPLETE board of the last ending): in the MATSURI modes it notes that the board is up, for
; boardhush. The chime and the girl's line come from the game; on the real board there is no tune (build 101 and 102 played one) ----
bd_make:
  sts.l pr,@-r15
  mov.l BDO,r0
  jsr @r0
  nop
  tst r0,r0
  bt bd9
  mov.l BDF,r1
  mov.l @r1,r1
  tst r1,r1
  bt bd9
  mov.l BDM,r1
  mov #1,r0
  mov.l r0,@r1
  mov.l r8,@-r15            ; the last explosions (sounds 6D-71) ring on for four seconds, over the chime: stop their channels here
  mov.l r9,@-r15
  mov.l BDC,r8              ; per channel: priority, sound number (kept by the game's sound routine)
  mov #1,r9
bd1:
  add #8,r8
  mov.b @(1,r8),r0
  add #-0x6d,r0
  mov #4,r1
  cmp/hi r1,r0
  bt bd2
  mov.l BDS,r0
  jsr @r0
  mov r9,r4
  mov #0,r0
  mov.b r0,@r8
bd2:
  add #1,r9
  mov #8,r0
  cmp/eq r0,r9
  bf bd1
  mov.l BDQ,r1              ; and forget the ones asked for in the last frame, which would start now
  mov #0,r0
  mov #5,r9
bd3:
  mov.b r0,@r1
  dt r9
  bf/s bd3
  add #6,r1
  mov.l @r15+,r9
  mov.l @r15+,r8
  mov #1,r0
bd9:
  lds.l @r15+,pr
  rts
  nop
  .align 4
BDO: .long 0x0C092930
BDF: .long MATSFLAG
BDM: .long boardup
BDC: .long 0x0C4EAC54
BDQ: .long 0x0C514FB9        ; state of request 6D (0C514D2B + 6 per sound)
BDS: .long 0x0C05FED8        ; stop channel r4
'''

def main():
    global BOSS
    assert GOD and PINK, 'the build needs --god and --pink'
    ps_mem, ps_sheets = pink_sweets.read_pink(PINK)
    blob, BOSS, recipe = boss_port.convert(ps_mem)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boss_recipe.bin'), 'wb') as f:
        f.write(recipe)     # read by update_patchers.py
    for b in BOSS['bosses']:        # the Pink Sweets bosses' own time limits
        ENEMIES.append((b['upd'], b['clock'], 0xB8, 2, b['limits']))
        print('timer', b['name'], hex(b['upd']))
    sites = patch_sites(open(RAM_DUMP, 'rb').read() if RAM_DUMP else None)
    cell_top = 0x0C483A50 + (MENU_COL * 30 + MENU_ROW) * 4
    dirty_bottom = 0x0C4EAC98 + (MENU_COL - 4) * 8
    body = SRC.replace('KNIFESHEET', hex(pink_sweets.TALK_SHEET + 1)).replace('KNIFEFRAMES', ', '.join('1, 0x%x, 0xf8f8, 0x0f0f, 0' % (x << 8 | y) for x, y in pink_sweets.KNIFE_CELLS)).replace('KNSTEP', '7').replace('KNALPHA', '0xC0C0').replace('RINGSHEET', hex(pink_sweets.TALK_SHEET + 2)).replace('RINGFRAMES', ', '.join('1, 0x%x, 0xf8f8, 0x0f0f, 0' % (168 << 8 | 16 * i) for i in range(16)) + ''.join(', 1, 0x%x, 0xf8f8, 0x0f0f, 0' % (184 << 8 | 16 * i) for i in range(8))).replace('BLOBSRC', hex(0x80000000 | pink_sweets.BLOB_ROM)).replace('BLOBDST', hex(BOSS['org'])).replace('BLOBLONGS', str(BOSS['longs'])).replace('BLOBLOAD', hex(BOSS['load'])).replace('BOSSRAMN', str((boss_port.RES - boss_port.SHADOW) // 4)).replace('BOSSRAM', hex(boss_port.SHADOW)).replace('MATSFLAG', hex(boss_port.FLAG)).replace('SHADOWREC', hex(boss_port.SHADOW)).replace('CELL_TOP', hex(cell_top)).replace('DIRTY_BOTTOM', hex(dirty_bottom)).replace('#ARROW', f'#{ARROW}')
    body = (body.replace('TALKING', hex(BOSS['talking'])).replace('TALKROWS', str(len(BOSS['talk'])))
            .replace('TALKSHEETS', ', '.join(hex(pink_sweets.TALK_SHEET + i) for i in range(pink_sweets.TALK_SHEETS)))
            .replace('BALLSHEETS', '%#x, %#x, 0' % (pink_sweets.BALL_SHEET, pink_sweets.BALL_SHEET + 1))
            .replace('SPAWNPLACES', ', '.join('%#x' % BOSS['spawns'][i] for i in (0, 1, 2, 4, 6)))
            .replace('BETWEENPLACES', ', '.join('%#x' % BOSS['spawns'][i] for i in (2, 3, 4, 5)))
            .replace('SHIELDSHEETS', ', '.join(hex(v) for v in (pink_sweets.BALL_SHEET, pink_sweets.BALL_SHEET + 1, *range(pink_sweets.ROSE_SHEET, pink_sweets.ROSE_SHEET + 7), 0)))
            .replace('TALKTABLE', ''.join('  .word ' + ', '.join(hex(v) for v in (r[0], r[1], *(w for a, b, c, d in r[2:] for w in (a << 8 | b, c << 8 | d)))) + chr(10) for r in BOSS['talk'])))
    tint = lambda t: '0x%08x' % (t[0] << 16 | t[1] << 8 | t[2])
    sizes = ''
    for w, h, off in god_glyphs.GLYPH_LAYOUT:
        st = god_glyphs.GLYPH_STRIDE
        sizes += f'  .word {w}, {h}, {st * h}, {st}' + chr(10) + '  .long ' + ', '.join('0x%08x' % (GLYPH_ADDR + off + d * st * h * 2) for d in range(10)) + chr(10)
    st, (w0, h0, _) = god_glyphs.GLYPH_STRIDE, god_glyphs.GLYPH_LAYOUT[0]
    gh = god_glyphs.GLOW_H
    imgtab = ''
    for d in range(10):     # digits: x FN_VX, 16 px apart
        imgtab += f'  .long 0x{GLYPH_ADDR + d * st * h0 * 2:08x}' + chr(10) + f'  .word {FN_VX}, {FN_VBASE + d * 16}, {h0 - 1}, {st * h0}' + chr(10)
    for d in range(10):     # glows: x FN_VX + 24, 22 px apart
        imgtab += f'  .long 0x{GLYPH_ADDR + god_glyphs.GLOW_OFF + d * st * gh * 2:08x}' + chr(10) + f'  .word {FN_VX + 24}, {FN_VBASE + d * 22}, {gh - 1}, {st * gh}' + chr(10)
    assert h0 <= 16 and gh <= 22 and FN_VBASE + 9 * 22 + gh <= 4096 and FN_VX % 8 == 0
    body = (body.replace('TINTOR', tint(FN_TINT_ORANGE)).replace('TINTGD', tint(FN_TINT_GOLD))
            .replace('XCV', str(FN_XC)).replace('YCV', str(FN_YC)).replace('VXV', str(FN_VX)).replace('VBV', str(FN_VBASE))
            .replace('SIZETABLE', sizes).replace('IMGTABLE', imgtab)
            .replace('GXV', str(FN_VX + 24)).replace('GWV', str(god_glyphs.GLOW_W - 1)).replace('GHV', str(god_glyphs.GLOW_H - 1)))
    stub = '''romstub:
; boot entry (0x1C4 points here, in ROM): copy the whole patch into RAM and continue there, so none of it runs
; out of the program ROM during play
  mov.l RS_SRC,r1
  mov.l RS_DST,r2
  mov.l RS_LEN,r3
rs_l:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s rs_l
  add #4,r2
  mov.l RS_GO,r0
  jmp @r0
  nop
  .align 4
RS_SRC: .long ROMADDR
RS_DST: .long RUNBASE
RS_LEN: .long CODELONGS
RS_GO: .long patcher
'''.replace('ROMADDR', hex(ROM_ADDR)).replace('RUNBASE', hex(RUN_BASE))
    body = stub + body
    src = body + table_src() + warn_src() + '  .align 4\nsites:\n' + ''.join(f'  .long 0x{a:08x}, 0x{o:08x}, {t}\n' for a, o, t in sites) + '  .long 0\n'
    code, labels = Asm(RUN_BASE).assemble(src.replace('CODELONGS', '0'))
    longs = (len(code) + 3) // 4
    code, labels = Asm(RUN_BASE).assemble(src.replace('CODELONGS', str(longs)))
    assert RUN_BASE + longs * 4 <= RUN_LIMIT, 'patch too big for its RAM area'
    assert labels['romstub'] == RUN_BASE

    z = zipfile.ZipFile(ORIG_ZIP)
    u4 = bytearray(z.read('u4'))
    be = bytearray(len(u4)); be[0::2] = u4[1::2]; be[1::2] = u4[0::2]
    assert all(b == 0xFF for b in be[ROM_OFF:ROM_OFF + len(code)]), 'target area not blank'
    assert struct.unpack('>I', be[0x1C4:0x1C8])[0] == MAIN
    be[ROM_OFF:ROM_OFF + len(code)] = code
    be[0x1C4:0x1C8] = struct.pack('>I', ROM_ADDR)   # romstub, run from ROM once at boot
    assert ROM_OFF + len(code) <= GLYPH_OFF, 'patch code runs into the glyph area'
    assert all(b == 0xFF for b in be[GLYPH_OFF:GLYPH_OFF + god_glyphs.GLYPH_BYTES]), 'glyph area not blank'
    if GOD:
        be[GLYPH_OFF:GLYPH_OFF + god_glyphs.GLYPH_BYTES] = god_glyphs.build_glyphs(GOD)
    at = pink_sweets.BLOB_ROM
    assert at + len(blob) <= ROM_OFF and all(b == 0xFF for b in be[at:at + len(blob)]), 'boss code area not blank'
    be[at:at + len(blob)] = blob
    u2 = pink_sweets.patch_u2(z.read('u2'), ps_sheets)
    u23, u24 = pink_sweets.patch_sound(z.read('u23'), z.read('u24'), pink_sweets.read_voices(PINK))
    new = {'u4': None, 'u2': u2, 'u23': u23, 'u24': u24}
    sw = bytearray(len(be)); sw[0::2] = be[1::2]; sw[1::2] = be[0::2]
    with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as o:
        for n in z.namelist():
            o.writestr(n, bytes(sw) if n == 'u4' else new.get(n) or z.read(n))
    print('code bytes', len(code), 'patcher at', hex(labels['patcher']), 'wrapper', hex(labels['wrapper']),
          'timer', hex(labels['timer']), 'window', hex(labels['tk_state']), 'shield', hex(labels['sh_g']), 'u4 crc', hex(zlib.crc32(bytes(sw))), 'u2 crc', hex(zlib.crc32(u2)), 'boss code', len(blob), 'recipe', len(recipe))
    return labels

if __name__ == '__main__':
    main()

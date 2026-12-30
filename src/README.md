# Source

Everything needed to rebuild the patch from your own `mmpork.zip`. No ROM or RAM data is included.

| File | What it is |
|---|---|
| `build.py` | The whole patch: SH-3 assembly for the new routines, the list of RAM patch sites, the warning and title text. Builds a patched `mmpork.zip`; `--god` adds the FEVER counter digits from a 360 GOD package, and `--pink` the Pink Sweets bosses from a Pink Sweets romset. |
| `boss_port.py` | Turns the Pink Sweets bosses into code for this game: moves its routines and tables, and adds the adapters to this game's engine. Used by `build.py`, which writes the result as `boss_recipe.bin` (which ranges to copy from the user's Pink Sweets and which bytes to change). |
| `pink_sweets.py` | Reads `pinkswts.zip`: unpacks its program, builds its sprite tables by running its own start-up routines in a small SH-3 interpreter, follows the recipe, cuts and packs the pictures and adds them to u2, and puts the bosses' voices into u23. Standard library only; `update_patchers.py` copies it into `../patch.py`, and `../index.html` has the same code in JavaScript. |
| `god_glyphs.py` | Reads the 360 GOD package (`.zip` or `.7z`), decodes graphic 1610 of `MPD100.bin` (the same compression as the arcade NAND graphics) shrinks the 10 digits and builds a gold glow for each. Standard library only; `update_patchers.py` copies it into `../patch.py`, and `../index.html` has the same code in JavaScript. |
| `shasm.py` | Small SH-3 assembler used by `build.py` (only the instructions the patch needs). |
| `update_patchers.py` | Copies a new build's code bytes (never the digits or the bosses), the boss recipe and the CRCs into `../index.html`, `../patch.py` and the matsuri_u4, u2 and u23 CRCs in `../mister/Muchi Muchi Pork! Secret Matsuri.mra`. The build number is the one in `../index.html` plus 1. |
| `mame_tests/` | MAME Lua scripts used for testing (autoplay, lard/pickup trace, title menu, warning screen, three loops, pause). |

## Rebuild

```
python3 build.py mmpork.zip mmpork_patched.zip --god 435A07DE.zip --pink pinkswts.zip
python3 update_patchers.py mmpork.zip mmpork_patched.zip
```

`mmpork.zip` must hold the original `u4` (CRC `d06cfa42`). Build 111 gives `u4` CRC `46e49547`; the patchers save it as `matsuri_u4`. u2 gets 205 more sheets (CRC `76279654`) and u23 35 voices (CRC `2474a2f0`).

The FEVER counter digits sit at u4 0x1F3800, right after the 14 KB code area (16,320 bytes: the 10 digits and a glow image per digit, all in 24 px wide rows, as the blitter upload width must be a multiple of 8). The game draws them by appending, just before each frame's blitter list is closed (literal 0C062748), draws of the digits' glows (additive) and then of the digits (tinted). The 10 digits and 10 glows are kept in an unused corner of VRAM (digits at x 7000, glows at x 7024, from y 3856); all are uploaded when the counter appears, then one per frame in turn.

## Pink Sweets bosses (MATSURI and MATSURI ARRANGE)

`boss_port.py` makes one block per boss, plus a small resident part. They sit together at u4 0x100000. At start-up the resident part is copied to RAM; it copies a boss from the ROM, and puts it into the enemy and picture tables, when the stage script reaches the wait for that stage's regular boss. MATSURI and MATSURI ARRANGE then go on in their own ending for that stage, with the Pink Sweets boss after the regular one.

The shield (`shtick`, `shdraw` in `build.py`) is new code based on Pink Sweets' rules: 20 steps of waiting, 127 steps of growth (also while firing), and a rose of 124 steps set off by the lard button. The game runs at half speed while a rose is out (`vwait`). Every bullet it erases gives 10 points (`sh_erase`). Its nine picture sheets are loaded after the boss arrives, once 24 places are free in the picture memory, and given back when the boss is destroyed.

The bosses run Pink Sweets' own routines on private records, copied to this game's enemy records every frame. Everything lives in the only RAM the game leaves alone, 0C7D6000 to 0C7FB000 (see the notes in `boss_port.py`). The new sheets start at 0x64C, in u2 from block 499. The 35 voices take the numbers of sounds the game doesn't use. Their room in u23 comes from those sounds and from the waits at the end of twelve music timing lists; the sounds that stay are packed together without being changed (see `patch_sound`).

MAME keeps u2 in `nvram/mmpork/nand`: use a new `-nvram_directory` whenever u2 changes.

## Run a MAME test

From a folder with a `roms/` directory holding the patched set (run from the repo root so `src/mame_tests/common.lua` resolves):

```
mame mmpork -rompath roms -video none -sound none -nothrottle -autoboot_script src/mame_tests/arr.lua
```

`v16.lua` reads the environment variable `V101=1` to pick V1.01+ instead of Arcade.

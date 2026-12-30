## Muchi Muchi Pork! Secret Matsuri
  
A patch for `Muchi Muchi Pork! (Japan, 2007/ 4/17 MASTER VER.)`<br>
This repository holds only source, tools and notes. **No ROM data is included**; you patch your own legally owned dump.


## About this project
I made this rom because I always knew nobody else would. I always wanted to play Matsuri on an emulator and wanted to bring more Pink Sweets elements into it<br>
While Claude was used I put effort in making sure there are balanced gameplay.<br>
I did all the testing and planning, if AI triggers you then you'll be triggered for a long time because there are more to come.

   
## Patch Notes
- **Boss and midboss timer.** Shows the seconds left in every boss and midboss fight, on the line under the hi-score. It stops while the game is paused. The game's mode name is no longer shown there in any mode.
- **Boss health bar.** A bar centred under the timer showing the health of the boss or midboss part you are hitting. Each part has its own full bar; the bar stays on a part while you keep hitting it and switches to another part after half a second without hits on it, or when the part is destroyed. Before you hit anything it shows the main body. On the main body it is green when full, blue while it counts down, yellow at half or less, red with 15 health or less left; on any other boss part it is always cyan.
- **Title menu.** After a coin is inserted, or straight away on free play, the title shows **ARCADE / HARAHARA / V1.01+ / MATSURI / MATSURI ARRANGE**.
  - Move the arrow with the joystick and press Start. The selected mode is gold, the others are white.
  - The arrow starts on ARCADE every time.
  - Harahara is unlocked, so the code isn't needed. Manpuku is no longer on the menu.
- **MATSURI mode.** V1.01+ rules, with the extra Pink Sweets bosses of the Xbox 360 Matsuri version. One or two of them arrive after each stage's regular boss, with their Pink Sweets attacks, voices and dialogue windows, and the health they have in Matsuri.
  - **Shield.** The Pink Sweets shield can be used against the Pink Sweets bosses, also in MATSURI ARRANGE: a ball that blocks bullets charges up in front of you, shown on a meter above the bombs. When it is full, the lard attack button sets off a rose bomb. Every bullet it cancels gives 10 points.
  - The Pink Sweets bosses have the health bar and timer too, and fly away when the time is up.
- **MATSURI ARRANGE mode.** Starts as a copy of V1.01+ (all of the changes below), with the Pink Sweets bosses of MATSURI in every stage and the FEVER counter shown top right, under the score line, in the big digits of the Xbox 360 version (cut from your own 360 GOD package when you patch): orange while it fills, gold at 10000 and while Fever counts down, always with a gold glow around it.
  - The 2P line, the 2P score and the credits are not shown during play, to make room for the counter. Two players can still play. Fever, juggling and the FEVER counter follow player 1.
  - One loop: after the last boss the ending plays and the game is over.
  - Score extends follow your DIP switch settings.
  - **Medal juggling.** Hitting a medal with the lard shot splits it into two medals one value step higher (100 → 200 → … → 10000), which pop up toward the top of the screen and fall back down, one drifting to each side. Every value change pops, even when there is no room to split. A medal splits once as it enters the beam; it splits again only after leaving the beam and coming back (or when you fire a new lard beam). Up to 64 medals on screen.
  - **FEVER counter.** Every medal collected adds 0.3% of its value (100 adds 0.3, 10000 adds 30), up to 10000. It goes back to 0 when a new game starts (a continue keeps it). While the counter is full, every medal is a 10000 medal and enemies fire revenge bullets when destroyed (as in Manpuku).
  - **Fever mode.** With the counter at 10000, pressing bomb starts Fever instead of a bomb (getting hit with the counter at 10000 also starts Fever instead of losing a life): the lard meter is filled, every enemy bullet turns into a 10000 medal that bursts up and out across the screen at half speed, floats down slowly for 4 seconds and then falls normally, enemies can't shoot for 4 seconds, enemies keep firing revenge bullets when destroyed, the counter counts down 10 per frame and every medal is a 10000 medal. Fever runs at full speed, with no slow motion. Fever ends when you are hit (you don't lose a life, and you get a moment of safety), when the counter reaches 0, or when you press bomb again (no bomb goes off, and it works even with no bombs in stock). When Fever ends every enemy bullet turns into a medal that bursts out across the screen: a 100 medal if you were hit or pressed bomb, a 10000 medal if the counter ran out (the medals float). Enemies can't shoot for 4 seconds, the counter goes to 0, and the medal chain starts over at 100.
  - **Extra bomb on respawn.** After losing a life you come back with one more bomb than you had when you were hit (up to 4), and never fewer than the game normally gives.
- **V1.01+ mode.** Arcade with these changes: 
  - Pigs fill the lard meter twice as fast, and the lard shot lasts twice as long.
  - Two loops, the second following the first whether or not you died or bombed; after loop 2 the ending plays.
  - Score extends follow your settings in every loop.
  - Scores go to the Arcade high-score table.
  - The lard shot only fires while B is held. Letting go ends it straight away, with an empty or a full meter, and whatever is left in the lard meter is kept.
  - Power-up and bomb pickups count twice.
  - Small enemies no longer drop the extra medal every 40th kill; that drop is a power-up like the other drops.
- **Title screen.** `SALE BY AMI` is replaced with `NOT FOR SALE`.
## Patching the game
You need your own **mmpork.zip** (MAME set, 2007/ 4/17 MASTER VER.) with the original u4 (CRC `d06cfa42`), u2, u23 and u24, and your own **Muchi Muchi Pork! Xbox 360 Games-on-Demand package** as a `.zip` or `.7z` (any file name) holding `D51AAA66751AC42DD8A0` and the `D51AAA66751AC42DD8A0.data` folder: the MATSURI ARRANGE FEVER counter digits are cut from it when you patch. You also need your own **pinkswts.zip** (Pink Sweets, the parent set, with `pinkswts_u4` CRC `5d812c9e`, `pinkswts_u2`, `u23` and `u24`): the Pink Sweets bosses and their voices are cut from it. Nothing of either game is in this repository. Both patchers check the input and give identical files: `matsuri_u4` (CRC `a8438e69`), the complete romset `mmporkmat.zip` (`matsuri_u4`; `matsuri_u2`, u2 with the new pictures, CRC `be1e683d`; `matsuri_u23`, u23 with the voices, CRC `2474a2f0`; `u24` unchanged) and `Muchi Muchi Pork! Secret Matsuri.mra` for MiSTer.

### Web patcher
1. Open the [web patcher](https://iamthechuckster.github.io/Muchi_Muchi_Pork_Iberico_Secreto/).
2. Load your `mmpork.zip`. Everything runs in your browser; nothing is uploaded.
3. Load your `pinkswts.zip` in step 2.
4. Load your 360 GOD package (`.zip` or `.7z`) in step 3. A zip takes a second; a 7z takes about half a minute, as it has to be unpacked up to the digits.
5. Check that the files are shown as OK and that matsuri_u4, matsuri_u2 and matsuri_u23 all match.
6. Download **mmporkmat.zip** (complete romset) and **Muchi Muchi Pork! Secret Matsuri.mra**. For a real board, take `matsuri_u4`, `matsuri_u2` and `matsuri_u23` out of `mmporkmat.zip`.

### Python script
Needs Python 3 only (no extra packages). Download `patch.py` from this repository, then run:
```
python3 patch.py mmpork.zip --god 435A07DE.zip --pink pinkswts.zip --zip --mra
```
- `--god FILE` (required) is your 360 GOD package, `.zip` or `.7z`.
- `--pink FILE` (required) is your Pink Sweets romset.
- `--zip` also writes `mmporkmat.zip` (the input must be the zip). MATSURI and MATSURI ARRANGE need the matsuri_u2 and matsuri_u23 in it.
- `--mra` also writes `Muchi Muchi Pork! Secret Matsuri.mra`.
- `-o FILE` sets where `matsuri_u4` is written.
- A loose u4 can be given instead of the zip: `python3 patch.py u4 --god 435A07DE.zip --pink pinkswts.zip`.

### Using the patched files
- **MAME:** MAME doesn't know the `mmporkmat` set, so keep your original mmpork set safe and use the **mmpork.zip (MAME)** download of the web patcher in its place, or replace u4, u2 and u23 in a copy of your set with the `matsuri_` files, renamed to `u4`, `u2` and `u23`, and run `mame mmpork`. MAME will warn about wrong checksums; that is expected.
  - **Delete MAME's old copy of u2 first.** MAME keeps its own copy in `nvram/mmpork/nand`. With MAME closed, delete that `nand` file (not `eeprom`, which has your settings) whenever u2 changes; MAME makes a new one. Otherwise the game freezes when a Pink Sweets boss arrives.
- **MiSTer (CV1k core):** copy `mmporkmat.zip` to your `games/mame` folder and the `.mra` to `_Arcade`.

## Testing
This patch was tested with MAME 0.289 and [CV1k core for the MiSTer FPGA by Raki](https://www.patreon.com/c/ikamusume/posts)<br>
It may even work on a PCB but do so on your own risk.

## Credits

- [IAmTheChuckster](https://github.com/IAmTheChuckster)  project, testing
- [Claude](https://claude.ai) (Anthropic)  reverse engineering and patcher code
- Tested on the CV1k core for the MiSTer FPGA by [Raki](https://www.patreon.com/c/ikamusume/posts)

## Disclaimer

This repository contains a fan-made patch for research and technical analysis. The repository does not intentionally distribute the original game ROM, executable, or game assets. Users must obtain their own copy of the original game. This project is unofficial and is not affiliated with, endorsed by, or authorized by CAVE. All rights to the original game and its associated intellectual property remain with their respective rights holders. No license to third-party copyrighted material is granted by this repository.

# TI-84 Evo Projects

A collection of games and tools for the **TI-84 Evo** calculator.

## Projects

### PNG2Sprite

> `PNG2Sprite/png_to_sprite.py`

A desktop Python utility that converts PNG images into graphics for TI-84 Python programs. It has two output modes:

- **Sprite data** (default): a `sprites.py` file with palettes and rectangle-encoded sprites to draw with the `ti_draw` API.
- **Calculator images** (`--8xv2`): one `NAME.8xv2` image per PNG, drawn natively with `ti_graphics.drawImage("NAME", x, y)`. This is much faster, since a whole image takes about as long to draw as a single `fill_rect`.

**Requirements:** `Pillow`

```bash
pip install pillow
```

**Usage**

1. Place PNG files in `PNG2Sprite/input/`
2. Run the script from the `PNG2Sprite/` folder:

```bash
python png_to_sprite.py                  # convert every PNG at 100% scale
python png_to_sprite.py 50               # scale every image to 50%
python png_to_sprite.py 100 cloud.png    # convert only the listed files
python png_to_sprite.py --8xv2           # write .8xv2 calculator images
python png_to_sprite.py --8xv2 --opaque  # .8xv2 images with a solid background
python png_to_sprite.py --pad 16         # padded opaque .8xv2 copies: NAMER.png -> NAMERP
python png_to_sprite.py --pad 16 --plain # plain copies too: NAMER.png -> NAMER and NAMERP
python png_to_sprite.py --pad 16 --pad-side left  # choose the side instead of using the name
python png_to_sprite.py --no-trim        # keep empty margins
python png_to_sprite.py --bytes          # pack sprite rectangles as bytes literals
python png_to_sprite.py --max-rects 8    # approximate each sprite with at most 8 rectangles
python png_to_sprite.py --fill           # fill holes to make a solid silhouette
```

3. Output appears in `PNG2Sprite/output/`

**Sprite data output.** `sprites.py` contains a `NAME_palette` list (24-bit RGB integers) and a `NAME_sprites` dictionary for each image, ready to paste into a TI-84 Python script. Each `fill_rect` call costs about 8 ms on the calculator, so fewer colors and `--max-rects` keep moving sprites fast.

**Bytes format** (`BYTES = True`, the default, or `--bytes`). Each color's rectangles are stored as one `bytes` literal, 4 bytes (x, y, w, h) per rectangle, instead of a list of packed integers. `sprites.py` also includes a `draw_sprite(x, y, NAME_palette, NAME_sprites)` helper to draw them. This is about 30% smaller once compiled with Python2Byte and uses far less RAM, since each color is a single object. Images must be 255 x 255 or smaller; set `BYTES = False` for the older list-of-ints format.

**.8xv2 output.** The file name becomes the calculator variable name, so PNG names must be 8 characters or fewer, using only letters and digits and starting with a letter. Send the `.8xv2` files to the calculator with your Python program. Transparent pixels stay transparent, unless you use `--opaque`, which fills the background with `OPAQUE_BG` (white by default). An opaque sprite redrawn over itself covers its old frame, so a sprite moving on a plain background needs no erase and doesn't flicker.

**Padding.** `--pad N` adds N columns of `OPAQUE_BG` on a sprite's trailing side, so it paints over its own trail as it moves. Names ending in `R` (facing right) are padded on the left and names ending in `L` on the right; `--pad-side` overrides this. `P` is added to the output name, so PNG names must be 7 characters or fewer. It turns on `.8xv2` and opaque output, and turns trimming off unless `--trim` is given. `--plain` also writes the unpadded copy.

**Settings.** The constants at the top of the script control the defaults: `COLORS` (number of colors kept, 1 by default), `REMOVE_HALO` / `HALO_LEVEL` (removes near-white anti-aliasing fringe around the edges), `SMOOTH_SCALE` (nearest-neighbor or smooth resizing), `MAKE_8XV2`, `OPAQUE` / `OPAQUE_BG`, `BYTES`, and `MAX_WIDTH` / `MAX_HEIGHT`.

---

### Python2Byte

> `Python2Byte/build_8mp2.py`

A desktop Python utility that compiles a TI-84 Python program to MicroPython bytecode and packages it as a calculator module (`.8mp2`). It also writes a small launcher `.py` that imports the module. Your program then runs from the calculator's Python app like any other script. The calculator skips parsing and compiling at startup, and the source code isn't shipped.

**Requirements:** `mpy-cross` 1.17. The calculator needs `.mpy` format version 5, and newer releases of `mpy-cross` produce a different format.

```bash
pip install mpy-cross==1.17
```

**Usage**

1. Place your `.py` file in `Python2Byte/input/`
2. Edit the settings at the top of `build_8mp2.py`:

```python
NEW_PY_NAME = "TEST"         # launcher name (what you run on the calculator)
NEW_MOD_NAME = "TESTM"       # module name (the .8mp2 file)
OPTIMIZE = True               # compile with -O3
```

3. Run the script:

```bash
python build_8mp2.py
```

4. Output appears in `Python2Byte/output/`:
   - `<NEW_MOD_NAME>.8mp2`: the compiled program
   - `<NEW_PY_NAME>.py`: the launcher
5. Send both files to the calculator and run `<NEW_PY_NAME>` from the Python app.

**Naming rules.** `NEW_MOD_NAME` must be 1 to 8 characters, using only letters and digits and starting with a letter. It is uppercased automatically. The two names must be different.

**Input file.** If `input/` holds a single `.py` file, that file is built. If it holds several, the script builds the one named `<NEW_PY_NAME>.py`.

**Optimize.** With `OPTIMIZE = True`, the program is compiled with `-O3`. The output is about 7% smaller and `assert` statements are removed, but errors on the calculator no longer show line numbers. Leave it `False` while debugging.

**Missing module.** If the `.8mp2` file isn't on the calculator, the launcher prints a message asking you to send it, so you don't get a bare `ImportError`.

---

### Keyboard Codes

> `Keyboard Codes/KEYCODES.py`

A small tool that shows the code `ti_system.get_key()` returns for any key you press. Use it to look up key codes when writing your own programs. Press `[clear]` to quit.

---

### Snake

> `Snake/SNAKE.py`

Classic Snake game. Navigate the snake to eat apples without hitting the walls or yourself.

![Snake screenshot](Screenshots/snake.png)

---

### Blackjack

> `Blackjack/BLCKJACK.py`

A fully-featured Blackjack game.

![Blackjack screenshot](Screenshots/blackjack1.png) ![Backjack screenshot2](Screenshots/blackjack2.png) ![Backjack screenshot3](Screenshots/blackjack3.png)

**Features**
- Betting screen with balance tracking (starts at $500)
- Dealer hides second card until player stays
- Dealer draws to soft 17
- 5-Card Trick: collect 5 cards without busting to auto-win

**Installation:** send `BLCKJACK.py` and `BLCKJACM.8mp2` to the calculator, then run `BLCKJACK` from the Python app. The game is compiled to bytecode with Python2Byte, so `BLCKJACK.py` is only a small launcher that loads `BLCKJACM.8mp2`; it starts faster than the plain script.

**Source:** the full program is in `Blackjack/raw files/BLCKJACK.py`, which also runs on its own as a regular `.py`. The card and suit sprites are built into it in PNG2Sprite's bytes format; the PNGs in `Blackjack/raw files/images/` are the source images.

---

### Breakout

> `Breakout/BREAKOUT.py`

Classic brick-breaker. Move the paddle left and right to bounce the ball and clear every brick on the board.

![Breakout screenshot](Screenshots/breakout1.png) ![Breakout screenshot2](Screenshots/breakout2.png)

**Features**
- Title menu with two modes: Play (3 lives, score kept) and Practice (unlimited lives, no score)
- 5 rows of sprite bricks worth 1–5 points (the top row is worth the most)
- Wheel-style paddle: a tap nudges it, holding an arrow speeds it up, and it stops as soon as you let go
- Where the ball hits the paddle controls its bounce angle
- 6 rotating brick patterns, with the ball speeding up each level

**Controls**
- `[left]` / `[right]`: move the paddle
- `[up]` / `[down]` and `[enter]`: choose a menu option
- `[2nd]`: pause
- `[clear]`: back to the menu (quits from the menu)

**Installation:** send `BREAKOUT.py` and `BREAKOYM.8mp2` to the calculator, then run `BREAKOUT` from the Python app. The game is compiled to bytecode with Python2Byte, so `BREAKOUT.py` is only a small launcher that loads `BREAKOYM.8mp2`; it starts faster than the plain script.

**Source:** the full program is in `Breakout/raw files/BREAKOUT.py`, which also runs on its own as a regular `.py`. The brick sprites are built into it in PNG2Sprite's bytes format; the PNGs in `Breakout/raw files/images/` are the source images.

---

### Chess

> `Chess/CHESS.py`

Play chess against the calculator, or watch it play itself.

![Chess screenshot](Screenshots/chess1.png) ![Chess screenshot2](Screenshots/chess2.png)

**Features**
- Three difficulty levels: Easy, Normal and Hard (the CPU looks 1, 2 or 3 moves ahead)
- Play as White or Black (the board flips so your pieces are at the bottom), or pick Demo to watch CPU vs CPU
- All the rules: castling, en passant and pawn promotion (always to a queen)
- Detects check, checkmate and draws (stalemate, threefold repetition, the 50-move rule and insufficient material)
- Undo on Easy and Normal
- Score sheet at the end of the game listing every move in algebraic notation

**Controls**
- Arrow keys: move the cursor. Once a piece is selected, they jump between its legal squares
- `[enter]`: select a piece, then move it
- `[clear]`: unselect the piece
- `[del]`: undo your last move (Easy and Normal only)
- `[2nd]`: quit to the title screen
- `[stat]`: show the score sheet after the game ends

**Installation:** send `CHESS.py` and `CHESSM.8mp2` to the calculator, then run `CHESS` from the Python app. The game is compiled to bytecode with Python2Byte, so `CHESS.py` is only a small launcher that loads `CHESSM.8mp2`; it starts faster than the plain script.

**Source:** the full program is in `Chess/raw files/CHESS.py`, which also runs on its own as a regular `.py`. The piece sprites are built into it in PNG2Sprite's bytes format; the PNGs in `Chess/raw files/images/` are the source images.

---

### SkiLibre

> `SkiLibre/SKILIBRE.py`

My version of the famous skiing game created by Chris Pirih and released with Microsoft Entertainment Pack 3 for Windows 3.0 in October 1991. Pick a course, dodge trees, rocks, stumps and snowboarders, and watch out for what's waiting past the finish line.

![SkiLibre screenshot](Screenshots/skilibre1.png) ![SkiLibre screenshot2](Screenshots/skilibre2.png) ![SkiLibre screenshot3](Screenshots/skilibre3.png)

**Features**
- Three courses:
  - Slalom (500 m): pass each gate on the side its arrow points to, as fast as you can
  - Free-Style (800 m): earn style points by skiing off jumps and clearing obstacles; a crash costs 30 points
  - Tree Slalom (600 m): a tighter gate course through thick trees
- On the timed courses, each missed gate or crash adds 5 seconds
- Jump ramps send you higher the faster you hit them
- Best results are saved on the calculator in the list `SKIHS`

**Controls**
- `[left]` / `[right]`: turn (when standing sideways, press again to push off)
- `[down]`: point straight downhill
- `[up]`: jump
- `[2nd]`: tap for a burst of speed
- `[del]`: pause
- `[enter]` or an arrow key: get up after a crash
- `[up]` / `[down]` and `[enter]`: choose a course on the title screen
- `[clear]`: back to the menu (quits from the menu)

**Installation:** Use Install.html in the main directoy to install/uninstall OR manually send `SKILIBRE.py`, `SKILIBRM.8mp2` and **all 41 `.8xv2` images** in `SkiLibre/images/` to the calculator, then run `SKILIBRE` from the Python app. Every image is required, since the game's graphics are not built into the program. The game is compiled to bytecode with Python2Byte, so `SKILIBRE.py` is only a small launcher that loads `SKILIBRM.8mp2`; it starts faster than the plain script.

**Source:** the full source code is in `SkiLibre/raw files/SKILIBRE.py`, which also runs on its own as a regular `.py` (it still needs the 41 images). The images were made with PNG2Sprite's `--8xv2` mode; their PNGs are in `SkiLibre/raw files/images/`.

---

### Duck Hunt

> `Duck Hunt/DUCKHUNT.py`

My version of the classic duck-shooting game. Move the sight around and shoot the ducks before they fly away.

![Duck Hunt screenshot](Screenshots/duckhunt1.png) ![Duck Hunt screenshot2](Screenshots/duckhunt2.png)

**Features**
- 10 ducks per round and 3 shots per wave. A wave's ducks fly away after 8 seconds or once your shots run out
- Later rounds send 2, then 3 ducks per wave, and the ducks fly faster each round
- Each duck is worth 500 points in round 1, plus 100 for each round after. Hit all 10 for a Perfect bonus
- The sight has momentum: tap an arrow to nudge it, hold it to speed up, and alternate two arrows to move diagonally
- The top score is saved on the calculator in the list `DHHS`

**Controls**
- Arrow keys: move the sight
- `[2nd]`: shoot
- `[del]`: pause
- `[clear]`: quit

**Installation:** Use Install.html in the main directoy to install/uninstall OR manually send `DUCKHUNT.py`, `DUCKHNTM.8mp2` and **all 20 `.8xv2` images** in `Duck Hunt/images/` to the calculator, then run `DUCKHUNT` from the Python app. Every image is required, since the game's graphics are not built into the program. The game is compiled to bytecode with Python2Byte, so `DUCKHUNT.py` is only a small launcher that loads `DUCKHNTM.8mp2`.

**Source:** the full source code is in `Duck Hunt/raw files/DUCKHUNT.py`, which also runs on its own as a regular `.py` (it still needs the 20 images). The images were made with PNG2Sprite's `--8xv2` mode; their PNGs are in `Duck Hunt/raw files/images/`.

---

### Dr. Mario

> `Dr. Mario/DRMARIO.py`

My version of the classic puzzle game first released by Nintendo in 1990. Steer and rotate the two-color capsules as they fall into the bottle. Line up 4 or more of the same color, across or down, to clear them, and clear every virus to finish the stage.

![Dr. Mario screenshot](Screenshots/drmario1.png) ![Dr. Mario screenshot2](Screenshots/drmario2.png)

**Controls**
- `[left]` / `[right]`: move the capsule
- `[2nd]`: rotate clockwise
- `[mode]`: rotate counterclockwise
- `[down]`: drop faster (tap for one row, hold to speed up)
- `[del]`: pause
- `[up]` / `[down]`, `[left]` / `[right]` and `[enter]`: choose the level and speed on the title screen
- `[clear]`: back to the title screen (quits from the title screen)

**Installation:** Use Install.html in the main directoy to install/uninstall OR manually send `DRMARIO.py`, `DRMARIOM.8mp2` and **all 30 `.8xv2` images** in `Dr. Mario/images/` to the calculator, then run `DRMARIO` from the Python app. Every image is required, since the game's graphics are not built into the program. The game is compiled to bytecode with Python2Byte, so `DRMARIO.py` is only a small launcher that loads `DRMARIOM.8mp2`.

**Source:** the full source code is in `Dr. Mario/raw files/DRMARIO.py`, which also runs on its own as a regular `.py` (it still needs the 30 images). The images were made with PNG2Sprite's `--8xv2` mode; their PNGs are in `Dr. Mario/raw files/images/`.

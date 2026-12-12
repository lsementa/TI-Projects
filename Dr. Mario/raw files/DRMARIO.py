import ti_draw
import ti_graphics
import time
import math
import random
from ti_system import *
try:
    from micropython import const
except ImportError:
    def const(x):
        return x

# Screen
SCREEN_W = const(321)
SCREEN_H = const(211)
IMG_OFS_Y = const(30)       # ti_graphics y = ti_draw y + this

BG_COLOR = (0, 0, 0)
TEXT_COLOR = (255, 255, 255)

# Background image (320 x 210, full screen)
BG_IMG = "DRMBG"
BG_X = const(0)
BG_Y = const(0)

# Playing field: 8 x 16 cells of 10 x 10 px (80 x 160)
CELL = const(10)
COLS = const(8)
ROWS = const(16)
FIELD_X = const(BG_X + 120)     # 120
FIELD_Y = const(BG_Y + 41)      # 41 (ti_draw y; +IMG_OFS_Y for drawImage)
FIELD_W = const(COLS * CELL)    # 80
FIELD_H = const(ROWS * CELL)    # 160

# Empty cell: cleared with a black CELL x CELL rectangle
EMPTY_COLOR = (0, 0, 0)

# Drawn Sprites
# game_over.png: 80 x 54
game_over_palette = [15717153, 0, 15138906, 6532607]
game_over_sprites = {0: b'\x06\x06J0', 1: b'\x00\x00P\x06\x00\x06\x060J\x06\x060\x060J\x06', 2: b'\x02\x01L\x02\x01\x02N\x01\x01\x03\x04\x01K\x03\x04\x01\x01\x04\x03\x01L\x04\x03\x01\x01\x05\x02/M\x05\x02/\x031\x01\x04L1\x03\x03\x042\x01\x03K2\x04\x02\x053J\x01\x024L\x01', 3: b'\x05\x04F\x01\x04\x05\x02\x01J\x05\x02\x01\x04\x06\x01+K\x06\x01+\x050\x01\x02J0\x02\x01\x061E\x01'}

# stage_clear.png: 80 x 96
stage_clear_palette = [15717153, 0, 15138906, 6532607]
stage_clear_sprites = {0: b'\x06\x06JZ', 1: b'\x00\x00P\x06\x00\x06\x06ZJ\x06\x06Z\x06ZJ\x06', 2: b'\x02\x01L\x02\x01\x02N\x01\x01\x03\x04\x01K\x03\x04\x01\x01\x04\x03\x01L\x04\x03\x01\x01\x05\x02YM\x05\x02Y\x03[\x01\x04L[\x03\x03\x04\\\x01\x03K\\\x04\x02\x05]J\x01\x02^L\x01', 3: b'\x05\x04F\x01\x04\x05\x02\x01J\x05\x02\x01\x04\x06\x01UK\x06\x01U\x05Z\x01\x02JZ\x02\x01\x06[E\x01'}

# Speed_Highlight.png: 55 x 21
Speed_Highlight_palette = [16265304]
Speed_Highlight_sprites = {0: b'\x05\x00-\x04\x03\x011\x03\x02\x023\x02\x01\x035\x01\x01\x04\x05\x011\x04\x05\x01\x00\x05\x05\x012\x05\x05\x01\x00\x06\x04\n3\x06\x04\n\x04\x0f\x01\x052\x0f\x05\x01\x01\x10\x05\x021\x10\x05\x02\x06\x110\x01\x02\x123\x01\x03\x131\x01\x05\x14-\x01'}

# Speed_Unselect.png: 55 x 21
Speed_Unselect_palette = [0]
Speed_Unselect_sprites = {0: b'\x05\x00-\x04\x03\x011\x03\x02\x023\x02\x01\x035\x01\x01\x04\x05\x011\x04\x05\x01\x00\x05\x05\x012\x05\x05\x01\x00\x06\x04\n3\x06\x04\n\x04\x0f\x01\x052\x0f\x05\x01\x01\x10\x05\x021\x10\x05\x02\x06\x110\x01\x02\x123\x01\x03\x131\x01\x05\x14-\x01'}

# Virus_Level_Highlight.png: 103 x 21
Virus_Level_Highlight_palette = [16265304]
Virus_Level_Highlight_sprites = {0: b'\x05\x00]\x04\x03\x01a\x03\x02\x02c\x02\x01\x03e\x01\x01\x04\x05\x01a\x04\x05\x01\x00\x05\x05\x01b\x05\x05\x01\x00\x06\x04\nc\x06\x04\n\x04\x0f\x01\x05b\x0f\x05\x01\x01\x10\x05\x02a\x10\x05\x02\x06\x11`\x01\x02\x12c\x01\x03\x13a\x01\x05\x14]\x01'}

# Virus_Level_Unselect.png: 103 x 21
Virus_Level_Unselect_palette = [0]
Virus_Level_Unselect_sprites = {0: b'\x05\x00]\x04\x03\x01a\x03\x02\x02c\x02\x01\x03e\x01\x01\x04\x05\x01a\x04\x05\x01\x00\x05\x05\x01b\x05\x05\x01\x00\x06\x04\nc\x06\x04\n\x04\x0f\x01\x05b\x0f\x05\x01\x01\x10\x05\x02a\x10\x05\x02\x06\x11`\x01\x02\x12c\x01\x03\x13a\x01\x05\x14]\x01'}

# Foot_down.png: 10 x 6
Foot_down_palette = [12607488, 0, 16316664, 16304296]
Foot_down_sprites = {0: b'\x06\x02\x04\x04\x05\x03\x05\x03\x00\x04\n\x02', 1: b'\x05\x00\x05\x02\x05\x02\x01\x01\t\x02\x01\x01\x00\x03\x05\x01\t\x05\x01\x01', 2: b'\x00\x00\x05\x03', 3: b'\x08\x03\x01\x01'}

# Foot_up.png: 10 x 6
Foot_up_palette = [12607488, 0, 16316664, 16304296]
Foot_up_sprites = {0: b'\x06\x00\x04\x06\x05\x01\x05\x05\x03\x02\x07\x04\x02\x03\x08\x03\x00\x04\n\x02', 1: b'\x05\x00\x01\x01\x08\x00\x02\x01\x03\x01\x02\x01\t\x01\x01\x05\x02\x02\x01\x01\x00\x03\x02\x01\x08\x03\x02\x03\x06\x04\x04\x02\x00\x05\x01\x01\x03\x05\x07\x01', 2: b'\x00\x00\x05\x01\x00\x01\x03\x01\x00\x02\x02\x01', 3: b'\x05\x02\x01\x01'}


# Panels: (sprite x, y, palette, sprite, (text box x, y, w, h))
GAME_OVER_PANEL = (120, 61, game_over_palette, game_over_sprites, (127, 68, 68, 42))
STAGE_CLEAR_PANEL = (120, 61, stage_clear_palette, stage_clear_sprites, (127, 68, 68, 84))
PANEL_INK = (0, 0, 0)     # panel text color
PANEL_BASE = const(7)           # small-font baseline offset when centering a line block
PANEL_LINE_H = const(16)        # px between panel lines' baselines

# Sprites (.8xv2 images)
# Per color: (left, right, top, bottom, clear, remains, virus 1, virus 2)
BLUE = const(0)
RED = const(1)
YELLOW = const(2)
SPRITES = (
    ("DRMBLUL", "DRMBLUR", "DRMBLUT", "DRMBLUB", "DRMBLUC", "DRMBLURM", "DRMBLUV1", "DRMBLUV2"),
    ("DRMRREDL", "DRMREDR", "DRMREDT", "DRMREDB", "DRMREDC", "DRMREDRM", "DRMREDV1", "DRMREDV2"),
    ("DRMYELL", "DRMYELR", "DRMYELT", "DRMYELB", "DRMYELC", "DRMYELRM", "DRMYELV1", "DRMYELV2"),
)
NUM_COLORS = const(3)

# Parts (index into a color's sprites)
LEFT = const(0)         # left half of a horizontal capsule (partner at col + 1)
RIGHT = const(1)        # right half (partner at col - 1)
TOP = const(2)          # top half of a vertical capsule (partner at row + 1)
BOTTOM = const(3)       # bottom half (partner at row - 1)
CLEAR = const(4)        # shown briefly when a match disappears
SINGLE = const(5)       # a half whose partner was cleared (Remains)
VIRUS = const(6)        # virus, frame 1 (VIRUS + 1 = frame 2). Never falls.
# part -> (dcol, drow) of its partner
PARTNER = {LEFT: (1, 0), RIGHT: (-1, 0), TOP: (0, 1), BOTTOM: (0, -1)}

# Capsule orientation, rotating clockwise 0 -> 1 -> 2 -> 3 -> 0.
# The pivot (col, row) is the bottom-left cell. Each entry gives half A and
# half B as (dcol, drow, part).
#   0: A B        1: A        2: B A        3: B
#                    B                         A
SHAPES = (
    ((0, 0, LEFT), (1, 0, RIGHT)),
    ((0, -1, TOP), (0, 0, BOTTOM)),
    ((1, 0, RIGHT), (0, 0, LEFT)),
    ((0, 0, BOTTOM), (0, -1, TOP)),
)

# Keys
K_SCND = const(21)      # rotate clockwise
K_MODE = const(22)      # rotate counterclockwise
K_LEFT = const(24)
K_UP = const(25)
K_RIGHT = const(26)
K_DOWN = const(34)
K_CLEAR = const(45)
K_DEL = const(23)       # pause / resume
K_ENTER = const(105)

DOWN_IMPULSE = 8.0      # rows/s from a fresh press (plus 1 row at once)
DOWN_BOOST = 6.0        # rows/s added by each further report (held)
DOWN_MAX = 40.0         # rows/s
DOWN_GLIDE = 0.1        # once reports stop, speed drops to 37% every GLIDE s
DOWN_STOP = 1.0         # rows/s: slower than this and it stops
KEY_DELAY = 0.45        # a held key's first repeat comes this late
KEY_SLOP = 0.1
HELD_GAP = 0.15        # s between reports that still counts as held
POLL_TIME = 0.012      # s spent polling the keypad each frame
MAX_FRAME = 0.25       # s: longest frame step used for movement
DUP_GAP = 0.05         # one tap can be reported twice: ignore a repeat this soon

# Levels / speed
MAX_START_LEVEL = const(20)     # pick 0..20 on the title screen
MAX_VIRUSES = const(84)         # 4 x level + 4, capped here (level 20+)
SPEED_NAMES = ("LOW", "MED", "HI")
FALL_TIMES = (0.8, 0.65, 0.28)  # s per row at the start, per speed
SPEED_UP_EVERY = const(10)      # capsules
SPEED_UP = 0.92                 # fall time x this every SPEED_UP_EVERY capsules
MIN_FALL_TIME = 0.08
# Points: 1st virus of a capsule's chain = base, each more doubles, 6 max
SCORE_BASE = (100, 200, 300)
SCORE_CAP = const(6)

# Timing / rules
CLEAR_TIME = 0.3        # s the Clear sprites stay up before disappearing
SETTLE_TIME = 0.08      # s per row when loose pieces fall after a clear
ANIM_TIME = 0.4         # s per virus animation frame
ANIM_BATCH = const(6)   # viruses redrawn per loop (spreads the work out)
MATCH = const(4)        # same colors in a row needed to clear
SPAWN_COL = const(3)    # pivot of a new capsule (left half, top row)
SPAWN_ROW = const(0)

# HUD
SCORE_BOX = (BG_X + 232, BG_Y + 116, 68, 68, 4)   # TOP / 0002100 / SCORE / 0000000
SCORE_DY = const(4)     # px the SCORE label + score value sit lower than the grid   # TOP / 0002100 / SCORE / 0000000
INFO_BOX = (BG_X + 23, BG_Y + 55, 68, 107, 6)    # LEVEL / 00 / SPEED / LOW / VIRUS / 04
HUD_PAD = const(5)      # px of padding inside each HUD box, all four sides

HS_LIST = "DRMHS" #Top score

THROW_BOX_X = const(BG_X + 233)
THROW_BOX_Y = const(BG_Y + 33)
THROW_BOX_W = const(66)
THROW_BOX_H = const(60)
THROWER_W = const(44)
THROWER_H = const(46)
THROWER_X = const(THROW_BOX_X + (THROW_BOX_W - THROWER_W) // 2)   # 244
THROWER_Y = const(THROW_BOX_Y + THROW_BOX_H - THROWER_H)          # 47, bottom of the box
NEXT_X = const(THROWER_X + 1)       # 245: the 2-cell capsule sits over his hand
NEXT_Y = const(THROWER_Y - CELL - 2)  # 35
THROWER_IMG = "DRMTROW1"
THROW_IMGS = ("DRMTROW2", "DRMTROW3")
OVER_IMG = "DRMOVER"
THROW_TIME = 0.1        # s per throw frame
SMALL_FONT = const(0)              # 0 = small, 1 = medium
NORMAL_FONT = const(1)
SMALL_CHAR_W = const(8)             # small font width, used to right-align
HUD_INK = (0, 0, 0)
HUD_PAPER = (255, 255, 255)

# Title screen
CHAR_W = const(10)
SEL_COLOR = (255, 220, 0)
DIM_COLOR = (120, 120, 120)
FLASH_TIME = 0.2        # s on / off for a flashing enter


# Drawing

def draw_cell(col, row, color, part):
    spr = SPRITES[color][part]
    x = FIELD_X + col * CELL
    y = FIELD_Y + row * CELL
    ti_graphics.drawImage(spr, x, y + IMG_OFS_Y)


def erase_cell(col, row):
    # Black CELL x CELL rectangle
    ti_draw.set_color(*EMPTY_COLOR)
    ti_draw.fill_rect(FIELD_X + col * CELL - 1, FIELD_Y + row * CELL - 1,
                      CELL + 1, CELL + 1)


def draw_thrower(img):
    ti_graphics.drawImage(img, THROWER_X, THROWER_Y + IMG_OFS_Y)


def draw_next(cap):
    # Next capsule (horizontal) above the thrower's hand; None = clear it
    if cap is None:
        ti_draw.set_color(*EMPTY_COLOR)
        ti_draw.fill_rect(NEXT_X - 1, NEXT_Y - 1, 2 * CELL + 1, CELL + 1)
        return
    y = NEXT_Y + IMG_OFS_Y
    ti_graphics.drawImage(SPRITES[cap.colors[0]][LEFT], NEXT_X, y)
    ti_graphics.drawImage(SPRITES[cap.colors[1]][RIGHT], NEXT_X + CELL, y)


def draw_sprite(x, y, palette, sprites):
    for c in sprites:
        rgb = palette[c]
        ti_draw.set_color(rgb >> 16, (rgb >> 8) & 255, rgb & 255)
        r = sprites[c]
        for i in range(0, len(r), 4):
            ti_draw.fill_rect(x + r[i] - 1, y + r[i + 1] - 1,
                              r[i + 2] + 1, r[i + 3] + 1)


# Text last written on each HUD line
hud_last = {}


def hud_line(box, i, text, right=False, dy=0):
    bx, by, bw, bh, lines = box
    x = bx + HUD_PAD                # keep text off the box edges
    y = by + HUD_PAD
    w = bw - 2 * HUD_PAD
    h = bh - 2 * HUD_PAD
    lh = h // lines
    base = y + (i + 1) * lh - 1 + dy    # text baseline
    if right:
        x += w - len(text) * SMALL_CHAR_W
    key = (box, i)
    old = hud_last.get(key)
    if old == (x, base, text):
        return                      # already showing
    ti_graphics.setFont(SMALL_FONT)
    if old is not None:
        ti_draw.set_color(*HUD_PAPER)
        ti_draw.draw_text(old[0], old[1], old[2])
    ti_draw.set_color(*HUD_INK)
    ti_draw.draw_text(x, base, text)
    ti_graphics.setFont(NORMAL_FONT)    # always back to medium
    hud_last[key] = (x, base, text)


def draw_background():
    hud_last.clear()
    ti_draw.set_color(*BG_COLOR)
    ti_draw.fill_rect(-1, -1, SCREEN_W + 1, SCREEN_H + 1)
    ti_graphics.drawImage(BG_IMG, BG_X, BG_Y + IMG_OFS_Y)


def field_message(lines, prompt="enter", panel=None):
    ti_draw.set_color(*EMPTY_COLOR)
    ti_draw.fill_rect(FIELD_X - 1, FIELD_Y - 1, FIELD_W + 1, FIELD_H + 1)
    mid = FIELD_X + FIELD_W // 2
    if panel:
        px, py, pal, spr, (tx, ty, tw, th) = panel
        draw_sprite(px, py, pal, spr)
        tmid = tx + tw // 2
        y0 = ty + (th - (len(lines) - 1) * PANEL_LINE_H) // 2 + PANEL_BASE
        ti_draw.set_color(*PANEL_INK)
        ti_graphics.setFont(SMALL_FONT)
        for i, t in enumerate(lines):
            ti_draw.draw_text(tmid - len(t) * SMALL_CHAR_W // 2,
                              y0 + i * PANEL_LINE_H, t)
        ti_graphics.setFont(NORMAL_FONT)    # back to medium for the prompt
    else:
        y = FIELD_Y + FIELD_H // 2 - (len(lines) * 22) // 2 + 16   # baselines
        ti_draw.set_color(*TEXT_COLOR)
        for i, t in enumerate(lines):
            ti_draw.draw_text(mid - len(t) * CHAR_W // 2, y + 22 * i, t)
    px = mid - len(prompt) * CHAR_W // 2
    py = FIELD_Y + FIELD_H - 8
    while get_key(0):
        pass
    on = None
    while True:
        show = int(time.monotonic() / FLASH_TIME) & 1 == 0
        if show != on:
            on = show
            if on:
                ti_draw.set_color(*TEXT_COLOR)
                ti_draw.draw_text(px, py, prompt)
            else:
                ti_draw.set_color(*EMPTY_COLOR)
                ti_draw.fill_rect(FIELD_X - 1, py - 19, FIELD_W + 1, 23)
        k = get_key(0)
        if k in (K_ENTER, K_SCND, K_CLEAR):
            return k


DEL_T = [-99.0]         # time of the last [del] report


def del_pressed(k):
    if k != K_DEL:
        return False
    now = time.monotonic()
    new = now - DEL_T[0] > KEY_DELAY + KEY_SLOP
    DEL_T[0] = now
    return new


def virus_count(level):
    return min(4 * level + 4, MAX_VIRUSES)


def virus_top_row(level):
    # Highest row viruses may use
    if level >= 19:
        return 3
    if level >= 17:
        return 4
    if level >= 15:
        return 5
    return 6


# Title screen

OPTN_IMG = "DRMOPTN"            # options screen background (320 x 210)
# Row frames: highlight = selected, unselect (black) = erases the highlight
VIRUS_FRAME = (79, 47, Virus_Level_Highlight_palette, Virus_Level_Highlight_sprites,
               Virus_Level_Unselect_palette, Virus_Level_Unselect_sprites)
SPEED_FRAME = (79, 125, Speed_Highlight_palette, Speed_Highlight_sprites,
               Speed_Unselect_palette, Speed_Unselect_sprites)
TEXT_TOP = const(15)            # medium font: px from a letter's top to its baseline
LEVEL_NUM_X = const(150)        # top-left of the "00" level number
LEVEL_NUM_Y = const(81)
TICK_X = const(76)              # the ticker's box at level 0 (moves TICK_STEP / level)
TICK_Y = const(102)
TICK_W = const(8)
TICK_H = const(9)
TICK_STEP = const(8)
SPEED_X = const(110)            # top-left of the L in LOW
SPEED_TEXT_Y = const(165)
SPEED_GAP = const(5 * SMALL_CHAR_W)     # LOW -> MED -> HI (small font)
SMALL_TEXT_TOP = const(11)      # small font: px from a letter's top to its baseline
FOOT_X = const(220)             # tapping foot, top-left
FOOT_Y = const(74)
FOOT_FRAMES = ((Foot_up_palette, Foot_up_sprites),
               (Foot_down_palette, Foot_down_sprites))
FOOT_TIME = 0.3                 # s per foot frame


def foot_rects(frame):
    # A foot frame as fill_rect calls [(rgb, x, y, w, h), ...], same as
    # draw_sprite would make, in reverse so pop() gives them in draw order
    palette, sprites = frame
    out = []
    for c in sprites:
        rgb = palette[c]
        rgb = (rgb >> 16, (rgb >> 8) & 255, rgb & 255)
        r = sprites[c]
        for i in range(0, len(r), 4):
            out.append((rgb, FOOT_X + r[i] - 1, FOOT_Y + r[i + 1] - 1,
                        r[i + 2] + 1, r[i + 3] + 1))
    out.reverse()
    return out


def title_screen(level, speed):
    # Returns (level, speed), or None if [CLEAR] was pressed
    ti_draw.set_color(*BG_COLOR)
    ti_draw.fill_rect(-1, -1, SCREEN_W + 1, SCREEN_H + 1)
    ti_graphics.drawImage(OPTN_IMG, 0, IMG_OFS_Y)
    row = 0                     # 0 = virus level, 1 = speed
    shown = [None]              # level number now on screen (None = nothing)

    def draw_rows():
        for i, f in enumerate((VIRUS_FRAME, SPEED_FRAME)):
            if i == row:
                draw_sprite(f[0], f[1], f[2], f[3])
            else:
                draw_sprite(f[0], f[1], f[4], f[5])

    def draw_level():
        # Number, then the bar with one tick per level (same as before, moved)
        # The old number is erased by writing it again in black (like the
        # HUD), so only its own pixels change
        y = LEVEL_NUM_Y + TEXT_TOP
        if shown[0] is not None:
            ti_draw.set_color(*BG_COLOR)
            ti_draw.draw_text(LEVEL_NUM_X, y, shown[0])
        shown[0] = "%02d" % level
        ti_draw.set_color(*TEXT_COLOR)
        ti_draw.draw_text(LEVEL_NUM_X, y, shown[0])
        bar_w = (MAX_START_LEVEL + 1) * TICK_STEP
        ti_draw.set_color(*BG_COLOR)
        ti_draw.fill_rect(TICK_X, TICK_Y, bar_w, TICK_H)
        ti_draw.set_color(*DIM_COLOR)
        ti_draw.fill_rect(TICK_X, TICK_Y + 3, bar_w, 3)
        ti_draw.set_color(*SEL_COLOR)
        ti_draw.fill_rect(TICK_X + level * TICK_STEP, TICK_Y, TICK_W, TICK_H)

    def draw_speed():
        # Small font. The names never move, only their colors change, so
        # writing them again covers the old ones exactly: no erase needed.
        ti_graphics.setFont(SMALL_FONT)
        x = SPEED_X
        for i in range(3):
            ti_draw.set_color(*(SEL_COLOR if i == speed else DIM_COLOR))
            ti_draw.draw_text(x, SPEED_TEXT_Y + SMALL_TEXT_TOP, SPEED_NAMES[i])
            x += SPEED_GAP
        ti_graphics.setFont(NORMAL_FONT)

    draw_rows()
    draw_level()
    draw_speed()
    rects = [foot_rects(f) for f in FOOT_FRAMES]
    foot = 0
    draw_sprite(FOOT_X, FOOT_Y, FOOT_FRAMES[0][0], FOOT_FRAMES[0][1])
    todo = []
    foot_at = time.monotonic() + FOOT_TIME
    while get_key(0):
        pass
    while True:
        k = get_key(0)
        if not k:
            if todo:
                rgb, x, y, w, h = todo.pop()
                ti_draw.set_color(*rgb)
                ti_draw.fill_rect(x, y, w, h)
            elif time.monotonic() >= foot_at:
                foot ^= 1
                todo = list(rects[foot])
                foot_at = time.monotonic() + FOOT_TIME
            continue
        if k == K_CLEAR:
            return None
        elif k in (K_ENTER, K_SCND):
            return level, speed
        elif k in (K_UP, K_DOWN):
            row = 1 - row
            draw_rows()
        elif k in (K_LEFT, K_RIGHT):
            d = 1 if k == K_RIGHT else -1
            if row == 0:
                level = max(0, min(MAX_START_LEVEL, level + d))
                draw_level()
            else:
                speed = max(0, min(len(SPEED_NAMES) - 1, speed + d))
                draw_speed()


# Game

# Capsules come out of a shuffled "bag" holding every color pair (9 of them)
# twice. Each color shows up equally often and no pair goes missing for long,
# but repeats and streaks (even 3+ of the same capsule) can still happen.
BAG_COPIES = const(2)
_bag = []

try:
    random.seed(int(time.monotonic() * 1000))   # different deal every run
except Exception:
    pass


def next_colors():
    if not _bag:
        for _ in range(BAG_COPIES):
            for a in range(NUM_COLORS):
                for b in range(NUM_COLORS):
                    _bag.append((a, b))
        for i in range(len(_bag) - 1, 0, -1):   # Fisher-Yates shuffle
            j = random.randint(0, i)
            _bag[i], _bag[j] = _bag[j], _bag[i]
    return _bag.pop()


class Capsule:
    def __init__(self):
        self.colors = next_colors()
        self.col = SPAWN_COL
        self.row = SPAWN_ROW
        self.rot = 0

    def cells(self, col, row, rot):
        # [(col, row, color, part), ...] for both halves
        out = []
        for i, (dc, dr, part) in enumerate(SHAPES[rot]):
            out.append((col + dc, row + dr, self.colors[i], part))
        return out


class Game:
    def __init__(self, level, speed, score, top):
        self.level = level
        self.speed = speed
        self.score = score
        self.top = top
        # board[row][col] = (color, part) of a settled piece, or None
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.cap = None
        self.next = Capsule()
        self.throw_step = -1    # -1 = idle, else index into THROW_IMGS
        self.throw_at = 0.0
        self.drawn = []         # capsule cells currently on screen
        self.capsules = 0       # dropped so far (for speeding up)
        self.fall_time = FALL_TIMES[speed]
        self.viruses = []       # [col, row, frame drawn]
        self.anim_i = 0
        self.place_viruses()

    def empty(self, c, r):
        return 0 <= c < COLS and 0 <= r < ROWS and self.board[r][c] is None

    def color_at(self, c, r):
        if 0 <= c < COLS and 0 <= r < ROWS and self.board[r][c] is not None:
            return self.board[r][c][0]
        return -1

    # Setup

    def place_viruses(self):
        # Random cells in the lower part of the bottle. A virus never makes 3
        # of a color in a row, so the board never starts with a match.
        top = virus_top_row(self.level)
        cells = [(c, r) for r in range(top, ROWS) for c in range(COLS)]
        want = virus_count(self.level)
        n = 0
        tries = 0
        while n < want and cells and tries < 2000:
            tries += 1
            c, r = cells[random.randint(0, len(cells) - 1)]
            first = n % NUM_COLORS          # spread the colors evenly
            for k in range(NUM_COLORS):
                color = (first + k) % NUM_COLORS
                if not self.makes_three(c, r, color):
                    self.board[r][c] = (color, VIRUS)
                    self.viruses.append([c, r, 0])
                    cells.remove((c, r))
                    n += 1
                    break

    def makes_three(self, c, r, color):
        for dc, dr in ((1, 0), (0, 1)):
            run = 1
            for s in (1, -1):
                i = 1
                while self.color_at(c + dc * i * s, r + dr * i * s) == color:
                    run += 1
                    i += 1
            if run >= 3:
                return True
        return False

    def draw_all(self):
        draw_background()
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.board[r][c]
                if cell is not None:
                    draw_cell(c, r, cell[0], cell[1])
        hud_line(SCORE_BOX, 0, "TOP")
        hud_line(SCORE_BOX, 2, "SCORE", dy=SCORE_DY)
        self.draw_top()
        self.draw_score()
        hud_line(INFO_BOX, 0, "LEVEL")
        hud_line(INFO_BOX, 1, "%02d" % self.level, True)
        hud_line(INFO_BOX, 2, "SPEED")
        hud_line(INFO_BOX, 3, SPEED_NAMES[self.speed], True)
        hud_line(INFO_BOX, 4, "VIRUS")
        self.draw_virus_count()
        draw_thrower(THROWER_IMG)
        draw_next(self.next)

    def draw_top(self):
        hud_line(SCORE_BOX, 1, "%07d" % min(self.top, 9999999))

    def draw_score(self):
        hud_line(SCORE_BOX, 3, "%07d" % min(self.score, 9999999), dy=SCORE_DY)

    def draw_virus_count(self):
        hud_line(INFO_BOX, 5, "%02d" % len(self.viruses), True)

    # The falling capsule

    def spawn(self):
        # The next capsule is thrown into the bottle and a new one comes up
        self.cap = self.next
        self.next = Capsule()
        self.drawn = []
        draw_next(None)
        if not self.fits(self.cap.col, self.cap.row, self.cap.rot):
            self.throw_step = -1
            draw_thrower(OVER_IMG)
            return False
        draw_thrower(THROW_IMGS[0])
        self.throw_step = 0
        self.throw_at = time.monotonic() + THROW_TIME
        self.show(self.cap.col, self.cap.row, self.cap.rot)
        return True

    def animate_throw(self, now):
        # DRMTROW2 -> DRMTROW3 -> DRMTROW1 holding the new next capsule
        if self.throw_step < 0 or now < self.throw_at:
            return
        self.throw_step += 1
        if self.throw_step < len(THROW_IMGS):
            draw_thrower(THROW_IMGS[self.throw_step])
            self.throw_at = now + THROW_TIME
        else:
            draw_thrower(THROWER_IMG)
            draw_next(self.next)
            self.throw_step = -1

    def fits(self, col, row, rot):
        for c, r, _, _ in self.cap.cells(col, row, rot):
            if not self.empty(c, r):
                return False
        return True

    def show(self, col, row, rot):
        # Move the capsule to (col, row, rot) and redraw only what changed
        cap = self.cap
        cap.col, cap.row, cap.rot = col, row, rot
        new = cap.cells(col, row, rot)
        new_pos = [(c, r) for c, r, _, _ in new]
        # Draw the new position first, then erase only the cells it left, so
        # the capsule is never fully off screen
        for c, r, color, part in new:
            draw_cell(c, r, color, part)
        for c, r, _, _ in self.drawn:
            if (c, r) not in new_pos:
                erase_cell(c, r)
        self.drawn = new

    def draw_field(self):
        # Redraw the whole bottle: settled pieces, viruses and the capsule
        ti_draw.set_color(*EMPTY_COLOR)
        ti_draw.fill_rect(FIELD_X - 1, FIELD_Y - 1, FIELD_W + 1, FIELD_H + 1)
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.board[r][c]
                if cell is not None:
                    draw_cell(c, r, cell[0], cell[1])
        for v in self.viruses:
            v[2] = 0                    # drawn as frame 1 just now
        for c, r, color, part in self.drawn:
            draw_cell(c, r, color, part)

    def pause(self):
        # Hides the bottle and shows PAUSE until [del] is pressed again
        t0 = time.monotonic()
        ti_draw.set_color(*EMPTY_COLOR)
        ti_draw.fill_rect(FIELD_X - 1, FIELD_Y - 1, FIELD_W + 1, FIELD_H + 1)
        mid = FIELD_X + FIELD_W // 2
        y = FIELD_Y + FIELD_H // 2 + 5
        ti_draw.set_color(*TEXT_COLOR)
        ti_draw.draw_text(mid - 5 * CHAR_W // 2, y, "PAUSE")
        while True:
            k = get_key(0)
            if k == K_CLEAR:
                return None
            if del_pressed(k):
                break
        self.draw_field()
        return time.monotonic() - t0

    def move(self, dc, dr):
        cap = self.cap
        if self.fits(cap.col + dc, cap.row + dr, cap.rot):
            self.show(cap.col + dc, cap.row + dr, cap.rot)
            return True
        return False

    def rotate(self, step):
        # step 1 = clockwise, 3 = counterclockwise
        cap = self.cap
        rot = (cap.rot + step) & 3
        for dc in (0, -1):
            if self.fits(cap.col + dc, cap.row, rot):
                self.show(cap.col + dc, cap.row, rot)
                return

    def land(self):
        for c, r, color, part in self.drawn:
            self.board[r][c] = (color, part)
        self.drawn = []
        self.capsules += 1
        if self.capsules % SPEED_UP_EVERY == 0:
            self.fall_time = max(MIN_FALL_TIME, self.fall_time * SPEED_UP)
        # Clear matches, let loose pieces fall, repeat while that makes new
        killed = 0
        while True:
            k = self.clear_matches()
            if k < 0:
                break
            killed += k
            self.settle()
        if killed:
            n = min(killed, SCORE_CAP)
            self.score += SCORE_BASE[self.speed] << (n - 1)
            self.draw_score()
            if self.score > self.top:
                self.top = self.score
                self.draw_top()
            self.draw_virus_count()

    # Matches

    def find_matches(self):
        hit = set()
        b = self.board
        # Horizontal runs
        for r in range(ROWS):
            c = 0
            while c < COLS:
                if b[r][c] is None:
                    c += 1
                    continue
                color = b[r][c][0]
                end = c + 1
                while end < COLS and b[r][end] is not None and b[r][end][0] == color:
                    end += 1
                if end - c >= MATCH:
                    for i in range(c, end):
                        hit.add((i, r))
                c = end
        # Vertical runs
        for c in range(COLS):
            r = 0
            while r < ROWS:
                if b[r][c] is None:
                    r += 1
                    continue
                color = b[r][c][0]
                end = r + 1
                while end < ROWS and b[end][c] is not None and b[end][c][0] == color:
                    end += 1
                if end - r >= MATCH:
                    for i in range(r, end):
                        hit.add((c, i))
                r = end
        return hit

    def clear_matches(self):
        # Returns viruses destroyed, or -1 if nothing matched
        hit = self.find_matches()
        if not hit:
            return -1
        # Show the Clear sprite on every matched piece
        for c, r in hit:
            draw_cell(c, r, self.board[r][c][0], CLEAR)
        time.sleep(CLEAR_TIME)
        # Partners that survive become Remains
        loose = set()
        killed = 0
        for c, r in hit:
            part = self.board[r][c][1]
            if part == VIRUS:
                killed += 1
            elif part in PARTNER:
                dc, dr = PARTNER[part]
                p = (c + dc, r + dr)
                if p not in hit:
                    loose.add(p)
        for c, r in hit:
            self.board[r][c] = None
            erase_cell(c, r)
        for c, r in loose:
            color = self.board[r][c][0]
            self.board[r][c] = (color, SINGLE)
            draw_cell(c, r, color, SINGLE)
        if killed:
            self.viruses = [v for v in self.viruses
                            if self.board[v[1]][v[0]] is not None]
            self.anim_i = 0
        return killed

    # Gravity for loose pieces

    def settle(self):
        # Drop unsupported pieces one row at a time until nothing moves
        while self.settle_step():
            time.sleep(SETTLE_TIME)

    def settle_step(self):
        b = self.board
        moved = False
        # Bottom-up, so each piece moves at most one row per step
        for r in range(ROWS - 2, -1, -1):
            for c in range(COLS):
                cell = b[r][c]
                if cell is None:
                    continue
                part = cell[1]
                if part == SINGLE or part == BOTTOM:
                    if b[r + 1][c] is None:
                        self.drop(c, r)
                        if part == BOTTOM:
                            self.drop(c, r - 1)     # its top half follows
                        moved = True
                elif part == LEFT:
                    if b[r + 1][c] is None and b[r + 1][c + 1] is None:
                        self.drop(c, r)
                        self.drop(c + 1, r)
                        moved = True
                # TOP and RIGHT move with their partner; viruses stay put
        return moved

    def drop(self, c, r):
        # Move the piece at (c, r) down one row
        cell = self.board[r][c]
        self.board[r][c] = None
        self.board[r + 1][c] = cell
        erase_cell(c, r)
        draw_cell(c, r + 1, cell[0], cell[1])

    # Virus animation

    def animate(self, now):
        # Bring a few viruses up to the current frame each call
        vs = self.viruses
        if not vs:
            return
        f = int(now / ANIM_TIME) & 1
        n = 0
        for _ in range(len(vs)):
            if self.anim_i >= len(vs):
                self.anim_i = 0
            v = vs[self.anim_i]
            self.anim_i += 1
            if v[2] != f:
                v[2] = f
                draw_cell(v[0], v[1], self.board[v[1]][v[0]][0], VIRUS + f)
                n += 1
                if n >= ANIM_BATCH:
                    return

    # One stage

    def play(self):
        # Returns "clear", "over" or "quit"
        self.draw_all()
        if not self.viruses:
            return "clear"
        self.spawn()
        last_key = 0
        last_time = 0.0
        down_speed = 0.0
        down_acc = 0.0          # fraction of a row owed
        down_last = -99.0       # time of the last [down] report
        fall_at = time.monotonic() + self.fall_time
        prev = time.monotonic()
        while True:
            now = time.monotonic()
            dt = min(now - prev, MAX_FRAME)
            prev = now
            self.animate(now)
            self.animate_throw(now)

            # Poll the keypad for POLL_TIME so no report waits a whole frame
            rows = 0
            t0 = time.monotonic()
            while True:
                t = time.monotonic()
                k = get_key(0)
                if k and k == last_key and t - last_time < DUP_GAP:
                    k = 0                   # same tap reported twice
                elif k:
                    last_key = k
                    last_time = t
                if k == K_CLEAR:
                    return "quit"
                elif del_pressed(k):
                    held = self.pause()
                    if held is None:
                        return "quit"
                    fall_at += held         # the clock stops while paused
                    self.throw_at += held
                    down_speed = 0.0
                    down_acc = 0.0
                    t0 = prev = time.monotonic()
                elif k == K_LEFT:
                    self.move(-1, 0)
                elif k == K_RIGHT:
                    self.move(1, 0)
                elif k == K_SCND:
                    self.rotate(1)
                elif k == K_MODE:
                    self.rotate(3)
                elif k == K_DOWN:
                    if down_speed == 0.0:
                        rows += 1           # a tap: one row right away
                        down_speed = DOWN_IMPULSE
                    else:
                        down_speed = min(down_speed + DOWN_BOOST, DOWN_MAX)
                    down_last = t
                if t - t0 >= POLL_TIME:
                    break

            now = time.monotonic()
            if now - down_last > HELD_GAP:
                if down_speed:              # let go: glide to a stop
                    down_speed *= math.exp(-dt / DOWN_GLIDE)
                    if down_speed < DOWN_STOP:
                        down_speed = 0.0
                        down_acc = 0.0
            down_acc += down_speed * dt
            n = int(down_acc)
            down_acc -= n
            rows += n
            if now >= fall_at:
                rows += 1                   # gravity

            for _ in range(rows):
                fall_at = time.monotonic() + self.fall_time
                if not self.move(0, 1):
                    self.land()
                    down_acc = 0.0      # speed carries on to the next one
                    if not self.viruses:
                        return "clear"
                    if not self.spawn():
                        return "over"
                    break


def load_top():
    try:
        return int(recall_list(HS_LIST)[0])
    except:
        return 0


def save_top(top):
    try:
        store_list(HS_LIST, [top])
    except:
        pass


def main():
    level = 0
    speed = 1 # Medium default
    top = load_top()
    while True:
        sel = title_screen(level, speed)
        if sel is None:
            break
        level, speed = sel
        start_level = level
        score = 0
        while True:
            game = Game(level, speed, score, top)
            result = game.play()
            score = game.score
            if game.top > top:
                top = game.top
                save_top(top)
            if result == "clear":
                field_message(["STAGE", "CLEAR", "TRY", "NEXT"],
                              panel=STAGE_CLEAR_PANEL)
                level += 1              # keeps going past 20 (84 viruses)
            else:
                if result == "over":
                    field_message(["GAME", "OVER"], panel=GAME_OVER_PANEL)
                break
        level = min(start_level, MAX_START_LEVEL)


main()

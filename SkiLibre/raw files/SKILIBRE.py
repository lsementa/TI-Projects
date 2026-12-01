import ti_draw
import ti_graphics
import ti_image
import random
import time
from ti_system import *
try:
    from micropython import const
except ImportError:
    def const(x):
        return x

# Screen
SCREEN_WIDTH  = const(321)
SCREEN_HEIGHT = const(211)
IMG_RIGHT  = const(320)     # images are kept fully on screen: x + w <= this
IMG_BOTTOM = const(210)
IMG_OFS_Y  = const(30)      # ti_graphics y = ti_draw y + this
CHAR_W  = const(10)
HUD_Y   = const(20)         # HUD text baseline
HUD_H   = const(24)         # no sprite is ever drawn in the HUD's boxes
CX      = const(SCREEN_WIDTH // 2)  # skier top center x (fixed)
SKIER_Y = const(36)         # top of the skier image (fixed)
FEET    = const(28)         # the skier's feet, below SKIER_Y

# Title screen
TITLE_W   = const(245)
TITLE_X   = const((SCREEN_WIDTH - TITLE_W) // 2)
TITLE_Y   = const(12)
HEAD_Y    = const(108)      # "Select a course:"
MENU_Y    = const(136)      # first menu option
MENU_STEP = const(24)

# Colors
BG_COLOR   = (255, 255, 255)
TEXT_COLOR = (0, 0, 0)
KEY_COLOR  = (0, 0, 255)    # key names inside "[...]"
RED_FONT   = (255, 0, 0)

# Key codes
K_SCND  = const(21)
K_DEL   = const(23)
K_LEFT  = const(24)
K_UP    = const(25)
K_RIGHT = const(26)
K_DOWN  = const(34)
K_CLEAR = const(45)
K_ENTER = const(105)
GO_KEYS = (K_ENTER, K_LEFT, K_RIGHT, K_UP, K_DOWN)  # get up after a crash

# Time (s)
SUB_DT    = 0.02        # physics step; collisions are checked every step
MAX_FRAME = 0.25        # longer frames are capped (slows instead of skipping)
TICK      = 0.08        # the skier's speeds are in px per TICK

# Movement. Downhill speed (vy) and sideways speed (vx) are separate. Per turn
# amount (0 straight down, 1 slight, 2 sharp, STOP standing sideways):
#   (down accel, down max, side accel, side ratio)
# vy gains down accel per tick up to down max; |vx| heads for
# side ratio * vy / 2. Either one above its target drops by DECEL per tick
POSE_VEL = ((1.0, 16.0, 0.0, 0.0),
            (1.0, 12.0, 1.0, 1.0),
            (1.0, 6.0, 1.0, 4.0),
            (1.0, 0.0, 1.0, 8.0))
STOP  = const(3)
DECEL = const(2)
PUSH  = const(8)        # standing sideways, a tap that way pushes off
# A [2nd] tap adds BOOST (a share of the pose's down max); it fades per tick
BOOST      = 0.25
BOOST_MAX  = 0.5
BOOST_FADE = 0.016      # one tap lasts about 1.3 s
# In the air: height z rises by vz per tick, vz drops by GRAVITY. Something
# is cleared while z is more than its height
AIR_VEL = (1.0, 20.0, 0.0, 0.0)     # like POSE_VEL
GRAVITY = const(1)
HOP_VZ  = const(6)      # a hop clears rocks and stumps
RAMP_K  = 0.8           # ramp: vz = this * vy (full speed clears tall trees)

# Obstacles. The skier stays put on screen; a camera follows it. For every
# SPAWN_STEP px the camera moves, obstacles are placed just past that edge,
# unless their total area is over the course's limit. Those that leave at the
# sides are kept until SIDE_MARGIN px away, so you can ski back to them
SPAWN_STEP  = const(54)
SIDE_MARGIN = const(120)
AREA        = const((SCREEN_WIDTH + 2 * SIDE_MARGIN) *
                    (SCREEN_HEIGHT + SPAWN_STEP))
SPAWN_TRIES = const(3)      # attempts to find a free spot for each obstacle
MAP_GAP     = const(2)      # min px between obstacles
JUMP_CLEAR  = const(160)    # no hazard this close below a jump ramp

# Race
PX_PER_M   = const(6)
GATE_TIME  = const(5)       # s added per missed gate
CRASH_TIME = const(5)       # s added per crash
RAMP_PTS   = const(10)      # Free-Style points: a jump,
DOG_PTS    = const(5)       # hitting the dog,
OVER_PTS   = const(10)      # clearing something (+ as much per 16 px height)
CRASH_PTS  = const(30)      # and lost in a crash
MSG_TIME   = 1.5            # s a "MISSED +5s" / "+20" message stays up

# Dogs walk right (px/s), a new image every DOG_STEP px at DOG_COUNT per run
DOG_SPEED = const(30)
DOG_STEP  = const(4)
DOG_COUNT = (2, 3)

# Snowboarders ride down, carving left and right (px/s), and turn about every
# BOARD_TURN px. They come in from below, so only while the skier is faster
# (BOARD_MIN_VY px per TICK) at BOARD_COUNT per run
BOARD_SPEED  = const(100)
BOARD_SIDE   = const(60)
BOARD_MIN_VY = const(10)
BOARD_TURN   = (80, 180)
BOARD_COUNT  = (3, 4)

# Yeti. It comes YETI_AFTER m past the finish, a little faster than skiing
# straight down (200 px/s), so it gets you unless you keep using [2nd]. Every
# meter skied in the chase is an escape point
YETI_AFTER = const(300)
YETI_SPEED = const(205)     # px/s
YETI_LEASH = const(360)     # never more px behind than this
YETI_IN    = const(100)     # appears this many px below the skier's feet
YETI_STEP  = 0.12           # s per running image
CHEER_STEP = 0.3            # s per cheering image

# High scores  (0 = none yet), then the best escape points
HS_LIST  = "SKIHS"
ESC_BEST = const(3)
N_BEST   = const(4)


# --- Images -----------------------------------------------------------------
# (name, width, height, hitboxes (x0, y0, x1, y1) inside the image, kind).
# Kinds: 'S' skier, 'H' hazard (crash), 'B' snowboarder (crash), 'G' gate and
# 'D' dog (slow you down), 'J' jump ramp, 'Y' yeti. The skier's hitbox is the
# feet and skis; the body that the yeti grabs comes last

SKI_DOWN = ('SKIDOWN', 15, 32, ((2, 23, 13, 31),), 'S',
            ((2, 2, 13, 31),))
SKI_L1   = ('SKILEFT1', 22, 28, ((3, 19, 19, 27),), 'S',
            ((3, 2, 19, 27),))
SKI_L2   = ('SKILEFT2', 16, 31, ((2, 22, 15, 30),), 'S',
            ((2, 1, 15, 30),))
SKI_L3   = ('SKILEFT', 23, 26, ((1, 18, 22, 26),), 'S',
            ((1, 1, 22, 26),))
SKI_R1   = ('SKIRGHT1', 22, 28, ((3, 19, 19, 27),), 'S',
            ((3, 2, 19, 27),))
SKI_R2   = ('SKIRGHT2', 16, 31, ((1, 22, 14, 30),), 'S',
            ((1, 1, 14, 30),))
SKI_R3   = ('SKIRIGHT', 23, 26, ((1, 18, 22, 26),), 'S',
            ((1, 1, 22, 26),))
SKI_AIR  = ('SKIERJMP', 32, 32, ((11, 23, 22, 31),), 'S',
            ((8, 1, 19, 26),))
CRASH    = ('SKICRASH', 32, 25, (), 'S', ())
# Turn angle -> pose. *2 images are the slight turn, *1 the sharp one
POSES = {-3: SKI_L3, -2: SKI_L1, -1: SKI_L2, 0: SKI_DOWN,
         1: SKI_R2, 2: SKI_R1, 3: SKI_R3}
TRANSPARENT = ('SKIERJMP', 'SKICRASH')
# See-through poses, to redraw the skier over an obstacle or the yeti
OVER = {'SKIDOWN': ('SKIDOWNT',), 'SKILEFT1': ('SKILFT1T',),
        'SKILEFT2': ('SKILFT2T',), 'SKIRGHT1': ('SKIRHT1T',),
        'SKIRGHT2': ('SKIRHT2T',), 'SKILEFT': ('SKILEFTT',),
        'SKIRIGHT': ('SKIRIHTT',)}

# Only a tree's lowest branches and trunk count
TREE_L  = ('SKITREEL', 32, 64, ((4, 50, 28, 56), (12, 56, 21, 64)), 'H')
TREE_S  = ('SKITREES', 28, 32, ((3, 23, 25, 28), (11, 28, 19, 32)), 'H')
ROCK    = ('SKIROCK', 23, 11, ((3, 3, 20, 11),), 'H')
STUMP   = ('SKISTUMP', 16, 11, ((3, 2, 13, 11),), 'H')
JUMP    = ('SKIJUMP', 32, 8, ((0, 0, 32, 8),), 'J')
GATE_L  = ('SKIGATEL', 12, 24, ((0, 0, 12, 24),), 'G')  # pass left of it
GATE_R  = ('SKIGATER', 12, 24, ((0, 0, 12, 24),), 'G')  # pass right of it
DOGS    = (('SKIDOG1', 21, 15, ((1, 2, 17, 15),), 'D'),
           ('SKIDOG2', 21, 15, ((1, 2, 17, 15),), 'D'))
BOARD_L = ('SKISNBRL', 26, 30, ((5, 12, 20, 29),), 'B')
BOARD_R = ('SKISNBRR', 20, 29, ((5, 12, 19, 28),), 'B')

TITLE_IMG = ('SKITITLE', TITLE_W, 70)


def yeti_img(name, w, h):
    # Only the yeti's body catches the skier, not its arms and feet
    return (name, w, h, ((w // 4, h // 5, w - w // 4, h - 4),), 'Y')


YETI_L = (yeti_img('SKIYETL1', 30, 38), yeti_img('SKIYETL2', 25, 43),
          yeti_img('SKIYETL3', 27, 42))
YETI_R = (yeti_img('SKIYETR1', 30, 38), yeti_img('SKIYETR2', 25, 43),
          yeti_img('SKIYETR3', 27, 42))
_GRAB  = yeti_img('SKIYETE1', 32, 41)
_CHOMP = yeti_img('SKIYETE2', 29, 41)
# Caught: (image, seconds), then the cheer loops until a key is pressed
YETI_EAT = ((_GRAB, 0.2), (_CHOMP, 0.2), (_GRAB, 0.2), (_CHOMP, 0.2),
            (yeti_img('SKIYETE3', 29, 41), 0.35),
            (yeti_img('SKIYETE4', 23, 41), 0.35),
            (yeti_img('SKIYETE5', 26, 37), 0.6))
YETI_CHEER = (yeti_img('SKIYET1', 32, 40), yeti_img('SKIYET2', 28, 42))


# --- Courses ----------------------------------------------------------------

FREESTYLE = const(1)        # its index in MENU, COURSES and HELP
MENU = ("Slalom", "Free-Style", "Tree Slalom")
# Per course: (length m, gate spacing px (0 = no gates), gate offset px from
# the middle, clear lane half width px, what spawn() picks from (each entry
# equally likely), area divisor (bigger = sparser), obstacles per SPAWN_STEP)
COURSES = (
    (500, 190, 44, 60, (TREE_L, TREE_S, ROCK, STUMP), 30, 1),
    (800, 0, 0, 0, (JUMP, TREE_L, TREE_S, ROCK, STUMP, JUMP), 30, 1),
    (600, 200, 20, 26, (TREE_L, TREE_S, TREE_S, TREE_L), 18, 2),
)
FREE_SPAWN = (TREE_L, TREE_S, TREE_S, ROCK, STUMP, JUMP)  # after the finish
COURSE_START = const(260)   # world y of the first gate (the skier starts at 0)
COURSE_END   = const(150)   # no gate this close (px) to the finish
PASS_OFS     = const(14)    # the clear lane passes this far beside each gate

HELP_KEYS = ["[<] [>] turn [down] straight",
             "[up] jump  [2nd] faster",
             "[clear] Menu [enter] Start"]
HELP = (
    ["Slalom", "Pass each gate on the side", "its arrow points to.",
     "A missed gate is +5s."],
    ["Free-Style", "Ski off jumps and hop over", "things for points.",
     "A crash is -30 points."],
    ["Tree Slalom", "Weave through the trees,", "pass each gate on the",
     "side its arrow points to."],
)


# --- Drawing ----------------------------------------------------------------

_color = [None]


def color(c):
    if c != _color[0]:
        ti_draw.set_color(c[0], c[1], c[2])
        _color[0] = c


def IMG(e, x, y):
    ti_graphics.drawImage(e[0], x, y + IMG_OFS_Y)


def clip(x, y, w, h):
    # (x, y, w, h) clipped to the screen, or None if nothing is left
    if x < 0:
        w += x
        x = 0
    if y < 0:
        h += y
        y = 0
    if x + w > SCREEN_WIDTH:
        w = SCREEN_WIDTH - x
    if y + h > SCREEN_HEIGHT:
        h = SCREEN_HEIGHT - y
    if w > 0 and h > 0:
        return x, y, w, h
    return None


def px_rect(x, y, w, h):
    # Fill exactly the pixels [x, x+w) x [y, y+h) in the current color
    r = clip(x, y, w, h)
    if r:
        ti_draw.fill_rect(r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1)


def px_clear(x, y, w, h):
    color(BG_COLOR)
    px_rect(x, y, w, h)


def draw_bg():
    ti_image.clear_image()
    _color[0] = None
    for t in HUD_TXT:
        t[0] = None


def draw_keys(x, y, text, c):
    # Draw text with the key names inside "[...]" in KEY_COLOR
    color(c)
    ti_draw.draw_text(x, y, text)
    runs = []
    inside = False
    start = -1
    for i in range(len(text) + 1):
        ch = text[i] if i < len(text) else "]"
        key = inside and ch not in "[]/"
        if ch == "[":
            inside = True
        elif ch == "]":
            inside = False
        if key and start < 0:
            start = i
        elif not key and start >= 0:
            runs.append((start, i))
            start = -1
    for start, end in reversed(runs):
        color(KEY_COLOR)
        ti_draw.draw_text(x, y, text[:end])
        color(c)
        if start:
            ti_draw.draw_text(x, y, text[:start])


# --- Boxes ------------------------------------------------------------------
# A box is (x0, y0, x1, y1) in screen pixels, x1/y1 exclusive

def img_box(e, x, y):
    return (x, y, x + e[1], y + e[2])


def touch(a, b):
    return a is not None and b is not None and \
        a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def touch_any(boxes, b):
    for a in boxes:
        if touch(a, b):
            return True
    return False


def hits(a, ax, ay, b, bx, by, part=3):
    # Do image a at (ax, ay) and image b at (bx, by) collide (hitboxes)?
    # part=5: the skier's body instead of the feet
    for p in a[part]:
        for q in b[3]:
            if (p[0] + ax < q[2] + bx and p[2] + ax > q[0] + bx and
                    p[1] + ay < q[3] + by and p[3] + ay > q[1] + by):
                return True
    return False


def erase(b):
    if b[2] > b[0] and b[3] > b[1]:
        px_clear(b[0], b[1], b[2] - b[0], b[3] - b[1])


def erase_diff(old, new):
    # Erase the part of old that new doesn't cover (call it right after
    # drawing new). Returns the boxes that were erased
    if old is None:
        return []
    if new is None or not touch(old, new):
        erase(old)
        return [old]
    strips = []
    if old[1] < new[1]:
        strips.append((old[0], old[1], old[2], new[1]))
    if old[3] > new[3]:
        strips.append((old[0], new[3], old[2], old[3]))
    y0 = max(old[1], new[1])
    y1 = min(old[3], new[3])
    if old[0] < new[0]:
        strips.append((old[0], y0, new[0], y1))
    if old[2] > new[2]:
        strips.append((new[2], y0, old[2], y1))
    for b in strips:
        erase(b)
    return strips


# --- HUD and messages -------------------------------------------------------

# [text on screen, its x]: left (time or style points), right (distance) and
# middle (messages, the yeti)
HUD_TXT = [[None, 0], [None, 0], [None, 0]]


def meters_left(cam_y, dist):
    return max(0, dist - int(cam_y / PX_PER_M))


def secs_text(secs):
    c = int(secs * 100 + 0.5)
    return str(c // 100) + "." + str(c % 100 // 10) + str(c % 10)


def hud_boxes(left, right, mid):
    boxes = [(0, 0, 8 + len(left) * CHAR_W, HUD_H),
             (SCREEN_WIDTH - 8 - len(right) * CHAR_W, 0, SCREEN_WIDTH, HUD_H)]
    if mid:
        w = len(mid) * CHAR_W // 2 + 4
        boxes.append((CX - w, 0, CX + w, HUD_H))
    return boxes


def draw_hud_text(i, s, x, c=TEXT_COLOR):
    # Redraw HUD text i when it changes. The old text is overdrawn in the
    # background color first
    t = HUD_TXT[i]
    if t[0] == s:
        return
    if t[0]:
        color(BG_COLOR)
        ti_draw.draw_text(t[1], HUD_Y, t[0])
    if s:
        color(c)
        ti_draw.draw_text(x, HUD_Y, s)
    t[0] = s
    t[1] = x


def draw_hud(left, right, mid=""):
    draw_hud_text(0, left, 4)
    draw_hud_text(1, right, SCREEN_WIDTH - 4 - len(right) * CHAR_W)
    draw_hud_text(2, mid, CX - len(mid) * CHAR_W // 2, RED_FONT)


def draw_msg(lines, title_color=None):
    # Centered box with a border, drawn over whatever is on the slope
    # The first line is the title, centered; the rest are left aligned
    w = max([len(t) for t in lines]) * CHAR_W + 24
    h = 22 * len(lines) + 14
    x0 = (SCREEN_WIDTH - w) // 2
    y0 = (SCREEN_HEIGHT - h) // 2
    px_clear(x0, y0, w, h)
    color(TEXT_COLOR)
    px_rect(x0, y0, w, 1)
    px_rect(x0, y0 + h - 1, w, 1)
    px_rect(x0, y0, 1, h)
    px_rect(x0 + w - 1, y0, 1, h)
    y = y0 + 24
    for i, t in enumerate(lines):
        if i == 0:
            x = CX - len(t) * CHAR_W // 2
        else:
            x = x0 + 12
        if "[" in t:
            draw_keys(x, y, t, TEXT_COLOR)
        else:
            color(title_color if i == 0 and title_color else TEXT_COLOR)
            ti_draw.draw_text(x, y, t)
        y += 22


# --- Input ------------------------------------------------------------------

# Polled several times per frame so presses aren't lost during slow frames
# Every [left] / [right] report turns one step, so holding a key keeps turning
I_TURN  = const(0)      # turn steps (- left, + right)
I_DOWN  = const(1)      # [down] presses
I_QUIT  = const(2)      # [clear] pressed
I_PAUSE = const(3)      # [del] presses
I_PREV  = const(4)      # previous key
I_UP    = const(5)      # [up] presses
I_SCND  = const(6)      # [2nd] presses
INP = [0, 0, False, 0, 0, 0, 0]

_last_key = [0]         # for read_key()


def poll():
    k = get_key(0)
    if k == 0:
        INP[I_PREV] = 0
        return
    if k == K_LEFT:
        INP[I_TURN] -= 1
    elif k == K_RIGHT:
        INP[I_TURN] += 1
    elif k == K_DOWN:
        INP[I_TURN] = 0
        INP[I_DOWN] += 1
    elif k != INP[I_PREV]:
        if k == K_CLEAR:
            INP[I_QUIT] = True
        elif k == K_DEL:
            INP[I_PAUSE] += 1
        elif k == K_SCND:
            INP[I_SCND] += 1
        elif k == K_UP:
            INP[I_UP] += 1
    INP[I_PREV] = k


def clear_input():
    INP[I_TURN] = 0
    INP[I_DOWN] = 0
    INP[I_QUIT] = False
    INP[I_PAUSE] = 0
    INP[I_UP] = 0
    INP[I_SCND] = 0


def wait_for(keys):
    prev = get_key(0)
    while True:
        k = get_key(0)
        if k != prev:
            if k == K_CLEAR:
                return False
            if k in keys:
                return True
        prev = k


def read_key():
    while True:
        k = get_key(0)
        if k != _last_key[0]:
            _last_key[0] = k
            if k:
                return k


# --- Title screen -----------------------------------------------------------

def draw_text_centered(y, text, c):
    color(c)
    ti_draw.draw_text(CX - len(text) * CHAR_W // 2, y, text)


def draw_brackets(options, i, c):
    # Draw "[" and "]" around option i
    longest = max(len(t) for t in options)
    x = CX - longest * CHAR_W // 2
    y = MENU_Y + i * MENU_STEP
    color(c)
    ti_draw.draw_text(x - CHAR_W - 6, y, "[")
    ti_draw.draw_text(x + longest * CHAR_W + 6, y, "]")


def title_screen(sel):
    # The title and the course menu, starting on option sel
    draw_bg()
    IMG(TITLE_IMG, TITLE_X, TITLE_Y)
    draw_text_centered(HEAD_Y, "Select a course:", TEXT_COLOR)
    for i, option in enumerate(MENU):
        draw_text_centered(MENU_Y + i * MENU_STEP, option, KEY_COLOR)
    draw_brackets(MENU, sel, TEXT_COLOR)
    _last_key[0] = get_key(0)       # a key still held from the game is old
    while True:
        key = read_key()
        if key == K_CLEAR:
            return None
        if key == K_ENTER:
            return sel
        new_sel = sel
        if key == K_UP and sel > 0:
            new_sel -= 1
        elif key == K_DOWN and sel < len(MENU) - 1:
            new_sel += 1
        if new_sel != sel:
            draw_brackets(MENU, sel, BG_COLOR)
            sel = new_sel
            draw_brackets(MENU, sel, TEXT_COLOR)


# --- High scores ------------------------------------------------------------

def load_best():
    try:
        best = list(recall_list(HS_LIST))
        if len(best) != N_BEST:
            best = [0] * N_BEST
    except:
        best = [0] * N_BEST
    return best


def save_best(best):
    try:
        store_list(HS_LIST, best)
    except:
        pass # no room: the scores just aren't kept


def results(mode, secs, missed, crashes, style, jumps, best):
    # The finish box's lines. Updates and saves best[mode]
    if mode == FREESTYLE:
        if style > best[mode]:
            best[mode] = style
            save_best(best)
        return ["Finish!",
                "Style:   " + str(style),
                "Jumps:   " + str(jumps),
                "Crashes: " + str(crashes),
                "Best:    " + str(best[mode]),
                "[clear] Menu", "[enter] Ski on"]
    total = secs + GATE_TIME * missed + CRASH_TIME * crashes
    total = round(total, 2)
    if best[mode] <= 0 or total < best[mode]:
        best[mode] = total
        save_best(best)
    return ["Finish!",
            "Time:    " + secs_text(total) + "s",
            "Missed:  " + str(missed),
            "Crashes: " + str(crashes),
            "Best:    " + secs_text(best[mode]) + "s",
            "[clear] Menu", "[enter] Ski on"]


# --- Course layout ----------------------------------------------------------

def make_gates(gap, dx, dist):
    # The course's gates, top to bottom: (world x, world y, image). They
    # alternate left of the middle (pass left) and right (pass right)
    gates = []
    if gap:
        y = COURSE_START
        left = True
        end = dist * PX_PER_M - COURSE_END
        while y < end:
            e = GATE_L if left else GATE_R
            cx = CX - dx if left else CX + dx
            gates.append((cx - e[1] // 2, y, e))
            y += gap
            left = not left
    return gates


def lane_points(gates):
    # The middle of the clear lane: (world x, world y) points, from above the
    # first gate, just beside each gate on its pass side, to below the last
    pts = []
    if gates:
        pts.append((CX, gates[0][1] - 150))
        for x, y, e in gates:
            px = x - PASS_OFS if e is GATE_L else x + e[1] + PASS_OFS
            pts.append((px, y + e[2]))
        pts.append((pts[-1][0], pts[-1][1] + 100))
    return pts


def in_lane(pts, w, x0, y0, x1, y1):
    # Does the world box (x0, y0)-(x1, y1) reach within w px of the lane?
    if not pts or y1 < pts[0][1] or y0 > pts[-1][1]:
        return False
    lo = None
    hi = None
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        if by < y0 or ay > y1:
            continue
        for yy in (max(ay, y0), min(by, y1)):
            xx = ax + (bx - ax) * (yy - ay) / (by - ay)
            if lo is None or xx < lo:
                lo = xx
            if hi is None or xx > hi:
                hi = xx
    return lo is not None and x0 < hi + w and x1 > lo - w


def spread(counts, dist):
    # Where (cam_y) the dogs or snowboarders come
    n = random.choice(counts)
    part = (dist * PX_PER_M - 2 * COURSE_START) // n
    return [COURSE_START + i * part + random.randint(0, part // 2)
            for i in range(n)]


# --- Obstacles --------------------------------------------------------------

def spot_free(obstacles, e, x, y, skip=None):
    # No overlap with another obstacle, and no hazard in the
    # path just below a jump ramp
    box = (x - MAP_GAP, y - MAP_GAP, x + e[1] + MAP_GAP, y + e[2] + MAP_GAP)
    for ob in obstacles:
        if ob is skip:
            continue
        oe = ob[2]
        if touch(box, img_box(oe, ob[0], ob[1])):
            return False
        if (e is JUMP and oe[4] == 'H') or (oe is JUMP and e[4] == 'H'):
            if e is JUMP:
                jx, jy, hx, hy, hw = x, y, ob[0], ob[1], oe[1]
            else:
                jx, jy, hx, hy, hw = ob[0], ob[1], x, y, e[1]
            gap = hy - (jy + JUMP[2])
            if (0 <= gap < JUMP_CLEAR and hx < jx + JUMP[1] + 16 and
                    hx + hw > jx - 16):
                return False
    return True


def spawn(obstacles, side, cam_x, cam_y, table, max_area, pts, lane_w):
    # One obstacle, if there is room, at a random spot just past the screen
    # edge side (0 bottom, -1 left, 1 right) of a camera at (cam_x, cam_y),
    # clear of the gates' lane.
    # Obstacle: [world x, world y, image, drawn box or None, hit, dog step]
    # (a snowboarder has three more: [..., side step, px to its next turn,
    # harmless: the skier just crashed, until it is ahead of the skier])
    area = 0
    for ob in obstacles:
        area += ob[2][1] * ob[2][2]
    if area > max_area:
        return False
    e = random.choice(table)
    cx = int(cam_x)
    cy = int(cam_y)
    for _ in range(SPAWN_TRIES):
        if side == 0:
            x = cx + random.randint(0, IMG_RIGHT - e[1])
            y = cy + IMG_BOTTOM + random.randint(0, SPAWN_STEP)
        else:
            if side > 0:
                x = cx + IMG_RIGHT + random.randint(0, SPAWN_STEP)
            else:
                x = cx - e[1] - random.randint(0, SPAWN_STEP)
            y = cy + random.randint(HUD_H, IMG_BOTTOM + SPAWN_STEP)
        if in_lane(pts, lane_w, x, y, x + e[1], y + e[2]):
            continue
        if spot_free(obstacles, e, x, y):
            obstacles.append([x, y, e, None, False, 0.0])
            return True
    return False


def have(obstacles, kind):
    for ob in obstacles:
        if ob[2][4] == kind:
            return True
    return False


def hazard_at(obstacles, e, cam_x, cam_y):
    # Does skier image e (in its usual spot) touch a hazard?
    icx = int(cam_x // 1)
    icy = int(cam_y // 1)
    sx = CX - e[1] // 2
    for ob in obstacles:
        if ob[2][4] == 'H' and hits(e, sx, SKIER_Y, ob[2],
                                    ob[0] - icx, ob[1] - icy):
            return True
    return False


def move_dogs(obstacles, dt):
    # Each dog walks right while the way is free, changing image as it goes
    for ob in obstacles:
        if ob[2][4] == 'D':
            ob[5] += DOG_SPEED * dt
            n = int(ob[5])
            if n:
                ob[5] -= n
                if spot_free(obstacles, ob[2], ob[0] + n, ob[1], ob):
                    ob[0] += n
                    ob[2] = DOGS[ob[0] // DOG_STEP % 2]
                else:
                    ob[5] = 0.0


def move_boarders(obstacles, dt, cam_x):
    # Each snowboarder rides down, carving. It turns the other way when its
    # way is blocked or it leaves the screen, and slides sideways along
    # something until it is past it
    for ob in obstacles:
        if ob[2][4] != 'B':
            continue
        ob[5] += BOARD_SPEED * dt
        ob[6] += BOARD_SIDE * dt
        m = int(ob[5])
        n = int(ob[6])
        ob[5] -= m
        ob[6] -= n
        if not m and not n:
            continue
        ob[7] -= m
        e = ob[2]
        if ob[0] < cam_x:
            e = BOARD_R
        elif ob[0] + e[1] > cam_x + IMG_RIGHT:
            e = BOARD_L
        elif ob[7] <= 0:
            e = BOARD_L if e is BOARD_R else BOARD_R
        if ob[7] <= 0:
            ob[7] = random.randint(BOARD_TURN[0], BOARD_TURN[1])
        back = BOARD_L if e is BOARD_R else BOARD_R
        for t, dy in ((e, m), (back, m), (e, 0), (back, 0)):
            # The image is turned around its middle
            x = ob[0] + (ob[2][1] - t[1]) // 2 + (n if t is BOARD_R else -n)
            if spot_free(obstacles, t, x, ob[1] + dy, ob):
                ob[0] = x
                ob[1] += dy
                ob[2] = t
                break


# --- Skier ------------------------------------------------------------------

def approach(v, goal, up, k):
    # v moved toward goal: up by up per tick, down by DECEL, over k ticks
    if v > goal:
        return max(goal, v - DECEL * k)
    return min(goal, v + up * k)


def skier_img(angle, dead, z):
    if dead:
        return CRASH
    if z > 0:
        return SKI_AIR
    return POSES[angle]


def skier_pose(angle, dead, z):
    # (image, x, y) of the skier
    e = skier_img(angle, dead, z)
    x = min(max(CX - e[1] // 2, 0), IMG_RIGHT - e[1])
    return e, x, SKIER_Y


# --- Sprites over obstacles -------------------------------------------------
# live is the obstacles on screen: (obstacle, x, y, box)

def on_screen(box, hud):
    # Sprites are drawn only while fully on screen and clear of the HUD
    return box[0] >= 0 and box[1] >= 0 and box[2] <= IMG_RIGHT and \
        box[3] <= IMG_BOTTOM and not touch_any(hud, box)


def redraw(strips, live):
    # Redraw the obstacles that strips touch
    for ob, ox, oy, b in live:
        if touch_any(strips, b):
            IMG(ob[2], ox, oy)


def redraw_skier(strips, live, se, sbox):
    # Redraw the skier if strips, or obstacles redrawn for them, covered it
    for ob, ox, oy, b in live:
        if touch_any(strips, b):
            strips.append(b)
    if touch_any(strips, sbox):
        IMG(se, sbox[0], sbox[1])


def show(e, cx, by, old, boxes, live):
    # Draw image e (the yeti or a snowboarder) with its feet (bottom center)
    # at (cx, by), replacing the one in box old (None: first, clear boxes
    # instead). Obstacles the erase cuts into are redrawn. Returns its box
    x = min(max(cx - e[1] // 2, 0), IMG_RIGHT - e[1])
    y = min(max(by - e[2], 0), IMG_BOTTOM - e[2])
    box = img_box(e, x, y)
    if old is None:
        strips = [b for b in boxes if b]
        for b in strips:
            erase(b)
        IMG(e, x, y)
    else:
        IMG(e, x, y)
        strips = erase_diff(old, box)
    again = False
    for ob, ox, oy, b in live:
        if touch_any(strips, b):
            IMG(ob[2], ox, oy)
            again = again or touch(b, box)
    if again:
        IMG(e, x, y)        # on top of the obstacles just redrawn
    return box


def crash_wait(obstacles, live, cam_x, icx, icy, se, sbox, hud):
    # The skier (crash image se in sbox) is down, until [enter] or an arrow
    # key: True, or [clear]: False. A snowboarder rides on meanwhile, until
    # it is off the bottom of the screen
    boards = [ob for ob in obstacles if ob[2][4] == 'B']
    still = [item for item in live if item[0][2][4] != 'B']
    prev = get_key(0)
    last = time.monotonic()
    while True:
        k = get_key(0)
        if k != prev:
            if k == K_CLEAR:
                return False
            if k in GO_KEYS:
                return True
        prev = k
        if not boards:
            continue
        now = time.monotonic()
        dt = min(now - last, MAX_FRAME)
        last = now
        move_boarders(obstacles, dt, cam_x)
        left = []
        for ob in boards:
            e = ob[2]
            old = ob[3]
            box = img_box(e, ob[0] - icx, ob[1] - icy)
            if box[1] < IMG_BOTTOM:
                left.append(ob)
            if not on_screen(box, hud):
                box = None
            if box == old:
                continue
            strips = [b for b in (old, box) if b]
            if box:
                show(e, box[0] + e[1] // 2, box[3], old, (), still)
            else:
                erase(old)
                redraw(strips, still)
            ob[3] = box
            redraw_skier(strips, still, se, sbox)
        boards = left


# --- Yeti -------------------------------------------------------------------

def yeti_frame(face, t):
    # The running yeti's image: facing right (face > 0) or left, t s in
    return (YETI_R if face > 0 else YETI_L)[int(t / YETI_STEP) % 3]


def yeti_crash(px, py, face, yt, ybox, se, sbox, live, left_s, dist_s):
    # The skier (crash image se in sbox) is down while the yeti, its feet at
    # (px, py) on screen, keeps coming. Returns (what happened, px, py, ybox):
    # 'U' up again ([enter] or an arrow key), 'Q' quit ([clear]), 'E' eaten
    tx = CX
    ty = SKIER_Y + SKI_DOWN[2]
    sx = CX - SKI_DOWN[1] // 2
    old_e = None
    prev = get_key(0)
    last = time.monotonic()
    while True:
        k = get_key(0)
        if k != prev:
            if k == K_CLEAR:
                return 'Q', px, py, ybox
            if k in GO_KEYS:
                return 'U', px, py, ybox
        prev = k
        now = time.monotonic()
        dt = min(now - last, MAX_FRAME)
        last = now
        dx = tx - px
        dy = ty - py
        d = (dx * dx + dy * dy) ** 0.5
        step = YETI_SPEED * dt
        if d > step:
            px += dx * step / d
            py += dy * step / d
            d -= step
        else:
            px = tx
            py = ty
            d = 0
        if dx > 4:
            face = 1
        elif dx < -4:
            face = -1
        yt += dt
        e = yeti_frame(face, yt)
        ix = int(px // 1)
        iy = int(py // 1)
        mid = "YETI " + str(int(d / PX_PER_M)) + "m"
        box = img_box(e, ix - e[1] // 2, iy - e[2])
        strips = []
        if on_screen(box, hud_boxes(left_s, dist_s, mid)):
            if box != ybox or e is not old_e:
                strips = [box]
                if ybox:
                    strips.append(ybox)
                show(e, ix, iy, ybox, (), live)
                ybox = box
                old_e = e
        elif ybox:
            strips = [ybox]
            erase(ybox)
            ybox = None
            old_e = None
            redraw(strips, live)
        if strips:
            redraw_skier(strips, live, se, sbox)
        draw_hud(left_s, dist_s, mid)
        if hits(SKI_DOWN, sx, SKIER_Y, e, ix - e[1] // 2, iy - e[2], 5):
            return 'E', px, py, ybox


def yeti_eats(cx, by, boxes, live):
    imgs = [e for e, secs in YETI_EAT] + list(YETI_CHEER)
    w = max([e[1] for e in imgs])
    h = max([e[2] for e in imgs])
    area = (cx - w // 2, by - h, cx - w // 2 + w, by)
    boxes = list(boxes) + [item[3] for item in live if touch(item[3], area)]
    live = [item for item in live if not touch(item[3], area)]
    old = None
    for e, secs in YETI_EAT:
        old = show(e, cx, by, old, boxes, live)
        t = time.monotonic()
        while time.monotonic() - t < secs:
            poll()
    prev = get_key(0)
    i = 0
    while True:
        old = show(YETI_CHEER[i % 2], cx, by, old, boxes, live)
        i += 1
        t = time.monotonic()
        while time.monotonic() - t < CHEER_STEP:
            k = get_key(0)
            if k != prev and (k in GO_KEYS or k == K_CLEAR):
                return
            prev = k


# --- Game -------------------------------------------------------------------

def run_game(mode, best):
    # One run down course mode. Returns when the player goes back to the
    # title: [clear], or the yeti got the skier
    dist, gap, dx, lane_w, table, div, per = COURSES[mode]
    fs = mode == FREESTYLE
    gates = make_gates(gap, dx, dist)
    pts = lane_points(gates)
    max_area = AREA // div
    dog_at = spread(DOG_COUNT, dist)
    board_at = spread(BOARD_COUNT, dist)

    draw_bg()
    draw_hud("Style 0" if fs else "Time 0s", str(dist) + "m")
    draw_msg(HELP[mode] + HELP_KEYS, RED_FONT)
    if not wait_for((K_ENTER,)):
        return
    clear_input()

    angle      = 0
    cam_x      = 0.0        # world position of the screen's top left corner
    cam_y      = 0.0
    obstacles  = []
    acc_x      = 0.0        # camera movement not yet answered with a spawn
    acc_y      = 0.0
    shown      = (0, 0)     # camera pixel position at the last draw
    next_in    = 0          # next gate to put on the slope
    next_pass  = 0          # next gate to ski past
    secs       = 0.0        # run time so far (pauses and crash waits excluded)
    crashes    = 0
    missed     = 0
    style      = 0
    jumps      = 0
    msg        = ["", 0.0]  # middle HUD message and when it goes
    vx         = 0.0        # px per TICK
    vy         = 0.0
    z          = 0.0        # height above the snow (px)
    vz         = 0.0
    boost      = 0.0        # extra speed from tapping [2nd]
    dead       = False      # crashed: shown until a key is pressed
    finished   = False      # past the finish line, skiing on
    yeti_at    = 0.0        # cam_y where the yeti comes
    old_e      = None
    old_sbox   = None
    yeti       = False      # the yeti is chasing
    ycx        = 0.0        # world position of the yeti's feet
    ycy        = 0.0
    yface      = 1          # 1 running right, -1 left
    yt         = 0.0        # yeti running clock (s)
    eaten      = False
    esc_y      = 0.0        # cam_y where the chase began (escape points)
    old_ye     = None
    old_ybox   = None
    redraw_all = True       # the help box is on screen

    last = time.monotonic()

    while True:
        poll()
        if INP[I_QUIT]:
            return

        if INP[I_PAUSE]:
            INP[I_PAUSE] = 0
            draw_msg(["PAUSED", "[del] to resume"])
            while not INP[I_PAUSE] and not INP[I_QUIT]:
                poll()
            if INP[I_QUIT]:
                return
            INP[I_PAUSE] = 0
            INP[I_SCND] = 0
            redraw_all = True
            last = time.monotonic()

        if redraw_all:
            redraw_all = False
            draw_bg()
            for ob in obstacles:
                ob[3] = None
            old_e = None
            old_sbox = None
            old_ye = None
            old_ybox = None

        # [up] hops, from the snow
        if INP[I_UP]:
            INP[I_UP] = 0
            if z == 0 and not dead:
                vz = HOP_VZ
                z = 0.01

        # Steering: [down] points straight downhill, each arrow report turns
        # Standing sideways, a tap further the same way pushes off that way
        new_angle = angle
        if INP[I_DOWN]:
            new_angle = 0
            INP[I_DOWN] = 0
        pushes = 0
        d = 1 if INP[I_TURN] > 0 else -1
        for _ in range(abs(INP[I_TURN])):
            if new_angle == STOP * d:
                pushes += 1
            elif abs(new_angle + d) <= STOP:
                new_angle += d
        INP[I_TURN] = 0
        if not dead and z == 0:
            angle = new_angle
            if pushes:
                vx = min(vx + PUSH, PUSH) if d > 0 else max(vx - PUSH, -PUSH)

        now = time.monotonic()
        dt = min(now - last, MAX_FRAME)
        last = now
        # Each [2nd] tap gives a boost, on the snow
        if INP[I_SCND]:
            if z == 0 and not dead:
                down_max = POSE_VEL[abs(angle)][1]
                boost = min(boost + BOOST * INP[I_SCND], BOOST_MAX)
                vy = max(vy, min(vy + BOOST * down_max * INP[I_SCND],
                                 down_max * (1 + boost)))
            INP[I_SCND] = 0
        if not dead and not finished:
            secs += dt
        move_dogs(obstacles, dt)
        move_boarders(obstacles, dt, cam_x)
        for ob in obstacles:
            # Ahead of the skier again after a crash: it can be hit again
            if ob[2][4] == 'B' and ob[1] >= cam_y + SKIER_Y + SKI_AIR[2]:
                ob[8] = False

        # Physics in small steps so nothing tunnels through at low fps
        steps = int(dt / SUB_DT) + 1
        h = dt / steps
        k = h / TICK            # ticks per step
        e = skier_img(angle, False, z)
        pts_on = fs and not finished    # style points only until the finish
        for _ in range(steps):
            if z > 0:
                # In the air: up and down, sideways speed bleeds off
                down_acc, down_max, side_acc, side_ratio = AIR_VEL
                s = 1 if vx > 0 else -1
                vz -= GRAVITY * k
                z += vz * k
                if z <= 0:
                    z = 0.0         # landed, pointing straight down
                    vz = 0.0
                    angle = 0
            else:
                down_acc, down_max, side_acc, side_ratio = POSE_VEL[abs(angle)]
                if angle:
                    s = 1 if angle > 0 else -1
                else:
                    s = 1 if vx > 0 else -1
            if boost:
                down_max *= 1 + boost
                boost = max(0.0, boost - BOOST_FADE * k)
            # Sideways speed, measured the way the skis point (straight
            # down: the way the skier is drifting), heads for a share of
            # the downhill speed; downhill speed heads for the pose's max
            side_goal = side_ratio * max(vy, 0.0) / 2
            vx = s * approach(s * vx, side_goal, side_acc, k)
            vy = approach(vy, down_max, down_acc, k)
            mx = vx * k
            my = vy * k
            cam_x += mx
            cam_y += my
            acc_x += mx
            acc_y += my

            # Collisions
            e = skier_img(angle, False, z)
            icx = int(cam_x // 1)
            icy = int(cam_y // 1)
            sx = CX - e[1] // 2
            for ob in obstacles:
                oe = ob[2]
                oy = ob[1] - icy
                if oy >= SKIER_Y + e[2] or oy + oe[2] <= SKIER_Y:
                    continue
                if not hits(e, sx, SKIER_Y, oe, ob[0] - icx, oy):
                    continue
                kind = oe[4]
                if kind == 'J':
                    if z == 0 and vy > 0 and not ob[4]:
                        ob[4] = True
                        vz = max(HOP_VZ, min(vy, AIR_VEL[1]) * RAMP_K)
                        z = 0.01
                        jumps += 1
                        if pts_on:
                            style += RAMP_PTS
                            msg = ["+" + str(RAMP_PTS), now + MSG_TIME]
                elif z > oe[2]:
                    # Over it: points the first time
                    if not ob[4]:
                        ob[4] = True
                        if pts_on and kind != 'G':
                            p = OVER_PTS * (1 + oe[2] // 16)
                            style += p
                            msg = ["+" + str(p), now + MSG_TIME]
                elif kind == 'B' and ob[8]:
                    pass            # riding away from the crash
                elif kind == 'H' or kind == 'B':
                    dead = True     # crashed, right where it is
                    break
                elif not ob[4]:
                    # A gate or the dog
                    ob[4] = True
                    vy /= 2
                    if pts_on and kind == 'D':
                        style += DOG_PTS
                        msg = ["+" + str(DOG_PTS), now + MSG_TIME]
            if dead:
                z = 0.0
                vz = 0.0
                if pts_on:
                    style = max(0, style - CRASH_PTS)
                    msg = ["-" + str(CRASH_PTS), now + MSG_TIME]

            # The yeti: comes in from one side, then heads straight for the
            # skier's feet
            tx = cam_x + CX
            ty = cam_y + SKIER_Y + e[2]
            if not yeti and finished and cam_y >= yeti_at:
                yeti = True
                esc_y = cam_y
                # Pops up just inside one side of the screen, a little
                # below the skier, so it's seen before it falls behind
                yface = random.choice((-1, 1))
                ycx = tx - yface * (CX - 20)
                ycy = ty + YETI_IN
            if yeti and not dead:
                ydx = tx - ycx
                ydy = ty - ycy
                yd = (ydx * ydx + ydy * ydy) ** 0.5
                if yd > YETI_LEASH:     # never too far behind
                    ycx = tx - ydx * YETI_LEASH / yd
                    ycy = ty - ydy * YETI_LEASH / yd
                    yd = YETI_LEASH
                step = YETI_SPEED * h
                if yd > step:
                    ycx += ydx * step / yd
                    ycy += ydy * step / yd
                else:
                    ycx = tx
                    ycy = ty
                if ydx > 4:
                    yface = 1
                elif ydx < -4:
                    yface = -1
                yt += h
                ye = yeti_frame(yface, yt)
                if hits(e, sx, SKIER_Y, ye, int(ycx) - icx - ye[1] // 2,
                        int(ycy) - icy - ye[2], 5):
                    eaten = True
            if dead or eaten or \
                    (not finished and meters_left(cam_y, dist) == 0):
                break
            poll()

        # Gates skied past: on the wrong side is a miss
        fy = cam_y + SKIER_Y + FEET
        while next_pass < len(gates) and \
                fy >= gates[next_pass][1] + gates[next_pass][2][2]:
            gx, gy, ge = gates[next_pass]
            next_pass += 1
            if (ge is GATE_L) != (cam_x + CX < gx + ge[1] / 2):
                missed += 1
                msg = ["MISSED +" + str(GATE_TIME) + "s", now + MSG_TIME]

        # Gates go on the slope a little before the random obstacles there,
        # so those keep clear of them
        while next_in < len(gates) and \
                gates[next_in][1] < cam_y + IMG_BOTTOM + 2 * SPAWN_STEP:
            gx, gy, ge = gates[next_in]
            obstacles.append([gx, gy, ge, None, False, 0.0])
            next_in += 1

        # New obstacles past the edges the camera is moving towards
        if finished:
            tbl, area, n = FREE_SPAWN, AREA // 30, 1
        else:
            tbl, area, n = table, max_area, per
        while acc_y >= SPAWN_STEP:
            acc_y -= SPAWN_STEP
            for _ in range(n):
                spawn(obstacles, 0, cam_x, cam_y, tbl, area, pts, lane_w)
        while acc_x >= SPAWN_STEP:
            acc_x -= SPAWN_STEP
            for _ in range(n):
                spawn(obstacles, 1, cam_x, cam_y, tbl, area, pts, lane_w)
        while acc_x <= -SPAWN_STEP:
            acc_x += SPAWN_STEP
            for _ in range(n):
                spawn(obstacles, -1, cam_x, cam_y, tbl, area, pts, lane_w)
        # The next dog, once its spot is reached and the last one is gone
        if dog_at and cam_y >= dog_at[0] and not finished:
            if not have(obstacles, 'D') and \
                    spawn(obstacles, 0, cam_x, cam_y, (DOGS[0],), AREA, pts,
                          lane_w):
                dog_at.pop(0)
        # The next snowboarder, likewise; the gates' lane is no safe place
        if board_at and cam_y >= board_at[0] and not finished and \
                not dead and vy >= BOARD_MIN_VY:
            if not have(obstacles, 'B') and \
                    spawn(obstacles, 0, cam_x, cam_y, (BOARD_L,), AREA, (), 0):
                board_at.pop(0)
                ob = obstacles[-1]
                ob.extend([0.0, random.randint(BOARD_TURN[0], BOARD_TURN[1]),
                           False])
                if ob[0] < cam_x + CX:
                    ob[2] = BOARD_R     # towards the skier

        # --- Draw ---
        icx = int(cam_x // 1)
        icy = int(cam_y // 1)
        meters = meters_left(cam_y, dist)
        if yeti:
            left_s = "Escape " + str(int((cam_y - esc_y) / PX_PER_M))
        elif fs:
            left_s = "Style " + str(style)
        else:
            left_s = "Time " + str(int(secs + GATE_TIME * missed +
                                       CRASH_TIME * crashes)) + "s"
        if finished:
            dist_s = str(int(cam_y / PX_PER_M)) + "m"
        else:
            dist_s = str(meters) + "m"
        mid_s = ""
        if yeti:
            ydx = cam_x + CX - ycx
            ydy = cam_y + SKIER_Y + e[2] - ycy
            mid_s = "YETI " + str(int((ydx * ydx + ydy * ydy) ** 0.5
                                      / PX_PER_M)) + "m"
        elif msg[0] and now < msg[1]:
            mid_s = msg[0]
        hud = hud_boxes(left_s, dist_s, mid_s)
        gone = []
        keep = []
        live = []
        for ob in obstacles:
            x = ob[0] - icx
            y = ob[1] - icy
            if y < 0 or x + ob[2][1] < -SIDE_MARGIN or \
                    x > SCREEN_WIDTH + SIDE_MARGIN or \
                    (ob[2][4] == 'B' and y > IMG_BOTTOM + SPAWN_STEP):
                if ob[3]:
                    gone.append(ob[3])  # leaves at the top / too far off
                continue
            keep.append(ob)
            box = img_box(ob[2], x, y)
            if on_screen(box, hud):
                live.append((ob, x, y, box))
            elif ob[3]:
                gone.append(ob[3])      # off the side / under the HUD
                ob[3] = None
        obstacles = keep

        se, sx, y = skier_pose(angle, dead, z)
        sbox = img_box(se, sx, y)
        see_through = se[0] in TRANSPARENT

        ye = None
        ybox = None
        if yeti:
            fe = yeti_frame(yface, yt)
            b = img_box(fe, int(ycx) - icx - fe[1] // 2,
                        int(ycy) - icy - fe[2])
            if on_screen(b, hud):
                ye = fe
                ybox = b

        # Dirty = every box an obstacle is drawn into or erased from
        draw = []
        dirty = list(gone)
        for item in live:
            ob, ox, oy, box = item
            if box != ob[3] or touch_any(gone, box):
                draw.append(item)
                dirty.append(box)
                if ob[3]:
                    dirty.append(ob[3])

        # Order: skier, then obstacles, then the skier again if an obstacle
        # was drawn over it, then the HUD. Every image is drawn at its new
        # spot first, then the strip it left behind is erased, so nothing
        # flickers. Obstacles go front to back along the way they move (the
        # sort); one that a later strip still cuts into is redrawn at the end
        for b in gone:
            erase(b)
        poll()
        skier_new = se is not old_e or sbox != old_sbox
        if skier_new:
            if see_through:
                # It doesn't hide the skier it replaces: clear that first.
                # It is drawn last, on top of everything
                strips = [old_sbox] if old_sbox else []
                for b in strips:
                    erase(b)
            else:
                IMG(se, sx, y)
                strips = erase_diff(old_sbox, sbox)
                # Its white background hid what it overlaps: redraw that
                # below, then the see-through skier on top
                for item in live:
                    if touch(item[3], sbox):
                        strips.append(sbox)
                        break
                if touch(ybox, sbox):
                    dirty.append(sbox)
            old_e, old_sbox = se, sbox
            # The erase cut into an obstacle right beside the skier: redraw below
            for item in live:
                if item not in draw and touch_any(strips, item[3]):
                    draw.append(item)
                    dirty.append(item[3])
        # The yeti, the same way
        yeti_new = ye is not old_ye or ybox != old_ybox
        if yeti_new:
            if ye:
                IMG(ye, ybox[0], ybox[1])
            strips = erase_diff(old_ybox, ybox)
            old_ye, old_ybox = ye, ybox
            dirty.extend(strips)
            for item in live:
                if item not in draw and touch_any(strips, item[3]):
                    draw.append(item)
                    dirty.append(item[3])
        poll()
        # How far the slope scrolled since the last frame
        fdx = icx - shown[0]
        fdy = icy - shown[1]
        shown = (icx, icy)
        # The obstacles at the skier go last, so it is whole again right after
        far = []
        near = []
        for item in draw:
            if touch(item[3], sbox) or touch(item[0][3], sbox):
                near.append(item)
            else:
                far.append(item)
        far.sort(key=lambda item: item[1] * fdx + item[2] * fdy)  # see above
        near.sort(key=lambda item: item[1] * fdx + item[2] * fdy)
        n_far = len(far)
        draw = far + near
        # The strip an obstacle leaves is its old box minus its new one, and
        # new boxes never overlap, so it cuts an earlier obstacle exactly when
        # its old box touches that obstacle's new box
        cut = [False] * len(draw)
        for i in range(len(draw)):
            ob, ox, oy, box = draw[i]
            old = ob[3]
            IMG(ob[2], ox, oy)
            erase_diff(old, box)
            ob[3] = box
            if old and (fdx or i >= n_far or ob[2][4] in 'DB'):
                o0, o1, o2, o3 = old
                for j in range(i):
                    b = draw[j][3]
                    if o0 < b[2] and o2 > b[0] and o1 < b[3] and o3 > b[1]:
                        cut[j] = True
            poll()
        for i in range(n_far, len(draw)):
            if cut[i]:
                ob, ox, oy, box = draw[i]
                IMG(ob[2], ox, oy)
        # The skier, on top of the obstacles and yeti: right away, unless the
        # yeti is at the skier too and has to be drawn first
        top = se
        if se[0] in OVER:
            for item in live:
                if touch(item[3], sbox):
                    top = OVER[se[0]]
                    break
            if touch(ybox, sbox):
                top = OVER[se[0]]
        wait_yeti = touch(ybox, sbox)
        if not wait_yeti and ((skier_new and see_through) or
                              touch_any(dirty, sbox)):
            IMG(top, sx, y)
        poll()
        for i in range(n_far):
            if cut[i]:
                ob, ox, oy, box = draw[i]
                IMG(ob[2], ox, oy)
                poll()
        if ye:
            if touch_any(dirty, ybox):
                IMG(ye, ybox[0], ybox[1])   # on top of the obstacles
                yeti_new = True
            if yeti_new:
                dirty.append(ybox)
        if wait_yeti and ((skier_new and see_through) or
                          touch_any(dirty, sbox)):
            IMG(top, sx, y)

        draw_hud(left_s, dist_s, mid_s)

        if dead and yeti and not eaten:
            # Crashed in the chase: the yeti doesn't wait
            if INP[I_QUIT]:
                return
            end, px, py, ybox = yeti_crash(ycx - icx, ycy - icy, yface, yt,
                                           ybox, se, sbox, live, left_s,
                                           dist_s)
            if end == 'Q':
                return
            eaten = end == 'E'
            ycx = px + icx
            ycy = py + icy

        if eaten:
            yeti_eats(CX, SKIER_Y + se[2], (sbox, ybox), live)
            esc = int((cam_y - esc_y) / PX_PER_M)
            if esc > best[ESC_BEST]:
                best[ESC_BEST] = esc
                save_best(best)
            draw_msg(["Caught by the yeti!",
                      "Escape: " + str(esc),
                      "Best:   " + str(best[ESC_BEST]),
                      "[clear] Menu"], RED_FONT)
            wait_for((K_ENTER,))
            return

        if not finished and meters == 0:
            # The finish: the result, then ski on (the yeti is coming) or
            # back to the title
            draw_msg(results(mode, secs, missed, crashes, style, jumps, best),
                     RED_FONT)
            if INP[I_QUIT] or not wait_for((K_ENTER,)):
                return
            finished = True
            yeti_at = cam_y + YETI_AFTER * PX_PER_M
            clear_input()
            redraw_all = True
            last = time.monotonic()

        if dead:
            # Show the crash until [enter] or an arrow key (with the yeti
            # coming, yeti_crash did that), then carry on: the camera moves
            # down until the skier's spot is clear
            if not yeti and (INP[I_QUIT] or not crash_wait(
                    obstacles, live, cam_x, icx, icy, se, sbox, hud)):
                return
            if not finished:
                crashes += 1
            # A snowboarder rides on: harmless until it is past the skier
            for ob in obstacles:
                if ob[2][4] == 'B':
                    ob[8] = True
            shift = 0
            for _ in range(50):
                if not hazard_at(obstacles, SKI_DOWN, cam_x, cam_y + shift):
                    break
                shift += 4
            # The slope the camera skips over gets its obstacles
            y0 = cam_y
            while y0 + SPAWN_STEP <= cam_y + shift:
                y0 += SPAWN_STEP
                spawn(obstacles, 0, cam_x, y0, tbl, area, pts, lane_w)
            cam_y += shift
            esc_y += shift      # no escape points for the skipped slope
            ycy += shift        # ...and no lead on the yeti
            dead = False
            angle = 0
            vx = 0.0
            vy = 0.0
            boost = 0.0
            clear_input()
            redraw_all = True
            last = time.monotonic()


def main():
    best = load_best()
    sel = 0
    while True:
        mode = title_screen(sel)
        if mode is None:
            break
        sel = mode
        run_game(mode, best)
    draw_bg()


main()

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

# --- Screen ---
SCREEN_W = const(321)
SCREEN_H = const(211)
HUD_H = const(25)
HUD_TOP = const(SCREEN_H - HUD_H)   # HUD is y HUD_TOP..SCREEN_H
GRASS_IMG = "DHGRASS"               # 320 x 20, the full width
GRASS_H = const(20)
PLAY_H = const(HUD_TOP - GRASS_H)   # play area is y 0..PLAY_H, then grass, HUD
IMG_OFS_Y = const(30)               # ti_graphics y = ti_draw y + this
CHAR_W = const(10)

# --- Colors ---
BG_COLOR = (0, 0, 255)          # sky
HUD_COLOR = (0, 0, 0)
TEXT_COLOR = (255, 255, 255)
SHELL_COLOR = (255, 200, 0)
WAIT_COLOR = (255, 255, 255)    # duck mark: not out yet / flying
HIT_COLOR = (255, 0, 0)         # duck mark: shot
MISS_COLOR = (128, 128, 128)    # duck mark: got away
KEY_COLOR  = (0, 0, 255)        # key names inside "[...]"
MSG_KEY_COLOR = HUD_COLOR       # ...in messages over the blue sky
OVER_COLOR = HUD_COLOR          # "GAME OVER"

# --- Keys ---
K_CLEAR = const(45)
K_SCND = const(21)
K_DEL = const(23)
K_LEFT = const(24)
K_UP = const(25)
K_RIGHT = const(26)
K_DOWN = const(34)
KEY_DELAY = 0.45
KEY_REPEAT = 0.10
KEY_SLOP = 0.1
MAX_FRAME = 0.25

# --- Images ---
# name -> (width, height, box of its non-blue pixels (x0, y0, x1, y1))
IMAGES = {
    "DHSIGHT":  (24, 24, (2, 2, 22, 22)),
    "DHDCKFL1": (35, 35, (8, 2, 26, 33)),
    "DHDCKFL2": (35, 35, (8, 2, 26, 33)),
    "DHDCKHIT": (35, 35, (2, 3, 33, 32)),
    "DHDKLFT1": (35, 35, (1, 3, 35, 32)),
    "DHDKLFT2": (35, 35, (1, 7, 35, 27)),
    "DHDKLFT3": (35, 35, (1, 5, 35, 29)),
    "DHDKRHT1": (35, 35, (0, 3, 34, 32)),
    "DHDKRHT2": (35, 35, (0, 7, 34, 27)),
    "DHDKRHT3": (35, 35, (0, 5, 34, 29)),
    "DHDKUPL1": (35, 35, (4, 2, 31, 33)),
    "DHDKUPL2": (35, 35, (2, 3, 34, 32)),
    "DHDKUPL3": (35, 35, (5, 2, 30, 33)),
    "DHDKUPR1": (35, 35, (4, 2, 31, 33)),
    "DHDKUPR2": (35, 35, (1, 3, 33, 32)),
    "DHDKUPR3": (35, 35, (5, 2, 30, 33)),
    "DHDOG1":   (29, 40, (0, 0, 29, 40)),
    "DHDOG2":   (29, 40, (0, 0, 29, 40)),
}

# --- Sight ---
SIGHT_IMG = "DHSIGHT"
SIGHT = const(24)
SIGHT_MAX_X = const(SCREEN_W - SIGHT)
SIGHT_MAX_Y = const(PLAY_H - SIGHT)
# Sight movement: momentum per axis (left/right, up/down). Measured on the
# calculator with SIGHTTST.py: get_key reports one key at a time, a key
# pressed while another is held is never reported, a held key repeats after
# 0.45 s and then every 0.10 s, and one tap can be reported twice at once.
# So each arrow report pushes its axis's speed. While reports keep coming
# (key held) it doesn't slow down; once they stop, the axis glides to a
# halt. Alternating taps ([up] [right] [up] ...) keep both axes going, which
# moves it diagonally. Keys are polled in a burst each frame.
# arrow -> (axis: 0 left/right, 1 up/down, direction)
ARROW_AXIS = {K_LEFT: (0, -1), K_RIGHT: (0, 1), K_UP: (1, -1), K_DOWN: (1, 1)}
IMPULSE = 110.0         # px/s from a press while still (or reversing)
BOOST = 30.0            # px/s added by each further report the same way
SPEED_MAX = 200.0
GLIDE = 0.2             # once reports stop, speed drops to 37% every GLIDE s
                        # (longer = longer glide, easier diagonals)
HELD_GAP = 0.15         # s between reports that still counts as held
DUP_GAP = 0.05          # a repeat report sooner than this is ignored
STOP_SPEED = 5.0        # px/s: slower than this and the axis stops
POLL_TIME = 0.012       # s spent polling the keypad each frame

# --- Ducks ---
DUCK = const(35)
DIAG = 0.7071           # diagonal flight: each axis gets speed * this
DUCK_MAX_X = const(SCREEN_W - DUCK)
DUCK_MAX_Y = const(PLAY_H - DUCK)
RIGHT_IMGS = ("DHDKRHT1", "DHDKRHT2", "DHDKRHT3")
LEFT_IMGS = ("DHDKLFT1", "DHDKLFT2", "DHDKLFT3")
UPR_IMGS = ("DHDKUPR1", "DHDKUPR2", "DHDKUPR3")
UPL_IMGS = ("DHDKUPL1", "DHDKUPL2", "DHDKUPL3")
# flight direction -> (dx, dy, images). There are no down images, so
# down-right/left use the level ones
FLIGHT = {
    "R":  (1.0, 0.0, RIGHT_IMGS),
    "L":  (-1.0, 0.0, LEFT_IMGS),
    "UR": (DIAG, -DIAG, UPR_IMGS),
    "UL": (-DIAG, -DIAG, UPL_IMGS),
    "DR": (DIAG, DIAG, RIGHT_IMGS),
    "DL": (-DIAG, DIAG, LEFT_IMGS),
}
FLIGHT_DIRS = ("R", "L", "UR", "UL", "DR", "DL")
GO_RIGHT = {"L": "R", "UL": "UR", "DL": "DR"}   # bounce off the left edge
GO_LEFT = {"R": "L", "UR": "UL", "DR": "DL"}    # ...the right edge
GO_DOWN = {"UR": "DR", "UL": "DL"}              # ...the top
GO_UP = {"DR": "UR", "DL": "UL"}                # ...the bottom
HIT_IMG = "DHDCKHIT"
FALL_IMGS = ("DHDCKFL1", "DHDCKFL2")

ANIM_SEQ = (0, 1, 2, 1)     # flap: image 1, 2, 3, 2
DUCK_ANIM = 0.1             # s per flap image
TURN_CHANCE = 0.35          # chance to change direction after each flap
HIT_TIME = 0.5              # s the hit image shows before it falls
FALL_SPEED = 90.0           # px per second
FALL_ANIM = 0.12            # s per falling image
AWAY_BOOST = 1.5            # flying away is this much faster
FLY_TIME = 8.0              # s before a wave's ducks fly away
HIT_SLOP = const(2)         # px around a duck that still count as a hit
WAVE_PAUSE = 0.6            # s between waves

# --- Dog: ---
DOG_IMGS = ("DHDOG1", "DHDOG2")     # 29 x 40, blue background
DOG_W = const(29)
DOG_H = const(40)
DOG_X = const((SCREEN_W - 1 - DOG_W) // 2)
DOG_SINK = const(2)        # px its bottom goes down into the grass
DOG_FRAMES = const(12)     # image swaps
DOG_FRAME_T = 0.15         # s per image

# --- Rounds ---
# Duck states
FLY = const(0)
AWAY = const(1)  # flying off the top
HIT = const(2)
FALL = const(3)
DOWN = const(4)  # shot and landed (gone)
GONE = const(5)  # got away (gone)

DUCKS_PER_ROUND = const(10)
SHOTS = const(3)

# --- Title screen ---
TITLE_IMG = "DHTITLE"
TITLE_W = const(197)
TITLE_H = const(101)
TITLE_X = const((SCREEN_W - TITLE_W) // 2)
TITLE_Y = const(12)
TITLE_BG = (0, 0, 0)

HS_LIST = "DHHS"            # list holding the top score

# --- HUD layout ---
HUD_TEXT_Y = const(HUD_TOP + 21)
SHELL_X = const(44)
SHELL_GAP = const(8)
SHELL_W = const(4)
SHELL_H = const(12)
SHELL_Y = const(HUD_TOP + 7)
MARK_X = const(76)              # 10 duck marks
MARK_GAP = const(12)
MARK_SZ = const(9)
MARK_Y = const(HUD_TOP + 6)
NEED_Y = const(MARK_Y + MARK_SZ + 2)  # line under the marks you need to hit
SCORE_X = const(SCREEN_W - 4 - 6 * CHAR_W)


class Quit(Exception):
    pass


# --- Drawing ----------------------------------------------------------------

_col = [None]


def color(c):
    if c != _col[0]:
        ti_draw.set_color(c[0], c[1], c[2])
        _col[0] = c


def fill(b, c):
    # Fill exactly the pixels of box b = (x0, y0, x1, y1), x1/y1 exclusive
    if b[2] > b[0] and b[3] > b[1]:
        color(c)
        ti_draw.fill_rect(b[0] - 1, b[1] - 1, b[2] - b[0] + 1, b[3] - b[1] + 1)


def touch(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def touch_any(boxes, b):
    for a in boxes:
        if touch(a, b):
            return True
    return False


def erase_diff(old, new):
    # Paint blue the part of box old that box new doesn't cover
    if not touch(old, new):
        fill(old, BG_COLOR)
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
        fill(b, BG_COLOR)
    return strips


def draw_keys(x, y, text, c, kc=KEY_COLOR):
    # Draw text with the key names inside "[...]" in color kc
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
        color(kc)
        ti_draw.draw_text(x, y, text[:end])
        color(c)
        if start:
            ti_draw.draw_text(x, y, text[:start])


def text_center(y, t):
    ti_draw.draw_text((SCREEN_W - len(t) * CHAR_W) // 2, y, t)


class Sprite:
    # Remembers the image it last drew and where
    def __init__(self):
        self.dn = None          # image drawn (None: not on screen)
        self.dx = 0
        self.dy = 0
        self.dirty = False      # something painted over it: redraw

    def show(self, name, x, y):
        # Draw image name at (x, y) and clean up the old one
        if (not self.dirty and name == self.dn and x == self.dx
                and y == self.dy):
            return []
        w, h, v = IMAGES[name]
        ti_graphics.drawImage(name, x, y + IMG_OFS_Y)
        new = (x, y, x + w, y + h)
        out = [new]
        if self.dn:
            out += erase_diff(self.vis(), new)
        self.dn = name
        self.dx = x
        self.dy = y
        self.dirty = False
        return out

    def hide(self):
        if not self.dn:
            return []
        b = self.vis()
        fill(b, BG_COLOR)
        self.dn = None
        return [b]

    def vis(self):
        # box of the non-blue pixels of what's drawn
        v = IMAGES[self.dn][2]
        return (self.dx + v[0], self.dy + v[1], self.dx + v[2], self.dy + v[3])

    def box(self):
        w, h, v = IMAGES[self.dn]
        return (self.dx, self.dy, self.dx + w, self.dy + h)


def mark_dirty(sprites, boxes, skip=None):
    # Sprites on screen that boxes painted over get redrawn
    for s in sprites:
        if s is not skip and s.dn and touch_any(boxes, s.box()):
            s.dirty = True


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Sight(Sprite):
    def __init__(self):
        Sprite.__init__(self)
        self.center()

    def center(self):
        # back to the middle
        self.x = float(SIGHT_MAX_X // 2)
        self.y = float(SIGHT_MAX_Y // 2)
        self.axes = [[0.0, -99.0], [0.0, -99.0]]

    def press(self, k, now):
        a, d = ARROW_AXIS[k]
        ax = self.axes[a]               # [speed (signed px/s), last report]
        if ax[0] * d > 0 and now - ax[1] < DUP_GAP:
            return                      # same tap reported twice
        if ax[0] * d <= 0:
            ax[0] = d * IMPULSE         # starts, or reverses
        else:
            ax[0] = d * min(abs(ax[0]) + BOOST, SPEED_MAX)
        ax[1] = now

    def move(self, now, dt):
        for ax in self.axes:
            if ax[0] and now - ax[1] > HELD_GAP:
                ax[0] *= math.exp(-dt / GLIDE)      # let go: glide
                if -STOP_SPEED < ax[0] < STOP_SPEED:
                    ax[0] = 0.0
        self.x = clamp(self.x + self.axes[0][0] * dt, 0.0, float(SIGHT_MAX_X))
        self.y = clamp(self.y + self.axes[1][0] * dt, 0.0, float(SIGHT_MAX_Y))


class Duck(Sprite):
    def __init__(self, x, slot, speed, now):
        Sprite.__init__(self)
        self.x = float(x)
        self.y = float(DUCK_MAX_Y)
        self.dir = "UR" if random.random() < 0.5 else "UL"
        self.state = FLY
        self.seq = 0            # animation step
        self.t = now            # when the animation step (or state) began
        self.slot = slot        # its mark in the HUD
        self.speed = speed

    def fly_away(self):
        self.state = AWAY
        self.dir = "UR" if FLIGHT[self.dir][0] > 0 else "UL"

    def update(self, now, dt):
        st = self.state
        if st == FLY or st == AWAY:
            dx, dy, imgs = FLIGHT[self.dir]
            v = self.speed * dt
            if st == AWAY:
                v *= AWAY_BOOST
            self.x += dx * v
            self.y += dy * v
            if self.x < 0:
                self.x = 0.0
                self.dir = GO_RIGHT.get(self.dir, self.dir)
            elif self.x > DUCK_MAX_X:
                self.x = float(DUCK_MAX_X)
                self.dir = GO_LEFT.get(self.dir, self.dir)
            if st == AWAY:
                if self.y <= 0:
                    self.y = 0.0
                    self.state = GONE   # reached the top: escaped
            elif self.y < 0:
                self.y = 0.0
                self.dir = GO_DOWN.get(self.dir, self.dir)
            elif self.y > DUCK_MAX_Y:
                self.y = float(DUCK_MAX_Y)
                self.dir = GO_UP.get(self.dir, self.dir)
            if now - self.t >= DUCK_ANIM:
                self.t = now
                self.seq += 1
                if self.seq >= len(ANIM_SEQ):
                    # flap done: maybe change direction
                    self.seq = 0
                    if st == FLY and random.random() < TURN_CHANCE:
                        self.dir = random.choice(FLIGHT_DIRS)
        elif st == HIT:
            if now - self.t >= HIT_TIME:
                self.state = FALL
                self.t = now
                self.seq = 0
        elif st == FALL:
            self.y += FALL_SPEED * dt
            if now - self.t >= FALL_ANIM:
                self.t = now
                self.seq ^= 1
            if self.y >= DUCK_MAX_Y:
                self.y = float(DUCK_MAX_Y)
                self.state = DOWN

    def image(self):
        if self.state == HIT:
            return HIT_IMG
        if self.state == FALL:
            return FALL_IMGS[self.seq]
        return FLIGHT[self.dir][2][ANIM_SEQ[self.seq]]


# --- HUD and messages -------------------------------------------------------

def draw_play_bg():
    fill((0, 0, SCREEN_W + 1, PLAY_H), BG_COLOR)
    ti_graphics.drawImage(GRASS_IMG, 0, PLAY_H + IMG_OFS_Y)


def hud_shell(i, full):
    x = SHELL_X + i * SHELL_GAP
    fill((x, SHELL_Y, x + SHELL_W, SHELL_Y + SHELL_H),
         SHELL_COLOR if full else HUD_COLOR)


def hud_mark(i, c):
    x = MARK_X + i * MARK_GAP
    fill((x, MARK_Y, x + MARK_SZ, MARK_Y + MARK_SZ), c)


def hud_score(score):
    fill((SCORE_X - 1, HUD_TOP, SCREEN_W + 1, SCREEN_H + 1), HUD_COLOR)
    color(TEXT_COLOR)
    ti_draw.draw_text(SCORE_X, HUD_TEXT_Y, "%06d" % score)


def hud_all(r, score, need):
    fill((0, HUD_TOP, SCREEN_W + 1, SCREEN_H + 1), HUD_COLOR)
    color(TEXT_COLOR)
    ti_draw.draw_text(4, HUD_TEXT_Y, "R%d" % r)
    for i in range(DUCKS_PER_ROUND):
        hud_mark(i, WAIT_COLOR)
    x1 = MARK_X + (need - 1) * MARK_GAP + MARK_SZ
    fill((MARK_X, NEED_Y, x1, NEED_Y + 2), TEXT_COLOR)
    hud_score(score)


def message(lines, colors=None):
    w = max([len(t) for t in lines]) * CHAR_W
    x0 = (SCREEN_W - w) // 2
    y0 = (PLAY_H - 22 * len(lines)) // 2
    for i in range(len(lines)):
        t = lines[i]
        c = colors[i] if colors else TEXT_COLOR
        draw_keys((SCREEN_W - len(t) * CHAR_W) // 2, y0 + 20 + 22 * i, t,
                  c, MSG_KEY_COLOR)
    return (x0 - 4, y0 - 2, x0 + w + 4, y0 + 22 * len(lines) + 6)


# --- Input ------------------------------------------------------------------

def pause(secs):
    # Waits secs s (real time)
    end = time.monotonic() + secs
    while time.monotonic() < end:
        if get_key(0) == K_CLEAR:
            raise Quit


def wait_for(keys):
    # Waits for a new press of one of keys and returns it
    prev = get_key(0)
    while True:
        k = get_key(0)
        if k != prev:
            if k == K_CLEAR:
                raise Quit
            if k in keys:
                return k
        prev = k


INP = [-99.0, -99.0]    # time of the last [2nd] report, of its last press
CLK = [0.0]             # s spent paused (the game clock skips them)
DEL_T = [-99.0]         # real time of the last [del] report


def clock():
    # Game time: stops while paused, so timers and glides carry on after
    return time.monotonic() - CLK[0]


def del_pressed(k):
    if k != K_DEL:
        return False
    now = time.monotonic()
    new = now - DEL_T[0] > KEY_DELAY + KEY_SLOP
    DEL_T[0] = now
    return new


def pause_game(sight, ducks):
    # Shows PAUSED until [del] is pressed again. [clear] quits
    t0 = time.monotonic()
    b = message(["PAUSED", "[del] resume"])
    while True:
        k = get_key(0)
        if k == K_CLEAR:
            raise Quit
        if del_pressed(k):
            break
    fill(b, BG_COLOR)
    mark_dirty(ducks + [sight], [b])
    CLK[0] += time.monotonic() - t0


def poll(sight):
    # Polls the keypad for POLL_TIME s, so arrows pressed close together
    # land in the same frame. Arrows go to the sight
    fire = 0
    t0 = clock()
    while True:
        now = clock()
        k = get_key(0)
        if k == K_CLEAR:
            raise Quit
        if del_pressed(k):
            return K_DEL
        if k in ARROW_AXIS:
            sight.press(k, now)
        elif k == K_SCND:
            gap = now - INP[0]
            if gap <= KEY_REPEAT + KEY_SLOP:
                pass                    # auto-repeat: still held
            elif INP[0] == INP[1] and abs(gap - KEY_DELAY) <= KEY_SLOP:
                pass                    # the first auto-repeat
            else:
                fire = K_SCND
                INP[1] = now
            INP[0] = now
        if now - t0 >= POLL_TIME:
            return fire


# --- Game -------------------------------------------------------------------

def round_rules(r):
    # (ducks per wave, hits needed to pass, duck speed in px/s) for round r
    ducks = 1 if r <= 2 else 2 if r <= 5 else 3
    need = min(4 + (r + 1) // 2, 9)
    speed = min(40.0 + 6.0 * (r - 1), 110.0)
    return ducks, need, speed


def duck_points(r):
    return 500 + 100 * (r - 1)


def perfect_bonus(r):
    # all 10 ducks hit: 500, 1000, 1500 ... up to 5000
    return min(500 * r, 5000)


def spawn(n, slot, speed, now):
    # n ducks along the bottom, each in its own part of the width
    lane = DUCK_MAX_X // n
    return [Duck(random.randint(i * lane, (i + 1) * lane), slot + i, speed,
                 now) for i in range(n)]


def show_msg(lines, secs, sight):
    b = message(lines)
    pause(secs)
    fill(b, BG_COLOR)
    if sight.dn and touch(b, sight.box()):
        sight.dirty = True
        sight.show(SIGHT_IMG, sight.dx, sight.dy)


def dog():
    y = PLAY_H - DOG_H + DOG_SINK
    gy = PLAY_H + IMG_OFS_Y
    for i in range(DOG_FRAMES):
        ti_graphics.drawImage(DOG_IMGS[i % 2], DOG_X, y + IMG_OFS_Y)
        pause(DOG_FRAME_T)
    fill((DOG_X, y, DOG_X + DOG_W, PLAY_H), BG_COLOR)
    ti_graphics.drawImage(GRASS_IMG, 0, gy)


def flash(lines, times, on, off):
    # Blinks centered text: shown for on s, gone for off s, times times
    for i in range(times):
        b = message(lines)
        pause(on)
        fill(b, BG_COLOR)
        pause(off)


def play(top):
    draw_play_bg()
    sight = Sight()
    score = 0
    r = 1
    while True:
        n_wave, need, speed = round_rules(r)
        pts = duck_points(r)
        hud_all(r, score, need)
        sight.hide()
        sight.center()
        show_msg(["ROUND %d" % r, "Shoot %d of %d" % (need, DUCKS_PER_ROUND)],
                 1.5, sight)
        INP[0] = INP[1] = clock()   # a [2nd] still held from before can't fire
        sight.show(SIGHT_IMG, int(sight.x), int(sight.y))
        hits = 0
        slot = 0
        prev = clock()
        while slot < DUCKS_PER_ROUND:
            now = clock()
            n = min(n_wave, DUCKS_PER_ROUND - slot)
            ducks = spawn(n, slot, speed, now)
            slot += n
            shots = SHOTS
            for i in range(SHOTS):
                hud_shell(i, True)
            wave_t = now
            wave_hits = hits
            end_t = 0.0             # when the last duck was gone

            while True:
                now = clock()
                dt = min(now - prev, MAX_FRAME)
                prev = now

                k = poll(sight)
                if k == K_DEL:
                    pause_game(sight, ducks)
                    prev = clock()
                    continue
                sight.move(now, dt)

                if k == K_SCND and shots > 0:
                    shots -= 1
                    hud_shell(shots, False)
                    cx = int(sight.x) + SIGHT // 2
                    cy = int(sight.y) + SIGHT // 2
                    for d in ducks:
                        if d.state <= AWAY and d.dn:
                            v = d.vis()
                            if (v[0] - HIT_SLOP <= cx < v[2] + HIT_SLOP and
                                    v[1] - HIT_SLOP <= cy < v[3] + HIT_SLOP):
                                d.state = HIT
                                d.t = now
                                # hide the sight so the hit image shows
                                # whole (the duck is drawn right after)
                                mark_dirty(ducks, sight.hide())
                                hits += 1
                                score += pts
                                hud_mark(d.slot, HIT_COLOR)
                                hud_score(score)
                                break

                if shots == 0 or now - wave_t > FLY_TIME:
                    for d in ducks:
                        if d.state == FLY:
                            d.fly_away()

                # ducks
                painted = []
                alive = False
                for d in ducks:
                    if d.state >= DOWN:
                        continue
                    d.update(now, dt)
                    # blue painted over another duck
                    if d.state >= DOWN:
                        p = d.hide()
                        mark_dirty(ducks, p, d)
                        if d.state == GONE:
                            hud_mark(d.slot, MISS_COLOR)
                    else:
                        p = d.show(d.image(), int(d.x), int(d.y))
                        mark_dirty(ducks, p[1:], d)
                        alive = True
                    painted += p

                # sight, on top. Redrawn if it moved or a duck covered it
                # Hidden while a hit duck shows its hit image
                hide = False
                for d in ducks:
                    if d.state == HIT:
                        hide = True
                nx = int(sight.x)
                ny = int(sight.y)
                if touch_any(painted, (nx, ny, nx + SIGHT, ny + SIGHT)):
                    sight.dirty = True
                sp = [] if hide else sight.show(SIGHT_IMG, nx, ny)
                if len(sp) > 1:
                    # its clean-up painted over part of a duck
                    for d in ducks:
                        if d.dn and touch_any(sp[1:], d.box()):
                            d.dirty = True

                if not alive:
                    if not end_t:
                        end_t = now
                    elif now - end_t >= WAVE_PAUSE:
                        break

            if hits == wave_hits:
                # every duck in the wave got away: the dog comes up. The
                # sight is hidden meanwhile and comes back where it was
                sight.hide()
                dog()
                sight.show(SIGHT_IMG, int(sight.x), int(sight.y))
                prev = clock()

        sight.hide()
        if hits < need:
            if score > top:
                best = "New top score!"
            else:
                best = "Top %d" % top
            message(["GAME OVER", "Score %d" % score, best, "[2nd] to continue"],
                    [OVER_COLOR, TEXT_COLOR, TEXT_COLOR, TEXT_COLOR])
            wait_for((K_SCND,))
            return score
        show_msg(["ROUND CLEAR", "%d of %d hit" % (hits, DUCKS_PER_ROUND)],
                 1.5, sight)
        if hits == DUCKS_PER_ROUND:
            bonus = perfect_bonus(r)
            flash(["Perfect!!"], 3, 0.4, 0.2)
            score += bonus
            hud_score(score)
            flash(["+%d pts" % bonus], 3, 0.4, 0.2)
        r += 1


# --- Title screen and top score --------------------------------------------

def load_top():
    try:
        return int(recall_list(HS_LIST)[0])
    except:
        return 0            # no list yet


def save_top(top):
    try:
        store_list(HS_LIST, [top])
    except:
        pass


def title_screen(top):
    # Returns when [2nd] is pressed. [clear] quits
    fill((0, 0, SCREEN_W + 1, SCREEN_H + 1), TITLE_BG)
    ti_graphics.drawImage(TITLE_IMG, TITLE_X, TITLE_Y + IMG_OFS_Y)
    color(TEXT_COLOR)
    y = TITLE_Y + TITLE_H + 32
    text_center(y, "TOP SCORE = %d" % top)
    t = "[2nd] to shoot"                        # 2 lines below
    draw_keys((SCREEN_W - len(t) * CHAR_W) // 2, y + 44, t, TEXT_COLOR)
    wait_for((K_SCND,))


def main():
    top = load_top()
    try:
        while True:
            title_screen(top)
            score = play(top)
            if score > top:
                top = score
                save_top(top)
    except Quit:
        pass


main()

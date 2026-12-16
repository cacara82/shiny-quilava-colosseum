"""
Shadow Quilava shiny hunt - Pokémon Colosseum (Dolphin, Windows).
See README.md for setup and usage. Hold F12 to stop at any time.
"""
import ctypes, sys, time, os, json, winsound
from ctypes import wintypes
from PIL import Image, ImageChops, ImageGrab, ImageStat

# ======================================================================
#  SETTINGS  (seconds)
# ======================================================================
X_INTERVAL             = 1.0
MAX_X_TO_CONTINUE      = 25
WAIT_AFTER_LOAD        = 3.0
PAUSE_BETWEEN_MOVES    = 0.05
PAUSE_BETWEEN_STEPS    = 3.0
MAX_TRAINER_SEARCH     = 60
TURBO_WHILE_SEARCHING  = False
SEARCH_X_INTERVAL      = 0.25
MAX_BATTLE_INTRO       = 60
PAUSE_BEFORE_MENU      = 0.5
MAX_WAIT_QUILAVA       = 90
WAIT_AFTER_RESET       = 2.0
MAX_ERRORS_IN_A_ROW    = 3
MAX_NO_TRAINER_IN_A_ROW = 10

# ======================================================================
#  KEYS  (scan code, extended key)
# ======================================================================
TAB   = (0x0F, False)
X     = (0x2D, False)
UP    = (0x48, True)
DOWN  = (0x50, True)
LEFT  = (0x4B, True)
RIGHT = (0x4D, True)
DEL   = (0x53, True)

# ======================================================================
#  ROUTE  (key, seconds held, description) - no turbo, 25 fps
# ======================================================================
ROUTE = {
    1: [(LEFT,  0.35, "LEFT"),
        (UP,    1.85, "UP"),
        (LEFT,  1.10, "LEFT"),
        (UP,    0.75, "UP")],
    2: [(RIGHT, 0.40, "RIGHT"),
        (DOWN,  3.60, "DOWN"),
        (RIGHT, 0.40, "RIGHT"),
        (UP,    0.75, "UP")],
    3: [(UP,    3.50, "UP"),
        (LEFT,  1.00, "LEFT"),
        (DOWN,  6.00, "DOWN"),
        (RIGHT, 0.25, "RIGHT"),
        (DOWN,  0.50, "DOWN")],
    4: [(LEFT,  0.50, "LEFT"),
        (UP,    6.00, "UP"),
        (RIGHT, 0.45, "RIGHT")],
    5: [(DOWN,  0.55, "DOWN"),
        (LEFT,  0.40, "LEFT"),
        (DOWN,  2.50, "DOWN"),
        (RIGHT, 0.30, "RIGHT"),
        (DOWN,  2.50, "DOWN"),
        (LEFT,  0.50, "LEFT -> trainer's room")],
}

# ======================================================================
#  TRAINER SEARCH  (key or None to stand still, seconds)
# ======================================================================
SEARCH_PATTERN = [
    (None,  1.5),
    (DOWN,  0.6), (RIGHT, 0.6), (UP,    0.6), (LEFT,  0.6),
    (None,  1.5),
    (DOWN,  1.2), (LEFT,  0.6), (UP,    1.2), (RIGHT, 0.6),
]

# ======================================================================
#  BATTLE MENU  (key, seconds to wait after it, description) - no turbo
# ======================================================================
BATTLE_MENU = [
    (RIGHT, 0.6, "cursor to ITEM"),
    (X,     1.5, "open bag"),
    (RIGHT, 1.0, "BALLS tab"),
    (DOWN,  0.5, "down"),
    (DOWN,  0.5, "down"),
    (DOWN,  0.5, "down"),
    (DOWN,  0.5, "down -> MASTER BALL"),
    (X,     1.0, "select"),
    (X,     1.5, "use"),
    (X,     1.0, "target: QUILAVA"),
    (X,     0.5, "safety X"),
]
MENU_KEY_HOLD = 0.12

# ======================================================================
#  SCREEN DETECTION  (1920x1080, Dolphin maximized)
# ======================================================================
PORTRAIT = (675, 285, 760, 370)
RED_THRESHOLD = 0.15
TEAL_THRESHOLD = 0.10
SAME_READINGS = 2
ZONES = {
    "continue_prompt":  (380, 740, 1100, 795),
    "cursor_no":        (470, 615, 540, 680),
    "menu":             (455, 805, 960, 915),
    "quilava_mine":     (322, 283, 438, 316),
    "quilava_opponent": (1232, 143, 1345, 177),
}
MATCH_THRESHOLD = 0.5
MAX_SHIFT = 3
DIALOGUE_ZONE = (380, 655, 1200, 710)
DIALOGUE_THRESHOLD = 0.04

# ======================================================================
#  INTERNALS
# ======================================================================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

user32 = ctypes.WinDLL("user32", use_last_error=True)
ctypes.windll.winmm.timeBeginPeriod(1)

FOLDER = os.path.dirname(os.path.abspath(__file__))
CALIBRATION = os.path.join(FOLDER, "calibration.json")
COUNTER = os.path.join(FOLDER, "counter.txt")

if os.path.exists(CALIBRATION):
    try:
        PORTRAIT = tuple(json.load(open(CALIBRATION))["portrait"])
    except Exception:
        print("Warning: could not read calibration.json, using default PORTRAIT")

ULONG_PTR = ctypes.c_size_t

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]

class Stop(Exception):
    pass

held = set()

def _send(key, release):
    scan, ext = key
    flags = 0x0008 | (0x0001 if ext else 0) | (0x0002 if release else 0)
    inp = INPUT(type=1, u=_U(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

def press(k):
    _send(k, False); held.add(k)

def release(k):
    _send(k, True); held.discard(k)

def release_all():
    for k in list(held):
        release(k)

def wait(sec):
    end = time.perf_counter() + sec
    while True:
        if user32.GetAsyncKeyState(0x7B) & 0x8000:  # F12
            raise Stop()
        left = end - time.perf_counter()
        if left <= 0:
            return
        if left > 0.005:
            time.sleep(min(0.01, left - 0.003))

def tap(k, dur=0.06):
    press(k); wait(dur); release(k)

def hold(k, sec):
    press(k); wait(sec); release(k); wait(PAUSE_BETWEEN_MOVES)

def turbo(on):
    if on and TAB not in held:
        press(TAB)
    elif not on and TAB in held:
        release(TAB)

KEY_NAMES = {UP: "UP", DOWN: "DOWN", LEFT: "LEFT", RIGHT: "RIGHT"}

def walk_route(start=None, verbose=False):
    turbo(False)
    steps = [s for s in sorted(ROUTE) if start is None or s >= start]
    for n, step in enumerate(steps):
        if n > 0:
            if verbose:
                print(f"  (wait {PAUSE_BETWEEN_STEPS:.1f} s)")
            wait(PAUSE_BETWEEN_STEPS)
        if verbose:
            print(f"Step {step}")
        for i, (key, sec, text) in enumerate(ROUTE[step], 1):
            if verbose:
                print(f"  {step}.{i}  {KEY_NAMES[key]:<6} {sec:.2f} s  {text}")
            hold(key, sec)

REFERENCES = {k: Image.open(os.path.join(FOLDER, "references", k + ".png")).convert("1")
              for k in ZONES}

def text_mask(img):
    r, g, b = img.convert("RGB").split()
    lowest = ImageChops.darker(ImageChops.darker(r, g), b)
    return lowest.point(lambda v: 255 if v > 200 else 0).convert("1")

def _white(m):
    return m.histogram()[-1]

def similarity(name, screen=None):
    x1, y1, x2, y2 = ZONES[name]
    d = MAX_SHIFT
    if screen is None:
        screen = ImageGrab.grab(bbox=(x1 - d, y1 - d, x2 + d, y2 + d))
        ox, oy = x1 - d, y1 - d
    else:
        ox, oy = 0, 0
    ref, best = REFERENCES[name], 0.0
    for dx in range(-d, d + 1):
        for dy in range(-d, d + 1):
            m = text_mask(screen.crop((x1 + dx - ox, y1 + dy - oy, x2 + dx - ox, y2 + dy - oy)))
            union = _white(ImageChops.logical_or(m, ref))
            if union:
                best = max(best, _white(ImageChops.logical_and(m, ref)) / union)
    return best

def sees(name, screen=None):
    return similarity(name, screen) > MATCH_THRESHOLD

def dialogue_open(screen=None):
    zone = screen.crop(DIALOGUE_ZONE) if screen else ImageGrab.grab(bbox=DIALOGUE_ZONE)
    m = text_mask(zone)
    return _white(m) / (m.width * m.height) > DIALOGUE_THRESHOLD

def measure_portrait(img=None):
    if img is None:
        img = ImageGrab.grab(bbox=PORTRAIT)
    b = img.convert("RGB").convert("HSV").tobytes()
    pixels = [(b[i], b[i + 1], b[i + 2]) for i in range(0, len(b), 3)]
    red = teal = 0
    for h, s, v in pixels:
        if s < 90 or v < 45:
            continue
        deg = h * 360 / 255
        if deg < 20 or deg > 340:
            red += 1
        elif 140 <= deg <= 200:
            teal += 1
    return red / len(pixels), teal / len(pixels)

def classify(red, teal):
    if red > RED_THRESHOLD and red > 3 * teal:
        return "shiny"
    if teal > TEAL_THRESHOLD and teal > 3 * red:
        return "normal"
    return None

def _search_move(key, sec):
    if key:
        press(key)
    try:
        end = time.perf_counter() + sec
        while time.perf_counter() < end:
            if dialogue_open():
                return True
            tap(X)
            wait(SEARCH_X_INTERVAL)
        return dialogue_open()
    finally:
        if key:
            release(key)

def find_trainer():
    turbo(TURBO_WHILE_SEARCHING)
    end = time.time() + MAX_TRAINER_SEARCH
    i = 0
    while time.time() < end:
        key, sec = SEARCH_PATTERN[i % len(SEARCH_PATTERN)]
        if _search_move(key, sec):
            return True
        i += 1
    return False

def talk_until_menu():
    turbo(True)
    end = time.time() + MAX_BATTLE_INTRO
    while time.time() < end:
        screen = ImageGrab.grab()
        if sees("menu", screen):
            return True
        if dialogue_open(screen):
            tap(X)
        wait(0.4)
    return False

def run_battle_menu(verbose=False):
    turbo(False)
    wait(PAUSE_BEFORE_MENU)
    for key, delay, text in BATTLE_MENU:
        if verbose:
            print(f"  {text}")
        tap(key, MENU_KEY_HOLD); wait(delay)
    turbo(True)

def check_quilava():
    end = time.time() + MAX_WAIT_QUILAVA
    last, streak = None, 0
    while time.time() < end:
        screen = ImageGrab.grab()
        if sees("quilava_mine", screen):
            res = classify(*measure_portrait(screen.crop(PORTRAIT)))
            streak = streak + 1 if (res and res == last) else 1
            last = res
            if res and streak >= SAME_READINGS:
                return res
        elif sees("menu", screen) and sees("quilava_opponent", screen):
            return "not_caught"
        wait(0.3)
    return "unknown"

def load_game():
    turbo(True)
    for _ in range(MAX_X_TO_CONTINUE):
        end = time.time() + X_INTERVAL
        while time.time() < end:
            if sees("continue_prompt"):
                break
            wait(0.1)
        else:
            tap(X)
            continue
        break
    else:
        return False
    wait(0.5)
    for _ in range(3):
        tap(UP); wait(0.4)
        if not sees("cursor_no"):
            break
    else:
        return False
    tap(X)
    wait(WAIT_AFTER_LOAD)
    return True

def battle():
    if not find_trainer():
        return "no_trainer"
    print("  Trainer found")
    if not talk_until_menu():
        return "error"
    run_battle_menu()
    return check_quilava()

def one_attempt():
    tap(DEL); wait(WAIT_AFTER_RESET)
    if not load_game():
        return "error"
    walk_route()
    return battle()

def read_counter():
    try:
        return int(open(COUNTER).read().strip())
    except Exception:
        return 0

def save_counter(n):
    with open(COUNTER, "w") as f:
        f.write(f"{n}\n")

def alert_and_stop(text):
    turbo(False); release_all()
    print(text)
    for _ in range(8):
        winsound.Beep(1200, 300); time.sleep(0.2)

def hunt():
    n = read_counter()
    print(f"Encounters so far: {n}")
    print("Click on the Dolphin window. Starting in 5 s (hold F12 to stop).")
    time.sleep(5)
    errors = no_trainer = 0
    while True:
        print(f"Attempt (encounter {n + 1})...")
        res = one_attempt()
        if res in ("shiny", "normal"):
            n += 1
            save_counter(n)
            errors = no_trainer = 0
        if res == "shiny":
            alert_and_stop(f"SHINY found on encounter {n}! Stopped.")
            return
        if res == "unknown":
            alert_and_stop("Capture result unknown. Stopped without resetting: check the game.")
            return
        if res == "normal":
            print(f"  Not shiny (encounter {n}). Reset.")
        elif res == "no_trainer":
            no_trainer += 1
            print(f"  Trainer not found ({no_trainer} in a row). Reset.")
            if no_trainer >= MAX_NO_TRAINER_IN_A_ROW:
                print("Trainer not found too many times in a row. Stopped.")
                return
        else:
            errors += 1
            reason = "Not caught (menu error)" if res == "not_caught" else "Error"
            print(f"  {reason} ({errors} in a row). Reset.")
            if errors >= MAX_ERRORS_IN_A_ROW:
                print("Too many errors in a row. Stopped.")
                return

def mode_pixel():
    pt = wintypes.POINT()
    while True:
        user32.GetCursorPos(ctypes.byref(pt))
        color = ImageGrab.grab(bbox=(pt.x, pt.y, pt.x + 1, pt.y + 1)).getpixel((0, 0))
        print(f"x={pt.x} y={pt.y} color={color[:3]}      ", end="\r")
        time.sleep(0.3)

def wait_f9():
    while user32.GetAsyncKeyState(0x78) & 0x8000:
        time.sleep(0.02)
    while not user32.GetAsyncKeyState(0x78) & 0x8000:
        time.sleep(0.02)

def mouse_pos():
    pt = wintypes.POINT(); user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

def mode_calibrate():
    print("Show a battle on screen.")
    print("Move the mouse to the TOP-LEFT corner of the portrait and press F9...")
    wait_f9(); x1, y1 = mouse_pos(); print(f"  -> {x1},{y1}")
    print("Now the BOTTOM-RIGHT corner of the portrait and press F9...")
    wait_f9(); x2, y2 = mouse_pos(); print(f"  -> {x2},{y2}")
    box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    json.dump({"portrait": box}, open(CALIBRATION, "w"))
    ImageGrab.grab(bbox=box).save("portrait_test.png")
    print(f"Saved {box} to calibration.json. Check portrait_test.png")

def mode_test():
    img = ImageGrab.grab(bbox=PORTRAIT)
    img.save("portrait_test.png")
    red, teal = measure_portrait(img)
    mean = tuple(int(v) for v in ImageStat.Stat(img.convert("RGB")).mean)
    print(f"Zone {PORTRAIT}  mean color={mean}")
    print(f"red={red:.0%} teal={teal:.0%} ->", classify(red, teal) or "Quilava not detected")
    print("Check portrait_test.png: it should show only the portrait.")
    if max(mean) < 10:
        print("The capture is BLACK: Dolphin is not windowed or the game is not being captured.")

def mode_detect():
    print("Watching the screen (Ctrl+C to exit)...")
    while True:
        s = ImageGrab.grab()
        red, teal = measure_portrait(s.crop(PORTRAIT))
        print(f"continue={similarity('continue_prompt', s):.2f} cursor_no={similarity('cursor_no', s):.2f} "
              f"menu={similarity('menu', s):.2f} mine={similarity('quilava_mine', s):.2f} "
              f"opponent={similarity('quilava_opponent', s):.2f} "
              f"dialogue={'yes' if dialogue_open(s) else 'no'} "
              f"portrait={classify(red, teal) or '-'}      ", end="\r")
        time.sleep(0.5)

def mode_capture():
    n = 1
    print("Press F9 to save a full screenshot (Ctrl+C to exit).")
    while True:
        wait_f9()
        while os.path.exists(f"capture_{n}.png"):
            n += 1
        ImageGrab.grab().save(f"capture_{n}.png")
        print(f"  capture_{n}.png")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "hunt"
    try:
        if mode == "pixel":
            mode_pixel()
        elif mode == "test":
            print("Measuring in 3 s...")
            time.sleep(3)
            mode_test()
        elif mode == "menu":
            print("Click on Dolphin with the FIGHT menu on screen. Starting in 5 s.")
            time.sleep(5)
            run_battle_menu(verbose=True)
        elif mode == "detect":
            mode_detect()
        elif mode == "search":
            print("Click on Dolphin (at the end of the route). Starting in 5 s.")
            time.sleep(5)
            print("Result:", battle())
        elif mode == "calibrate":
            mode_calibrate()
        elif mode == "capture":
            mode_capture()
        elif mode == "route":
            start = int(sys.argv[2]) if len(sys.argv) > 2 else None
            print("Click on Dolphin. Starting in 5 s." + (f" (from step {start})" if start else ""))
            time.sleep(5)
            walk_route(start, verbose=True)
        else:
            hunt()
    except (Stop, KeyboardInterrupt):
        print("\nStopped.")
    finally:
        release_all()

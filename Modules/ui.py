import os
import random
import shutil
import sys
import threading
import time
from contextlib import contextmanager

from Modules.config import COLUMNS, LEVELS, ROWS, SECTOR_LETTER

REVERSE = "\x1b[7m"
RESET = "\x1b[0m"
CLEAR = "\x1b[2J\x1b[H"
ENTER_ALT = "\x1b[?1049h"
LEAVE_ALT = "\x1b[?1049l"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
NO_WRAP = "\x1b[?7l"
WRAP = "\x1b[?7h"

# the render loop ticks at this rate no matter what; the animation itself runs on the clock, not on the frame count
FPS = 60
LOGO_STEP = 0.04  # seconds per logo growth frame
DOTS_STEP = 0.05  # seconds per step of the dots wave

# the logo, traced pixel by pixel from the png. # = filled. The p drops a row under the baseline, that's the font, not a typo.
LOGO = [
    ".###................#.",
    "#....##..##..#..#.#.##",
    ".##..#.#.#..#.#.#.#.#.",
    "...#.#.#.#..#.#.#.#.#.",
    "###..##..#...#...##..#",
    ".....#................",
]

# stick to characters that exist in code page 437 so it looks right on a plain old console
SHADES = " \u2591\u2592\u2593\u2588"

FANCY = sys.stdout.isatty()
if FANCY and os.name == "nt":
    # a no-op command, but it flips the Windows console into ANSI mode. Without it the escape codes print as garbage. Don't ask me why this works.
    os.system("")


STREAM = sys.stdout


def fix_output():
    global STREAM
    encoding = (sys.stdout.encoding or "").lower().replace("-", "")
    if encoding != "utf8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    STREAM = sys.stdout


def emit(text):
    try:
        STREAM.write(text)
    except UnicodeEncodeError:
        STREAM.reconfigure(encoding="utf-8", errors="replace")
        STREAM.write(text)
    STREAM.flush()


def term_size():
    size = shutil.get_terminal_size((80, 24))
    return size.columns, size.lines


@contextmanager
def takeover(nowrap=False):
    # same trick vim and less use: the terminal saves what's on screen, we get a blank one,
    # and on the way out everything comes back exactly as it was (scrollback included)
    # nowrap is for the animations: a line wider than a shrunken terminal gets cut instead of wrapping onto the next row
    emit(ENTER_ALT + CLEAR + HIDE_CURSOR + (NO_WRAP if nowrap else ""))
    try:
        yield
    finally:
        emit((WRAP if nowrap else "") + SHOW_CURSOR + LEAVE_ALT)


def draw(lines, clear=False):
    columns, rows = term_size()
    top = max((rows - len(lines)) // 2, 0)

    # every line is placed with an absolute cursor move and clipped to the window. No "\n" anywhere: a newline on the
    # last row scrolls the whole screen, and that scrolling (plus re-wrapping) is what made it crawl in a small terminal.
    out = CLEAR if clear else ""
    for i, line in enumerate(lines):
        y = top + i
        if y >= rows:
            break
        x = max((columns - len(line)) // 2, 0)
        out += "\x1b[" + str(y + 1) + ";" + str(x + 1) + "H" + line[:max(columns - x, 0)] + "\x1b[K"

    emit(out)


def run_clock(step):
    # fixed 60 fps loop. step(elapsed, resized) repaints only when the animation moved on or the terminal changed size,
    # but the loop itself (and so the reaction to a resize) never slows down. It returns True when the animation is over.
    start = time.perf_counter()
    deadline = start
    last_size = None
    while True:
        size = term_size()
        if step(time.perf_counter() - start, size != last_size):
            return
        last_size = size

        deadline += 1.0 / FPS
        wait = deadline - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
        else:
            # we're behind (slow terminal): don't try to catch up with a burst of frames
            deadline = time.perf_counter()


def grow_frames():
    height = len(LOGO)
    width = len(LOGO[0])
    delays = [random.randint(0, 6) for _ in range(width)]
    last = max(delays) + height + len(SHADES)

    frames = []
    for t in range(last + 1):
        lines = []
        for r in range(height):
            row = ""
            for c in range(width):
                if LOGO[r][c] == "#":
                    # each pixel waits for its column's delay plus its height above the ground, then climbs through the shades. That's what makes it grow instead of just fade in.
                    level = t - delays[c] - (height - 1 - r)
                    row += SHADES[min(max(level, 0), len(SHADES) - 1)] * 2
                else:
                    row += "  "
            lines.append(row)

        frames.append(lines)

    return frames


def boot_logo():
    fix_output()
    frames = grow_frames()

    if FANCY:
        last = len(frames) - 1
        state = {"shown": None}

        def step(elapsed, resized):
            index = min(int(elapsed / LOGO_STEP), last)
            if index != state["shown"] or resized:
                draw(frames[index], clear=resized)
                state["shown"] = index
            return index == last

        with takeover(nowrap=True):
            run_clock(step)

    # the logo stays in the normal screen so the prompts below it still make sense
    print()
    for line in frames[-1]:
        print("    " + line.rstrip())
    print()


def dots_line(head, count=9):
    parts = []
    for i in range(count):
        behind = head - i
        if 0 <= behind < 4:
            parts.append("\u2588\u2593\u2592\u2591"[behind] * 2)
        else:
            parts.append("\u2591\u2591")
    return "  ".join(parts)


def work_animation(job):
    box = {}

    def run():
        try:
            box["result"] = job()
        except BaseException as error:
            # catch everything, even KeyboardInterrupt, so the main thread can re-raise it instead of the thread dying silently
            box["error"] = error

    # model work runs in a thread so the main thread is free to keep the dots moving
    worker = threading.Thread(target=run, daemon=True)
    worker.start()

    if not FANCY:
        worker.join()
    else:
        count = 9
        period = count + 4
        state = {"shown": None, "end": None}

        def step(elapsed, resized):
            index = int(elapsed / DOTS_STEP)
            if index != state["shown"] or resized:
                draw([dots_line(index % period, count)], clear=resized)
                state["shown"] = index

            if worker.is_alive():
                return False
            # the job is done: keep going until the wave finishes its sweep, otherwise it cuts off mid-pass and looks glitchy.
            # A target step instead of "index % period == 0", so a skipped frame can't make it miss the end and do another lap.
            if state["end"] is None:
                state["end"] = -(-index // period) * period
            return index >= state["end"]

        with takeover(nowrap=True):
            run_clock(step)

    if "error" in box:
        raise box["error"]
    return box["result"]


def getkey():
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            # arrow keys on Windows arrive as two reads: a prefix (0x00 or 0xe0), then the actual key code
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch(), "")
        return clean_key(ch)

    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        # raw mode gets us keys without waiting for enter. The finally puts the terminal back, or the shell stays broken after a crash.
        tty.setraw(fd)
        # os.read instead of sys.stdin.read: Python buffers stdin, so a lone ESC would sit there waiting for bytes that never come
        ch = os.read(fd, 1).decode(errors="ignore")
        if ch == "\x1b":
            if select.select([fd], [], [], 0.05)[0]:
                rest = os.read(fd, 2).decode(errors="ignore")
                return {"[A": "up", "[B": "down", "[D": "left", "[C": "right"}.get(rest, "")
            return "esc"
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

    return clean_key(ch)


def clean_key(ch):
    if ch == "\x03":
        raise KeyboardInterrupt
    if ch in ("\r", "\n"):
        return "enter"
    if ch == "\x1b":
        return "esc"
    return ch


def paint(text, *codes):
    return "".join(codes) + text + RESET


def screen(lines):
    emit(CLEAR + "\n".join("    " + line for line in lines) + "\n")


SINGLE = "\u250c\u2510\u2514\u2518\u2500\u2502"
DOUBLE = "\u2554\u2557\u255a\u255d\u2550\u2551"


def extrude(front, style, dx, dy, side, top, off, total, shadow, reverse_rows=()):
    tl, tr, bl, br, h, v = style
    step = dx // dy
    wf = len(front[0])
    hf = len(front)
    w = wf + dx
    chars = [[" "] * w for _ in range(total)]
    rev = [[False] * w for _ in range(total)]

    def put(y, x, c, r=False):
        chars[y + off][x] = c
        rev[y + off][x] = r

    for r in range(dy):
        xl = dx - step * r
        if r == 0:
            put(0, xl, tl)
            for x in range(xl + 1, xl + wf - 1):
                put(0, x, h)
            put(0, xl + wf - 1, tr)
        else:
            put(r, xl, "/")
            for x in range(xl + 1, xl + wf - 1):
                put(r, x, top)
            put(r, xl + wf - 1, "/")

    for i, line in enumerate(front):
        for x, c in enumerate(line):
            put(dy + i, x, c, i in reverse_rows and 0 < x < wf - 1)

    xb = w - 1
    for y in range(dy + hf):
        left = wf if y >= dy else wf + step * (dy - y)
        right = xb - 1 if y <= hf - 1 else wf - 2 + step * (dy + hf - 1 - y)
        for x in range(left, right + 1):
            put(y, x, side)
        if 1 <= y <= hf - 2:
            put(y, xb, v)
        if y == hf - 1:
            put(y, xb, br)
        if hf <= y <= dy + hf - 2:
            put(y, wf - 1 + step * (dy + hf - 1 - y), "/")

    if shadow:
        for x in range(2, w):
            chars[total - 1][x] = "\u2591"

    lines = []
    for y in range(total):
        line = ""
        for x in range(w):
            line += REVERSE + chars[y][x] + RESET if rev[y][x] else chars[y][x]
        lines.append(line)
    return lines


def sector_rack(number, selected):
    inner = 7
    style = DOUBLE if selected else SINGLE
    tl, tr, bl, br, h, v = style

    title = "[" + str(number) + "]"
    front = [tl + h + title + h * (inner - 1 - len(title)) + tr]
    for _ in range(2):
        front.append(v + "\\|/ \\|/" + v)
    front.append(bl + h * inner + br)

    return extrude(
        front,
        style,
        dx=3,
        dy=3,
        side="\u2593" if selected else "\u2591",
        top="\u2592" if selected else " ",
        off=0 if selected else 1,
        total=9,
        shadow=True,
        reverse_rows={1, 2} if selected else (),
    )


def level_rack(current):
    inner = 25
    tl, tr, bl, br, h, v = SINGLE
    plants = " " + "\\|/  " * 4 + "\\|/" + " "

    front = [tl + h * inner + tr]
    rows = {}
    for level in range(LEVELS, 0, -1):
        rows[level] = len(front)
        front.append(v + plants + v)
        if level > 1:
            front.append("\u251c" + h * inner + "\u2524")
        else:
            front.append(bl + h * inner + br)

    dy = 3
    lines = extrude(
        front,
        SINGLE,
        dx=dy,
        dy=dy,
        side="\u2591",
        top="\u2591",
        off=0,
        total=dy + len(front),
        shadow=False,
        reverse_rows={rows[current]},
    )

    out = []
    for y, line in enumerate(lines):
        label = " " * 11
        for level, row in rows.items():
            if y == dy + row:
                text = ("> LEVEL " if level == current else "  LEVEL ") + str(level) + "  "
                label = paint(text, REVERSE) if level == current else text
        out.append(label + line)
    return out


def pick_sector(sectors):
    current = 0
    per_row = 5

    while True:
        lines = ["SPROUT  >  select sector", ""]
        racks = [sector_rack(i + 1, i == current) for i in range(sectors)]

        for start in range(0, sectors, per_row):
            group = racks[start:start + per_row]
            for row in range(len(group[0])):
                lines.append("  ".join(rack[row] for rack in group))

        lines.append("")
        lines.append("arrows or number: move    enter: select    esc: quit")
        screen(lines)

        key = getkey()
        if key == "enter":
            return current + 1
        if key == "esc":
            return None
        if key == "left":
            current = max(current - 1, 0)
        if key == "right":
            current = min(current + 1, sectors - 1)
        if key == "up" and current - per_row >= 0:
            current -= per_row
        if key == "down" and current + per_row < sectors:
            current += per_row
        if key.isdigit() and 1 <= int(key) <= sectors:
            current = int(key) - 1


def pick_level(sector):
    current = 1

    while True:
        lines = ["SPROUT  >  sector " + str(sector) + "  >  select level", ""]
        lines.extend(level_rack(current))
        lines.append("")
        lines.append("up/down or number: move    enter: select    esc: quit")
        screen(lines)

        key = getkey()
        if key == "enter":
            return current
        if key == "esc":
            return None
        if key == "up":
            current = min(current + 1, LEVELS)
        if key == "down":
            current = max(current - 1, 1)
        if key.isdigit() and 1 <= int(key) <= LEVELS:
            current = int(key)


def pick_cell(sector, level):
    row = 0
    col = 0

    while True:
        title = "SPROUT  >  sector " + str(sector) + "  >  level " + str(level) + "  >  select row and column"
        header = "   " + " ".join(
            paint(str(n + 1).ljust(2), REVERSE) if n == col else str(n + 1).ljust(2) for n in range(COLUMNS)
        )
        lines = [title, "", header]

        for r in range(len(ROWS)):
            cells = []
            for c in range(COLUMNS):
                if r == row and c == col:
                    cells.append(SHADES[4] * 2)
                else:
                    cells.append(SHADES[1] * 2)
            letter = paint(ROWS[r], REVERSE) if r == row else ROWS[r]
            lines.append(letter + "  " + " ".join(cells))

        lines.append("")
        lines.append("row " + ROWS[row] + ", column " + str(col + 1))
        lines.append("arrows (or letter / number): move    enter: confirm    esc: quit")
        screen(lines)

        key = getkey()
        if key == "enter":
            return row, col
        if key == "esc":
            return None
        if key == "left":
            col = max(col - 1, 0)
        if key == "right":
            col = min(col + 1, COLUMNS - 1)
        if key == "up":
            row = max(row - 1, 0)
        if key == "down":
            row = min(row + 1, len(ROWS) - 1)
        if key.isdigit() and 1 <= int(key) <= COLUMNS:
            col = int(key) - 1
        if len(key) == 1 and key.isalpha() and key.upper() in ROWS:
            row = ROWS.index(key.upper())


def select_spot(sectors):
    if not FANCY:
        print("--select needs a real terminal, type the ID instead.")
        return None

    with takeover():
        sector = pick_sector(sectors)
        if sector is None:
            return None
        level = pick_level(sector)
        if level is None:
            return None
        cell = pick_cell(sector, level)
        if cell is None:
            return None

    # the 'A' in the sector part (A2) is hardcoded, nobody told me what the letter stands for. Move it to config if it varies.
    return "PL-" + SECTOR_LETTER + str(sector) + "-" + str(level) + ROWS[cell[0]] + str(cell[1] + 1)

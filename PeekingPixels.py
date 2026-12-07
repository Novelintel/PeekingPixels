import argparse
import os
import subprocess
import sys
import threading
import itertools
import time
import random
import re

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

CELL = 40

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
PURPLE = "\033[95m"
WHITE = "\033[97m"
GREEN = "\033[92m"
RED = "\033[91m"

WIDTH = 72


def animate_startup():
    frames = ["◐", "◓", "◑", "◒"]

    for frame in itertools.islice(itertools.cycle(frames), 12):
        sys.stdout.write(
            f"\r  {PURPLE}{BOLD}{frame} Loading PeekingPixels...{RESET}"
        )
        sys.stdout.flush()
        time.sleep(0.06)

    sys.stdout.write("\r" + " " * 45 + "\r")
    sys.stdout.flush()


def run_with_spinner(message, function, *args):
    stop = threading.Event()

    def spin():
        frames = itertools.cycle(["◐", "◓", "◑", "◒"])

        while not stop.is_set():
            sys.stdout.write(
                f"\r  {PURPLE}{BOLD}{next(frames)} {message}{RESET}"
            )
            sys.stdout.flush()
            time.sleep(0.09)

    thread = threading.Thread(target=spin, daemon=True)
    thread.start()

    try:
        return function(*args)
    finally:
        stop.set()
        thread.join()
        sys.stdout.write("\r" + " " * (len(message) + 8) + "\r")
        sys.stdout.flush()


def clear_line():
    print(f"{DIM}  {'─' * WIDTH}{RESET}")


def section(title):
    print()
    print(f"{PURPLE}{BOLD}  {title}{RESET}")
    clear_line()


def menu_option(key, label, value):
    print(
        f"  {PURPLE}{BOLD}{key:>2}){RESET} "
        f"{WHITE}{label:<20}{RESET} "
        f"{WHITE}{value}{RESET}"
    )


def status(message):
    print(f"\n  {GREEN}✓ {message}{RESET}")


def error(message):
    print(f"\n  {RED}✗ {message}{RESET}")


def prompt():
    return input(f"\n  {PURPLE}{BOLD}❯ {RESET}").strip().lower()


def parse_color(text):
    text = text.strip()

    if all(c in "0123456789abcdefABCDEF" for c in text) and len(text) in (3, 4, 6, 8):
        text = "#" + text

    return np.array(ImageColor.getrgb(text)[:3], dtype=float)


def resolve_font(spec):
    if os.path.isfile(spec):
        return spec

    try:
        path = subprocess.check_output(
            ["fc-match", "-f", "%{file}", spec],
            text=True
        ).strip()

        if path:
            return path

    except (OSError, subprocess.CalledProcessError):
        pass

    raise ValueError(f"Could not find font '{spec}'.")


def installed_fonts():
    try:
        out = subprocess.check_output(
            ["fc-list", ":", "family"],
            text=True
        )

    except OSError:
        sys.exit("fc-list not found. Install fontconfig or pass a .ttf path.")

    return sorted({
        f.strip()
        for line in out.splitlines()
        for f in line.split(",")
        if f.strip()
    })


def list_fonts():
    print("\n".join(installed_fonts()))


def render(digit, font_path, cols, rows, fill):
    W, H = cols * CELL, rows * CELL

    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)

    size = H

    for _ in range(3):
        font = ImageFont.truetype(font_path, max(int(size), 1))
        l, t, r, b = d.textbbox((0, 0), str(digit), font=font)

        scale = min(
            H * fill / max(b - t, 1),
            W * fill / max(r - l, 1)
        )

        size *= scale

    font = ImageFont.truetype(font_path, max(int(size), 1))

    l, t, r, b = d.textbbox((0, 0), str(digit), font=font)

    x = (W - (r - l)) / 2 - l
    y = (H - (b - t)) / 2 - t

    d.text((x, y), str(digit), fill=255, font=font)

    return np.asarray(img, dtype=float) / 255.0


def pixelate(arr, cols, rows):
    return arr.reshape(rows, CELL, cols, CELL).mean(axis=(1, 3))


def colorize(values, bg, fg):
    rgb = bg + (fg - bg) * values[..., None]

    return Image.fromarray(
        rgb.round().astype(np.uint8),
        "RGB"
    )


def draw_grid(img, cols, rows, color, width):
    d = ImageDraw.Draw(img)

    W, H = img.size

    for i in range(1, cols):
        x = round(i * W / cols)
        d.line([(x, 0), (x, H)], fill=color, width=width)

    for j in range(1, rows):
        y = round(j * H / rows)
        d.line([(0, y), (W, y)], fill=color, width=width)

    return img


DEFAULTS = dict(
    bg="#2f3a8c",
    fg="#ffffff",
    grid="2x4",
    font="DejaVu Sans:bold",
    digits="example",
    fill=0.8,
    line="#ffffff",
    out="PeekingPixels.png",
    image="",
    grids="2x4,3x6,4x8",
    img_digits="1",
    overlay="#ff0000",
)


def parse_grid(text):
    try:
        cols, rows = (
            int(n)
            for n in text.lower().replace(" ", "").split("x")
        )

        if cols < 1 or rows < 1:
            raise ValueError

        return cols, rows

    except ValueError:
        raise ValueError(f"Grid must look like 2x4 (got '{text}')")


def generate(s):
    cols, rows = parse_grid(s["grid"])

    bg = parse_color(s["bg"])
    fg = parse_color(s["fg"])

    line = tuple(parse_color(s["line"]).astype(int))

    font_path = resolve_font(s["font"])

    W, H = cols * CELL, rows * CELL

    pad = 24
    n = len(s["digits"])

    sheet = Image.new(
        "RGB",
        (n * (W + pad) + pad, 3 * H + 4 * pad),
        (26, 26, 26)
    )

    for i, ch in enumerate(s["digits"]):
        arr = render(ch, font_path, cols, rows, s["fill"])

        small = pixelate(arr, cols, rows)

        original = colorize(arr, bg, fg)

        draw_grid(original, cols, rows, line, 2)

        plain = colorize(small, bg, fg).resize(
            (W, H),
            Image.Resampling.NEAREST
        )

        gridded = plain.copy()

        draw_grid(
            gridded,
            cols,
            rows,
            line,
            4 if cols * rows <= 40 else 2
        )

        x = pad + i * (W + pad)

        sheet.paste(original, (x, pad))
        sheet.paste(gridded, (x, 2 * pad + H))
        sheet.paste(plain, (x, 3 * pad + 2 * H))

    sheet.save(s["out"])

    return sheet


def find_content_bbox(img, threshold=20):
    arr = np.asarray(img).astype(int)

    corners = np.array([
        arr[0, 0],
        arr[0, -1],
        arr[-1, 0],
        arr[-1, -1]
    ])

    bg = np.median(corners, axis=0)

    diff = np.max(np.abs(arr - bg), axis=2)

    ys, xs = np.where(diff > threshold)

    if len(xs) == 0:
        return (0, 0, img.width, img.height)

    return (
        int(xs.min()),
        int(ys.min()),
        int(xs.max()) + 1,
        int(ys.max()) + 1
    )


def overlay_sheet(s):
    path = os.path.expanduser(
        str(s["image"]).strip().strip("'\"")
    )

    if not path:
        raise ValueError(
            "No image set. Use option 8 to add an image path."
        )

    try:
        img = Image.open(path).convert("RGB")

    except OSError as e:
        raise ValueError(f"Can't open image: {e}")

    n = int(s["img_digits"])

    color = tuple(parse_color(s["overlay"]).astype(int))

    grids = [
        g.strip()
        for g in s["grids"].split(",")
        if g.strip()
    ]

    if not grids:
        raise ValueError("No grids set. Use option 9.")

    bbox = find_content_bbox(img)

    img = img.crop(bbox)

    h = 600
    w = max(1, round(img.width * h / img.height))

    img = img.resize(
        (w, h),
        Image.Resampling.NEAREST if img.height < h else Image.Resampling.LANCZOS
    )

    try:
        label_font = ImageFont.truetype(
            resolve_font("DejaVu Sans"),
            24
        )

    except Exception:
        label_font = ImageFont.load_default()

    pad, label_h = 24, 40

    per_row = min(3, len(grids))
    nrows = -(-len(grids) // per_row)

    sheet = Image.new(
        "RGB",
        (
            per_row * (w + pad) + pad,
            nrows * (h + label_h + pad) + pad
        ),
        (26, 26, 26)
    )

    d = ImageDraw.Draw(sheet)

    for k, g in enumerate(grids):
        cols, rows = parse_grid(g)

        panel = img.copy()

        draw_grid(
            panel,
            cols * n,
            rows,
            color,
            max(2, h // 150)
        )

        x = pad + (k % per_row) * (w + pad)
        y = pad + (k // per_row) * (h + label_h + pad)

        label = g if n == 1 else f"{g} per character, {n} characters"

        d.text(
            (x, y),
            label,
            fill=(255, 255, 255),
            font=label_font
        )

        sheet.paste(panel, (x, y + label_h))

    out = os.path.splitext(s["out"])[0] + "_overlay.png"

    sheet.save(out)

    return sheet, out


def unique_puzzle_path():
    folder = os.path.expanduser("~")

    base = os.path.join(
        folder,
        "PeekingPixels_Puzzle.png"
    )

    if not os.path.exists(base):
        return base

    i = 2

    while True:
        path = os.path.join(
            folder,
            f"PeekingPixels_Puzzle_{i}.png"
        )

        if not os.path.exists(path):
            return path

        i += 1


PUZZLE_THEMES = [
    {
        "name": "Discord",
        "background": "#313338",
        "bubble": "#383A40",
        "text": "#F2F3F5"
    },
    {
        "name": "iMessage",
        "background": "#F2F2F7",
        "bubble": "#007AFF",
        "text": "#FFFFFF"
    },
    {
        "name": "WhatsApp",
        "background": "#EFEAE2",
        "bubble": "#D9FDD3",
        "text": "#111B21"
    },
    {
        "name": "Telegram",
        "background": "#17212B",
        "bubble": "#2B5278",
        "text": "#FFFFFF"
    },
    {
        "name": "Messenger",
        "background": "#F0F2F5",
        "bubble": "#0084FF",
        "text": "#FFFFFF"
    },
    {
        "name": "Instagram",
        "background": "#FFFFFF",
        "bubble": "#EFEFEF",
        "text": "#262626"
    },
    {
        "name": "Snapchat",
        "background": "#FFFC00",
        "bubble": "#FFFFFF",
        "text": "#000000"
    },
    {
        "name": "Signal",
        "background": "#FFFFFF",
        "bubble": "#3A76F0",
        "text": "#FFFFFF"
    },
    {
        "name": "Slack",
        "background": "#1A1D21",
        "bubble": "#222529",
        "text": "#D1D2D3"
    },
    {
        "name": "Google Chat",
        "background": "#F8F9FA",
        "bubble": "#D3E3FD",
        "text": "#1F1F1F"
    },
    {
        "name": "LINE",
        "background": "#7494B8",
        "bubble": "#FFFFFF",
        "text": "#333333"
    },
    {
        "name": "Viber",
        "background": "#665CAC",
        "bubble": "#FFFFFF",
        "text": "#333333"
    }
]


PUZZLE_CONTENT = {
    "easy": {
        "usernames": [
            "@ShadowWolf92",
            "@pixelmaster",
            "@alex_2008",
            "@NightOwl",
            "@BlueDragon47",
            "@unknown_user",
            "@CyberFox",
            "@Moonlight23",
            "@ghost.exe",
            "@star_gazer",
            "@coffeeaddict",
            "@littlecloud"
        ],
        "sentences": [
            "Meet me after school",
            "The package arrived today",
            "Call me when you get home",
            "I left my phone upstairs",
            "We should meet tomorrow",
            "The movie starts at seven",
            "Please bring your keys",
            "I will text you later"
        ],
        "phones": [
            "+1 202-555-0142",
            "+1 202-555-0187",
            "+1 202-555-0126",
            "+1 202-555-0193",
            "+1 202-555-0108",
            "+1 202-555-0164"
        ],
        "passwords": [
            "Demo!Cloud_4829",
            "PurpleTiger#731",
            "Pixel_Secret92!",
            "FakePass!2048",
            "Moonlight#583",
            "BlueSky!4912"
        ]
    },
    "medium": {
        "usernames": [
            "@TheRealShadowWolf",
            "@pixelmaster_2008",
            "@NightOwlGaming",
            "@BlueDragonOfficial",
            "@unknown_user_472",
            "@CyberFox_Online",
            "@MoonlightExplorer",
            "@ghost_in_the_system",
            "@star_gazer_92"
        ],
        "sentences": [
            "I think someone left their phone in the classroom",
            "We should probably meet near the old train station",
            "The package you ordered should arrive tomorrow morning",
            "I will send you the pictures when I get home",
            "Someone left a strange message on my computer",
            "Remember to bring everything for the trip tomorrow",
            "I think we should talk about what happened yesterday"
        ],
        "phones": [
            "+1 202-555-0142",
            "+1 202-555-0187",
            "+1 202-555-0126",
            "+1 202-555-0193",
            "+1 202-555-0108",
            "+1 202-555-0164"
        ],
        "passwords": [
            "Demo!Cloud_4829",
            "PurpleTiger#731",
            "Pixel_Secret92!",
            "FakePass!2048",
            "Moonlight#583",
            "Example$Password7",
            "BlueSky!4912"
        ]
    },
    "hard": {
        "usernames": [
            "@TheOfficialShadowWolf92",
            "@pixelmaster_2008_official",
            "@NightOwlGamingCommunity",
            "@BlueDragon_Online_47",
            "@unknown_user_from_the_north",
            "@CyberFox_OfficialAccount",
            "@MoonlightExplorer_2008"
        ],
        "sentences": [
            "I think someone has been accessing my account without permission",
            "The documents should arrive at the office before the meeting tomorrow",
            "I received a message from someone I haven't spoken to in years",
            "We need to discuss everything that happened during the weekend",
            "Someone appears to have changed the settings on my computer",
            "I will explain everything when we finally meet again tomorrow",
            "The information you requested should be available later this afternoon"
        ],
        "phones": [
            "+1 202-555-0142",
            "+1 202-555-0187",
            "+1 202-555-0126",
            "+1 202-555-0193",
            "+1 202-555-0108",
            "+1 202-555-0164"
        ],
        "passwords": [
            "Demo!Cloud_4829",
            "PurpleTiger#731",
            "Pixel_Secret92!",
            "FakePass!2048",
            "Moonlight#583",
            "Example$Password7",
            "BlueSky!4912"
        ]
    }
}


def get_puzzle_content(difficulty):
    content = PUZZLE_CONTENT[difficulty]

    category = random.choice([
        "usernames",
        "sentences",
        "phones",
        "passwords"
    ])

    text = random.choice(content[category])

    spans = []

    if category == "sentences":
        words = list(re.finditer(r"\S+", text))

        if difficulty == "easy":
            selected = random.choice(words)
            spans = [(selected.start(), selected.end())]

        elif difficulty == "medium":
            if random.choice([True, False]):
                selected = random.choice(words)
                spans = [(selected.start(), selected.end())]
            else:
                spans = [(0, len(text))]

        else:
            spans = [(0, len(text))]

    else:
        spans = [(0, len(text))]

    return text, spans, category


def pixelate_region(image, box, cols, rows):
    x0, y0, x1, y1 = box

    region = image.crop((x0, y0, x1, y1))

    small_width = max(1, cols)
    small_height = max(1, rows)

    small = region.resize(
        (small_width, small_height),
        Image.Resampling.BOX
    )

    pixelated = small.resize(
        region.size,
        Image.Resampling.NEAREST
    )

    image.paste(pixelated, (x0, y0))


def generate_puzzle(difficulty):
    if difficulty not in ("easy", "medium", "hard"):
        raise ValueError("Invalid difficulty")

    text, spans, category = get_puzzle_content(difficulty)

    grid_ranges = {
        "easy": ((3, 5), (4, 8)),
        "medium": ((2, 4), (4, 6)),
        "hard": ((2, 3), (4, 5))
    }

    min_grid, max_grid = grid_ranges[difficulty]

    cols = random.randint(min_grid[0], max_grid[0])
    rows = random.randint(min_grid[1], max_grid[1])

    theme = random.choice(PUZZLE_THEMES)

    font_path = resolve_font("DejaVu Sans")
    font = ImageFont.truetype(font_path, 34)

    temp = Image.new("RGB", (1, 1))
    d = ImageDraw.Draw(temp)

    bbox = d.textbbox((0, 0), text, font=font)

    left, top, right, bottom = bbox

    text_width = right - left
    text_height = bottom - top

    padding_x = 24
    padding_y = 20

    text_layer = Image.new(
        "RGB",
        (
            max(1, text_width + 10),
            max(1, text_height + 10)
        ),
        theme["bubble"]
    )

    td = ImageDraw.Draw(text_layer)

    td.text(
        (5 - left, 5 - top),
        text,
        fill=ImageColor.getrgb(theme["text"]),
        font=font
    )

    for start, end in spans:
        x0 = round(5 + font.getlength(text[:start]))
        x1 = round(5 + font.getlength(text[:end]))

        x0 = max(0, min(x0, text_layer.width - 1))
        x1 = max(x0 + 1, min(x1, text_layer.width))

        y0 = 0
        y1 = text_layer.height

        character_count = max(1, len(text[start:end]))

        pixelate_region(
            text_layer,
            (x0, y0, x1, y1),
            cols * character_count,
            rows
        )

    bubble_width = text_layer.width + padding_x * 2
    bubble_height = text_layer.height + padding_y * 2

    canvas_width = max(600, bubble_width + 100)
    canvas_height = max(220, bubble_height + 100)

    sheet = Image.new(
        "RGB",
        (canvas_width, canvas_height),
        theme["background"]
    )

    bubble_x = 40
    bubble_y = (canvas_height - bubble_height) // 2

    d = ImageDraw.Draw(sheet)

    d.rounded_rectangle(
        (
            bubble_x,
            bubble_y,
            bubble_x + bubble_width,
            bubble_y + bubble_height
        ),
        radius=18,
        fill=theme["bubble"]
    )

    sheet.paste(
        text_layer,
        (
            bubble_x + padding_x,
            bubble_y + padding_y
        )
    )

    out = unique_puzzle_path()

    sheet.save(out)

    return out


def puzzle_menu():
    while True:
        print()
        print(f"{PURPLE}{BOLD}  === Puzzle Generator ==={RESET}")

        clear_line()

        print(f"  {PURPLE}{BOLD}1){RESET} {WHITE}Easy{RESET}")
        print(f"  {PURPLE}{BOLD}2){RESET} {WHITE}Medium{RESET}")
        print(f"  {PURPLE}{BOLD}3){RESET} {WHITE}Hard{RESET}")

        clear_line()

        print(f"  {RED}{BOLD}q){RESET} Quit")

        choice = prompt()

        if choice == "q":
            return

        difficulties = {
            "1": "easy",
            "2": "medium",
            "3": "hard"
        }

        difficulty = difficulties.get(choice)

        if difficulty is None:
            error("Pick 1, 2, 3 or q.")
            continue

        try:
            out = run_with_spinner(
                "Generating puzzle...",
                generate_puzzle,
                difficulty
            )

        except Exception as e:
            error(f"Error: {e}")
            continue

        print()
        print(f"  {GREEN}{BOLD}✓ Puzzle saved as:{RESET}")
        print(f"  {WHITE}{os.path.basename(out)}{RESET}")
        print(f"  {DIM}{out}{RESET}")

        input(f"\n  {PURPLE}Press Enter to continue...{RESET}")

        return


def pick_font(current):
    print("\nType a font name (e.g. Liberation Serif), a .ttf path,")
    print("a number from the list, or ? to browse (?mono filters the list).")

    shown = []

    while True:
        v = input(f"Font [{current}]: ").strip()

        if not v:
            return current

        if v.startswith("?"):
            q = v[1:].strip().lower()

            shown = [
                f for f in installed_fonts()
                if q in f.lower()
            ]

            for i, f in enumerate(shown, 1):
                print(f"  {PURPLE}{i:3}){RESET} {WHITE}{f}{RESET}")

            if not shown:
                print("  (no matches)")

            continue

        if v.isdigit():
            idx = int(v) - 1

            if not 0 <= idx < len(shown):
                print("  Not in the list. Use ? first.")
                continue

            v = shown[idx]

        if os.path.isfile(v):
            return v

        if ":" not in v:
            bold = input("Bold? [Y/n]: ").strip().lower() != "n"
            v = v + (":bold" if bold else "")

        try:
            resolve_font(v)
            return v

        except ValueError as e:
            print(" ", e)


def validate(name, v):
    if name in ("bg", "fg", "line", "overlay"):
        parse_color(v)

    elif name == "grid":
        parse_grid(v)

    elif name == "grids":
        for g in v.split(","):
            parse_grid(g)

    elif name == "digits":
        if not v.strip():
            raise ValueError("Enter at least one character")

        if any(not c.isprintable() for c in v):
            raise ValueError("Non-printable characters are not supported")

    elif name == "fill":
        if not 0 < float(v) <= 1:
            raise ValueError("Fill must be greater than 0 and at most 1")

    elif name == "img_digits":
        if not (str(v).isdigit() and int(v) >= 1):
            raise ValueError("Enter a whole number, 1 or more")

    elif name == "image":
        p = os.path.expanduser(v.strip().strip("'\""))

        if not os.path.isfile(p):
            raise ValueError("File not found")


class ThemedHelpFormatter(argparse.HelpFormatter):
    def _format_heading(self, heading):
        return f"{PURPLE}{BOLD}{heading}:{RESET}\n"

    def _format_usage(self, usage, actions, groups, prefix):
        result = super()._format_usage(
            usage,
            actions,
            groups,
            prefix
        )

        if result.startswith("usage:"):
            result = (
                f"{PURPLE}{BOLD}usage:{RESET}"
                f"{WHITE}{result[6:]}{RESET}"
            )

        return result

    def _format_action_invocation(self, action):
        if not action.option_strings:
            return f"{WHITE}{super()._format_action_invocation(action)}{RESET}"

        options = ", ".join(
            f"{PURPLE}{BOLD}{option}{RESET}"
            for option in action.option_strings
        )

        if action.nargs == 0:
            return options

        default = self._get_default_metavar_for_optional(action)
        args = self._format_args(action, default)

        return f"{options} {WHITE}{args}{RESET}"

    def _fill_text(self, text, width, indent):
        result = super()._fill_text(text, width, indent)
        return f"{WHITE}{result}{RESET}"


def build_parser():
    try:
        p = argparse.ArgumentParser(
            description="Pixelate digits, letters and special characters.",
            formatter_class=ThemedHelpFormatter,
            color=False
        )
    except TypeError:
        p = argparse.ArgumentParser(
            description="Pixelate digits, letters and special characters.",
            formatter_class=ThemedHelpFormatter
        )

    p.add_argument("--menu", action="store_true", help="open the interactive menu")

    p.add_argument("--bg", default=DEFAULTS["bg"], help="background color")
    p.add_argument("--fg", default=DEFAULTS["fg"], help="foreground color")
    p.add_argument("--grid", default=DEFAULTS["grid"], help="grid dimensions")
    p.add_argument("--font", default=DEFAULTS["font"], help="font name or file path")

    p.add_argument(
        "--digits",
        default=DEFAULTS["digits"],
        help="characters to pixelate"
    )

    p.add_argument(
        "--fill",
        type=float,
        default=DEFAULTS["fill"],
        help="character fill percentage"
    )

    p.add_argument("--line", default=DEFAULTS["line"], help="grid line color")
    p.add_argument("--out", default=DEFAULTS["out"], help="output filename")

    p.add_argument(
        "--image",
        default="",
        help="analyze an image instead of generating characters"
    )

    p.add_argument(
        "--grids",
        default=DEFAULTS["grids"],
        help="comma-separated candidate grids"
    )

    p.add_argument(
        "--image-digits",
        dest="img_digits",
        default=DEFAULTS["img_digits"],
        help="number of characters side by side in the image"
    )

    p.add_argument(
        "--overlay",
        default=DEFAULTS["overlay"],
        help="overlay grid color"
    )

    p.add_argument(
        "--puzzle",
        choices=["easy", "medium", "hard"],
        help="generate a puzzle at the selected difficulty"
    )

    p.add_argument(
        "--list-fonts",
        action="store_true",
        help="list installed fonts"
    )

    p.add_argument(
        "--show",
        action="store_true",
        help="open the generated image"
    )

    return p


def menu():
    s = dict(DEFAULTS)

    pixel_items = [
        ("1", "Background color", "bg"),
        ("2", "Digit color", "fg"),
        ("3", "Grid (COLSxROWS)", "grid"),
        ("4", "Font", "font"),
        ("5", "Characters", "digits"),
        ("6", "Grid line color", "line"),
        ("7", "Output file", "out"),
    ]

    image_items = [
        ("8", "Image path", "image"),
        ("9", "Grids to try", "grids"),
        ("10", "Characters in image", "img_digits"),
        ("11", "Overlay line color", "overlay"),
    ]

    items = pixel_items + image_items

    animate_startup()

    while True:
        print()
        print(f"{PURPLE}{BOLD}  ╔{'═' * WIDTH}╗{RESET}")
        print(f"{PURPLE}{BOLD}  ║{'PeekingPixels':^{WIDTH}}║{RESET}")
        print(f"{PURPLE}{BOLD}  ╚{'═' * WIDTH}╝{RESET}")

        section("=== PeekingPixels ===")

        for key, label, name in pixel_items:
            value = (
                "0-9, a-z, A-Z, special characters"
                if name == "digits" and s[name] == "example"
                else s[name]
            )

            menu_option(key, label, value)

        section("=== Image Analysis ===")

        for key, label, name in image_items:
            menu_option(key, label, s[name] or "(none)")

        clear_line()

        print(f"  {PURPLE}{BOLD}12){RESET} Generate a puzzle")
        print()
        print(f"  {GREEN}{BOLD}g){RESET} Generate")
        print(f"  {GREEN}{BOLD}o){RESET} Generate and open")
        print(f"  {GREEN}{BOLD}i){RESET} Overlay grids on image (opens result)")
        print(f"  {RED}{BOLD}q){RESET} Quit")

        clear_line()

        choice = prompt()

        if choice == "q":
            return

        if choice == "12":
            puzzle_menu()
            continue

        if choice in ("g", "o"):
            try:
                sheet = run_with_spinner(
                    "Generating characters...",
                    generate,
                    s
                )

            except Exception as e:
                error(f"Error: {e}")
                continue

            status(f"Saved {s['out']}")

            if choice == "o":
                sheet.show()

            continue

        if choice == "i":
            try:
                sheet, out = run_with_spinner(
                    "Analyzing image...",
                    overlay_sheet,
                    s
                )

            except Exception as e:
                error(f"Error: {e}")
                continue

            status(f"Saved {out}")
            sheet.show()
            continue

        name = next(
            (n for k, _, n in items if k == choice),
            None
        )

        if name is None:
            error("Pick a number, g, o, i, 12 or q.")
            continue

        if name == "font":
            s["font"] = pick_font(s["font"])
            continue

        hint = (
            "  (separate several with commas, e.g. 2x4,3x6)"
            if name == "grids"
            else ""
        )

        v = input(
            f"\n  {PURPLE}New value [{s[name] or 'none'}]{hint}: {RESET}"
        ).strip()

        if not v:
            continue

        try:
            validate(name, v)

        except ValueError as e:
            error(f"Invalid: {e}")
            continue

        s[name] = (
            v.strip("'\"")
            if name == "image"
            else v
        )


def main():
    if len(sys.argv) == 1:
        return menu()

    p = build_parser()

    a = p.parse_args()

    if a.menu:
        return menu()

    if a.list_fonts:
        return list_fonts()

    try:
        validate("bg", a.bg)
        validate("fg", a.fg)
        validate("line", a.line)
        validate("overlay", a.overlay)
        validate("grid", a.grid)
        validate("grids", a.grids)
        validate("digits", a.digits)
        validate("fill", a.fill)
        validate("img_digits", a.img_digits)

        if a.image:
            validate("image", a.image)

        if a.puzzle:
            out = run_with_spinner(
                "Generating puzzle...",
                generate_puzzle,
                a.puzzle
            )

            print(f"\n  {GREEN}{BOLD}✓ Puzzle saved as:{RESET}")
            print(f"  {WHITE}{os.path.basename(out)}{RESET}")
            print(f"  {DIM}{out}{RESET}")

            if a.show:
                Image.open(out).show()

            return

        if a.image:
            sheet, out = run_with_spinner(
                "Analyzing image...",
                overlay_sheet,
                vars(a)
            )

        else:
            sheet = run_with_spinner(
                "Generating characters...",
                generate,
                vars(a)
            )

            out = a.out

    except (ValueError, OSError) as e:
        sys.exit(f"{RED}Error: {e}{RESET}")

    print(f"\n  {GREEN}✓ Saved {out}{RESET}")

    if a.show:
        sheet.show()


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        print(f"\n{PURPLE}Exiting...{RESET}")
        sys.exit(0)

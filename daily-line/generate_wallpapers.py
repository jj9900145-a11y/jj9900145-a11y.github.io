#!/usr/bin/env python3
"""Generate 1080x1920 wallpapers and 360x640 gallery previews for Daily Line."""
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Output next to this file if site/wallpapers exists, else ./wallpapers
HERE = Path(__file__).resolve().parent
if (HERE / "site" / "wallpapers").is_dir() or (HERE / "site").is_dir():
    OUT = HERE / "site" / "wallpapers"
elif (HERE / "wallpapers").is_dir() or HERE.name == "daily-line":
    OUT = HERE / "wallpapers"
else:
    OUT = HERE / "wallpapers"
OUT.mkdir(parents=True, exist_ok=True)
PREVIEWS = OUT / "previews"
PREVIEWS.mkdir(parents=True, exist_ok=True)

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

QUOTES = [
    ("01", "The only thing we have to fear is fear itself.", "Franklin D. Roosevelt"),
    ("02", "And so, my fellow Americans: ask not what your country can do for you—ask what you can do for your country.", "John F. Kennedy"),
    ("03", "It is not the critic who counts; not the man who points out how the strong man stumbles, or where the doer of deeds could have done them better.", "Theodore Roosevelt"),
    ("04", "Hope is the thing with feathers\nThat perches in the soul,\nAnd sings the tune without the words,\nAnd never stops at all,", "Emily Dickinson"),
    ("05", "To be, or not to be, that is the question.", "William Shakespeare"),
    ("06", "All that we see or seem\nIs but a dream within a dream.", "Edgar Allan Poe"),
    ("07", "Two roads diverged in a wood, and I—\nI took the one less traveled by,\nAnd that has made all the difference.", "Robert Frost"),
    ("08", "It was the best of times, it was the worst of times,", "Charles Dickens"),
    ("09", "I went to the woods because I wished to live deliberately, to front only the essential facts of life, and see if I could not learn what it had to teach, and not, when I came to die, discover that I had not lived.", "Henry David Thoreau"),
    ("10", "Some are born great, some achieve greatness, and some have greatness thrust upon 'em.", "William Shakespeare"),
]


def make(q, author, dest):
    bg, fg, af = (18, 24, 44), (245, 240, 230), (190, 180, 160)
    im = Image.new("RGB", (1080, 1920), bg)
    d = ImageDraw.Draw(im)
    n = len(q)
    size = 64 if n < 90 else 54 if n < 160 else 44 if n < 260 else 38
    F = ImageFont.truetype(FONT_SERIF, size)
    S = ImageFont.truetype(FONT_SANS, 36)
    wrap_w = 22 if size >= 54 else 28 if size >= 44 else 32
    lines = []
    for para in q.split("\n"):
        if para.strip() == "":
            lines.append("")
        else:
            lines.extend(textwrap.wrap(para, wrap_w) or [para])
    line_h = int(size * 1.35)
    y = 960 - (len(lines) * line_h) // 2
    for line in lines:
        if line == "":
            y += line_h // 2
            continue
        w = d.textlength(line, font=F)
        d.text(((1080 - w) / 2, y), line, font=F, fill=fg)
        y += line_h
    attr = "— " + author
    w = d.textlength(attr, font=S)
    d.text(((1080 - w) / 2, y + 48), attr, font=S, fill=af)
    im.save(dest, "PNG", optimize=True)


def make_previews(full_png, stem):
    im = Image.open(full_png)
    prev = im.resize((360, 640), Image.Resampling.LANCZOS)
    webp = PREVIEWS / f"{stem}.webp"
    png = PREVIEWS / f"{stem}.png"
    prev.save(webp, "WEBP", quality=80, method=6)
    prev.save(png, "PNG", optimize=True)
    print("wrote", webp, webp.stat().st_size, "and", png, png.stat().st_size)


def main():
    for i, q, a in QUOTES:
        dest = OUT / f"{i}.png"
        if not dest.exists():
            make(q, a, dest)
            print("wrote", dest, dest.stat().st_size)
        else:
            print("keep", dest, dest.stat().st_size)
        make_previews(dest, i)


if __name__ == "__main__":
    main()

"""Render the orange cut-paper cover from an original video frame."""

import shutil
import subprocess
import sys
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


SIZE = (1080, 1440)
PAPER = "#e8e4da"
LANCZOS = Image.Resampling.LANCZOS
BICUBIC = Image.Resampling.BICUBIC


def orange_paper():
    random = Random(32)
    clouds = Image.frombytes("L", (12, 18), random.randbytes(12 * 18)).resize(SIZE, BICUBIC)
    base = ImageOps.colorize(clouds, "#db6410", "#f58a19")
    grain = Image.frombytes("L", SIZE, random.randbytes(SIZE[0] * SIZE[1]))
    return ImageChops.soft_light(base, grain.point(lambda value: 115 + value // 10).convert("RGB"))


def lettering(lines, font, scale):
    rows = []
    for line in lines:
        tiles = []
        for index, char in enumerate(line):
            if char.isspace():
                tiles.append((Image.new("L", (font.size // 3, 1)), 0))
                continue
            left, top, right, bottom = font.getbbox(char, stroke_width=2)
            tile = Image.new("L", (max(1, right - left), max(1, bottom - top)))
            ImageDraw.Draw(tile).text((-left, -top), char, font=font, fill=255, stroke_width=2)
            factor = (1, 0.87, 1.04, 0.94)[index % 4]
            tile = tile.resize((max(1, round(tile.width * factor)), max(1, round(tile.height * factor))), LANCZOS)
            tile = tile.rotate((8, -6, 10, -4)[index % 4], resample=BICUBIC, expand=True)
            tiles.append((tile, (6, 0, 10, 3)[index % 4]))
        kerning = min(14, font.size // 10)
        steps = [max(1, tile.width - kerning) for tile, _ in tiles[:-1]]
        row = Image.new("L", (sum(steps) + tiles[-1][0].width,
                              max(tile.height + offset for tile, offset in tiles)))
        x = 0
        for (tile, offset), step in zip(tiles, [*steps, 0]):
            y = (row.height - tile.height) // 2 + offset // 2
            overlapped = row.crop((x, y, x + tile.width, y + tile.height))
            row.paste(ImageChops.lighter(overlapped, tile), (x, y))
            x += step
        rows.append(row.crop(row.getbbox()))
    combined = Image.new("L", (max(row.width for row in rows), sum(row.height for row in rows) + 6 * (len(rows) - 1)))
    y = 0
    for row in rows:
        combined.paste(row, ((combined.width - row.width) // 2, y))
        y += row.height + 6
    factor = min(round(1000 * scale) / combined.width, round(330 * scale) / combined.height,
                 1050 / combined.width, 375 / combined.height, 1.5)
    return combined.resize((max(1, round(combined.width * factor)), max(1, round(combined.height * factor))), LANCZOS)


def foreground_mask(frame):
    if sys.platform != "darwin" or not (swift := shutil.which("swift")):
        return None
    with TemporaryDirectory(prefix="cover-foreground-") as work:
        source, result = Path(work) / "frame.png", Path(work) / "mask.png"
        ImageOps.contain(frame, (1280, 1280), LANCZOS).save(source)
        try:
            subprocess.run([swift, str(Path(__file__).with_name("foreground_mask.swift")), str(source), str(result)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            with Image.open(result) as image:
                return image.convert("L").resize(frame.size, LANCZOS).point(lambda value: 255 if value >= 148 else 0)
        except (OSError, subprocess.SubprocessError):
            return None


def photo_and_mask(frame, use_cutout, protected):
    mask = foreground_mask(frame) if use_cutout else None
    box = mask.getbbox() if mask else None
    if box and protected:
        x0, y0, x1, y1 = protected
        if not (box[0] <= x0 and box[1] <= y0 and box[2] >= x1 and box[3] >= y1):
            box = None
    if box and (box[2] - box[0]) * (box[3] - box[1]) > frame.width * frame.height * 0.03:
        return frame.crop(box), mask.crop(box)
    return frame, None


def newspaper_photo(photo):
    gray = ImageOps.autocontrast(ImageOps.grayscale(photo), cutoff=1).point(lambda value: round(22 + value * 0.85))
    dots = Image.new("L", gray.size)
    draw = ImageDraw.Draw(dots)
    sample = gray.load()
    for y in range(3, gray.height, 7):
        for x in range(3 + (y // 7 % 2) * 3, gray.width, 7):
            radius = 0.6 + 2.4 * (1 - sample[x, y] / 255)
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=76)
    return Image.composite(Image.new("RGB", gray.size, "#262421"), gray.convert("RGB"), dots)


def paste_photo(canvas, frame, region, cutout, protected):
    photo, mask = photo_and_mask(frame, cutout, protected)
    top, bottom = region
    photo = ImageOps.contain(photo, (1015, bottom - top), LANCZOS)
    w, h = photo.size
    if mask:
        mask = mask.resize(photo.size, LANCZOS)
    else:
        retain_frame = protected is not None or not cutout
        mask = Image.new("L", photo.size, 255 if retain_frame else 0)
        if not retain_frame:
            corner = min(w, h) // 12
            ImageDraw.Draw(mask).polygon([(corner, 0), (w - 1, 0), (w - 1, h - corner),
                                          (w - corner, h - 1), (0, h - 1), (0, corner)], fill=255)

    edge = 30
    outline = ImageOps.expand(mask, border=edge).filter(ImageFilter.MaxFilter(39))
    coarse = (max(2, outline.width // 26), max(2, outline.height // 26))
    outline = outline.resize(coarse, Image.Resampling.BOX).resize(outline.size, Image.Resampling.BILINEAR)
    outline = outline.point(lambda value: 255 if value >= 124 else 0)
    outline = ImageChops.lighter(outline, ImageOps.expand(mask, border=edge))
    x = max(0, (SIZE[0] - w) // 2 - 70)
    y = bottom - h if bottom >= SIZE[1] else top + (bottom - top - h) // 2
    canvas.paste("#813008", (x - edge + 10, y - edge + 15), outline.filter(ImageFilter.GaussianBlur(9)))
    canvas.paste(PAPER, (x - edge, y - edge), outline)
    canvas.paste(newspaper_photo(photo), (x, y), mask)


def paste_label(canvas, text, font, palette, y, accent):
    left, top, right, bottom = font.getbbox(text)
    w, h = right - left + 40, bottom - top + 22
    strip = Image.new("RGBA", (w, h), palette["accent_color"] if accent else "#4e2a1b")
    ImageDraw.Draw(strip).text((20 - left, 11 - top), text, fill=palette["subtitle_color"], font=font)
    strip = strip.rotate(7, expand=True, resample=BICUBIC)
    canvas.paste(strip, (SIZE[0] - strip.width - 34, y), strip)


def render_collage(frame, lines, font, label, label_font, palette, position, scale, accent, protected, cutout):
    canvas = orange_paper()
    headline = lettering(lines, font, scale)
    y = {"top": 42, "middle": (SIZE[1] - headline.height) // 2,
         "bottom": SIZE[1] - headline.height - 42}[position]
    x = max(16, (SIZE[0] - headline.width) // 2 - 18)
    canvas.paste(palette["title_color"], (x, y), headline)
    region = (34, y - 35) if position == "bottom" else (y + headline.height + 12, SIZE[1] + 3)
    paste_photo(canvas, frame, region, cutout, protected)
    if label_font:
        paste_label(canvas, label, label_font, palette, y - 110 if position == "bottom" else 1288, accent)
    return canvas

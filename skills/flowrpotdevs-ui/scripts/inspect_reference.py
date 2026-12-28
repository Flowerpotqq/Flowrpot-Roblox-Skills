"""Read a local image or ZIP without extracting it. Requires Pillow."""

import argparse
from collections import Counter
from io import BytesIO
from itertools import groupby
from pathlib import Path
from zipfile import BadZipFile, ZipFile, is_zipfile

from PIL import Image, ImageOps


def repeated_band(lines):
    # Pick the longest run of identical non-empty RGBA scanlines.
    candidates = []
    for row, run in groupby(enumerate(lines), key=lambda pair: pair[1]):
        start = next(run)[0]
        length = 1 + sum(1 for _ in run)
        if length > 1 and any(row[3::4]):
            candidates.append((length, start))
    if not candidates:
        return "none"
    size, start = max(candidates, key=lambda item: item[0])
    return f"[{start},{start+size})"


def describe(source, crop):
    with Image.open(source) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGBA")
    if crop:
        x, y, right, bottom = crop
        if not (0 <= x < right <= im.width and 0 <= y < bottom <= im.height):
            raise ValueError("Region must be inside the oriented image, with positive area")
        im = im.crop(crop)
    w, h = im.size
    print(f"Area {w} x {h} px, ratio {w/h:.3f}. Alpha bounds {im.getchannel('A').getbbox()}")
    # Bound palette work on large photos. Count real sampled colors, never blended ones.
    step = max(1, (max(w, h) + 767) // 768)
    px = im.load()
    colors = Counter(px[x, y][:3] for y in range(0, h, step) for x in range(0, w, step)
                     if px[x, y][3] >= 240)
    print(f"Frequent opaque RGB, stride {step} px",
          " ".join("#%02X%02X%02X" % color for color, _ in colors.most_common(6)) or "none")
    if max(w, h) <= 2048:
        def rows(img):
            data = img.tobytes()
            n = img.width * 4
            return (data[i:i+n] for i in range(0, len(data), n))

        x_run = repeated_band(rows(im.transpose(Image.Transpose.TRANSPOSE)))
        y_run = repeated_band(rows(im))
        print(f"Identical columns X {x_run}, rows Y {y_run}. Local pixels, end excluded.")
        print("Check the motif and corners visually before choosing a stretch region.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--member", help="exact image path inside ZIP, using /")
    parser.add_argument("--region", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="sample this rectangle only, excluding right and bottom edges")
    args = parser.parse_args()
    try:
        if not is_zipfile(args.source):
            if args.member:
                parser.error("--member needs a ZIP file")
            describe(args.source, args.region)
            return
        with ZipFile(args.source) as archive:
            members = [item for item in archive.infolist()
                       if not item.is_dir() and not item.filename.startswith("__MACOSX/")
                       and not Path(item.filename).name.startswith(".")]
            if not args.member:
                if args.region:
                    parser.error("choose a --member before sampling an archive region")
                groups = Counter((Path(item.filename).parent.as_posix(), Path(item.filename).suffix.lower())
                                 for item in members)
                for (directory, ext), count in sorted(groups.items()):
                    print(f"{count:4}   {directory}/*{ext}")
                print("Try --member with a path from the ZIP. Example images")
                images = (m.filename for m in members if m.filename.lower().endswith(
                    (".png", ".jpg", ".jpeg", ".webp")))
                for _, name in zip(range(10), images):
                    print(name)
                return
            choices = [m for m in members if m.filename == args.member]
            if len(choices) != 1 or choices[0].file_size > 64 * 1024**2:
                parser.error("choose a unique visible member up to 64 MiB")
            describe(BytesIO(archive.read(choices[0])), args.region)
    except (OSError, ValueError, BadZipFile, RuntimeError, Image.DecompressionBombError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

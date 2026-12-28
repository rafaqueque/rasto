"""Prepare a temporary lossless input for the handwriting reader."""
import argparse
import re

from PIL import Image, ImageFilter, ImageOps


def main_column(image):
    """Follow a ruled margin through horizontal bands, including tilted scans."""
    import numpy as np

    w, h = image.size
    if min(w, h) < 80:
        return image
    ink = np.asarray(image.convert("L")) < 140
    # Ignore isolated specks when measuring the outer paper margins.
    occupied = np.flatnonzero(ink.mean(axis=0) > 0.02)
    if not occupied.size:
        return image
    start, stop = int(occupied[0]), int(occupied[-1]) + 1
    bands = np.array_split(ink, 8)
    found = False
    for side in (slice(0, w // 3), slice(w - w // 3, w)):
        points = []
        y = 0
        for band in bands:
            density = band[:, side].mean(axis=0)
            x = int(density.argmax())
            if density[x] >= 0.8:
                points.append((y + len(band) / 2, side.start + x))
            y += len(band)
        if len(points) < 7:
            continue
        ys, xs = np.array(points).T
        slope, offset = np.polyfit(ys, xs, 1)
        if abs(slope) > 0.1 or max(abs(xs - slope * ys - offset)) > max(2, w * 0.006):
            continue
        # A rectangular crop follows the median position of a slightly tilted rule.
        boundary = int(np.median(xs))
        left = side.start == 0
        outside = ink[:, :boundary] if left else ink[:, boundary + 1:]
        if outside.shape[1] < w * 0.05 or not 0.03 < outside.mean() < 0.55:
            continue
        if left:
            start = boundary + 1
        else:
            stop = boundary
        found = True
    if not found or stop - start < w / 2:
        return image

    density = ink[:, start:stop].mean(axis=1)
    if density.mean() < 0.02:
        return image
    # Skip a ruled heading only when a clear gap separates it from the body.
    top = 0
    gap = max(3, h // 100)
    for y in range(h // 20, h // 5):
        if density[y:y + gap].max() < 0.03 and density[:y].max() > 0.4:
            top = y + gap // 2
            break
    return image.crop((start, top, stop, h))


def prepare(source, crop=None, denoise=False, rotate=0):
    image = ImageOps.exif_transpose(source).convert("RGB")
    if rotate not in (0, 90, 180, 270):
        raise ValueError("Use --rotate 0, 90, 180 or 270.")
    if rotate:
        image = image.rotate(-rotate, expand=True)
    if crop == "auto":
        image = main_column(image)
        crop = None
    if crop is not None:
        if not re.fullmatch(r"[0-9]+(?:,[0-9]+){3}", crop):
            raise ValueError("Use --crop left,top,right,bottom in pixels.")
        left, top, right, bottom = map(int, crop.split(","))
        if not (left < right <= image.width and top < bottom <= image.height):
            raise ValueError(f"Choose a nonempty crop inside {image.width} × {image.height}.")
    if denoise:
        image = image.filter(ImageFilter.MedianFilter(3))
    if crop is not None:
        image = image.crop((left, top, right, bottom))
    return image


def enlarged(image):
    if image.width * image.height > 4_000_000:
        raise ValueError("Retry is for small scans. Crop the page or omit --retry.")
    return image.resize((2 * image.width, 2 * image.height), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--crop")
    parser.add_argument("--retry")
    parser.add_argument("--denoise", action="store_true")
    parser.add_argument("--rotate", type=int, default=0)
    args = parser.parse_args()
    try:
        with Image.open(args.source) as source:
            result = prepare(source, args.crop, args.denoise, args.rotate)
            with open(args.output, "xb") as output:
                result.save(output, format="PNG")
            if args.retry:
                with open(args.retry, "xb") as output:
                    enlarged(result).save(output, format="PNG")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

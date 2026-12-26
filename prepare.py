"""Prepare a temporary lossless input for the handwriting reader."""
import argparse
import re

from PIL import Image, ImageFilter, ImageOps


def prepare(source, crop=None, denoise=False):
    image = ImageOps.exif_transpose(source).convert("RGB")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--crop")
    parser.add_argument("--denoise", action="store_true")
    args = parser.parse_args()
    try:
        with Image.open(args.source) as source:
            result = prepare(source, args.crop, args.denoise)
            with open(args.output, "xb") as output:
                result.save(output, format="PNG")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

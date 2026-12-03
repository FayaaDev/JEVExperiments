# /// script
# requires-python = ">=3.10"
# dependencies = ["python-dotenv", "typesafe-sdk[pil]>=0.7.5,<0.8"]
# ///

import argparse
import json
import sys
from math import prod
from pathlib import Path

from PIL import Image as PillowImage, ImageDraw, ImageOps
from typesafe_sdk import Box, BoxCoordinates, Choice, Image, Noul, TypeSafeClient, TypeSafeError

from ask_image import IMAGE_HEADERS, MODEL, read_api_key

MAX_EXACT_COUNT = 20
BATCH_SIZE = 4
MAX_SPLITS = 5
MIN_SPLIT_SIDE = 64
MIN_BOX_SIDE = 4
PRESENCE_THRESHOLD = 0.5
USD_PER_MILLION_INPUT_TOKENS = 0.042
COUNT_CRITERIA = {str(n): f"Exactly {n} umbrellas." for n in range(MAX_EXACT_COUNT + 1)}
OVERFLOW = f"{MAX_EXACT_COUNT + 1}+"
COUNT_CRITERIA[OVERFLOW] = f"{MAX_EXACT_COUNT + 1} or more umbrellas."

PixelBox = tuple[int, int, int, int]
Viewport = tuple[float, float, float, float]


def prepare_crop(crop: PillowImage.Image) -> tuple[Image, Viewport]:
    # Enlarge small crops without distorting them; pad only if the aspect ratio requires it.
    scale = min(1568 / max(crop.size), max(1, 280 / min(crop.size)))
    size = tuple(max(1, round(side * scale)) for side in crop.size)
    if size != crop.size:
        crop = crop.resize(size, PillowImage.Resampling.LANCZOS)
    width, height = max(280, crop.width), max(280, crop.height)
    x, y = (width - crop.width) // 2, (height - crop.height) // 2
    viewport = (x / width, y / height, crop.width / width, crop.height / height)
    if crop.size != (width, height):
        padded = PillowImage.new("RGB", (width, height), "#808080")
        padded.paste(crop, (x, y))
        crop = padded
    return Image.from_pil(crop), viewport


def grid_regions(photo: PillowImage.Image, columns: int, rows: int) -> dict[str, PixelBox]:
    regions = {}
    for row in range(rows):
        top, bottom = (step * photo.height // rows for step in (row, row + 1))
        for column in range(columns):
            left, right = (step * photo.width // columns for step in (column, column + 1))
            regions[f"r{row + 1}_c{column + 1}"] = (left, top, right, bottom)
    return regions


def count_regions(
    client: TypeSafeClient,
    photo: PillowImage.Image,
    regions: dict[str, PixelBox],
    input_tokens: list[int | None],
    *,
    color: str | None = None,
) -> dict:
    color_rule = (
        f"Count only umbrellas whose dominant visible canopy color is {color}."
        if color else "Include white umbrellas."
    )
    tiles = {}
    names = list(regions)
    for start in range(0, len(names), BATCH_SIZE):
        questions = {}
        for name in names[start:start + BATCH_SIZE]:
            crop, _ = prepare_crop(photo.crop(regions[name]))
            questions[name] = Choice(
                instructions={
                    "task": (
                        "How many distinct open umbrella canopies have their centers inside this "
                        "photo crop? Include partly visible umbrellas if their centers are inside. "
                        f"{color_rule} Exclude hats, clothing, and other objects."
                    ),
                    "photo": crop,
                },
                criteria=COUNT_CRITERIA,
            )
        result = client.system_one(
            model=MODEL,
            state="Each question contains one crop from the same photo.",
            questions=questions,
            extra_headers=IMAGE_HEADERS,
        )
        if result.choices.keys() != questions.keys():
            raise ValueError("TypeSafe did not return one Choice answer per tile")
        input_tokens.append(result.usage.input_tokens)
        for name, answer in result.choices.items():
            if answer.choice not in COUNT_CRITERIA:
                raise ValueError(f"TypeSafe returned an unexpected count for tile {name}")
            tiles[name] = {
                "count": OVERFLOW if answer.choice == OVERFLOW else int(answer.choice),
                "probability": answer.probabilities[answer.choice],
            }
    return tiles


def split_region(region: PixelBox) -> tuple[PixelBox, PixelBox]:
    left, top, right, bottom = region
    if right - left >= bottom - top:
        middle = (left + right) // 2
        return (left, top, middle, bottom), (middle, top, right, bottom)
    middle = (top + bottom) // 2
    return (left, top, right, middle), (left, middle, right, bottom)


def source_box(edges: BoxCoordinates, region: PixelBox, viewport: Viewport) -> PixelBox:
    left, top, right, bottom = region
    x, y, width, height = viewport

    def scale_edge(edge: float, offset: float, span: float, start: int, end: int) -> int:
        return round(start + (end - start) * min(1, max(0, (edge - offset) / span)))

    return (
        scale_edge(edges.left, x, width, left, right),
        scale_edge(edges.top, y, height, top, bottom),
        scale_edge(edges.right, x, width, left, right),
        scale_edge(edges.bottom, y, height, top, bottom),
    )


def add_crop_context(region: PixelBox, photo: PillowImage.Image) -> PixelBox:
    left, top, right, bottom = region
    x_margin = max(4, (right - left) // 8)
    y_margin = max(4, (bottom - top) // 8)
    return (
        max(0, left - x_margin),
        max(0, top - y_margin),
        min(photo.width, right + x_margin),
        min(photo.height, bottom + y_margin),
    )


def highlight_umbrellas(
    client: TypeSafeClient,
    photo: PillowImage.Image,
    regions: dict[str, PixelBox],
    counts: dict,
    input_tokens: list[int | None],
    output: Path,
    *,
    color: str | None = None,
) -> list[float]:
    canopy = f"umbrella canopy whose dominant visible color is {color}" if color else "umbrella canopy"
    candidates = {}
    for depth in range(MAX_SPLITS + 1):
        children = {}
        split_parents = {}
        for name, region in regions.items():
            count = counts[name]["count"]
            if count == 0:
                continue
            left, top, right, bottom = region
            # shortcut: localize one umbrella in crops too small to split again.
            if (
                count != 1
                and depth < MAX_SPLITS
                and max(right - left, bottom - top) >= MIN_SPLIT_SIDE
            ):
                names = (f"{name}_1", f"{name}_2")
                split_parents[name] = names
                children.update(zip(names, split_region(region)))
                continue
            candidates[name] = region
        if not children:
            break
        counts = count_regions(client, photo, children, input_tokens, color=color)
        # A cut can obscure a canopy that Jev saw in the larger crop.
        for name, child_names in split_parents.items():
            if all(counts[child]["count"] == 0 for child in child_names):
                candidates[name] = regions[name]
        regions = children

    proposals = {}
    names = list(candidates)
    for start in range(0, len(names), BATCH_SIZE):
        questions, views = {}, {}
        for name in names[start:start + BATCH_SIZE]:
            region = add_crop_context(candidates[name], photo)
            image, viewport = prepare_crop(photo.crop(region))
            views[name] = (region, viewport)
            questions[name] = Box(
                instructions={
                    "task": f"Locate the most prominent open handheld {canopy}.",
                    "photo": image,
                }
            )
        result = client.system_one(
            model=MODEL,
            state="Each question contains one crop from the same photo.",
            questions=questions,
            extra_headers=IMAGE_HEADERS,
        )
        input_tokens.append(result.usage.input_tokens)
        for name, (region, viewport) in views.items():
            box = source_box(result.boxes[name].box, region, viewport)
            left, top, right, bottom = box
            if min(right - left, bottom - top) < MIN_BOX_SIDE:
                continue
            x0, y0, x1, y1 = candidates[name]
            # The margin provides context; the nonoverlapping tile owns the box center.
            if x0 <= (left + right) / 2 < x1 and y0 <= (top + bottom) / 2 < y1:
                proposals[name] = box

    boxes = {}
    names = list(proposals)
    for start in range(0, len(names), BATCH_SIZE):
        questions = {}
        for name in names[start:start + BATCH_SIZE]:
            image, _ = prepare_crop(photo.crop(proposals[name]))
            questions[name] = Noul(
                instructions={
                    "task": (
                        f"Does this crop show a recognizable open {canopy} as a main "
                        "subject? Ignore sky, clothing, and tiny slivers at the edge."
                    ),
                    "photo": image,
                }
            )
        result = client.system_one(
            model=MODEL,
            state="Each question contains a proposed umbrella box cropped from the photo.",
            questions=questions,
            extra_headers=IMAGE_HEADERS,
        )
        input_tokens.append(result.usage.input_tokens)
        for name in questions:
            probability = result.nouls[name].noul
            if probability >= PRESENCE_THRESHOLD:
                boxes[proposals[name]] = probability

    if not boxes:
        print("Jev found no usable umbrella boxes. No bounding PNG was written.", file=sys.stderr)
        return []

    annotated = photo.copy()
    draw = ImageDraw.Draw(annotated)
    for box in boxes:
        draw.rectangle(box, outline="#ff3838", width=max(2, max(photo.size) // 500))
    with output.open("xb") as stream:
        annotated.save(stream, format="PNG")
    return list(boxes.values())


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Estimate the visible umbrella count in a PNG or JPEG using Jev.",
        epilog=(
            "Each crop is sent to TypeSafe. With --bounding, the estimate counts the boxes "
            "drawn and the probability multiplies their verification probabilities. Otherwise, "
            "grid probability multiplies the selected tile probabilities. Price is estimated in USD."
        ),
    )
    parser.add_argument("image", type=Path)
    parser.add_argument("--grid", nargs=2, type=int, metavar=("COLUMNS", "ROWS"), default=(1, 1))
    parser.add_argument(
        "--color", type=str.strip, metavar="COLOR", help="Count only this dominant canopy color"
    )
    parser.add_argument("--bounding", type=Path, metavar="OUTPUT.png", help="Save a copy with umbrella boxes")
    args = parser.parse_args()
    columns, rows = args.grid
    if columns < 1 or rows < 1:
        parser.error("grid dimensions must be positive")
    if args.color == "":
        parser.error("--color must not be empty")
    if args.bounding:
        if args.bounding.suffix.lower() != ".png":
            parser.error("--bounding output must end in .png")
        if args.bounding.exists() or args.bounding.is_symlink():
            parser.error(f"highlight output already exists: {args.bounding}")
        if not args.bounding.parent.is_dir():
            parser.error(f"highlight output directory not found: {args.bounding.parent}")

    try:
        with PillowImage.open(args.image, formats=["PNG", "JPEG"]) as source:
            if getattr(source, "is_animated", False):
                parser.error("use a still image")
            photo = ImageOps.exif_transpose(source).convert("RGB")
        if columns > photo.width or rows > photo.height:
            parser.error("grid cannot have more columns or rows than the image has pixels")
    except (OSError, PillowImage.DecompressionBombError) as error:
        parser.exit(1, f"Cannot read image: {error}\n")

    api_key = read_api_key(parser)
    regions = grid_regions(photo, columns, rows)
    input_tokens = []
    verified_probabilities = None
    try:
        with TypeSafeClient(api_key=api_key) as client:
            tiles = count_regions(client, photo, regions, input_tokens, color=args.color)
            if args.bounding:
                verified_probabilities = highlight_umbrellas(
                    client, photo, regions, tiles, input_tokens, args.bounding, color=args.color
                )
    except (OSError, KeyError, ValueError, TypeSafeError) as error:
        parser.exit(1, f"TypeSafe count failed: {error}\n")

    estimated_count = None
    probability = None
    if verified_probabilities:
        estimated_count = len(verified_probabilities)
        probability = prod(verified_probabilities)
    elif all(tile["count"] != OVERFLOW for tile in tiles.values()):
        count = sum(tile["count"] for tile in tiles.values())
        if verified_probabilities is None or count == 0:
            estimated_count = count
            probability = prod(tile["probability"] for tile in tiles.values())
    price = None
    if None not in input_tokens:
        cost = sum(input_tokens) * USD_PER_MILLION_INPUT_TOKENS / 1_000_000
        price = f"${cost:.9f} USD"
    report = {
        "model": MODEL,
        "estimated_count": estimated_count,
        "probability": probability,
        "price": price,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

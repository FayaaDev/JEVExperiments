# /// script
# requires-python = ">=3.10"
# dependencies = ["python-dotenv", "typesafe-sdk>=0.7.5,<0.8"]
# ///

import argparse
import os
from pathlib import Path

from dotenv import dotenv_values
from typesafe_sdk import Box, Image, Noul, TypeSafeClient, TypeSafeError

MODEL = "jev-1.14.0"
IMAGE_HEADERS = {"TypeSafe-Danger-Zone-Images": "true"}


def read_api_key(parser: argparse.ArgumentParser) -> str:
    api_key = os.getenv("TYPESAFE_API_KEY") or os.getenv("TYPESAFE_API")
    if not api_key:
        env_file = Path(__file__).resolve().parents[1] / ".env"
        config = dotenv_values(env_file)
        api_key = config.get("TYPESAFE_API_KEY") or config.get("TYPESAFE_API")
    if not api_key:
        parser.error("set TYPESAFE_API_KEY or TYPESAFE_API in the environment or the repo root .env")
    return api_key


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Send one still PNG or JPEG to Jev 1.14 and print answers as JSON.",
        epilog="Each image side must be 280–1568 pixels. Refer to the file as `image` in questions.",
    )
    parser.add_argument("image", type=Path, help="Path to the image to upload")
    parser.add_argument(
        "--ask", type=str.strip, metavar="QUESTION", help="Ask a yes/no question (Noul)"
    )
    parser.add_argument(
        "--find", type=str.strip, metavar="TARGET", help="Locate a target and check that it is visible"
    )
    args = parser.parse_args()

    questions = {}
    if args.ask:
        questions["answer"] = Noul(instructions=args.ask)
    if args.find:
        questions["present"] = Noul(
            instructions=f"Is this target visible in `image`: {args.find}?"
        )
        questions["location"] = Box(instructions=f"Locate this target in `image`: {args.find}")
    if not questions:
        parser.error("provide a nonempty --ask question or --find target")
    if not args.image.is_file():
        parser.error(f"image file not found: {args.image}")

    api_key = read_api_key(parser)
    try:
        with TypeSafeClient(api_key=api_key) as client:
            result = client.system_one(
                model=MODEL,
                state={"image": Image(args.image)},
                questions=questions,
                extra_headers=IMAGE_HEADERS,
            )
    except (OSError, TypeSafeError) as error:
        parser.exit(1, f"TypeSafe request failed: {error}\n")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

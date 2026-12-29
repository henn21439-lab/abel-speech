import argparse
from pathlib import Path

from .engine import synthesize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="abel-speech",
        description="Synthesize text into a spoken WAV file.",
    )
    parser.add_argument("text", nargs="+", help="Text to synthesize")
    parser.add_argument("-o", "--output", default="speech.wav", help="WAV output path")
    parser.add_argument(
        "--voice",
        choices=("low", "normal", "high"),
        default="normal",
        help="Base voice pitch",
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=22050,
        help="Output sample rate (default: 22050)",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    text = " ".join(args.text)
    output = Path(args.output)
    synthesize(text, output, voice=args.voice, sample_rate=args.sample_rate)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()

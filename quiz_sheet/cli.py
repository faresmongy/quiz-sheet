"""The command line: check a bank, build a quiz and its answer key."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .bank import load_bank
from .labels import STYLES, choice_label
from .quiz import build_variants
from .render import SheetMeta, render_key, render_quiz
from .texts import STRINGS


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return _check(args)
    return _build(args)


def _check(args: argparse.Namespace) -> int:
    bank = load_bank(args.bank)
    print(f"{args.bank}: {len(bank)} question(s), {_number(bank.total_marks)} mark(s) in total")
    if bank.topics:
        print("topics: " + ", ".join(bank.topics))
    if not bank.errors:
        print("the bank is clean")
        return 0
    for error in bank.errors:
        print(str(error), file=sys.stderr)
    print(f"{len(bank.errors)} problem(s) found", file=sys.stderr)
    return 1


def _build(args: argparse.Namespace) -> int:
    bank = load_bank(args.bank)
    if not bank.ok:
        for error in bank.errors:
            print(str(error), file=sys.stderr)
        print("nothing was written; fix the bank first", file=sys.stderr)
        return 1

    try:
        quizzes = build_variants(
            bank,
            args.variants,
            count=args.count,
            seed=args.seed,
            topics=args.topic,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    meta = SheetMeta(
        title=args.title,
        centre=args.centre,
        subject=args.subject,
        date=args.date,
        duration=args.duration,
        instructions=args.instructions,
        language=args.language,
        labels=args.labels,
        columns=args.columns,
        total_marks=args.total_marks,
        show_variant=args.variants > 1,
    )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for quiz in quizzes:
        letter = choice_label(quiz.variant, "latin").lower()
        sheet = out / f"quiz-{letter}.html"
        key = out / f"key-{letter}.html"
        sheet.write_text(render_quiz(quiz, meta), encoding="utf-8")
        key.write_text(render_key(quiz, meta), encoding="utf-8")
        print(f"{sheet} and {key}: {len(quiz)} questions, {_number(quiz.total_marks)} marks")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quiz-sheet",
        description="Turn a CSV question bank into a printable quiz and answer key.",
    )
    parser.add_argument("--version", action="version", version=f"quiz-sheet {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="report what is wrong with a bank")
    check.add_argument("bank", help="the CSV file to check")

    build = commands.add_parser("build", help="write the quiz and answer key HTML")
    build.add_argument("bank", help="the CSV file to build from")
    build.add_argument("-o", "--out", default="out", help="folder to write the HTML into (default: out)")
    build.add_argument("-n", "--count", type=int, help="how many questions (default: all of them)")
    build.add_argument("-s", "--seed", help="the same seed always rebuilds the same sheet")
    build.add_argument("-v", "--variants", type=int, default=1, help="how many sheets to build (default: 1)")
    build.add_argument("--topic", action="append", default=[], help="only this topic; repeat for more")
    build.add_argument("-t", "--title", default="Quiz", help="the title printed on the sheet")
    build.add_argument("--centre", default="", help="centre or school name")
    build.add_argument("--subject", default="", help="subject line")
    build.add_argument("--date", default="", help="date line, printed as given")
    build.add_argument("--duration", default="", help="time allowed, printed as given")
    build.add_argument("--instructions", default="", help="instructions printed above the questions")
    build.add_argument("--language", choices=sorted(STRINGS), default="en", help="wording language (default: en)")
    build.add_argument("--labels", choices=sorted(STYLES), default="latin", help="choice labels (default: latin)")
    build.add_argument("--columns", type=int, choices=(1, 2), default=1, help="columns of questions (default: 1)")
    build.add_argument("--total-marks", type=float, default=None, help="override the total printed in the header")
    return parser


def _number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"

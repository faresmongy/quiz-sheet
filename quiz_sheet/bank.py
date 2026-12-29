"""Load a question bank from CSV and report what is wrong with it.

One question per row. Required columns: ``id``, ``question``, ``choices``,
``answer``. Optional columns: ``marks`` (default 1) and ``topic``. Choices are
separated with a pipe. The answer is either the letter of the correct choice
(A, B, C ...) or the exact text of that choice.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from .labels import choice_label

LETTERS = "ABCDEFGH"
CHOICE_SEPARATOR = "|"
REQUIRED_COLUMNS = ("id", "question", "choices", "answer")
OPTIONAL_COLUMNS = ("marks", "topic")
DEFAULT_MARKS = 1.0


class BankError(NamedTuple):
    """One problem with the bank, tied to the line it came from."""

    line: int
    message: str

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}"


@dataclass(frozen=True)
class Question:
    """One multiple-choice question."""

    id: str
    text: str
    choices: tuple[str, ...]
    answer: int  # 0-based position of the correct choice
    marks: float = DEFAULT_MARKS
    topic: str = ""

    def __post_init__(self) -> None:
        if not 0 <= self.answer < len(self.choices):
            raise ValueError(f"{self.id}: answer {self.answer} is outside the choices")

    @property
    def answer_text(self) -> str:
        return self.choices[self.answer]

    def letter(self, style: str = "latin") -> str:
        return choice_label(self.answer, style)


@dataclass
class Bank:
    """A loaded bank: the questions that parsed, and the errors that did not."""

    questions: list[Question] = field(default_factory=list)
    errors: list[BankError] = field(default_factory=list)
    source: Path | None = None

    def __len__(self) -> int:
        return len(self.questions)

    @property
    def ok(self) -> bool:
        return not self.errors

    @property
    def total_marks(self) -> float:
        return sum(question.marks for question in self.questions)

    @property
    def topics(self) -> tuple[str, ...]:
        return tuple(sorted({q.topic for q in self.questions if q.topic}))

    def by_topic(self, *topics: str) -> list[Question]:
        """The questions in the given topics, or every question when none are named."""
        if not topics:
            return list(self.questions)
        wanted = {topic.strip().lower() for topic in topics}
        return [q for q in self.questions if q.topic.lower() in wanted]


def load_bank(path: str | Path) -> Bank:
    """Read a bank from ``path``. Never raises for a bad file; errors are collected."""
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        reason = exc.strerror or str(exc)
        return Bank(errors=[BankError(0, f"cannot read {path}: {reason}")], source=path)
    return load_bank_text(raw, source=path)


def load_bank_text(raw: str, source: Path | None = None) -> Bank:
    """Read a bank from CSV text."""
    bank = Bank(source=source)
    raw = raw.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(raw))
    if reader.fieldnames is None:
        bank.errors.append(BankError(1, "the file is empty; expected a header row"))
        return bank

    headers = [name.strip().lower() for name in reader.fieldnames]
    missing = [column for column in REQUIRED_COLUMNS if column not in headers]
    if missing:
        bank.errors.append(BankError(1, "missing required column(s): " + ", ".join(missing)))
        return bank
    reader.fieldnames = headers

    seen: dict[str, int] = {}
    for row in reader:
        line = reader.line_num
        extra = row.get(None)
        if extra:
            bank.errors.append(BankError(line, f"{len(extra)} extra value(s) past the last column"))
            continue
        values = {key: (value or "").strip() for key, value in row.items() if key is not None}
        if not any(values.values()):
            continue
        question = _parse_row(values, line, seen, bank.errors)
        if question is not None:
            bank.questions.append(question)

    if not bank.questions and not bank.errors:
        bank.errors.append(BankError(0, "the bank has no questions"))
    return bank


def _parse_row(values, line, seen, errors):
    question_id = values.get("id", "")
    if not question_id:
        errors.append(BankError(line, "no id"))
        return None
    key = question_id.lower()
    if key in seen:
        errors.append(BankError(line, f"duplicate id '{question_id}' (first used on line {seen[key]})"))
        return None
    seen[key] = line

    text = values.get("question", "")
    if not text:
        errors.append(BankError(line, f"{question_id}: no question text"))
        return None

    choices = tuple(choice.strip() for choice in values.get("choices", "").split(CHOICE_SEPARATOR))
    if len(choices) < 2:
        errors.append(BankError(line, f"{question_id}: needs at least two choices, separated with '{CHOICE_SEPARATOR}'"))
        return None
    if any(not choice for choice in choices):
        errors.append(BankError(line, f"{question_id}: an empty choice"))
        return None
    if len(choices) > len(LETTERS):
        errors.append(BankError(line, f"{question_id}: {len(choices)} choices; at most {len(LETTERS)} are supported"))
        return None
    lowered = [choice.lower() for choice in choices]
    repeated = {choice for choice in lowered if lowered.count(choice) > 1}
    if repeated:
        errors.append(BankError(line, f"{question_id}: duplicate choice '{sorted(repeated)[0]}'"))
        return None

    answer = _parse_answer(values.get("answer", ""), choices, question_id, line, errors)
    if answer is None:
        return None

    marks = _parse_marks(values.get("marks", ""), question_id, line, errors)
    if marks is None:
        return None

    return Question(
        id=question_id,
        text=text,
        choices=choices,
        answer=answer,
        marks=marks,
        topic=values.get("topic", ""),
    )


def _parse_answer(raw, choices, question_id, line, errors):
    if not raw:
        errors.append(BankError(line, f"{question_id}: no answer"))
        return None
    if len(raw) == 1 and raw.upper() in LETTERS[: len(choices)]:
        return LETTERS.index(raw.upper())
    for index, choice in enumerate(choices):
        if choice.lower() == raw.lower():
            return index
    last = LETTERS[len(choices) - 1]
    errors.append(
        BankError(
            line,
            f"{question_id}: answer '{raw}' is neither a choice text nor a letter A-{last}",
        )
    )
    return None


def _parse_marks(raw, question_id, line, errors):
    if not raw:
        return DEFAULT_MARKS
    try:
        marks = float(raw)
    except ValueError:
        errors.append(BankError(line, f"{question_id}: marks '{raw}' is not a number"))
        return None
    if marks <= 0:
        errors.append(BankError(line, f"{question_id}: marks must be greater than zero"))
        return None
    return marks

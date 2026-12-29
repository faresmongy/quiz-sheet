"""Pick questions from a bank and shuffle them into one or more quizzes."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable, Sequence

from .bank import Bank, Question
from .labels import choice_label


@dataclass(frozen=True)
class QuizItem:
    """One question as it will be printed: the question and the choice order."""

    question: Question
    order: tuple[int, ...]  # the question's choice positions, in printed order

    @property
    def choices(self) -> tuple[str, ...]:
        return tuple(self.question.choices[index] for index in self.order)

    @property
    def answer_position(self) -> int:
        """Where the correct choice ended up on the sheet (0-based)."""
        return self.order.index(self.question.answer)

    def answer_label(self, style: str = "latin") -> str:
        return choice_label(self.answer_position, style)


@dataclass(frozen=True)
class Quiz:
    """A numbered set of items, ready to render."""

    items: tuple[QuizItem, ...]
    seed: object = None
    variant: int = 0

    def __len__(self) -> int:
        return len(self.items)

    @property
    def total_marks(self) -> float:
        return sum(item.question.marks for item in self.items)

    @property
    def topics(self) -> tuple[str, ...]:
        return tuple(sorted({item.question.topic for item in self.items if item.question.topic}))

    def numbered(self):
        """Yield ``(number, item)`` pairs, numbered from one."""
        for index, item in enumerate(self.items, start=1):
            yield index, item


def build_quiz(
    bank: Bank,
    count: int | None = None,
    seed: object = None,
    topics: Iterable[str] = (),
    shuffle_questions: bool = True,
    shuffle_choices: bool = True,
) -> Quiz:
    """Build one quiz from ``bank``.

    ``count`` is how many questions to use; leaving it out uses every question
    that matches ``topics``. The same ``seed`` always gives the same sheet.
    """
    pool = bank.by_topic(*topics)
    if not pool:
        raise ValueError("no questions left after the topic filter")
    if count is None:
        count = len(pool)
    if count < 1:
        raise ValueError(f"count must be at least 1, got {count}")
    if count > len(pool):
        raise ValueError(
            f"asked for {count} questions but only {len(pool)} are available"
        )

    rng = random.Random(seed)
    if count < len(pool):
        selected = rng.sample(pool, count)
    else:
        selected = list(pool)
        if shuffle_questions:
            rng.shuffle(selected)

    items = tuple(_shuffled_choices(question, rng) if shuffle_choices else _in_order(question) for question in selected)
    return Quiz(items=items, seed=seed)


def build_variants(
    bank: Bank,
    variants: int,
    count: int | None = None,
    seed: object = None,
    topics: Iterable[str] = (),
) -> tuple[Quiz, ...]:
    """Build ``variants`` quizzes that differ from each other.

    Variant A is the plain quiz for ``seed``; each later variant is built from
    the same seed mixed with its number, so a rerun with the same seed gives
    the same set of sheets. When the pool is big enough the variants differ in
    which questions they ask; when it is not, they differ in order.
    """
    if variants < 1:
        raise ValueError(f"variants must be at least 1, got {variants}")

    quizzes: list[Quiz] = []
    for variant in range(variants):
        for attempt in range(5):
            variant_seed = seed if variant == 0 else f"{seed}|{variant}|{attempt}"
            quiz = build_quiz(bank, count=count, seed=variant_seed, topics=topics)
            if _differs_from(quiz, quizzes):
                break
        quizzes.append(Quiz(items=quiz.items, seed=quiz.seed, variant=variant))
    return tuple(quizzes)


def _differs_from(quiz: Quiz, earlier: Sequence[Quiz]) -> bool:
    signature = tuple(item.question.id for item in quiz.items)
    return all(signature != tuple(item.question.id for item in other.items) for other in earlier)


def _shuffled_choices(question: Question, rng: random.Random) -> QuizItem:
    order = list(range(len(question.choices)))
    rng.shuffle(order)
    return QuizItem(question=question, order=tuple(order))


def _in_order(question: Question) -> QuizItem:
    return QuizItem(question=question, order=tuple(range(len(question.choices))))

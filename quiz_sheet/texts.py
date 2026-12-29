"""The words printed around the questions, in the two languages the tool knows.

A quiz in Arabic with English headings reads badly and the mixed directions
move the punctuation around, so the wording follows the sheet's language.
"""

from __future__ import annotations

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "name": "Name",
        "group": "Group",
        "seat": "Seat",
        "marks": "Marks",
        "subject": "Subject",
        "date": "Date",
        "time": "Time",
        "variant": "Variant",
        "answer_key": "Answer key",
        "number": "#",
        "answer": "Answer",
        "question": "Question",
        "topic": "Topic",
        "totals": "{count} questions, {marks} marks in total.",
        "by_topic_prefix": "By topic: ",
        "list_separator": ", ",
        "untopiced": "no topic",
    },
    "ar": {
        "name": "الاسم",
        "group": "المجموعة",
        "seat": "المقعد",
        "marks": "الدرجة",
        "subject": "المادة",
        "date": "التاريخ",
        "time": "الزمن",
        "variant": "النسخة",
        "answer_key": "مفتاح الإجابة",
        "number": "م",
        "answer": "الإجابة",
        "question": "السؤال",
        "topic": "الموضوع",
        "totals": "{count} سؤال، الدرجة الكلية {marks}.",
        "by_topic_prefix": "حسب الموضوع: ",
        "list_separator": "، ",
        "untopiced": "بدون موضوع",
    },
}


def strings(language: str) -> dict[str, str]:
    """The wording for ``language`` (``en`` or ``ar``)."""
    try:
        return STRINGS[language]
    except KeyError:
        raise ValueError(
            f"unknown language {language!r}; use one of {', '.join(sorted(STRINGS))}"
        ) from None

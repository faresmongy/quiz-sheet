"""Render a quiz and its answer key as print-ready HTML.

One file per sheet, no external assets and no JavaScript: open it in a browser
and print it, or save it as a PDF from the print dialog.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from .labels import choice_label
from .quiz import Quiz
from .texts import strings

_CSS = """
:root { --ink: #111; --muted: #555; --rule: #b9b9b9; }
@page { size: A4; margin: 15mm 14mm; }
* { box-sizing: border-box; }
body {
  margin: 0;
  color: var(--ink);
  font-family: "Segoe UI", Tahoma, "Noto Naskh Arabic", Arial, sans-serif;
  font-size: 11.5pt;
  line-height: 1.55;
}
header.sheet-head { border-bottom: 1.5pt solid var(--ink); padding-bottom: 3mm; margin-bottom: 5mm; }
.centre { margin: 0; text-align: center; font-size: 10.5pt; color: var(--muted); }
h1 { margin: 1mm 0 0; text-align: center; font-size: 17pt; }
dl.facts { display: flex; flex-wrap: wrap; justify-content: center; gap: 2mm 8mm; margin: 3mm 0 0; font-size: 10pt; }
dl.facts div { display: flex; gap: 2mm; }
dl.facts dt { color: var(--muted); }
dl.facts dd { margin: 0; font-weight: 600; }
.student { display: flex; flex-wrap: wrap; gap: 3mm 8mm; margin: 0 0 5mm; font-size: 10.5pt; }
.field { display: flex; align-items: baseline; gap: 2mm; flex: 1 1 45mm; }
.field .blank { flex: 1; border-bottom: 0.75pt dotted var(--rule); height: 4.5mm; }
.instructions { border: 0.75pt solid var(--rule); padding: 2.5mm 3mm; margin: 0 0 5mm; font-size: 10pt; }
.instructions p { margin: 0; }
ol.questions { list-style: none; margin: 0; padding: 0; }
li.question { break-inside: avoid; page-break-inside: avoid; margin: 0 0 5.5mm; }
p.prompt { margin: 0 0 1.5mm; }
p.prompt .number { font-weight: 700; margin-inline-end: 2mm; }
p.prompt .marks { color: var(--muted); font-size: 9.5pt; margin-inline-start: 2mm; white-space: nowrap; }
.choices { display: grid; gap: 1mm; margin-inline-start: 6mm; }
.choice .label { font-weight: 600; margin-inline-end: 1.5mm; }
body.cols-2 ol.questions { column-count: 2; column-gap: 10mm; }
body.cols-2 .choices { margin-inline-start: 4mm; }
table.key { width: 100%; border-collapse: collapse; font-size: 10.5pt; }
table.key th, table.key td { border-bottom: 0.5pt solid var(--rule); padding: 1.5mm 2mm; text-align: start; vertical-align: top; }
table.key th { font-size: 9.5pt; color: var(--muted); }
table.key td.num { width: 10mm; color: var(--muted); }
table.key td.ans { width: 16mm; font-weight: 700; }
table.key td.marks { width: 14mm; text-align: end; }
table.key td.topic { width: 26mm; color: var(--muted); }
.summary { margin: 0 0 4mm; font-size: 10.5pt; }
.summary p { margin: 0 0 1mm; }
"""


@dataclass(frozen=True)
class SheetMeta:
    """The wording around the questions: everything a teacher fills in once."""

    title: str = "Quiz"
    centre: str = ""
    subject: str = ""
    date: str = ""
    duration: str = ""
    instructions: str = ""
    language: str = "en"
    labels: str = "latin"
    columns: int = 1
    total_marks: float | None = None
    show_variant: bool = False
    rtl: bool | None = None

    @property
    def words(self) -> dict[str, str]:
        return strings(self.language)

    @property
    def direction(self) -> str:
        if self.rtl is not None:
            return "rtl" if self.rtl else "ltr"
        return "rtl" if self.language == "ar" else "ltr"


def render_quiz(quiz: Quiz, meta: SheetMeta) -> str:
    """The sheet the students write on."""
    words = meta.words
    body = [
        _header(meta, quiz, meta.title),
        '<div class="student">'
        + "".join(
            f'<span class="field"><span>{escape(words[key])}</span><span class="blank"></span></span>'
            for key in ("name", "group", "seat")
        )
        + "</div>",
    ]
    if meta.instructions:
        body.append(f'<div class="instructions"><p>{escape(meta.instructions)}</p></div>')
    body.append(_questions(quiz, meta))
    return _document(meta, meta.title, "\n".join(body))


def render_key(quiz: Quiz, meta: SheetMeta) -> str:
    """The sheet the teacher marks from."""
    words = meta.words
    heading = f"{words['answer_key']}: {meta.title}" if meta.title else words["answer_key"]
    rows = []
    for number, item in quiz.numbered():
        question = item.question
        rows.append(
            "<tr>"
            f'<td class="num">{number}</td>'
            f'<td class="ans">{escape(item.answer_label(meta.labels))}</td>'
            f'<td class="text">{escape(_shorten(question.text))}</td>'
            f'<td class="topic">{escape(question.topic or words["untopiced"])}</td>'
            f'<td class="marks">{_number(question.marks)}</td>'
            "</tr>"
        )

    body = [
        _header(meta, quiz, heading),
        f'<div class="summary">{_summary(quiz, meta)}</div>',
        '<table class="key"><thead><tr>'
        f'<th>{escape(words["number"])}</th>'
        f'<th>{escape(words["answer"])}</th>'
        f'<th>{escape(words["question"])}</th>'
        f'<th>{escape(words["topic"])}</th>'
        f'<th>{escape(words["marks"])}</th>'
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>",
    ]
    return _document(meta, heading, "\n".join(body))


def _header(meta: SheetMeta, quiz: Quiz, heading: str) -> str:
    words = meta.words
    parts = ['<header class="sheet-head">']
    if meta.centre:
        parts.append(f'<p class="centre">{escape(meta.centre)}</p>')
    parts.append(f"<h1>{escape(heading)}</h1>")
    facts = []
    if meta.subject:
        facts.append((words["subject"], meta.subject))
    if meta.date:
        facts.append((words["date"], meta.date))
    if meta.duration:
        facts.append((words["time"], meta.duration))
    facts.append((words["marks"], _number(_total_marks(meta, quiz))))
    if meta.show_variant:
        facts.append((words["variant"], choice_label(quiz.variant, "latin")))
    cells = "".join(f"<div><dt>{escape(name)}</dt><dd>{escape(value)}</dd></div>" for name, value in facts)
    parts.append(f'<dl class="facts">{cells}</dl>')
    parts.append("</header>")
    return "\n".join(parts)


def _questions(quiz: Quiz, meta: SheetMeta) -> str:
    parts = ['<ol class="questions">']
    for number, item in quiz.numbered():
        question = item.question
        marks = ""
        if question.marks != 1:
            marks = f'<span class="marks">({_number(question.marks)})</span>'
        choices = "".join(
            f'<span class="choice"><span class="label">{escape(choice_label(position, meta.labels))})</span>'
            f"{escape(choice)}</span>"
            for position, choice in enumerate(item.choices)
        )
        parts.append(
            '<li class="question">'
            f'<p class="prompt"><span class="number">{number}.</span>{escape(question.text)} {marks}</p>'
            f'<div class="choices">{choices}</div>'
            "</li>"
        )
    parts.append("</ol>")
    return "\n".join(parts)


def _summary(quiz: Quiz, meta: SheetMeta) -> str:
    words = meta.words
    total = _number(_total_marks(meta, quiz))
    lines = [f"<p>{escape(words['totals'].format(count=len(quiz), marks=total))}</p>"]
    counts: dict[str, int] = {}
    for item in quiz.items:
        topic = item.question.topic or words["untopiced"]
        counts[topic] = counts.get(topic, 0) + 1
    if len(counts) > 1:
        separator = words["list_separator"]
        breakdown = separator.join(f"{escape(topic)} {count}" for topic, count in sorted(counts.items()))
        lines.append(f"<p>{escape(words['by_topic_prefix'])}{breakdown}.</p>")
    return "".join(lines)


def _document(meta: SheetMeta, title: str, body: str) -> str:
    classes = []
    if meta.columns == 2:
        classes.append("cols-2")
    if meta.direction == "rtl":
        classes.append("rtl")
    language = meta.language
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{language}" dir="{meta.direction}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n"
        f'<body class="{" ".join(classes)}">\n'
        f"{body}\n"
        "</body>\n"
        "</html>\n"
    )


def _total_marks(meta: SheetMeta, quiz: Quiz) -> float:
    return quiz.total_marks if meta.total_marks is None else meta.total_marks


def _number(value: float) -> str:
    """Print 2.0 as 2 and 1.5 as 1.5."""
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"


def _shorten(text: str, limit: int = 70) -> str:
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1].rstrip() + "…"

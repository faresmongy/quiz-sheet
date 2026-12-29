# quiz-sheet

Turns a CSV question bank into a printable quiz and an answer key: two HTML
files you open in a browser and print, or save as a PDF from the print dialog.

I teach programming and maths, and printing a quiz used to mean copying the
questions into Word, deleting the answers, and making a second copy by hand for
the row of desks next to the first. This does that part. It picks the questions,
shuffles the choices, builds a second sheet with the same questions in another
order, and writes the answer key from the shuffled sheet, so the key cannot
disagree with what is printed.

Python 3.10 or newer. Nothing else to install.

## Screenshots

Real output from `examples/sample_bank.csv`, captured in a browser and printed
as A4.

![An Arabic quiz sheet: centre and title, subject, date, time and marks, a name/group/seat line, then eight questions with أ/ب/ج/د choices](docs/screenshots/quiz-arabic.png)

*An Arabic sheet. The wording, the direction and the choice labels follow the
language; the marks sit beside each question that carries more than one.*

![The answer key for the same sheet: a table of number, answer letter, the question, its topic and its marks](docs/screenshots/key-arabic.png)

*The key for the same sheet, built from the same shuffled questions.*

![An English two-column quiz sheet](docs/screenshots/quiz-two-columns.png)

*Two columns, for a short quiz on one page.*

## Quick start

```bash
pip install .                     # gives you the quiz-sheet command
quiz-sheet check examples/sample_bank.csv
quiz-sheet build examples/sample_bank.csv -n 10 -s 42 -o out \
    --title "Algebra quiz" --subject "Maths" --date "30 Dec 2026"
```

That writes `out/quiz-a.html` and `out/key-a.html`. Open either one and print.
From a checkout without installing, `python -m quiz_sheet` takes the same
arguments.

An Arabic sheet, with Arabic wording and labels:

```bash
quiz-sheet build examples/sample_bank.csv -n 8 -s 42 -o out \
    --title "اختبار رياضيات" --centre "مركز نسق" --language ar --labels arabic \
    --instructions "اختر الإجابة الصحيحة."
```

## The bank

A CSV file, one question per row. Excel and Google Sheets both export this, and
a file saved from Excel with a byte order mark reads fine.

| column | required | what it holds |
| --- | --- | --- |
| `id` | yes | a short name for the question, unique in the file; the answer key and the tests refer to it |
| `question` | yes | the question text |
| `choices` | yes | the choices, separated with a pipe character; two to eight of them |
| `answer` | yes | the correct choice: its letter (`A`, `B`, `C` ...) or its exact text |
| `marks` | no | how many marks the question is worth; blank means 1 |
| `topic` | no | a topic name, used for filtering and for the breakdown on the key |

```
id,question,choices,answer,marks,topic
m1,ناتج ٧ + ٥ × ٢ يساوي,24|17|19|14,B,1,algebra
m10,مساحة مستطيل طوله ٨ سم وعرضه ٥ سم تساوي,13|26|40|80,40,2,geometry
```

`quiz-sheet check` reports every problem with its line number and keeps going:
a duplicate id names the line it was first used on, an answer that matches no
choice is printed with the letters that would have worked, a repeated choice is
caught ignoring case (because "Yes" and "yes" would print as the same option),
and a bare number in `answer` is refused rather than guessed at, since a choice
whose text is "1" and a position 1 cannot be told apart.

## Seeds and variants

`-s/--seed` makes a build repeatable: the same seed and the same bank give the
same sheet, so a quiz can be rebuilt after a mistake without losing the version
that was already printed.

`-v/--variants 2` writes a second sheet. With a bank bigger than the sheet the
two differ in which questions they ask; with a bank the size of the sheet they
differ in order, which is what stops the next row of desks from copying. The
files are `quiz-a.html`/`key-a.html`, `quiz-b.html`/`key-b.html`, and the sheet
prints its own letter in the header.

## What is on the sheet

Centre and title, then subject, date, time allowed, total marks and the variant
letter, a name/group/seat line, the instructions, and the questions with their
choices. Questions are numbered from one and are not split across a page break.
The key is a table: number, answer letter, the question shortened to 70
characters, its topic, and its marks, plus the count, the total and a breakdown
by topic.

Both files are self-contained: no fonts, no images, no JavaScript, no network
requests. The styling is one `@page` rule and a print stylesheet, so the browser
decides the paper size and margins and the print dialog gives you the PDF.

## Options

| option | what it does |
| --- | --- |
| `-o, --out` | folder for the HTML (default `out`) |
| `-n, --count` | how many questions; default every question in the bank |
| `-s, --seed` | seed for the shuffle |
| `-v, --variants` | how many sheets to build (default 1) |
| `--topic` | only this topic; repeat the flag for more than one |
| `-t, --title` | the title on the sheet |
| `--centre` | centre or school name |
| `--subject`, `--date`, `--duration` | printed as given, no parsing |
| `--instructions` | instructions above the questions |
| `--language` | `en` or `ar`; the wording and the direction follow it |
| `--labels` | `latin` (A, B, C) or `arabic` (أ, ب, ج) |
| `--columns` | `1` or `2` |
| `--total-marks` | override the total printed in the header |

Exit codes: `0` clean, `1` the bank has problems or cannot be read, `2` the
request cannot be met, such as asking for 40 questions from a bank of 12. A
`build` with a broken bank writes nothing.

## Tests

```bash
python -m unittest discover
```

89 tests, no test dependencies. They cover the loader and every rule it
enforces, the shuffle and its reproducibility, that the key's letter always
points at the correct choice as printed, that variants differ, that every
question and choice is escaped, that the output contains no external resource,
and the CLI's exit codes and file names. The same tests run on Python 3.10 to
3.12 in `.github/workflows/tests.yml`.

## What it does not do

- No images or diagrams inside a question; the text is text.
- One correct answer per question, multiple choice only.
- No marking, no grades, no export to a learning platform.
- No automatic page numbers or a running header on later pages.

## Licence

MIT. See [LICENSE](LICENSE).

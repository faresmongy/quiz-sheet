import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from quiz_sheet.cli import main

GOOD = (
    "id,question,choices,answer,marks,topic\n"
    + "".join(
        f"q{n},Question {n}?,alpha|beta|gamma|delta,{'ABCD'[n % 4]},1,{'algebra' if n % 2 else 'geometry'}\n"
        for n in range(1, 13)
    )
)
BAD = "id,question,choices,answer\nq1,Fine?,a|b,A\nq2,Broken?,a|b,z\n"


def run(*argv: str):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CheckTests(unittest.TestCase):
    def write(self, directory: str, text: str) -> str:
        path = Path(directory) / "bank.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_a_clean_bank_exits_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            code, out, _ = run("check", self.write(directory, GOOD))
        self.assertEqual(code, 0)
        self.assertIn("12 question(s), 12 mark(s) in total", out)
        self.assertIn("the bank is clean", out)
        self.assertIn("algebra, geometry", out)

    def test_a_broken_bank_exits_one_and_names_the_line(self):
        with tempfile.TemporaryDirectory() as directory:
            code, _, err = run("check", self.write(directory, BAD))
        self.assertEqual(code, 1)
        self.assertIn("line 3", err)
        self.assertIn("1 problem(s) found", err)

    def test_a_missing_file_is_reported(self):
        code, _, err = run("check", "/nonexistent/bank.csv")
        self.assertEqual(code, 1)
        self.assertIn("cannot read", err)


class BuildTests(unittest.TestCase):
    def write(self, directory: str, text: str = GOOD) -> str:
        path = Path(directory) / "bank.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_writes_a_sheet_and_a_key(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            code, out, _ = run("build", bank, "-o", str(out_dir), "-n", "6", "-s", "42", "-t", "Algebra")
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "quiz-a.html").exists())
            self.assertTrue((out_dir / "key-a.html").exists())
            self.assertIn("6 questions, 6 marks", out)

    def test_the_written_sheet_carries_the_options(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            run(
                "build", bank, "-o", str(out_dir), "-n", "4", "-s", "7",
                "-t", "اختبار", "--centre", "مركز نسق", "--language", "ar",
                "--labels", "arabic", "--instructions", "اختر الإجابة",
            )
            sheet = (out_dir / "quiz-a.html").read_text(encoding="utf-8")
            key = (out_dir / "key-a.html").read_text(encoding="utf-8")
        self.assertIn('dir="rtl"', sheet)
        self.assertIn("مركز نسق", sheet)
        self.assertIn("اختر الإجابة", sheet)
        self.assertIn("أ)", sheet)
        self.assertIn("مفتاح الإجابة: اختبار", key)

    def test_variants_are_written_with_their_own_letters(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            code, _, _ = run("build", bank, "-o", str(out_dir), "-n", "6", "-s", "3", "-v", "3")
            self.assertEqual(code, 0)
            names = sorted(path.name for path in out_dir.iterdir())
        self.assertEqual(names, ["key-a.html", "key-b.html", "key-c.html", "quiz-a.html", "quiz-b.html", "quiz-c.html"])

    def test_variants_are_labelled_on_the_sheet(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            run("build", bank, "-o", str(out_dir), "-n", "6", "-s", "3", "-v", "2")
            second = (out_dir / "quiz-b.html").read_text(encoding="utf-8")
        self.assertIn("<dt>Variant</dt><dd>B</dd>", second)

    def test_the_same_seed_rebuilds_the_same_sheet(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            first = Path(directory) / "one"
            second = Path(directory) / "two"
            run("build", bank, "-o", str(first), "-n", "8", "-s", "99")
            run("build", bank, "-o", str(second), "-n", "8", "-s", "99")
            self.assertEqual(
                (first / "quiz-a.html").read_text(encoding="utf-8"),
                (second / "quiz-a.html").read_text(encoding="utf-8"),
            )

    def test_a_broken_bank_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory, BAD)
            out_dir = Path(directory) / "out"
            code, _, err = run("build", bank, "-o", str(out_dir))
            self.assertEqual(code, 1)
            self.assertIn("nothing was written", err)
            self.assertFalse(out_dir.exists())

    def test_asking_for_too_many_questions_exits_two(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            code, _, err = run("build", bank, "-o", str(Path(directory) / "out"), "-n", "40")
        self.assertEqual(code, 2)
        self.assertIn("asked for 40 questions but only 12", err)

    def test_a_topic_can_be_chosen(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            code, _, _ = run("build", bank, "-o", str(out_dir), "--topic", "geometry", "-s", "1")
            sheet = (out_dir / "quiz-a.html").read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        self.assertEqual(sheet.count('<li class="question">'), 6)

    def test_total_marks_can_be_overridden(self):
        with tempfile.TemporaryDirectory() as directory:
            bank = self.write(directory)
            out_dir = Path(directory) / "out"
            run("build", bank, "-o", str(out_dir), "-n", "4", "-s", "1", "--total-marks", "20")
            sheet = (out_dir / "quiz-a.html").read_text(encoding="utf-8")
        self.assertIn("<dd>20</dd>", sheet)


if __name__ == "__main__":
    unittest.main()

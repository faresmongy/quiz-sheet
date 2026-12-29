import tempfile
import unittest
from pathlib import Path

from quiz_sheet.bank import (
    DEFAULT_MARKS,
    Question,
    load_bank,
    load_bank_text,
)

HEADER = "id,question,choices,answer,marks,topic\n"
GOOD_ROW = "q1,What is 2 + 2?,3|4|5,4,2,arithmetic\n"


def bank_of(*rows: str):
    return load_bank_text(HEADER + "".join(rows))


class LoadTests(unittest.TestCase):
    def test_reads_a_good_row(self):
        bank = bank_of(GOOD_ROW)
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(len(bank), 1)
        question = bank.questions[0]
        self.assertEqual(question.id, "q1")
        self.assertEqual(question.text, "What is 2 + 2?")
        self.assertEqual(question.choices, ("3", "4", "5"))
        self.assertEqual(question.answer, 1)
        self.assertEqual(question.answer_text, "4")
        self.assertEqual(question.marks, 2)
        self.assertEqual(question.topic, "arithmetic")

    def test_marks_default_to_one(self):
        bank = bank_of("q1,Pick one,a|b,B\n")
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(bank.questions[0].marks, DEFAULT_MARKS)

    def test_total_marks_adds_up(self):
        bank = bank_of(GOOD_ROW, "q2,Pick one,a|b|c,A,0.5,arithmetic\n")
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(bank.total_marks, 2.5)

    def test_answer_can_be_the_choice_text(self):
        bank = bank_of("q1,2 + 2 = ?,3|4|5,4\n")
        self.assertEqual(bank.questions[0].answer, 1)

    def test_answer_text_match_ignores_case(self):
        bank = bank_of("q1,Capital of Egypt?,Alexandria|cairo|Giza,CAIRO\n")
        self.assertEqual(bank.questions[0].answer, 1)

    def test_answer_letter_ignores_case(self):
        bank = bank_of("q1,Pick one,a|b|c,c\n")
        self.assertEqual(bank.questions[0].answer, 2)

    def test_excel_byte_order_mark_is_ignored(self):
        bank = load_bank_text("\ufeff" + HEADER + GOOD_ROW)
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(bank.questions[0].id, "q1")

    def test_arabic_questions_survive_the_round_trip(self):
        bank = bank_of("m1,ناتج ٧ + ٥ × ٢,24|17|19|14,17\n")
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(bank.questions[0].text, "ناتج ٧ + ٥ × ٢")
        self.assertEqual(bank.questions[0].answer_text, "17")

    def test_blank_lines_are_skipped(self):
        bank = bank_of(GOOD_ROW, "\n", "   \n")
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(len(bank), 1)

    def test_topics_are_listed_once_and_sorted(self):
        bank = bank_of(
            "q1,a?,x|y,A,1,zeta\n",
            "q2,b?,x|y,B,1,alpha\n",
            "q3,c?,x|y,C,1,alpha\n",
        )
        self.assertEqual(bank.topics, ("alpha", "zeta"))

    def test_filter_by_topic(self):
        bank = bank_of(
            "q1,a?,x|y,A,1,algebra\n",
            "q2,b?,x|y,B,1,geometry\n",
        )
        self.assertEqual([q.id for q in bank.by_topic("geometry")], ["q2"])
        self.assertEqual([q.id for q in bank.by_topic()], ["q1", "q2"])

    def test_reads_a_file_and_records_its_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bank.csv"
            path.write_text(HEADER + GOOD_ROW, encoding="utf-8")
            bank = load_bank(path)
        self.assertTrue(bank.ok, bank.errors)
        self.assertEqual(bank.source, path)
        self.assertEqual(len(bank), 1)

    def test_missing_file_is_an_error_not_a_crash(self):
        bank = load_bank("/nonexistent/bank.csv")
        self.assertFalse(bank.ok)
        self.assertIn("cannot read", bank.errors[0].message)


class ErrorTests(unittest.TestCase):
    def messages(self, *rows: str) -> str:
        bank = bank_of(*rows)
        self.assertFalse(bank.ok)
        return " | ".join(str(error) for error in bank.errors)

    def test_missing_required_column(self):
        bank = load_bank_text("id,question,choices\nq1,a?,x|y\n")
        self.assertFalse(bank.ok)
        self.assertIn("missing required column(s): answer", bank.errors[0].message)

    def test_empty_file(self):
        bank = load_bank_text("")
        self.assertFalse(bank.ok)
        self.assertIn("empty", bank.errors[0].message)

    def test_duplicate_id_points_at_the_first_use(self):
        text = self.messages("q1,a?,x|y,A\n", "Q1,b?,x|y,B\n")
        self.assertIn("line 3: duplicate id 'Q1'", text)
        self.assertIn("line 2", text)

    def test_missing_answer(self):
        self.assertIn("q1: no answer", self.messages("q1,a?,x|y,\n"))

    def test_answer_that_is_not_a_choice(self):
        self.assertIn("answer 'z'", self.messages("q1,a?,x|y,z\n"))

    def test_answer_letter_past_the_last_choice(self):
        self.assertIn("answer 'C'", self.messages("q1,a?,x|y,C\n"))

    def test_single_choice(self):
        self.assertIn("at least two choices", self.messages("q1,a?,x,B\n"))

    def test_empty_choice(self):
        self.assertIn("empty choice", self.messages("q1,a?,x||y,A\n"))

    def test_duplicate_choice(self):
        self.assertIn("duplicate choice 'y'", self.messages("q1,a?,x|y|Y,A\n"))

    def test_marks_must_be_a_number(self):
        self.assertIn("not a number", self.messages("q1,a?,x|y,A,two\n"))

    def test_marks_must_be_positive(self):
        self.assertIn("greater than zero", self.messages("q1,a?,x|y,A,0\n"))

    def test_extra_values_are_reported(self):
        self.assertIn("extra value", self.messages("q1,a?,x|y,A,1,topic,more\n"))

    def test_a_bad_row_does_not_stop_the_good_ones(self):
        bank = bank_of("q1,a?,x|y,z\n", "q2,b?,x|y,B\n")
        self.assertEqual([q.id for q in bank.questions], ["q2"])
        self.assertEqual(len(bank.errors), 1)

    def test_empty_bank_with_only_a_header(self):
        bank = load_bank_text(HEADER)
        self.assertFalse(bank.ok)
        self.assertIn("no questions", bank.errors[0].message)

    def test_question_needs_text(self):
        self.assertIn("no question text", self.messages("q1, ,x|y,A\n"))

    def test_question_rejects_an_answer_outside_its_choices(self):
        with self.assertRaises(ValueError):
            Question(id="q1", text="a?", choices=("x", "y"), answer=2)


if __name__ == "__main__":
    unittest.main()

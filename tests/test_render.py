import unittest

from quiz_sheet.bank import load_bank_text
from quiz_sheet.quiz import build_quiz, build_variants
from quiz_sheet.render import SheetMeta, render_key, render_quiz

HEADER = "id,question,choices,answer,marks,topic\n"


def make_quiz(rows: str = "", seed: int = 1):
    text = HEADER + (rows or "q1,2 + 2 = ?,3|4|5,4,1,arithmetic\nq2,3 + 3 = ?,5|6|7,6,2,arithmetic\n")
    bank = load_bank_text(text)
    assert bank.ok, bank.errors
    return build_quiz(bank, seed=seed)


class QuizSheetTests(unittest.TestCase):
    def test_title_and_centre_appear(self):
        html = render_quiz(make_quiz(), SheetMeta(title="Algebra quiz", centre="Nasaq centre"))
        self.assertIn("Algebra quiz", html)
        self.assertIn("Nasaq centre", html)

    def test_questions_are_numbered_from_one(self):
        html = render_quiz(make_quiz(), SheetMeta())
        self.assertIn('<span class="number">1.</span>', html)
        self.assertIn('<span class="number">2.</span>', html)

    def test_every_choice_is_printed_with_its_label(self):
        html = render_quiz(make_quiz(), SheetMeta())
        for label in ("A)", "B)", "C)"):
            self.assertIn(label, html)

    def test_arabic_labels(self):
        html = render_quiz(make_quiz(), SheetMeta(labels="arabic"))
        self.assertIn("أ)", html)
        self.assertIn("ب)", html)

    def test_arabic_sets_dir_and_lang(self):
        html = render_quiz(make_quiz(), SheetMeta(language="ar"))
        self.assertIn('dir="rtl"', html)
        self.assertIn('lang="ar"', html)

    def test_right_to_left_can_be_forced_for_another_language(self):
        html = render_quiz(make_quiz(), SheetMeta(language="en", rtl=True))
        self.assertIn('dir="rtl"', html)
        self.assertIn('lang="en"', html)

    def test_left_to_right_by_default(self):
        html = render_quiz(make_quiz(), SheetMeta())
        self.assertIn('dir="ltr"', html)
        self.assertIn('lang="en"', html)

    def test_two_columns_class(self):
        self.assertIn('<body class="cols-2">', render_quiz(make_quiz(), SheetMeta(columns=2)))
        self.assertIn('<body class="">', render_quiz(make_quiz(), SheetMeta(columns=1)))

    def test_marks_are_shown_when_they_are_not_one(self):
        html = render_quiz(make_quiz(), SheetMeta())
        self.assertIn('<span class="marks">(2)</span>', html)
        self.assertNotIn('<span class="marks">(1)</span>', html)

    def test_total_marks_comes_from_the_quiz(self):
        html = render_quiz(make_quiz(), SheetMeta())
        self.assertIn("<dd>3</dd>", html)

    def test_total_marks_can_be_overridden(self):
        html = render_quiz(make_quiz(), SheetMeta(total_marks=20))
        self.assertIn("<dd>20</dd>", html)

    def test_instructions_are_printed(self):
        html = render_quiz(make_quiz(), SheetMeta(instructions="No calculators."))
        self.assertIn("No calculators.", html)

    def test_no_instructions_block_when_empty(self):
        self.assertNotIn('<div class="instructions">', render_quiz(make_quiz(), SheetMeta()))

    def test_variant_letter_only_when_asked(self):
        quizzes = build_variants(
            load_bank_text(HEADER + "".join(f"q{n},Q{n}?,a|b|c,A,1,t\n" for n in range(1, 9))),
            2,
            count=4,
            seed=3,
        )
        self.assertIn("<dd>B</dd>", render_quiz(quizzes[1], SheetMeta(show_variant=True)))
        self.assertNotIn("<dt>Variant</dt>", render_quiz(quizzes[1], SheetMeta()))

    def test_question_text_is_escaped(self):
        quiz = make_quiz("q1,Is 2 < 3 and 5 > 4?,yes|no,yes,1,logic\n")
        html = render_quiz(quiz, SheetMeta(title='<script>alert("x")</script>'))
        self.assertIn("2 &lt; 3", html)
        self.assertNotIn("<script>", html)

    def test_choice_text_is_escaped(self):
        quiz = make_quiz("q1,Pick,<b>a</b>|b,A,1,t\n")
        self.assertNotIn("<b>a</b>", render_quiz(quiz, SheetMeta()))

    def test_sheet_has_no_external_resources_or_scripts(self):
        html = render_quiz(make_quiz(), SheetMeta())
        self.assertNotIn("http", html)
        self.assertNotIn("<script", html)
        self.assertNotIn("onclick", html)

    def test_student_line_is_on_the_quiz_but_not_the_key(self):
        self.assertIn('<span class="field"><span>Name</span>', render_quiz(make_quiz(), SheetMeta()))
        self.assertNotIn('class="field"', render_key(make_quiz(), SheetMeta()))

    def test_arabic_wording(self):
        quiz = make_quiz()
        sheet = render_quiz(quiz, SheetMeta(language="ar", title="اختبار"))
        self.assertIn("الاسم", sheet)
        self.assertNotIn(">Name<", sheet)
        key = render_key(quiz, SheetMeta(language="ar", title="اختبار"))
        self.assertIn("مفتاح الإجابة: اختبار", key)
        self.assertIn("الدرجة", key)

    def test_unknown_language_is_an_error(self):
        with self.assertRaises(ValueError):
            render_quiz(make_quiz(), SheetMeta(language="fr"))


class AnswerKeyTests(unittest.TestCase):
    def test_key_lists_every_question(self):
        quiz = make_quiz()
        html = render_key(quiz, SheetMeta())
        self.assertEqual(html.count("<tr>"), len(quiz) + 1)  # plus the header row

    def test_key_letter_matches_the_printed_answer(self):
        quiz = make_quiz(
            "".join(f"q{n},Q{n}?,a|b|c|d,{letter},1,t\n" for n, letter in enumerate("ABCDABCD", start=1)),
            seed=5,
        )
        html = render_key(quiz, SheetMeta())
        for number, item in quiz.numbered():
            expected = f'<td class="num">{number}</td><td class="ans">{item.answer_label()}</td>'
            self.assertIn(expected, html)

    def test_key_uses_the_chosen_label_style(self):
        quiz = make_quiz()
        html = render_key(quiz, SheetMeta(labels="arabic"))
        labels = {item.answer_label("arabic") for item in quiz.items}
        for label in labels:
            self.assertIn(f'<td class="ans">{label}</td>', html)

    def test_key_counts_and_totals(self):
        html = render_key(make_quiz(), SheetMeta())
        self.assertIn("2 questions, 3 marks in total.", html)

    def test_key_shortens_long_questions(self):
        long_text = "A " * 100
        quiz = make_quiz(f"q1,{long_text}?,x|y,x,1,t\n")
        html = render_key(quiz, SheetMeta())
        self.assertIn("…", html)
        self.assertNotIn(long_text.strip(), html)

    def test_key_heading_names_the_quiz(self):
        self.assertIn("Answer key: Algebra quiz", render_key(make_quiz(), SheetMeta(title="Algebra quiz")))

    def test_topic_breakdown_appears(self):
        quiz = make_quiz("q1,a?,x|y,A,1,algebra\nq2,b?,x|y,B,1,geometry\n")
        html = render_key(quiz, SheetMeta())
        self.assertIn("By topic: algebra 1, geometry 1.", html)


if __name__ == "__main__":
    unittest.main()

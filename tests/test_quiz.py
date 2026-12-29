import unittest

from quiz_sheet.bank import Question, load_bank_text
from quiz_sheet.quiz import Quiz, build_quiz, build_variants

HEADER = "id,question,choices,answer,marks,topic\n"


def make_bank(rows: int = 10):
    lines = [HEADER]
    for number in range(1, rows + 1):
        answer = "ABCD"[number % 4]
        lines.append(
            f"q{number},Question {number}?,choice one|choice two|choice three|choice four,{answer},1,"
            f"{'algebra' if number % 2 else 'geometry'}\n"
        )
    bank = load_bank_text("".join(lines))
    assert bank.ok, bank.errors
    return bank


class BuildTests(unittest.TestCase):
    def test_default_uses_every_question(self):
        bank = make_bank(6)
        quiz = build_quiz(bank, seed=1)
        self.assertEqual(len(quiz), 6)
        self.assertEqual(sorted(item.question.id for item in quiz.items), sorted(q.id for q in bank.questions))

    def test_count_limits_the_questions(self):
        quiz = build_quiz(make_bank(10), count=4, seed=1)
        self.assertEqual(len(quiz), 4)

    def test_same_seed_gives_the_same_sheet(self):
        bank = make_bank(10)
        first = build_quiz(bank, count=5, seed=7)
        second = build_quiz(bank, count=5, seed=7)
        self.assertEqual([i.question.id for i in first.items], [i.question.id for i in second.items])
        self.assertEqual([i.choices for i in first.items], [i.choices for i in second.items])
        self.assertEqual([i.answer_position for i in first.items], [i.answer_position for i in second.items])

    def test_a_different_seed_gives_a_different_sheet(self):
        bank = make_bank(10)
        first = build_quiz(bank, count=5, seed=1)
        second = build_quiz(bank, count=5, seed=2)
        self.assertNotEqual(
            [i.question.id for i in first.items],
            [i.question.id for i in second.items],
        )

    def test_choices_are_a_permutation_of_the_original(self):
        bank = make_bank(5)
        quiz = build_quiz(bank, seed=3)
        for item in quiz.items:
            self.assertEqual(sorted(item.choices), sorted(item.question.choices))

    def test_the_answer_label_points_at_the_right_choice(self):
        bank = make_bank(12)
        quiz = build_quiz(bank, count=8, seed=11)
        for item in quiz.items:
            self.assertEqual(item.choices[item.answer_position], item.question.answer_text)

    def test_choices_can_be_left_in_order(self):
        bank = make_bank(3)
        quiz = build_quiz(bank, seed=5, shuffle_choices=False)
        for item in quiz.items:
            self.assertEqual(item.choices, item.question.choices)
            self.assertEqual(item.answer_position, item.question.answer)

    def test_marks_are_kept(self):
        bank = load_bank_text(HEADER + "q1,a?,x|y,A,3,t\nq2,b?,x|y,B,1.5,t\n")
        quiz = build_quiz(bank, seed=1)
        self.assertEqual(quiz.total_marks, 4.5)

    def test_topic_filter_is_respected(self):
        quiz = build_quiz(make_bank(6), seed=1, topics=["geometry"])
        self.assertEqual({item.question.topic for item in quiz.items}, {"geometry"})

    def test_asking_for_more_than_the_bank_holds_is_an_error(self):
        with self.assertRaises(ValueError) as caught:
            build_quiz(make_bank(3), count=5, seed=1)
        self.assertIn("asked for 5 questions but only 3", str(caught.exception))

    def test_asking_for_zero_is_an_error(self):
        with self.assertRaises(ValueError):
            build_quiz(make_bank(3), count=0, seed=1)

    def test_empty_topic_filter_is_an_error(self):
        with self.assertRaises(ValueError):
            build_quiz(make_bank(3), seed=1, topics=["nothing here"])

    def test_numbering_starts_at_one(self):
        quiz = build_quiz(make_bank(3), seed=1)
        self.assertEqual([number for number, _ in quiz.numbered()], [1, 2, 3])


class VariantTests(unittest.TestCase):
    def test_builds_the_requested_number_of_variants(self):
        quizzes = build_variants(make_bank(20), 3, count=8, seed=4)
        self.assertEqual(len(quizzes), 3)
        self.assertEqual([quiz.variant for quiz in quizzes], [0, 1, 2])
        for quiz in quizzes:
            self.assertEqual(len(quiz), 8)

    def test_variants_differ_from_each_other(self):
        quizzes = build_variants(make_bank(20), 3, count=8, seed=4)
        signatures = {tuple(item.question.id for item in quiz.items) for quiz in quizzes}
        self.assertEqual(len(signatures), 3)

    def test_variants_differ_in_order_when_the_whole_bank_is_used(self):
        quizzes = build_variants(make_bank(6), 3, seed=4)
        signatures = {tuple(item.question.id for item in quiz.items) for quiz in quizzes}
        self.assertEqual(len(signatures), 3)

    def test_variants_are_reproducible(self):
        bank = make_bank(20)
        first = build_variants(bank, 3, count=8, seed=9)
        second = build_variants(bank, 3, count=8, seed=9)
        for one, two in zip(first, second):
            self.assertEqual([i.question.id for i in one.items], [i.question.id for i in two.items])
            self.assertEqual([i.answer_position for i in one.items], [i.answer_position for i in two.items])

    def test_variant_a_matches_a_plain_quiz_with_the_same_seed(self):
        bank = make_bank(20)
        quiz = build_quiz(bank, count=8, seed=9)
        variant = build_variants(bank, 1, count=8, seed=9)[0]
        self.assertEqual([i.question.id for i in quiz.items], [i.question.id for i in variant.items])

    def test_zero_variants_is_an_error(self):
        with self.assertRaises(ValueError):
            build_variants(make_bank(3), 0, seed=1)

    def test_a_tiny_bank_still_builds_its_variants(self):
        bank = load_bank_text(HEADER + "q1,a?,x|y,A,1,t\n")
        quizzes = build_variants(bank, 2, seed=1)
        self.assertEqual(len(quizzes), 2)


class ItemTests(unittest.TestCase):
    def test_answer_label_uses_the_choice_position(self):
        question = Question(id="q1", text="a?", choices=("x", "y", "z"), answer=2)
        from quiz_sheet.quiz import QuizItem

        item = QuizItem(question=question, order=(2, 0, 1))
        self.assertEqual(item.choices, ("z", "x", "y"))
        self.assertEqual(item.answer_position, 0)
        self.assertEqual(item.answer_label(), "A")
        self.assertEqual(item.answer_label("arabic"), "أ")


if __name__ == "__main__":
    unittest.main()

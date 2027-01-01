import json

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Quiz
from .quiz_forms import QuizForm


class QuizFormTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="author", password="test-password")
        self.question = {"text": "Question?", "question_type": "single_choice", "weight": "2",
                         "options": [{"text": "Yes", "is_correct": True}, {"text": "No", "is_correct": False}]}

    def form(self, questions, **overrides):
        data = {"title": "Quiz", "description": "", "display_mode": "all_at_once", "access_mode": "private",
                "identity_mode": "anonymous", "max_score": "100", "max_attempts": "1",
                "questions_json": json.dumps(questions)}
        data.update(overrides)
        return QuizForm(data)

    def test_create_with_question(self):
        form = self.form([self.question], is_published="on")
        self.assertTrue(form.is_valid(), form.errors)
        quiz = form.save_with_questions(self.user)
        self.assertEqual(quiz.author, self.user)
        self.assertEqual(quiz.questions.get().options.count(), 2)

    def test_published_quiz_requires_questions(self):
        self.assertFalse(self.form([], is_published="on").is_valid())

    def test_choice_with_two_correct_answers_is_rejected(self):
        self.question["options"][1]["is_correct"] = True
        self.assertFalse(self.form([self.question]).is_valid())

    def test_invalid_timer_for_display_mode_is_rejected(self):
        self.assertFalse(self.form([self.question], time_per_question_seconds="5").is_valid())

    def test_draft_can_be_empty(self):
        form = self.form([])
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.save_with_questions(self.user).is_published)

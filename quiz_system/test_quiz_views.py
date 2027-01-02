import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AnswerOption, AttemptAnswer, Question, Quiz, QuizAttempt


class QuizViewsTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.author = users.objects.create_user(username="author", password="password")
        self.other = users.objects.create_user(username="other", password="password")
        self.quiz = Quiz.objects.create(author=self.author, title="Secret", access_mode=Quiz.AccessMode.PRIVATE, is_published=True)
        self.question = Question.objects.create(quiz=self.quiz, text="2+2?", question_type=Question.QuestionType.SINGLE_CHOICE)
        self.correct = AnswerOption.objects.create(question=self.question, text="4", is_correct=True, order=1)
        AnswerOption.objects.create(question=self.question, text="5", is_correct=False, order=2)

    def test_list_public_and_own_only_link_still_works(self):
        public = Quiz.objects.create(author=self.author, title="Public", access_mode=Quiz.AccessMode.PUBLIC, is_published=True)
        draft = Quiz.objects.create(author=self.author, title="Draft")
        self.client.force_login(self.other)
        response = self.client.get(reverse("quiz_list"))
        self.assertContains(response, public.title)
        self.assertNotContains(response, self.quiz.title)
        self.assertNotContains(response, draft.title)
        self.assertEqual(self.client.get(reverse("quiz_detail", args=[self.quiz.uid])).status_code, 200)
        self.assertEqual(self.client.get(reverse("quiz_detail", args=[draft.uid])).status_code, 404)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(reverse("quiz_list")), "Draft")

    def test_published_public_visible_without_login(self):
        self.quiz.access_mode = Quiz.AccessMode.PUBLIC
        self.quiz.save()
        self.assertContains(self.client.get(reverse("quiz_list")), "Secret")
        self.assertEqual(self.client.get(reverse("quiz_detail", args=[self.quiz.uid])).status_code, 200)
        self.assertEqual(self.client.post(reverse("quiz_start", args=[self.quiz.uid])).status_code, 302)

    def test_edit_is_only_for_author_and_attempts_prevent_deletion(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("quiz_edit", args=[self.quiz.uid])).status_code, 404)
        QuizAttempt.objects.create(quiz=self.quiz, user=self.other)
        self.client.force_login(self.author)
        self.assertRedirects(self.client.get(reverse("quiz_edit", args=[self.quiz.uid])), reverse("quiz_detail", args=[self.quiz.uid]))
        self.assertTrue(Question.objects.filter(pk=self.question.pk).exists())

    def test_start_answer_score_and_max_attempts(self):
        self.client.force_login(self.other)
        start = reverse("quiz_start", args=[self.quiz.uid])
        response = self.client.post(start)
        attempt = QuizAttempt.objects.get(user=self.other)
        self.assertRedirects(response, reverse("quiz_attempt", args=[attempt.pk]))
        self.assertEqual(self.client.get(reverse("quiz_attempt", args=[attempt.pk])).status_code, 200)
        response = self.client.post(reverse("quiz_attempt", args=[attempt.pk]), {f"answer_{self.question.pk}": str(self.correct.pk)})
        self.assertRedirects(response, reverse("quiz_result", args=[attempt.pk]))
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, QuizAttempt.Status.COMPLETED)
        self.assertEqual(attempt.score, 100)
        self.client.post(start)
        self.assertEqual(QuizAttempt.objects.count(), 1)

    def test_invalid_other_quiz_option_cannot_be_used(self):
        other_quiz = Quiz.objects.create(author=self.author, title="Other")
        other_question = Question.objects.create(quiz=other_quiz, text="Other question")
        option = AnswerOption.objects.create(question=other_question, text="Other", is_correct=True)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, user=self.other)
        self.client.force_login(self.other)
        response = self.client.post(reverse("quiz_attempt", args=[attempt.pk]), {f"answer_{self.question.pk}": str(option.pk)})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(attempt.answers.exists())

    def test_timed_question_cannot_be_answered_after_expiry(self):
        self.quiz.display_mode = Quiz.DisplayMode.ONE_BY_ONE
        self.quiz.time_per_question_seconds = 10
        self.quiz.save()
        now = timezone.now()
        attempt = QuizAttempt.objects.create(quiz=self.quiz, user=self.other, question_started_at=now - timedelta(seconds=11))
        self.client.force_login(self.other)
        with patch("quiz-system.views.timezone.now", return_value=now):
            response = self.client.post(reverse("quiz_attempt", args=[attempt.pk]), {"question_index": "0", f"answer_{self.question.pk}": str(self.correct.pk)})
        self.assertRedirects(response, reverse("quiz_result", args=[attempt.pk]))
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)
        self.assertFalse(attempt.answers.exists())

    def test_manual_review_recalculates_and_authorizes(self):
        long_q = Question.objects.create(quiz=self.quiz, order=2, text="Explain", question_type=Question.QuestionType.LONG_TEXT)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, user=self.other)
        self.client.force_login(self.other)
        self.client.post(reverse("quiz_attempt", args=[attempt.pk]), {f"answer_{self.question.pk}": str(self.correct.pk), f"answer_{long_q.pk}": "Answer"})
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, QuizAttempt.Status.PENDING_REVIEW)
        answer = attempt.answers.get(question=long_q)
        review = reverse("quiz_review", args=[self.quiz.uid])
        self.assertEqual(self.client.post(review, {"answer_id": answer.pk, "earned_weight": "1"}).status_code, 404)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(review), "Answer")
        self.assertRedirects(self.client.post(review, {"answer_id": answer.pk, "earned_weight": "1"}), review)
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, QuizAttempt.Status.COMPLETED)
        self.assertEqual(attempt.score, 100)

    def test_create_view_saves_questions(self):
        self.client.force_login(self.author)
        question = {"text": "New question", "question_type": "short_text", "weight": "1", "accepted_answers": ["Yes"]}
        response = self.client.post(reverse("quiz_create"), {"title": "New", "display_mode": "all_at_once", "access_mode": "public", "identity_mode": "anonymous", "max_score": "100", "max_attempts": "1", "questions_json": json.dumps([question]), "is_published": "on"})
        self.assertEqual(response.status_code, 302)
        quiz = Quiz.objects.get(title="New")
        self.assertTrue(quiz.is_published)
        self.assertEqual(quiz.questions.get().accepted_answers.get().text, "Yes")

    def test_editor_and_timed_attempt_render(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(reverse("quiz_edit", args=[self.quiz.uid])), "2+2?")
        self.quiz.display_mode = Quiz.DisplayMode.ONE_BY_ONE
        self.quiz.time_per_question_seconds = 10
        self.quiz.save()
        attempt = QuizAttempt.objects.create(quiz=self.quiz, user=self.author, question_started_at=timezone.now())
        self.assertContains(self.client.get(reverse("quiz_attempt", args=[attempt.pk])), "seconds-left")

    def test_private_test_does_not_expose_correct_options(self):
        self.client.force_login(self.other)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, user=self.other)
        response = self.client.get(reverse("quiz_attempt", args=[attempt.pk]))
        self.assertNotContains(response, "is_correct")

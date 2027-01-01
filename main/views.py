import json
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from .models import AttemptAnswer, Question, Quiz, QuizAttempt
from .quiz_forms import QuizForm


class QuizListView(ListView):
    model = Quiz
    template_name = "quiz_system/quiz_list.html"
    context_object_name = "quiz_list"

    def get_queryset(self):
        visible = Q(is_published=True, access_mode=Quiz.AccessMode.PUBLIC)
        if self.request.user.is_authenticated:
            visible |= Q(author=self.request.user)
        return Quiz.objects.filter(visible).select_related("author").order_by("-created_at")


def accessible_quiz(request, uid):
    quiz = get_object_or_404(Quiz.objects.select_related("author"), uid=uid)
    if not quiz.is_published and (not request.user.is_authenticated or quiz.author_id != request.user.id):
        raise Http404
    return quiz


def quiz_detail(request, uid):
    quiz = accessible_quiz(request, uid)
    return render(request, "quiz_system/quiz_detail.html", {"quiz": quiz})


def serialize_questions(quiz):
    return [{"text": q.text, "question_type": q.question_type, "weight": str(q.weight),
             "explanation": q.explanation, "case_sensitive": q.case_sensitive,
             "options": [{"text": o.text, "is_correct": o.is_correct} for o in q.options.all()],
             "accepted_answers": [a.text for a in q.accepted_answers.all()]}
            for q in quiz.questions.prefetch_related("options", "accepted_answers").all()]


@login_required
def quiz_edit(request, uid=None):
    quiz = get_object_or_404(Quiz, uid=uid, author=request.user) if uid else None
    # Replacing questions after a participant has answered would destroy their answers.
    if quiz and quiz.attempts.exists():
        messages.error(request, "Цей тест уже проходили. Щоб зберегти результати, його редагування недоступне.")
        return redirect("quiz_detail", uid=quiz.uid)
    initial_questions = serialize_questions(quiz) if quiz else []
    form = QuizForm(request.POST or None, instance=quiz)
    if request.method == "POST":
        try:
            initial_questions = json.loads(request.POST.get("questions_json", "[]"))
            if not isinstance(initial_questions, list):
                initial_questions = []
        except (ValueError, TypeError):
            initial_questions = []
        if form.is_valid():
            with transaction.atomic():
                if quiz:
                    locked = Quiz.objects.select_for_update().get(pk=quiz.pk)
                    if locked.attempts.exists():
                        return HttpResponseForbidden("Тест уже почали проходити. Редагування недоступне.")
                saved = form.save_with_questions(request.user)
            return redirect("quiz_detail", uid=saved.uid)
    return render(request, "quiz_system/quiz_editor.html", {"form": form, "quiz": quiz, "initial_questions": initial_questions})


def complete_attempt(attempt, now):
    total = sum((q.weight for q in attempt.quiz.questions.all()), Decimal("0"))
    answers = list(attempt.answers.all())
    earned = sum((a.earned_weight for a in answers), Decimal("0"))
    attempt.score = ((earned / total) * attempt.max_score_snapshot).quantize(Decimal("0.01")) if total else Decimal("0")
    attempt.status = (QuizAttempt.Status.PENDING_REVIEW if any(a.review_status == AttemptAnswer.ReviewStatus.PENDING for a in answers)
                      else QuizAttempt.Status.COMPLETED)
    attempt.completed_at = now
    attempt.duration_seconds = max(0, int((now - attempt.started_at).total_seconds()))
    attempt.save(update_fields=["status", "score", "completed_at", "duration_seconds"])


def advance_expired(attempt, questions, now):
    timer = attempt.quiz.time_per_question_seconds
    if attempt.quiz.display_mode != Quiz.DisplayMode.ONE_BY_ONE or not timer:
        return
    if not attempt.question_started_at:
        attempt.question_started_at = attempt.started_at
    while attempt.current_question_index < len(questions):
        deadline = attempt.question_started_at + timedelta(seconds=timer)
        if now < deadline:
            break
        attempt.current_question_index += 1
        attempt.question_started_at = deadline
    attempt.save(update_fields=["current_question_index", "question_started_at"])
    if attempt.current_question_index >= len(questions):
        complete_attempt(attempt, now)


def store_answer(attempt, question, data, now):
    key = f"answer_{question.pk}"
    answer = AttemptAnswer(attempt=attempt, question=question, answered_at=now)
    if question.question_type in (Question.QuestionType.SINGLE_CHOICE, Question.QuestionType.MULTIPLE_CHOICE, Question.QuestionType.TRUE_FALSE):
        values = data.getlist(key)
        if any(not value.isdecimal() for value in values) or len(values) != len(set(values)):
            raise ValueError("Неправильний варіант відповіді.")
        options = list(question.options.filter(pk__in=values))
        if len(options) != len(values) or (question.question_type != Question.QuestionType.MULTIPLE_CHOICE and len(options) > 1):
            raise ValueError("Неправильний варіант відповіді.")
        correct_ids = set(question.options.filter(is_correct=True).values_list("pk", flat=True))
        answer.is_correct = bool(values) and {o.pk for o in options} == correct_ids
        answer.earned_weight = question.weight if answer.is_correct else Decimal("0")
        answer.save()
        answer.selected_options.set(options)
    else:
        value = data.get(key, "").strip()
        if len(value) > 10000:
            raise ValueError("Занадто довга відповідь.")
        answer.text_answer = value
        if question.question_type == Question.QuestionType.LONG_TEXT and value:
            answer.review_status = AttemptAnswer.ReviewStatus.PENDING
            answer.is_correct = None
        elif question.question_type == Question.QuestionType.SHORT_TEXT:
            accepted = list(question.accepted_answers.values_list("text", flat=True))
            answer.is_correct = bool(value) and (value in accepted if question.case_sensitive else value.casefold() in {v.casefold() for v in accepted})
            answer.earned_weight = question.weight if answer.is_correct else Decimal("0")
        else:
            answer.is_correct = False
        answer.save()


@login_required
@require_POST
def quiz_start(request, uid):
    accessible_quiz(request, uid)
    with transaction.atomic():
        quiz = get_object_or_404(Quiz.objects.select_for_update(), uid=uid)
        if not quiz.is_published or not quiz.questions.exists():
            raise Http404
        current = quiz.attempts.filter(user=request.user, status=QuizAttempt.Status.IN_PROGRESS).first()
        if current:
            return redirect("quiz_attempt", attempt_id=current.pk)
        if quiz.max_attempts is not None and quiz.attempts.filter(user=request.user).exclude(status=QuizAttempt.Status.ABANDONED).count() >= quiz.max_attempts:
            messages.error(request, "Ви вже використали доступні спроби.")
            return redirect("quiz_detail", uid=quiz.uid)
        attempt = QuizAttempt.objects.create(quiz=quiz, user=request.user, question_started_at=timezone.now())
    return redirect("quiz_attempt", attempt_id=attempt.pk)


@login_required
def quiz_attempt(request, attempt_id):
    with transaction.atomic():
        attempt = get_object_or_404(QuizAttempt.objects.select_for_update().select_related("quiz"), pk=attempt_id, user=request.user)
        if attempt.status != QuizAttempt.Status.IN_PROGRESS:
            return redirect("quiz_result", attempt_id=attempt.pk)
        questions = list(attempt.quiz.questions.prefetch_related("options").all())
        if not questions:
            raise Http404
        now = timezone.now()
        advance_expired(attempt, questions, now)
        if attempt.status != QuizAttempt.Status.IN_PROGRESS:
            return redirect("quiz_result", attempt_id=attempt.pk)
        one_by_one = attempt.quiz.display_mode == Quiz.DisplayMode.ONE_BY_ONE
        shown = [questions[attempt.current_question_index]] if one_by_one else questions
        if request.method == "POST":
            if one_by_one and request.POST.get("question_index") != str(attempt.current_question_index):
                return redirect("quiz_attempt", attempt_id=attempt.pk)
            try:
                # A savepoint prevents partially saved answers when validation fails.
                with transaction.atomic():
                    for question in shown:
                        store_answer(attempt, question, request.POST, now)
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            if one_by_one:
                attempt.current_question_index += 1
                attempt.question_started_at = now
                attempt.save(update_fields=["current_question_index", "question_started_at"])
                if attempt.current_question_index < len(questions):
                    return redirect("quiz_attempt", attempt_id=attempt.pk)
            complete_attempt(attempt, now)
            return redirect("quiz_result", attempt_id=attempt.pk)
        seconds_left = None
        if one_by_one and attempt.quiz.time_per_question_seconds:
            deadline = attempt.question_started_at + timedelta(seconds=attempt.quiz.time_per_question_seconds)
            seconds_left = max(0, (deadline - now).total_seconds())
        return render(request, "quiz_system/quiz_attempt.html", {"attempt": attempt, "questions": shown,
            "question_number": attempt.current_question_index + 1, "question_count": len(questions),
            "one_by_one": one_by_one, "seconds_left": seconds_left})


@login_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt.objects.select_related("quiz"), pk=attempt_id, user=request.user)
    if attempt.status == QuizAttempt.Status.IN_PROGRESS:
        return redirect("quiz_attempt", attempt_id=attempt.pk)
    return render(request, "quiz_system/quiz_result.html", {"attempt": attempt})


@login_required
def quiz_review(request, uid):
    quiz = get_object_or_404(Quiz, uid=uid, author=request.user)
    if request.method == "POST":
        answer_id = request.POST.get("answer_id", "")
        if not answer_id.isdecimal():
            return HttpResponseBadRequest("Некоректна відповідь.")
        with transaction.atomic():
            answer = get_object_or_404(AttemptAnswer.objects.select_for_update().select_related("attempt", "question"),
                                       pk=answer_id, attempt__quiz=quiz, attempt__status=QuizAttempt.Status.PENDING_REVIEW,
                                       review_status=AttemptAnswer.ReviewStatus.PENDING)
            try:
                points = Decimal(request.POST.get("earned_weight", ""))
                if not points.is_finite() or points < 0 or points > answer.question_weight_snapshot or points.as_tuple().exponent < -2:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                return HttpResponseBadRequest("Некоректна кількість балів.")
            answer.earned_weight = points
            answer.is_correct = points == answer.question_weight_snapshot
            answer.review_status = AttemptAnswer.ReviewStatus.MANUALLY_CHECKED
            answer.feedback = request.POST.get("feedback", "")[:10000]
            answer.reviewed_by = request.user
            answer.reviewed_at = timezone.now()
            answer.save(update_fields=["earned_weight", "is_correct", "review_status", "feedback", "reviewed_by", "reviewed_at"])
            attempt = QuizAttempt.objects.select_for_update().get(pk=answer.attempt_id)
            if attempt.status != QuizAttempt.Status.IN_PROGRESS:
                total = sum((q.weight for q in quiz.questions.all()), Decimal("0"))
                earned = sum((a.earned_weight for a in attempt.answers.all()), Decimal("0"))
                attempt.score = ((earned / total) * attempt.max_score_snapshot).quantize(Decimal("0.01")) if total else Decimal("0")
                if not attempt.answers.filter(review_status=AttemptAnswer.ReviewStatus.PENDING).exists():
                    attempt.status = QuizAttempt.Status.COMPLETED
                attempt.save(update_fields=["score", "status"])
        return redirect("quiz_review", uid=quiz.uid)
    answers = AttemptAnswer.objects.filter(attempt__quiz=quiz, review_status=AttemptAnswer.ReviewStatus.PENDING,
                                           attempt__status=QuizAttempt.Status.PENDING_REVIEW).select_related("attempt", "attempt__user", "question")
    return render(request, "quiz_system/quiz_review.html", {"quiz": quiz, "answers": answers})


# Keep the existing class name available for callers that import it.
from django.views import View
from django.utils.decorators import method_decorator


@method_decorator(login_required, name="dispatch")
class QuizCreateView(View):
    def get(self, request):
        return quiz_edit(request)

    def post(self, request):
        return quiz_edit(request)

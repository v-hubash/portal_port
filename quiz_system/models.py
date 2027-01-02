import uuid
from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.conf import settings
from django.core.exceptions import ValidationError


class Quiz(models.Model):
    class DisplayMode(models.TextChoices):
        ALL_AT_ONCE = "all_at_once", "Усі запитання на одній сторінці"
        ONE_BY_ONE = "one_by_one", "По одному запитанню"

    class AccessMode(models.TextChoices):
        PUBLIC = "public", "Публічний"
        PRIVATE = "private", "Приватний"
        LINK = "link", "Доступ за посиланням"

    class IdentityMode(models.TextChoices):
        ANONYMOUS = "anonymous", "Анонімне проходження"
        ADMIN_ONLY = "admin_only", "Особу та відповіді бачить лише адміністратор тесту"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_quizzes")
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title = models.CharField(max_length=255, verbose_name="Назва тесту")
    description = models.TextField(blank=True, verbose_name="Опис тесту")
    display_mode = models.CharField(max_length=20, choices=DisplayMode.choices, default=DisplayMode.ALL_AT_ONCE)
    access_mode = models.CharField(max_length=10, choices=AccessMode.choices, default=AccessMode.PRIVATE)
    identity_mode = models.CharField(max_length=15, choices=IdentityMode.choices, default=IdentityMode.ANONYMOUS)
    max_score = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("100.00"), verbose_name="Максимальна кількість балів")
    max_attempts = models.PositiveIntegerField(default=1, null=True, blank=True, verbose_name="Максимальна кількість спроб")
    time_per_question_seconds = models.PositiveIntegerField(null=True, blank=True, verbose_name="Час на одне запитання (секунди)")
    is_published = models.BooleanField(default=False, verbose_name="Опублікований")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(max_score__gt=0), name="quiz_max_score_positive"),
            models.CheckConstraint(condition=Q(max_attempts__isnull=True) | Q(max_attempts__gte=1), name="quiz_max_attempts_positive"),
            models.CheckConstraint(condition=Q(time_per_question_seconds__isnull=True) | (Q(display_mode="one_by_one") & Q(time_per_question_seconds__gte=1)), name="quiz_timer_only_one_by_one")
        ]
        verbose_name = "Тест"
        verbose_name_plural = "Тести"

    def clean(self):
        super().clean()
        if self.display_mode != self.DisplayMode.ONE_BY_ONE and self.time_per_question_seconds is not None:
            raise ValidationError({"time_per_question_seconds": "Таймер доступний тільки в режимі проходження по одному запитанню."})

    def __str__(self):
        return self.title


    class Meta:
        permissions = [
            ("publish_quiz", "Може публікувати тести"),
            ("take_quiz", "Може проходити тести"),
            ("view_quiz_results", "Може переглядати результати тестів"),
            ("manage_quiz_access", "Може керувати доступом до тестів"),
        ]



class Question(models.Model):
    class QuestionType(models.TextChoices):
        SINGLE_CHOICE = "single_choice", "Одна правильна відповідь"
        MULTIPLE_CHOICE = "multiple_choice", "Декілька правильних відповідей"
        TRUE_FALSE = "true_false", "Так / Ні"
        SHORT_TEXT = "short_text", "Коротка текстова відповідь"
        LONG_TEXT = "long_text", "Розгорнута текстова відповідь"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    question_type = models.CharField(max_length=20, choices=QuestionType.choices, default=QuestionType.SINGLE_CHOICE)
    text = models.TextField(verbose_name="Текст запитання")
    explanation = models.TextField(blank=True, verbose_name="Пояснення відповіді")
    order = models.PositiveIntegerField(default=1, verbose_name="Порядок запитання")
    weight = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("1.00"), verbose_name="Бали за відповідь")
    case_sensitive = models.BooleanField(default=False, verbose_name="Враховувати регістр літер")

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["quiz", "order"], name="unique_question_order_per_quiz"),
            models.CheckConstraint(condition=Q(weight__gt=0), name="question_weight_positive")
        ]
        verbose_name = "Запитання"
        verbose_name_plural = "Запитання"

    def __str__(self):
        return f"{self.quiz.title} — запитання {self.order}"


class AnswerOption(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=500, verbose_name="Варіант відповіді")
    is_correct = models.BooleanField(default=False, verbose_name="Правильна відповідь")
    order = models.PositiveIntegerField(default=1, verbose_name="Порядок варіанта")

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["question", "order"], name="unique_option_order_per_question")
        ]
        verbose_name = "Варіант відповіді"
        verbose_name_plural = "Варіанти відповідей"

    def __str__(self):
        return self.text


class AcceptedAnswer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="accepted_answers")
    text = models.CharField(max_length=500, verbose_name="Допустима відповідь")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["question", "text"], name="unique_accepted_answer")
        ]
        verbose_name = "Допустима текстова відповідь"
        verbose_name_plural = "Допустимі текстові відповіді"

    def __str__(self):
        return self.text


class QuizAttempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "У процесі"
        PENDING_REVIEW = "pending_review", "Очікує перевірки"
        COMPLETED = "completed", "Завершено"
        ABANDONED = "abandoned", "Перервано"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    current_question_index = models.PositiveIntegerField(default=0)
    question_started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True, verbose_name="Тривалість проходження")
    max_score_snapshot = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    score = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name="Набрані бали")

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "Спроба проходження"
        verbose_name_plural = "Спроби проходження"

    def save(self, *args, **kwargs):
        if self._state.adding and self.max_score_snapshot is None:
            self.max_score_snapshot = self.quiz.max_score
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user} — {self.quiz.title}"


    class Meta:
        permissions = [
            ("view_all_attempts", "Може переглядати спроби інших користувачів"),
            ("reset_attempt", "Може скидати спроби проходження"),
            ("view_attempt_identity", "Може переглядати особу учасника"),
        ]

class AttemptAnswer(models.Model):
    class ReviewStatus(models.TextChoices):
        AUTO_CHECKED = "auto_checked", "Перевірено автоматично"
        PENDING = "pending", "Очікує перевірки"
        MANUALLY_CHECKED = "manually_checked", "Перевірено вручну"

    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="attempt_answers")
    selected_options = models.ManyToManyField(AnswerOption, blank=True, related_name="selected_in_attempts")
    text_answer = models.TextField(blank=True, verbose_name="Текстова відповідь")
    question_weight_snapshot = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    earned_weight = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"), verbose_name="Зараховані бали")
    is_correct = models.BooleanField(null=True, blank=True, verbose_name="Чи правильна відповідь")
    review_status = models.CharField(max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.AUTO_CHECKED)
    feedback = models.TextField(blank=True, verbose_name="Коментар до відповіді")
    answered_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.PositiveIntegerField(null=True, blank=True, verbose_name="Витрачений час")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_attempt_answers")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["attempt", "question"], name="unique_question_per_attempt")
        ]
        verbose_name = "Відповідь користувача"
        verbose_name_plural = "Відповіді користувачів"

    def clean(self):
        super().clean()
        if self.attempt_id and self.question_id and self.attempt.quiz_id != self.question.quiz_id:
            raise ValidationError("Запитання не належить до тесту, який проходить користувач.")

    def save(self, *args, **kwargs):
        if self._state.adding and self.question_weight_snapshot is None:
            self.question_weight_snapshot = self.question.weight
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.attempt} — {self.question}"


    class Meta:
        permissions = [
            ("review_answer", "Може перевіряти відповіді вручну"),
            ("modify_answer_score", "Може змінювати оцінку відповіді"),
        ]
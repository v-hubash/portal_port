import json
from decimal import Decimal, InvalidOperation

from django import forms
from django.db import transaction

from .models import AcceptedAnswer, AnswerOption, Question, Quiz


class QuizForm(forms.ModelForm):
    questions_json = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [(Quiz.AccessMode.PUBLIC, "Публічний"), (Quiz.AccessMode.PRIVATE, "Приватний — за посиланням")]
        if self.instance and self.instance.pk and self.instance.access_mode == Quiz.AccessMode.LINK:
            choices.append((Quiz.AccessMode.LINK, "За посиланням (раніше створений)"))
        self.fields["access_mode"].choices = choices

    class Meta:
        model = Quiz
        fields = [
            "title", "description", "display_mode", "access_mode", "identity_mode",
            "max_score", "max_attempts", "time_per_question_seconds", "is_published",
        ]

    def clean_questions_json(self):
        raw = self.cleaned_data.get("questions_json") or "[]"
        try:
            questions = json.loads(raw)
        except (ValueError, TypeError):
            raise forms.ValidationError("Не вдалося прочитати запитання.")
        if not isinstance(questions, list) or len(questions) > 200:
            raise forms.ValidationError("Неправильний список запитань.")
        result = []
        valid_types = set(Question.QuestionType.values)
        choice_types = {Question.QuestionType.SINGLE_CHOICE, Question.QuestionType.MULTIPLE_CHOICE, Question.QuestionType.TRUE_FALSE}
        for index, question in enumerate(questions, 1):
            if not isinstance(question, dict):
                raise forms.ValidationError(f"Неправильне запитання №{index}.")
            text, kind = question.get("text"), question.get("question_type")
            if not isinstance(text, str) or not text.strip() or kind not in valid_types:
                raise forms.ValidationError(f"Перевірте текст і тип запитання №{index}.")
            try:
                weight = Decimal(str(question.get("weight", "1")))
                if not weight.is_finite() or weight <= 0 or weight > Decimal("999999.99") or weight.as_tuple().exponent < -2:
                    raise InvalidOperation
            except (ValueError, InvalidOperation):
                raise forms.ValidationError(f"Неправильна вага запитання №{index}.")
            explanation = question.get("explanation", "")
            if not isinstance(explanation, str):
                raise forms.ValidationError(f"Неправильне пояснення запитання №{index}.")
            options, accepted = question.get("options", []), question.get("accepted_answers", [])
            if not isinstance(options, list) or not isinstance(accepted, list) or len(options) > 100 or len(accepted) > 100:
                raise forms.ValidationError(f"Неправильні відповіді запитання №{index}.")
            clean_options = []
            if kind in choice_types:
                for option in options:
                    if not isinstance(option, dict) or not isinstance(option.get("text"), str) or not option["text"].strip() or len(option["text"].strip()) > 500 or not isinstance(option.get("is_correct"), bool):
                        raise forms.ValidationError(f"Перевірте варіанти запитання №{index}.")
                    clean_options.append((option["text"].strip(), option["is_correct"]))
                correct = sum(right for _, right in clean_options)
                if len(clean_options) < 2 or correct < 1 or (kind != Question.QuestionType.MULTIPLE_CHOICE and correct != 1) or (kind == Question.QuestionType.TRUE_FALSE and len(clean_options) != 2):
                    raise forms.ValidationError(f"Перевірте правильні відповіді запитання №{index}.")
            clean_accepted = []
            if kind == Question.QuestionType.SHORT_TEXT:
                if any(not isinstance(a, str) or not a.strip() or len(a.strip()) > 500 for a in accepted):
                    raise forms.ValidationError(f"Перевірте текстові відповіді запитання №{index}.")
                clean_accepted = [a.strip() for a in accepted]
                if not clean_accepted or len(set(clean_accepted)) != len(clean_accepted):
                    raise forms.ValidationError(f"Додайте різні правильні відповіді до запитання №{index}.")
            result.append({"text": text.strip(), "question_type": kind, "weight": weight,
                           "explanation": explanation, "case_sensitive": question.get("case_sensitive") is True,
                           "options": clean_options, "accepted": clean_accepted})
        return result

    def clean(self):
        data = super().clean()
        if data.get("is_published") and not data.get("questions_json"):
            self.add_error("questions_json", "Для публікації додайте хоча б одне запитання.")
        return data

    @transaction.atomic
    def save_with_questions(self, author):
        quiz = self.save(commit=False)
        if not quiz.pk:
            quiz.author = author
        quiz.save()
        quiz.questions.all().delete()
        for order, item in enumerate(self.cleaned_data["questions_json"], 1):
            question = Question.objects.create(quiz=quiz, order=order, text=item["text"],
                question_type=item["question_type"], weight=item["weight"],
                explanation=item["explanation"], case_sensitive=item["case_sensitive"])
            AnswerOption.objects.bulk_create([AnswerOption(question=question, order=i, text=text, is_correct=correct)
                for i, (text, correct) in enumerate(item["options"], 1)])
            AcceptedAnswer.objects.bulk_create([AcceptedAnswer(question=question, text=text) for text in item["accepted"]])
        return quiz

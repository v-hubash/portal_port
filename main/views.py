from django.shortcuts import render
from main.models import *


def all_grades(request):
    grades = Grade.objects.filter(student=request.user)
    return render(request, 'e-diary/all_grades.html', {'grades': grades})

def lesson_grades(request, lesson_id):
    lesson = Lesson.objects.get(id=lesson_id)
    grades = Grade.objects.filter(lesson=lesson, student=request.user)
    return render(request, 'e-diary/lesson_grades.html', {'grades': grades, 'lesson': lesson})

def diary_menu(request):
    lessons = Lesson.objects.select_related('lesson_teacher').order_by('-lesson_date')
    return render(request, 'e-diary/diary_menu.html', {'lessons': lessons})

#створити окрему оцінку для вчителя 
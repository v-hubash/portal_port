from django.db.models import Count, Prefetch
from django.shortcuts import render
from e_diary.models import *
from collections import defaultdict
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required, user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from accounts.roles import get_user_role, ROLE_TEACHER, ROLE_ADMIN

from django.shortcuts import redirect

@login_required
def all_grades(request):
    grades = Grade.objects.filter(student=request.user)
    return render(request, 'e-diary/all_grades.html', {'grades': grades})

@login_required
def lesson_grades(request, lesson_id):
    lesson = Lesson.objects.get(id=lesson_id)
    grades = Grade.objects.filter(lesson=lesson, student=request.user)
    return render(request, 'e-diary/lesson_grades.html', {'grades': grades, 'lesson': lesson})

@login_required
@login_required
def diary_menu(request):
    role = get_user_role(request.user)
    teacher = role == ROLE_TEACHER
    admin = role == ROLE_ADMIN

    if teacher:
        lessons = (Lesson.objects
                   .filter(lesson_teacher=request.user)
                   .annotate(grades_count=Count('lesson_grades'))
                   .order_by('-lesson_date'))
    elif admin:
        lessons = Lesson.objects.none()
    else:
        lessons = (Lesson.objects
                   .select_related('lesson_teacher')
                   .prefetch_related(
                       Prefetch(
                           'lesson_grades',
                           queryset=Grade.objects.filter(student=request.user).order_by('created_at'),
                           to_attr='my_grades',
                       )
                   )
                   .order_by('-lesson_date'))

    return render(request, 'e-diary/diary_menu.html',
                  {'lessons': lessons, 'is_teacher': teacher, 'is_admin': admin})
def user_is_teacher(user):
    return user.groups.filter(name='Вчителі').exists() or user.is_staff

@login_required
@user_passes_test(user_is_teacher)
def teacher_diary(request):
    lessons = list(
        Lesson.objects
        .filter(lesson_teacher=request.user)
        .prefetch_related(
            Prefetch(
                'lesson_grades',
                queryset=Grade.objects.order_by('created_at'),
                to_attr='all_grades',
            )
        )
        .order_by('lesson_date')
    )
    students = list(
        User.objects
        .filter(is_staff=False, is_superuser=False)
        .order_by('last_name', 'first_name', 'username')
    )

    latest = {}                      # (учень, урок) -> остання оцінка
    totals = defaultdict(list)       # учень -> усі його оцінки
    for lesson in lessons:
        for grade in lesson.all_grades:
            latest[(grade.student_id, lesson.id)] = grade
            totals[grade.student_id].append(grade.grade)

    if request.method == 'POST':
        created = updated = invalid = 0
        with transaction.atomic():
            for student in students:
                for lesson in lessons:
                    raw = request.POST.get(f'grade_{student.id}_{lesson.id}', '').strip()
                    if not raw:
                        continue
                    try:
                        value = int(raw)
                    except ValueError:
                        value = None
                    if value is None or not 1 <= value <= 10:
                        invalid += 1
                        continue

                    existing = latest.get((student.id, lesson.id))
                    if existing is None:
                        Grade.objects.create(lesson=lesson, student=student, grade=value)
                        created += 1
                    elif existing.grade != value:
                        existing.grade = value
                        existing.save(update_fields=['grade'])
                        updated += 1

        if created or updated:
            messages.success(request, f'Збережено: нових оцінок — {created}, змінено — {updated}.')
        else:
            messages.info(request, 'Змін немає, нічого не збережено.')
        if invalid:
            messages.warning(request, f'Пропущено некоректних значень: {invalid} (потрібні числа від 1 до 10).')
        return redirect('teacher_diary')

    rows = []
    for student in students:
        marks = totals.get(student.id)
        rows.append({
            'student': student,
            'cells': [
                {'lesson_id': lesson.id, 'grade': latest.get((student.id, lesson.id))}
                for lesson in lessons
            ],
            'average': round(sum(marks) / len(marks), 1) if marks else None,
        })

    return render(request, 'e-diary/teacher_diary.html', {'lessons': lessons, 'rows': rows})
@login_required
def lesson_create(request):
    if request.method == 'POST':
        lesson_name = request.POST.get('lesson_name')
        lesson_description = request.POST.get('lesson_description')
        lesson_date = request.POST.get('lesson_date')

        Lesson.objects.create(
            lesson_name=lesson_name,
            lesson_description=lesson_description,
            lesson_date=lesson_date,
            lesson_teacher=request.user
        )
    return render(request, 'e-diary/lesson_create.html')
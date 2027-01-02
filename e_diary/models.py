from django.db import models

# Create your models here.
class Lesson(models.Model):
    lesson_name = models.CharField(max_length=100)
    lesson_description = models.TextField()
    lesson_date = models.DateField()
    lesson_teacher = models.ForeignKey('auth.User', on_delete=models.CASCADE)

    def __str__(self):
        return self.lesson_name

    class Meta:
        verbose_name = 'Lesson'
        verbose_name_plural = 'Lessons'
        permissions = [
            ('can_view_lesson', 'Can view lesson'),
            ('can_edit_lesson', 'Can edit lesson'),
            ('can_delete_lesson', 'Can delete lesson'),
            ('can_add_lesson', 'Can add lesson'),
            ('can_view_grades', 'Can view grades'),
            ('can_edit_grades', 'Can edit grades'),
            ('can_delete_grades', 'Can delete grades'),
            ('can_add_grades', 'Can add grades'),
            ('can_view_students', 'Can view students'),
            ('can_edit_students', 'Can edit students'),
            ('can_delete_students', 'Can delete students'),
            ('can_add_students', 'Can add students'),
            ('can_view_teachers', 'Can view teachers'),
            ('can_edit_teachers', 'Can edit teachers'),
            ('can_delete_teachers', 'Can delete teachers'),
            ('can_add_teachers', 'Can add teachers'),

        ]

class Grade(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='lesson_grades')
    student = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='student_grades')
    grade = models.IntegerField(choices=[(i, str(i)) for i in range(1, 11)])
    created_at = models.DateTimeField(auto_now_add=True)
    comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f'{self.lesson.lesson_name} - {self.student.username} - {self.grade}'

    class Meta:
        verbose_name = 'Grade'
        verbose_name_plural = 'Grades'
        permissions = [
            ('can_view_grade', 'Can view grade'),
            ('can_edit_grade', 'Can edit grade'),
            ('can_delete_grade', 'Can delete grade'),
            ('can_add_grade', 'Can add grade'),
        ]
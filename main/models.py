from django.db import models

# Create your models here.
class Lesson(models.Model):
    lesson_name = models.CharField(max_length=100)
    lesson_description = models.TextField()
    lesson_date = models.DateField()
    lesson_teacher = models.ForeignKey('auth.User', on_delete=models.CASCADE)

    def __str__(self):
        return self.lesson_name

class Grade(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='lesson_grades')
    student = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='student_grades')
    grade = models.IntegerField(choices=[(i, str(i)) for i in range(1, 11)])
    created_at = models.DateTimeField(auto_now_add=True)
    comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f'{self.lesson.lesson_name} - {self.student.username} - {self.grade}'
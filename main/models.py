from django.db import models

# Create your models here.
class UserPortfolio(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    photo = models.ImageField(upload_to='portfolio_photos/')
    description = models.CharField(max_length=255)
    skills = models.CharField(max_length=255)
    
    
class UserProject(models.Model):
    portfolio = models.ForeignKey(
    UserPortfolio,
    on_delete=models.CASCADE,
    related_name='projects'
) # привязка проєктів до самого портфоліо
    pr_title = models.CharField(max_length=255)
    pr_description = models.TextField()
    pr_image = models.ImageField(upload_to='portfolio_projects/')
    pr_link = models.URLField()
    pr_file = models.FileField(upload_to='portfolio_files/', blank=True, null=True)
    
    
    
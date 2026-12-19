from django import forms
from .models import UserPortfolio, UserProject

class UserPortfolioForm(forms.ModelForm):
    class Meta:
        model = UserPortfolio
        fields = ['photo', 'description', 'skills']

class UserProjectForm(forms.ModelForm):
    class Meta:
        model = UserProject
        fields = ['pr_title', 'pr_description', 'pr_image', 'pr_link', 'pr_file']
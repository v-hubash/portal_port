from django import forms
from .models import UserPortfolio, UserProject

class UserPortfolioForm(forms.ModelForm):
    class Meta:
        model = UserPortfolio
        fields = ['photo', 'description', 'skills']

class UserProjectForm(forms.ModelForm):
    class Meta:
        model = UserProject
        fields = ['title', 'description', 'image', 'link', 'file']

from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from .models import UserPortfolio, UserProject
from .forms import UserPortfolioForm, UserProjectForm

# Create your views here.


class PortfolioListView(ListView):
    model = UserPortfolio
    template_name = 'portfolio_list.html'
    context_object_name = 'portfolios'


class PortfolioCreateView(LoginRequiredMixin, CreateView):
    model = UserPortfolio
    template_name = 'portfolio_create.html'
    form_class = UserPortfolioForm
    success_url = reverse_lazy('portfolio_list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class PortfolioUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = UserPortfolio
    template_name = 'portfolio_create.html'
    form_class = UserPortfolioForm
    success_url = reverse_lazy('portfolio_list')
    
    def test_func(self):
        return self.get_object().user == self.request.user


class PortfolioDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = UserPortfolio
    template_name = 'portfolio_confirm_delete.html'
    success_url = reverse_lazy('portfolio_list')

    def test_func(self):
        return self.get_object().user == self.request.user
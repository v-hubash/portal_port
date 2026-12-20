
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from .models import UserPortfolio, UserProject
from .forms import UserPortfolioForm, UserProjectForm

# Create your views here.


class PortfolioListView(ListView):
    model = UserPortfolio
    template_name = 'portfolios/portfolio_list.html'
    context_object_name = 'portfolios'


class PortfolioCreateView(LoginRequiredMixin, CreateView):
    model = UserPortfolio
    template_name = 'portfolios/portfolio_create.html'
    form_class = UserPortfolioForm
    success_url = reverse_lazy('portfolio_list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class PortfolioUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = UserPortfolio
    template_name = 'portfolios/portfolio_create.html'
    form_class = UserPortfolioForm
    success_url = reverse_lazy('portfolio_list')
    
    def test_func(self):
        return self.get_object().user == self.request.user


class PortfolioDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = UserPortfolio
    template_name = 'portfolios/portfolio_confirm_delete.html'
    success_url = reverse_lazy('portfolio_list')

    def test_func(self):
        return self.get_object().user == self.request.user
    
    
    
class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = UserProject
    template_name = 'portfolios/project_create.html'
    form_class = UserProjectForm
    success_url = reverse_lazy('portfolio_list')

    def form_valid(self, form):
        form.instance.portfolio = UserPortfolio.objects.get(
            pk=self.kwargs['portfolio_id'],
            user=self.request.user
        )
        return super().form_valid(form)


class ProjectUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = UserProject
    template_name = 'portfolios/project_update.html'
    form_class = UserProjectForm
    success_url = reverse_lazy('portfolio_list')

    def test_func(self):
        return self.get_object().portfolio.user == self.request.user


class ProjectDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = UserProject
    template_name = 'portfolios/project_confirm_delete.html'
    success_url = reverse_lazy('portfolio_list')

    def test_func(self):
        return self.get_object().portfolio.user == self.request.user
    
class ProjectDetailView(DetailView):
    model = UserProject
    template_name = 'portfolios/project_detail.html'
    context_object_name = 'project'
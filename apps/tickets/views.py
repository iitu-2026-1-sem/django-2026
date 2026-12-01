from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import QuerySet
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView

from .forms import TicketForm
from .models import Ticket
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, QuerySet
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView

from .forms import TicketForm
from .models import Category, Ticket

User = get_user_model()

class TicketListView(LoginRequiredMixin, ListView):
    """Сотрудник видит свои заявки, исполнитель/руководитель — все."""

    model = Ticket
    paginate_by = 20
    template_name = "tickets/list.html"

    def get_queryset(self) -> QuerySet[Ticket]:
        qs = Ticket.objects.select_related(
            "category", "author", "assignee"
        )

        if not self.request.user.is_agent:
            qs = qs.filter(author=self.request.user)

        status = self.request.GET.get("status")
        if status in Ticket.Status.values:
            qs = qs.filter(status=status)

        # Поиск по теме и описанию
        query = self.request.GET.get("q", "").strip()
        if query:
            qs = qs.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
            )

        # Фильтр по категории
        category = self.request.GET.get("category")
        if category and category.isdigit():
            qs = qs.filter(category_id=int(category))

        # Фильтр по исполнителю
        assignee = self.request.GET.get("assignee")
        if assignee and assignee.isdigit():
            qs = qs.filter(assignee_id=int(assignee))

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["categories"] = Category.objects.all()
        context["assignees"] = User.objects.filter(
            assigned_tickets__isnull=False
        ).distinct().order_by("username")

        return context


class TicketDetailView(LoginRequiredMixin, DetailView):
    model = Ticket
    template_name = "tickets/detail.html"

    def get_queryset(self) -> QuerySet[Ticket]:
        qs = Ticket.objects.select_related("category", "author", "assignee")
        return qs if self.request.user.is_agent else qs.filter(author=self.request.user)


class TicketCreateView(LoginRequiredMixin, CreateView):
    model = Ticket
    form_class = TicketForm
    template_name = "tickets/form.html"
    success_url = reverse_lazy("tickets:list")

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

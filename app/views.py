from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, PasswordResetView
from django.db import connection
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic.edit import FormView
from django.views.generic import ListView, TemplateView

from .forms import SignUpForm, UpdateEmailForm
from .models import (
    Activity,
    Client,
    Contact,
    Deal,
    EmailDraft,
    EngagementAlert,
    Meeting,
    Proposal,
)


def health_check_view(request):
    if not settings.DEBUG:
        return JsonResponse({"detail": "Not found"}, status=404)

    return JsonResponse({"status": "ok"})


def deep_health_check_view(request):
    if not settings.DEBUG:
        return JsonResponse({"detail": "Not found"}, status=404)

    checks = {
        "database": "unknown",
        "valkey": "unknown",
    }
    status_code = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error:{exc.__class__.__name__}"
        status_code = 503

    try:
        from redis import Redis

        client = Redis.from_url(
            settings.CELERY_BROKER_URL,
            socket_connect_timeout=0.2,
            socket_timeout=0.2,
        )
        client.ping()
        checks["valkey"] = "ok"
    except Exception as exc:
        checks["valkey"] = f"error:{exc.__class__.__name__}"
        status_code = 503

    return JsonResponse(
        {
            "status": "ok" if status_code == 200 else "error",
            "checks": checks,
        },
        status=status_code,
    )


class CustomLoginView(LoginView):
    def get_success_url(self):
        if self.request.user.is_staff:
            return "/admin/"
        return super().get_success_url()


class CustomPasswordResetView(PasswordResetView):
    def form_valid(self, form):
        self.extra_email_context = {
            'protocol': getattr(settings, 'PASSWORD_RESET_PROTOCOL', 'http'),
            'domain': self.request.get_host(),
        }
        return super().form_valid(form)


class SignUpView(FormView):
    template_name = "auth/signup.html"
    form_class = SignUpForm
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')
        return super().form_valid(self)


class ProfileSettingsView(LoginRequiredMixin, FormView):
    template_name = "profile/settings.html"
    form_class = UpdateEmailForm
    success_url = reverse_lazy("profile-settings")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Email updated successfully.")
        return super().form_valid(self)


class HomePageView(LoginRequiredMixin, TemplateView):
    template_name = "home/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        open_deals = Deal.objects.exclude(stage__in=["closed_won", "closed_lost"])

        context.update(
            {
                "total_clients": Client.objects.count(),
                "active_clients": Client.objects.filter(status="active").count(),
                "upsell_ready_clients": Client.objects.filter(status="upsell_ready").count(),
                "retention_risk_clients": Client.objects.filter(status="retention_risk").count(),
                "open_deals_count": open_deals.count(),
                "pipeline_value": open_deals.aggregate(total=Sum("value"))["total"] or 0,
                "open_alerts": EngagementAlert.objects.filter(status__in=["open", "in_progress"]).count(),
                "scheduled_meetings": Meeting.objects.filter(status="scheduled").count(),
                "ready_proposals": Proposal.objects.filter(status="ready").count(),
                "ready_email_drafts": EmailDraft.objects.filter(status="ready").count(),
                "recent_clients": Client.objects.order_by("-created_at")[:6],
                "latest_deals": Deal.objects.select_related("client", "product", "owner")[:6],
            }
        )
        return context


class ClientsPageView(LoginRequiredMixin, ListView):
    model = Client
    template_name = "clients/clients.html"
    context_object_name = "clients"
    paginate_by = 25

    def get_queryset(self):
        queryset = (
            Client.objects.prefetch_related("contacts", "deals")
            .select_related("health")
            .order_by("name")
        )
        self.search_query = self.request.GET.get("q", "").strip()
        self.status_filter = self.request.GET.get("status", "").strip()
        self.industry_filter = self.request.GET.get("industry", "").strip()

        if self.search_query:
            queryset = queryset.filter(
                Q(name__icontains=self.search_query)
                | Q(industry__icontains=self.search_query)
                | Q(segment__icontains=self.search_query)
                | Q(country__icontains=self.search_query)
                | Q(city__icontains=self.search_query)
            )

        if self.status_filter:
            queryset = queryset.filter(status=self.status_filter)

        if self.industry_filter:
            queryset = queryset.filter(industry=self.industry_filter)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "search_query": self.search_query,
                "status_filter": self.status_filter,
                "industry_filter": self.industry_filter,
                "status_choices": Client.STATUS_CHOICES,
                "industry_choices": (
                    Client.objects.exclude(industry__isnull=True)
                    .exclude(industry="")
                    .order_by("industry")
                    .values_list("industry", flat=True)
                    .distinct()
                ),
            }
        )
        return context


class ClientPromptContextMixin:
    prompt_kind = "email"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        client = self.get_client()
        context["selected_client"] = client
        context["prefill_request"] = self.build_prefill_request(client) if client else ""
        return context

    def get_client(self):
        client_id = self.request.GET.get("client_id")
        if not client_id:
            return None

        try:
            return (
                Client.objects.select_related("health")
                .prefetch_related("contacts", "deals__product")
                .get(pk=client_id)
            )
        except (Client.DoesNotExist, ValueError):
            return None

    def build_prefill_request(self, client):
        primary_contact = client.contacts.filter(is_primary=True).first() or client.contacts.first()
        latest_deal = client.deals.select_related("product").first()
        parts = [
            f"Client: {client.name}",
            f"Industry: {client.industry or 'Not specified'}",
            f"Segment: {client.segment or 'Not specified'}",
            f"Status: {client.get_status_display()}",
        ]

        if client.main_profile:
            parts.append(f"Client profile: {client.main_profile}")

        if primary_contact:
            contact_bits = [primary_contact.name]
            if primary_contact.title:
                contact_bits.append(primary_contact.title)
            if primary_contact.email:
                contact_bits.append(primary_contact.email)
            parts.append(f"Primary contact: {', '.join(contact_bits)}")

        if latest_deal:
            parts.extend(
                [
                    f"Deal: {latest_deal.name}",
                    f"Product: {latest_deal.product.name}",
                    f"Stage: {latest_deal.get_stage_display()}",
                    f"Priority: {latest_deal.get_priority_display()}",
                    f"Value: {latest_deal.value or 'Not specified'}",
                ]
            )
            if latest_deal.outside_signal:
                parts.append(f"Outside signal: {latest_deal.outside_signal}")
            if latest_deal.notes:
                parts.append(f"Deal notes: {latest_deal.notes}")

        health = getattr(client, "health", None)
        if health and self.prompt_kind == "proposal":
            parts.extend(
                [
                    f"Health score: {health.health_score}",
                    f"Retention likelihood: {health.retention_likelihood}",
                    f"Churn risk: {health.churn_risk}",
                    f"Expansion potential: {health.expansion_potential}",
                ]
            )
            if health.ai_summary:
                parts.append(f"Health summary: {health.ai_summary}")
            if health.recommended_action:
                parts.append(f"Recommended action: {health.recommended_action}")

        if self.prompt_kind == "email":
            parts.append("Task: Write a professional follow-up sales email using this context.")
        else:
            parts.append("Task: Create a concise business proposal using this context.")

        return "\n".join(parts)


class EmailGeneratorPageView(ClientPromptContextMixin, LoginRequiredMixin, TemplateView):
    template_name = "services/email_generator/email_generator.html"
    prompt_kind = "email"


class ProposalGeneratorPageView(ClientPromptContextMixin, LoginRequiredMixin, TemplateView):
    template_name = "services/proposal_generator/proposal_generator.html"
    prompt_kind = "proposal"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_client = context.get("selected_client")
        saved_proposals = Proposal.objects.select_related(
            "client",
            "deal",
            "product",
            "generated_by",
        )

        if selected_client:
            saved_proposals = saved_proposals.filter(client=selected_client)

        context["saved_proposals"] = saved_proposals.order_by("-updated_at")[:10]
        return context


class LeadDiscoveryPageView(LoginRequiredMixin, TemplateView):
    template_name = "services/lead_discovery/lead_discovery.html"


class SemanticSearchPageView(LoginRequiredMixin, TemplateView):
    template_name = "services/semantic_search/semantic_search.html"


class MeetingIntelligencePageView(LoginRequiredMixin, TemplateView):
    template_name = "services/meeting_intelligence/meeting_intelligence.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        meetings = Meeting.objects.select_related("client", "deal")

        if not self.request.user.is_staff:
            meetings = meetings.filter(
                Q(created_by=self.request.user) | Q(connected_by=self.request.user)
            ).distinct()

        context.update(
            {
                "clients": Client.objects.prefetch_related("deals").all(),
                "deals": Deal.objects.select_related("client", "product").all(),
                "saved_meetings": meetings.order_by("-created_at")[:10],
                "selected_meeting_id": self.request.GET.get("meeting_id", ""),
            }
        )
        return context


class RAGChatbotPageView(LoginRequiredMixin, TemplateView):
    template_name = "services/rag_chatbot/rag_chatbot.html"


class ActivitiesPageView(LoginRequiredMixin, TemplateView):
    template_name = "activities/activities.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            "clients": Client.objects.order_by("name"),
            "deals": Deal.objects.select_related("client", "product").order_by("-created_at"),
            "contacts": Contact.objects.select_related("client").order_by("name"),
            "activity_type_choices": Activity.TYPE_CHOICES,
            "activity_status_choices": Activity.STATUS_CHOICES,
        })
class BusinessCardPageView(LoginRequiredMixin, TemplateView):
    template_name = "services/business_card/business_card.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["clients"] = Client.objects.order_by("name")
        return context

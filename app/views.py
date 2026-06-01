from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import (
    AuditLog,
    Client,
    ClientHealth,
    Contact,
    Deal,
    EmailDraft,
    EmailReadinessCheck,
    EngagementAction,
    EngagementAlert,
    Meeting,
    MeetingAINote,
    Product,
    Proposal,
    UserPermission,
    UserProfile,
)
from .serializers import (
    AuditLogSerializer,
    ClientHealthSerializer,
    ClientSerializer,
    ContactSerializer,
    DealSerializer,
    EmailDraftSerializer,
    EmailReadinessCheckSerializer,
    EngagementActionSerializer,
    EngagementAlertSerializer,
    MeetingAINoteSerializer,
    MeetingSerializer,
    ProductSerializer,
    ProposalSerializer,
    UserPermissionSerializer,
    UserProfileSerializer,
)
import os

from groq import Groq


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer


class ClientViewSet(viewsets.ModelViewSet):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer


class ContactViewSet(viewsets.ModelViewSet):
    queryset = Contact.objects.all()
    serializer_class = ContactSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class DealViewSet(viewsets.ModelViewSet):
    queryset = Deal.objects.all()
    serializer_class = DealSerializer


class ClientHealthViewSet(viewsets.ModelViewSet):
    queryset = ClientHealth.objects.all()
    serializer_class = ClientHealthSerializer


class EmailDraftViewSet(viewsets.ModelViewSet):
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer


class EmailReadinessCheckViewSet(viewsets.ModelViewSet):
    queryset = EmailReadinessCheck.objects.all()
    serializer_class = EmailReadinessCheckSerializer


class EngagementAlertViewSet(viewsets.ModelViewSet):
    queryset = EngagementAlert.objects.all()
    serializer_class = EngagementAlertSerializer


class EngagementActionViewSet(viewsets.ModelViewSet):
    queryset = EngagementAction.objects.all()
    serializer_class = EngagementActionSerializer


class MeetingViewSet(viewsets.ModelViewSet):
    queryset = Meeting.objects.all()
    serializer_class = MeetingSerializer


class MeetingAINoteViewSet(viewsets.ModelViewSet):
    queryset = MeetingAINote.objects.all()
    serializer_class = MeetingAINoteSerializer


class ProposalViewSet(viewsets.ModelViewSet):
    queryset = Proposal.objects.all()
    serializer_class = ProposalSerializer


class AuditLogViewSet(viewsets.ModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer


class UserPermissionViewSet(viewsets.ModelViewSet):
    queryset = UserPermission.objects.all()
    serializer_class = UserPermissionSerializer


@api_view(["POST"])
def summary_email_api(request):
    client_id = request.data.get("client_id")
    contact_id = request.data.get("contact_id")
    deal_id = request.data.get("deal_id")

    client = get_object_or_404(Client, id=client_id) if client_id else None
    contact = get_object_or_404(Contact, id=contact_id) if contact_id else None
    deal = get_object_or_404(Deal, id=deal_id) if deal_id else None

    client_name = (
        client.name
        if client
        else request.data.get("client_name", "Not provided")
    )
    contact_name = (
        contact.name
        if contact
        else request.data.get("contact_name", "Not provided")
    )
    deal_name = (
        deal.name
        if deal
        else request.data.get("deal_name", "Not provided")
    )

    objective = request.data.get("objective", "")
    context = request.data.get("context", "")
    tone = request.data.get("tone", "warm")

    if not objective and not context:
        return Response(
            {"error": "Please provide objective or context."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    groq_api_key = os.environ.get("GROQ_API_KEY")
    groq_model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

    if not groq_api_key:
        return Response(
            {"error": "GROQ_API_KEY is not configured."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    prompt = f"""
Create a professional sales follow-up email.

Client: {client_name}
Contact: {contact_name}
Deal: {deal_name}
Objective: {objective}
Tone: {tone}
Context: {context}

Requirements:
- Keep it concise.
- Make it professional and clear.
- Include a subject line.
- Include a clear next step.
- Do not invent facts outside the provided context.
"""

    try:
        client_groq = Groq(api_key=groq_api_key)

        completion = client_groq.chat.completions.create(
            model=groq_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a sales assistant for Deal IQ. "
                        "Your task is to write clear, professional, "
                        "client-specific follow-up emails."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.4,
            max_completion_tokens=700,
        )

        generated_email = completion.choices[0].message.content

    except Exception as error:
        return Response(
            {
                "error": "Failed to generate summary email.",
                "details": str(error),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    response_data = {
        "client": client_name,
        "contact": contact_name,
        "deal": deal_name,
        "objective": objective,
        "tone": tone,
        "model": groq_model,
        "generated_email": generated_email,
        "status": "email_generated",
    }

    return Response(response_data, status=status.HTTP_200_OK)


@api_view(["POST"])
def lead_ranking_api(request):
    conversation = request.data.get("conversation", "")

    if not conversation.strip():
        return Response(
            {"error": "Conversation is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    deal_id = request.data.get("deal_id")
    deal = get_object_or_404(Deal, id=deal_id) if deal_id else None

    text = conversation.lower()
    score = 40
    reasons = []

    positive_signals = {
        "budget": 10,
        "approved": 10,
        "decision maker": 12,
        "timeline": 8,
        "proposal": 8,
        "demo": 7,
        "pilot": 10,
        "urgent": 8,
        "meeting": 5,
    }

    risk_signals = {
        "delay": -8,
        "no reply": -10,
        "not interested": -20,
        "budget issue": -15,
        "security checklist": -7,
        "pending approval": -6,
    }

    for keyword, value in positive_signals.items():
        if keyword in text:
            score += value
            reasons.append(f"Positive signal detected: {keyword}")

    for keyword, value in risk_signals.items():
        if keyword in text:
            score += value
            reasons.append(f"Risk signal detected: {keyword}")

    score = max(0, min(score, 100))

    if score >= 75:
        priority = "high"
        recommended_action = "Move quickly with a clear proposal or next meeting."
    elif score >= 55:
        priority = "medium"
        recommended_action = "Follow up with more context and confirm decision path."
    else:
        priority = "low"
        recommended_action = "Keep the lead warm and wait for stronger buying signals."

    response_data = {
        "deal_id": deal.id if deal else None,
        "deal_name": deal.name if deal else request.data.get("deal_name"),
        "lead_score": score,
        "priority": priority,
        "reasons": reasons,
        "recommended_action": recommended_action,
    }

    return Response(response_data, status=status.HTTP_200_OK)
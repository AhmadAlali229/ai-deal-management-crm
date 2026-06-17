"""
Activity service layer.

All business logic for creating, linking, rolling up dates, and
notifying guests lives here — not scattered across views.
"""

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.utils import timezone

from app.models import (
    Activity,
    ActivityGuest,
    ActivityLink,
    Client,
    Contact,
    Deal,
)

# ─── Default activity type definitions (shown in UI) ─────────────────────────

DEFAULT_ACTIVITY_TYPES = [
    {"key": "call",     "label": "Call",     "icon": "📞", "color": "#2ecc8f"},
    {"key": "meeting",  "label": "Meeting",  "icon": "🤝", "color": "#2680d9"},
    {"key": "task",     "label": "Task",     "icon": "✅", "color": "#f39c12"},
    {"key": "deadline", "label": "Deadline", "icon": "⏰", "color": "#e85c4a"},
    {"key": "email",    "label": "Email",    "icon": "✉️", "color": "#7a9a88"},
    {"key": "lunch",    "label": "Lunch",    "icon": "🍽️", "color": "#9b59b6"},
    {"key": "custom",   "label": "Custom",   "icon": "⭐", "color": "#4a6355"},
]


# ─── Rollup helpers ───────────────────────────────────────────────────────────

def recalculate_activity_rollups_for_link(linked_type, linked_id):
    """
    Recompute last_activity_date and next_activity_date on the linked object.
    Only Deal, Contact, and Client (organization) carry these fields.
    """
    now = timezone.now()

    activity_ids = ActivityLink.objects.filter(
        linked_type=linked_type,
        linked_id=linked_id,
    ).values_list("activity_id", flat=True)

    done_qs = Activity.objects.filter(
        id__in=activity_ids,
        status="done",
    ).order_by("-marked_done_at", "-due_date")

    last_done = done_qs.first()
    last_activity_date = None
    if last_done:
        last_activity_date = last_done.marked_done_at or last_done.due_date

    scheduled_qs = Activity.objects.filter(
        id__in=activity_ids,
        status="scheduled",
        due_date__gte=now,
    ).order_by("due_date")

    next_scheduled = scheduled_qs.first()
    next_activity_date = next_scheduled.due_date if next_scheduled else None

    if linked_type == "deal":
        Deal.objects.filter(pk=linked_id).update(
            last_activity_date=last_activity_date,
            next_activity_date=next_activity_date,
        )
    elif linked_type == "contact":
        Contact.objects.filter(pk=linked_id).update(
            last_activity_date=last_activity_date,
            next_activity_date=next_activity_date,
        )
    elif linked_type == "organization":
        Client.objects.filter(pk=linked_id).update(
            last_activity_date=last_activity_date,
            next_activity_date=next_activity_date,
        )
    # "lead" (LeadCompany) does not carry rollup fields — skip


def recalculate_activity_rollups_for_activity(activity):
    """Recalculate rollups for every linked object of this activity."""
    for link in activity.links.all():
        recalculate_activity_rollups_for_link(link.linked_type, link.linked_id)


# ─── Linking rules ────────────────────────────────────────────────────────────

def _add_link(activity, linked_type, linked_id):
    """Create ActivityLink, silently skip if it already exists."""
    try:
        ActivityLink.objects.get_or_create(
            activity=activity,
            linked_type=linked_type,
            linked_id=linked_id,
        )
    except IntegrityError:
        pass


def apply_linking_rules(activity, linked_type, linked_id, extra_linked_type=None, extra_linked_id=None):
    """
    Enforce linking rules and create all appropriate ActivityLink records.

    Rules:
    - deal      → link deal + auto-link deal's client (organization).
                  If extra_linked_type==contact, link that contact too.
    - contact   → link contact + auto-link contact's client (organization).
    - organization → link only the organization.
    - lead      → link only the lead.
    """
    _add_link(activity, linked_type, linked_id)

    if linked_type == "deal":
        try:
            deal = Deal.objects.select_related("client").get(pk=linked_id)
            _add_link(activity, "organization", deal.client_id)
        except Deal.DoesNotExist:
            pass

        if extra_linked_type == "contact" and extra_linked_id:
            _add_link(activity, "contact", extra_linked_id)

    elif linked_type == "contact":
        try:
            contact = Contact.objects.get(pk=linked_id)
            _add_link(activity, "organization", contact.client_id)
        except Contact.DoesNotExist:
            pass

    # organization and lead: no auto-links needed


# ─── Guests ───────────────────────────────────────────────────────────────────

def _save_guests(activity, guests_data):
    for guest in guests_data:
        email = guest.get("email", "").strip().lower()
        if not email:
            continue
        ActivityGuest.objects.get_or_create(
            activity=activity,
            email=email,
            defaults={"name": guest.get("name", "").strip() or None},
        )
        send_guest_invite_email(activity, email, guest.get("name", ""))


# ─── Email notifications (placeholder) ───────────────────────────────────────

def send_guest_invite_email(activity, guest_email, guest_name=""):
    """
    TODO: Send a calendar-style invite to the guest.

    When an email backend is configured, replace this body with real sending.
    Do NOT include activity.note (private) in guest communications.

    from django.core.mail import send_mail
    send_mail(
        subject=f"You have been invited: {activity.title}",
        message=_build_invite_body(activity, guest_name),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[guest_email],
    )
    """
    pass


def _build_invite_body(activity, guest_name):
    lines = [
        f"Hi {guest_name or 'there'},",
        "",
        f"You have been invited to: {activity.title}",
        f"When: {activity.due_date.strftime('%Y-%m-%d %H:%M')} UTC",
        f"Duration: {activity.duration_minutes} minutes",
    ]
    if activity.location:
        lines.append(f"Location: {activity.location}")
    if activity.description:
        lines += ["", activity.description]
    return "\n".join(lines)


# ─── CRUD helpers ─────────────────────────────────────────────────────────────

@transaction.atomic
def create_activity(validated_data, user):
    """Create an Activity with its links, guests and rollups."""
    owner_id = validated_data.get("owner") or user.id
    try:
        owner = User.objects.get(pk=owner_id)
    except User.DoesNotExist:
        owner = user

    activity = Activity.objects.create(
        title=validated_data["title"],
        type=validated_data["type"],
        type_label=validated_data.get("type_label") or None,
        status=validated_data.get("status", "scheduled"),
        due_date=validated_data["due_date"],
        duration_minutes=validated_data.get("duration_minutes", 30),
        is_busy=validated_data.get("is_busy", False),
        note=validated_data.get("note") or None,
        description=validated_data.get("description") or None,
        location=validated_data.get("location") or None,
        owner=owner,
    )

    apply_linking_rules(
        activity,
        linked_type=validated_data["linked_type"],
        linked_id=validated_data["linked_id"],
        extra_linked_type=validated_data.get("extra_linked_type"),
        extra_linked_id=validated_data.get("extra_linked_id"),
    )

    _save_guests(activity, validated_data.get("guests", []))

    recalculate_activity_rollups_for_activity(activity)

    return activity


@transaction.atomic
def update_activity(activity, validated_data, user):
    """Update an Activity and refresh rollups."""
    owner_id = validated_data.get("owner")
    if owner_id is not None:
        try:
            activity.owner = User.objects.get(pk=owner_id)
        except User.DoesNotExist:
            pass

    update_fields = [
        "title", "type", "type_label", "status", "due_date",
        "duration_minutes", "is_busy", "note", "description", "location",
    ]
    for field in update_fields:
        if field in validated_data:
            value = validated_data[field]
            setattr(activity, field, value if value != "" else None)

    activity.save()

    # Re-link if primary link provided
    linked_type = validated_data.get("linked_type")
    linked_id = validated_data.get("linked_id")
    if linked_type and linked_id:
        activity.links.all().delete()
        apply_linking_rules(
            activity,
            linked_type=linked_type,
            linked_id=linked_id,
            extra_linked_type=validated_data.get("extra_linked_type"),
            extra_linked_id=validated_data.get("extra_linked_id"),
        )

    guests_data = validated_data.get("guests")
    if guests_data is not None:
        activity.guests.all().delete()
        _save_guests(activity, guests_data)

    recalculate_activity_rollups_for_activity(activity)

    return activity


@transaction.atomic
def mark_activity_done(activity):
    """Set status=done and record marked_done_at."""
    activity.status = "done"
    activity.marked_done_at = timezone.now()
    activity.save(update_fields=["status", "marked_done_at", "updated_at"])
    recalculate_activity_rollups_for_activity(activity)
    return activity


@transaction.atomic
def delete_activity(activity):
    """Delete activity and refresh rollups for all previously linked objects."""
    links_snapshot = list(
        activity.links.values_list("linked_type", "linked_id")
    )
    activity.delete()
    for linked_type, linked_id in links_snapshot:
        recalculate_activity_rollups_for_link(linked_type, linked_id)

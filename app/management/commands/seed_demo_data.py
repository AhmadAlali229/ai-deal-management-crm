from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from app.apis.activities.services import apply_linking_rules, recalculate_activity_rollups_for_activity
from app.models import (
    Activity,
    ActivityGuest,
    ActivityType,
    Client,
    ClientHealth,
    Contact,
    Deal,
    EmailDraft,
    EmailReadinessCheck,
    EngagementAction,
    EngagementAlert,
    LeadCompany,
    LeadCompanyContactStatus,
    LeadPerson,
    LeadSource,
    Meeting,
    MeetingAINote,
    Product,
    Proposal,
    UserPermission,
)


class Command(BaseCommand):
    help = "Seed the database with realistic Deal IQ demo CRM data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=15,
            help="Number of demo companies and primary contacts to create.",
        )

    def handle(self, *args, **options):
        count = max(options["count"], 1)
        now = timezone.now()
        owner = self._get_owner()
        products = self._seed_products()
        clients = []
        contacts = []
        deals = []

        for index in range(count):
            client = self._seed_client(index)
            contact = self._seed_contact(index, client)
            deal = self._seed_deal(index, client, products[index % len(products)], owner, now)

            self._seed_client_health(index, client, now)
            self._seed_email_draft(index, client, contact, deal, owner)
            self._seed_meeting(index, client, deal, owner, now)
            self._seed_proposal(index, client, deal, products[index % len(products)], owner)
            self._seed_engagement(index, client, deal, owner, now)

            clients.append(client)
            contacts.append(contact)
            deals.append(deal)

        leads = [self._seed_lead(index, owner) for index in range(count)]
        self._seed_user_permissions(owner)
        self._seed_activity_types(owner)
        self._seed_activities(count, owner, clients, contacts, deals, leads, now)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded demo data: {len(clients)} clients, {len(contacts)} contacts, "
                f"{len(deals)} deals, {len(leads)} leads, and activity records."
            )
        )

    def _get_owner(self):
        user, created = User.objects.get_or_create(
            username="demo.sales",
            defaults={
                "first_name": "Demo",
                "last_name": "Sales",
                "email": "demo.sales@dealiq.local",
                "is_staff": True,
            },
        )
        if created:
            user.set_password("DemoPass123!")
            user.save(update_fields=["password"])
        return user

    def _seed_products(self):
        product_data = [
            ("Hyrdd", "AI hiring workflow automation for faster shortlist generation."),
            ("inviews", "Video interview intelligence and candidate evaluation."),
            ("jobbit", "Job posting distribution and applicant tracking workspace."),
            ("Deal IQ Insights", "Revenue intelligence and opportunity scoring."),
            ("Customer Success Copilot", "AI summaries, renewal risk signals, and follow-up drafts."),
        ]
        products = []
        for name, description in product_data:
            product, _ = Product.objects.update_or_create(
                name=name,
                defaults={"description": description, "is_active": True},
            )
            products.append(product)
        return products

    def _seed_client(self, index):
        names = [
            "Noura Logistics",
            "Riyadh Cloud Systems",
            "Falcon Retail Group",
            "Mada Health Network",
            "Jeddah Foods Co",
            "Diriyah Construction",
            "Palm Fintech",
            "Eastern Petro Services",
            "Najd Education Group",
            "Red Sea Hospitality",
            "Tuwaiq Cyber Labs",
            "Sahara Mobility",
            "Qassim Manufacturing",
            "Hijaz Media House",
            "Aseer Renewable Energy",
        ]
        industries = [
            "Logistics",
            "Technology",
            "Retail",
            "Healthcare",
            "Food & Beverage",
            "Construction",
            "Financial Services",
            "Energy",
            "Education",
            "Hospitality",
            "Cybersecurity",
            "Transportation",
            "Manufacturing",
            "Media",
            "Renewable Energy",
        ]
        statuses = ["active", "upsell_ready", "stable", "retention_risk", "inactive"]
        cities = ["Riyadh", "Riyadh", "Jeddah", "Dammam", "Jeddah", "Riyadh", "Khobar"]
        name = names[index % len(names)]

        return Client.objects.update_or_create(
            name=name,
            defaults={
                "industry": industries[index % len(industries)],
                "segment": ["Enterprise", "Mid-Market", "SMB"][index % 3],
                "status": statuses[index % len(statuses)],
                "main_profile": (
                    f"{name} is a demo account used to test Deal IQ workflows, "
                    "pipeline tracking, meeting intelligence, proposals, and activities."
                ),
                "website": f"https://{name.lower().replace(' ', '').replace('&', 'and')}.example.com",
                "country": "Saudi Arabia",
                "city": cities[index % len(cities)],
            },
        )[0]

    def _seed_contact(self, index, client):
        people = [
            ("Sara Alotaibi", "Head of Sales"),
            ("Fahad Alharbi", "Operations Director"),
            ("Lina Alqahtani", "HR Transformation Lead"),
            ("Omar Alshehri", "Chief Technology Officer"),
            ("Maha Alghamdi", "Procurement Manager"),
            ("Yousef Almutairi", "General Manager"),
            ("Reem Alzahrani", "Customer Success Lead"),
            ("Khalid Alrashed", "Finance Director"),
            ("Hind Alsubaie", "Marketing Director"),
            ("Abdullah Alenezi", "IT Manager"),
            ("Alanoud Almansour", "People Operations Manager"),
            ("Turki Alshammari", "Business Development Lead"),
            ("Nawaf Alotaibi", "Supply Chain Manager"),
            ("Dana Alfaris", "Partnerships Manager"),
            ("Sultan Alharthi", "Digital Transformation Lead"),
        ]
        name, title = people[index % len(people)]
        slug = name.lower().replace(" ", ".")

        return Contact.objects.update_or_create(
            client=client,
            email=f"{slug}@{client.name.lower().replace(' ', '')}.example.com",
            defaults={
                "name": name,
                "title": title,
                "phone": f"+966 5{index % 10}{(index + 21) % 100:02d} {100000 + index:06d}",
                "is_primary": True,
                "is_decision_maker": index % 3 == 0,
                "notes": "Demo contact seeded for CRM workflows and activity tracking.",
            },
        )[0]

    def _seed_deal(self, index, client, product, owner, now):
        stages = ["discovery", "proposal", "technical_review", "negotiation", "closed_won", "closed_lost"]
        priorities = ["low", "medium", "high"]
        deal_name = f"{client.name} - {product.name} rollout"

        return Deal.objects.update_or_create(
            client=client,
            product=product,
            name=deal_name,
            defaults={
                "owner": owner,
                "value": Decimal("45000.00") + Decimal(index * 8500),
                "stage": stages[index % len(stages)],
                "priority": priorities[index % len(priorities)],
                "status": "Demo pipeline opportunity",
                "outside_signal": "Recent hiring growth and public expansion signals.",
                "expected_close_date": (now + timezone.timedelta(days=20 + index * 4)).date(),
                "notes": "Seeded opportunity for testing proposals, meetings, alerts, and activities.",
            },
        )[0]

    def _seed_client_health(self, index, client, now):
        score = 52 + (index * 3) % 45
        ClientHealth.objects.update_or_create(
            client=client,
            defaults={
                "health_score": score,
                "retention_likelihood": min(score + 5, 100),
                "churn_risk": max(100 - score, 0),
                "expansion_potential": 45 + (index * 4) % 50,
                "ai_summary": "Demo health summary based on engagement, pipeline, and renewal signals.",
                "risk_reason": "Low meeting frequency in the last cycle." if index % 4 == 0 else "",
                "recommended_action": "Schedule an executive follow-up and confirm next success milestone.",
                "usage_momentum": 50 + index % 40,
                "engagement_depth": 45 + index % 45,
                "support_risk": 10 + index % 35,
                "renewal_timing": 40 + index % 50,
                "commercial_value": 55 + index % 40,
                "health_signal": 50 + index % 45,
                "last_analyzed_at": now - timezone.timedelta(days=index),
            },
        )

    def _seed_email_draft(self, index, client, contact, deal, owner):
        draft, _ = EmailDraft.objects.update_or_create(
            client=client,
            contact=contact,
            deal=deal,
            subject=f"Next steps for {deal.product.name}",
            defaults={
                "created_by": owner,
                "objective": "Follow up after discovery call",
                "tone": ["warm", "consultative", "formal", "follow_up"][index % 4],
                "customer_context": f"{client.name} is evaluating {deal.product.name}.",
                "first_draft": "Thanks for the conversation. Sharing next steps below.",
                "ai_generated_draft": "Thank you for your time. Based on our discussion, here is a proposed plan.",
                "final_draft": "Thank you for your time. I suggest we align on scope and timeline this week.",
                "status": ["draft", "ready", "archived"][index % 3],
            },
        )
        checks = ["Confirm business pain", "Include success metrics", "Add clear next step"]
        for order, title in enumerate(checks):
            EmailReadinessCheck.objects.update_or_create(
                email_draft=draft,
                title=title,
                defaults={"is_checked": order <= index % 3, "checked_by": owner if order <= index % 3 else None},
            )

    def _seed_meeting(self, index, client, deal, owner, now):
        meeting, _ = Meeting.objects.update_or_create(
            client=client,
            deal=deal,
            title=f"{client.name} discovery sync",
            defaults={
                "meeting_link": f"https://meet.example.com/deal-iq-{index + 1}",
                "status": ["scheduled", "connected", "completed", "cancelled"][index % 4],
                "processing_status": ["uploaded", "processing", "completed", "failed"][index % 4],
                "scheduled_at": now + timezone.timedelta(days=index - 5, hours=2),
                "pre_meeting_summary": "Review account profile, open opportunity, and expected stakeholders.",
                "client_context_summary": f"{client.name} is a seeded account with an active demo workflow.",
                "transcript": "Customer discussed timeline, integrations, and implementation success criteria.",
                "post_meeting_summary": "Customer is interested in a phased rollout with clear ROI milestones.",
                "action_items": "Send proposal, confirm technical review, schedule stakeholder workshop.",
                "follow_up_email_draft": "Thanks for the meeting. I will send the proposal and suggested plan.",
                "connected_by": owner,
                "created_by": owner,
            },
        )
        for note_type in ["key_discussion_points", "next_steps"]:
            MeetingAINote.objects.update_or_create(
                meeting=meeting,
                note_type=note_type,
                content=f"Demo {note_type.replace('_', ' ')} for {client.name}.",
                defaults={"generated_by_ai": True, "created_by": owner},
            )

    def _seed_proposal(self, index, client, deal, product, owner):
        Proposal.objects.update_or_create(
            client=client,
            deal=deal,
            product=product,
            title=f"{product.name} proposal for {client.name}",
            defaults={
                "generated_by": owner,
                "client_summary": f"{client.name} is exploring ways to improve sales execution.",
                "situation_summary": "The team needs better visibility and faster follow-up cycles.",
                "proposed_solution": f"Deploy {product.name} with a 30-day implementation plan.",
                "next_step": "Review proposal with decision makers and agree on start date.",
                "status": ["draft", "ready", "downloaded", "archived"][index % 4],
            },
        )

    def _seed_engagement(self, index, client, deal, owner, now):
        alert, _ = EngagementAlert.objects.update_or_create(
            client=client,
            deal=deal,
            title=f"Follow up with {client.name}",
            defaults={
                "alert_type": ["no_reply", "deal_stuck", "budget_risk", "proposal_opened"][index % 4],
                "priority": ["low", "medium", "high"][index % 3],
                "status": ["open", "in_progress", "completed", "dismissed"][index % 4],
                "description": "Seeded engagement alert for testing account follow-up workflows.",
                "outside_signal": "Stakeholder visited pricing page twice this week.",
                "recommended_action": "Call the primary contact and confirm procurement timeline.",
                "due_date": (now + timezone.timedelta(days=index % 7)).date(),
                "assigned_to": owner,
                "created_by": owner,
                "completed_by": owner if index % 4 == 2 else None,
                "completed_at": now - timezone.timedelta(days=1) if index % 4 == 2 else None,
            },
        )
        EngagementAction.objects.update_or_create(
            alert=alert,
            action_type="note",
            notes=f"Demo action logged for {client.name}.",
            defaults={"created_by": owner},
        )

    def _seed_lead(self, index, owner):
        names = [
            "Bayt Supply",
            "Misk Analytics",
            "Tamara Clinics",
            "Naseej Retail",
            "Hala Logistics",
            "Qiwa Solutions",
            "Rakeez Foods",
            "Rawabi Schools",
            "Sadu Design Studio",
            "Afaq Travel",
            "Mawhiba Labs",
            "Jood Payments",
            "Bunyan Facilities",
            "Sela Events",
            "Waad Training",
        ]
        name = names[index % len(names)]
        website = f"https://{name.lower().replace(' ', '')}.example.com"
        lead, _ = LeadCompany.objects.update_or_create(
            company_name=name,
            website=website,
            defaults={
                "product_key": ["hyrdd", "inviews", "jobbit"][index % 3],
                "industry": ["SaaS", "Healthcare", "Retail", "Education", "Logistics"][index % 5],
                "location": "Saudi Arabia",
                "fit_score": 55 + (index * 3) % 40,
                "confidence": ["low", "medium", "high"][index % 3],
                "why_it_fits": "Hiring activity and digital transformation signals match the product.",
                "suggested_pitch": "Lead with time savings, workflow visibility, and fast implementation.",
                "matched_signals": ["hiring growth", "new branch", "technology investment"],
                "source_provider": "demo",
                "target_market": "Saudi Arabia",
                "city": ["Riyadh", "Jeddah", "Dammam"][index % 3],
            },
        )
        LeadPerson.objects.update_or_create(
            company=lead,
            name=f"Lead Contact {index + 1}",
            linkedin_url=f"https://linkedin.example.com/in/demo-lead-{index + 1}",
            defaults={
                "title": "Growth Manager",
                "email": f"lead{index + 1}@{name.lower().replace(' ', '')}.example.com",
                "phone": f"+966 55 20{index:02d} {3000 + index}",
                "confidence": ["low", "medium", "high"][index % 3],
                "source": website,
            },
        )
        LeadSource.objects.update_or_create(
            company=lead,
            url=f"{website}/news/demo-signal-{index + 1}",
            defaults={
                "title": f"{name} announces expansion plan",
                "snippet": "Demo source showing an expansion signal relevant to sales outreach.",
            },
        )
        LeadCompanyContactStatus.objects.update_or_create(
            user=owner,
            company=lead,
            defaults={
                "is_contacted": index % 2 == 0,
                "contacted_at": timezone.now() - timezone.timedelta(days=index) if index % 2 == 0 else None,
            },
        )
        return lead

    def _seed_user_permissions(self, owner):
        for permission, _label in UserPermission.PERMISSION_CHOICES:
            UserPermission.objects.update_or_create(
                user=owner,
                permission=permission,
                defaults={"is_enabled": True, "granted_by": owner, "notes": "Seeded demo permission."},
            )

    def _seed_activity_types(self, owner):
        custom_types = [
            ("Workshop", "presentation", "#5b8def"),
            ("Renewal Review", "refresh", "#2d9d78"),
            ("Executive Briefing", "briefcase", "#b46f00"),
        ]
        for name, icon, color in custom_types:
            ActivityType.objects.update_or_create(
                name=name,
                created_by=owner,
                defaults={"icon": icon, "color": color},
            )

    def _seed_activities(self, count, owner, clients, contacts, deals, leads, now):
        activity_types = ["call", "meeting", "task", "deadline", "email", "lunch", "custom"]
        statuses = ["scheduled", "scheduled", "done", "cancelled"]

        for index in range(count * 2):
            deal = deals[index % len(deals)]
            contact = contacts[index % len(contacts)]
            client = clients[index % len(clients)]
            status = statuses[index % len(statuses)]
            due_date = now + timezone.timedelta(days=index - count // 2, hours=9 + index % 6)
            marked_done_at = due_date + timezone.timedelta(minutes=45) if status == "done" else None
            activity_type = activity_types[index % len(activity_types)]

            title = f"{activity_type.title()} with {client.name}"
            activity, _ = Activity.objects.update_or_create(
                title=title,
                owner=owner,
                defaults={
                    "type": activity_type,
                    "type_label": "Executive Briefing" if activity_type == "custom" else None,
                    "status": status,
                    "due_date": due_date,
                    "duration_minutes": [15, 30, 45, 60, 90][index % 5],
                    "is_busy": index % 3 != 0,
                    "note": "Private demo note for internal users only.",
                    "description": "Public demo activity description for guests and calendar invites.",
                    "location": ["Zoom", "Client office", "Phone", "Riyadh HQ"][index % 4],
                    "marked_done_at": marked_done_at,
                },
            )

            activity.links.all().delete()
            if index % 4 == 0:
                apply_linking_rules(activity, "deal", deal.id, extra_linked_type="contact", extra_linked_id=contact.id)
            elif index % 4 == 1:
                apply_linking_rules(activity, "contact", contact.id)
            elif index % 4 == 2:
                apply_linking_rules(activity, "organization", client.id)
            else:
                apply_linking_rules(activity, "lead", leads[index % len(leads)].id)

            ActivityGuest.objects.update_or_create(
                activity=activity,
                email=contact.email,
                defaults={"name": contact.name},
            )
            recalculate_activity_rollups_for_activity(activity)

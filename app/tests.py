from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from unittest.mock import patch

from app.apis.meeting_intelligence.serializers import MeetingUploadSerializer
from app.apis.meeting_intelligence.services import (
    normalize_summary_response,
    save_meeting_intelligence,
)
from app.apis.rag_chatbot.serializers import RAGAskSerializer
from app.apis.rag_chatbot.services import ask_rag_chatbot, build_context_block
from app.apis.semantic_search.serializers import SemanticSearchSerializer
from app.apis.semantic_search.services import (
    build_client_document,
    build_deal_document,
    build_lead_company_document,
    build_meeting_document,
    build_proposal_document,
    get_content_hash,
)
from app.apis.activities.services import (
    apply_linking_rules,
    create_activity,
    mark_activity_done,
    recalculate_activity_rollups_for_link,
)
from app.models import (
    Activity,
    ActivityLink,
    Client,
    Contact,
    Deal,
    LeadCompany,
    Meeting,
    MeetingAINote,
    Product,
    Proposal,
    RAGChatMessage,
    RAGChatSource,
    SemanticDocument,
)


class SemanticSearchServiceTests(SimpleTestCase):
    def test_client_document_includes_searchable_fields(self):
        client = Client(
            id=1,
            name="Acme",
            industry="Technology",
            segment="Enterprise",
            status="retention_risk",
            main_profile="Needs renewal support",
            website="https://example.com",
            country="Saudi Arabia",
            city="Riyadh",
        )

        title, content, metadata = build_client_document(client)

        self.assertEqual(title, "Acme")
        self.assertIn("Technology", content)
        self.assertIn("Retention Risk", content)
        self.assertEqual(metadata["client_id"], 1)

    def test_deal_proposal_and_lead_company_documents_are_deterministic(self):
        client = Client(id=1, name="Acme")
        product = Product(id=1, name="Hyrdd")
        deal = Deal(
            id=2,
            client=client,
            product=product,
            name="Expansion",
            stage="proposal",
            priority="high",
            notes="Upsell candidate",
        )
        proposal = Proposal(
            id=3,
            client=client,
            deal=deal,
            product=product,
            title="Expansion Proposal",
            client_summary="Client context",
            proposed_solution="Recommended rollout",
            next_step="Schedule meeting",
            status="ready",
        )
        lead_company = LeadCompany(
            id=4,
            product_key="hyrdd",
            company_name="Future Co",
            fit_score=88,
            confidence="high",
            matched_signals=["hiring", "growth"],
        )

        self.assertIn("Upsell candidate", build_deal_document(deal)[1])
        self.assertIn("Recommended rollout", build_proposal_document(proposal)[1])
        self.assertIn("hiring, growth", build_lead_company_document(lead_company)[1])

    def test_meeting_document_includes_transcript_and_summary(self):
        client = Client(id=1, name="Acme")
        meeting = Meeting(
            id=5,
            client=client,
            title="Renewal Call",
            transcript="Customer asked about renewal terms.",
            post_meeting_summary="Renewal is likely.",
            action_items="- Send proposal",
        )

        title, content, metadata = build_meeting_document(meeting)

        self.assertEqual(title, "Renewal Call")
        self.assertIn("Customer asked about renewal terms.", content)
        self.assertEqual(metadata["meeting_id"], 5)

    def test_content_hash_changes_when_content_changes(self):
        self.assertNotEqual(
            get_content_hash("Client: Acme"),
            get_content_hash("Client: Different"),
        )


class SemanticSearchSerializerTests(SimpleTestCase):
    @override_settings(SEMANTIC_SEARCH_DEFAULT_LIMIT=5, SEMANTIC_SEARCH_MAX_LIMIT=20)
    def test_search_serializer_defaults_and_validates_limit(self):
        serializer = SemanticSearchSerializer(
            data={
                "query": "retention risk",
                "source_types": ["client", "proposal"],
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["limit"], 5)

        invalid_serializer = SemanticSearchSerializer(
            data={
                "query": "retention risk",
                "limit": 21,
            }
        )

        self.assertFalse(invalid_serializer.is_valid())
        self.assertIn("limit", invalid_serializer.errors)


class MeetingIntelligenceSerializerTests(TestCase):
    def setUp(self):
        self.client_obj = Client.objects.create(name="Acme")
        self.other_client = Client.objects.create(name="Other")
        self.product = Product.objects.create(name="Hyrdd")
        self.deal = Deal.objects.create(
            client=self.client_obj,
            product=self.product,
            name="Expansion",
        )
        self.other_deal = Deal.objects.create(
            client=self.other_client,
            product=self.product,
            name="Other Expansion",
        )

    def build_payload(self, **overrides):
        payload = {
            "client_id": self.client_obj.id,
            "title": "Discovery Recording",
            "recording_file": SimpleUploadedFile(
                "meeting.mp3",
                b"audio",
                content_type="audio/mpeg",
            ),
        }
        payload.update(overrides)
        return payload

    def test_upload_serializer_accepts_audio_recording(self):
        serializer = MeetingUploadSerializer(data=self.build_payload(deal_id=self.deal.id))

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["client"], self.client_obj)
        self.assertEqual(serializer.validated_data["deal"], self.deal)

    def test_upload_serializer_rejects_invalid_file_extension(self):
        serializer = MeetingUploadSerializer(
            data=self.build_payload(
                recording_file=SimpleUploadedFile("meeting.exe", b"bad")
            )
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("recording_file", serializer.errors)

    @override_settings(MEETING_UPLOAD_MAX_MB=1)
    def test_upload_serializer_rejects_large_file(self):
        serializer = MeetingUploadSerializer(
            data=self.build_payload(
                recording_file=SimpleUploadedFile("meeting.mp3", b"x" * ((1024 * 1024) + 1))
            )
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("recording_file", serializer.errors)

    def test_upload_serializer_rejects_deal_for_different_client(self):
        serializer = MeetingUploadSerializer(data=self.build_payload(deal_id=self.other_deal.id))

        self.assertFalse(serializer.is_valid())
        self.assertIn("deal_id", serializer.errors)


class MeetingIntelligenceServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rep", password="test")
        self.client_obj = Client.objects.create(name="Acme")
        self.meeting = Meeting.objects.create(
            client=self.client_obj,
            title="Renewal Call",
            transcript="Customer wants renewal pricing and timeline.",
            created_by=self.user,
        )

    def test_normalize_summary_response_defaults_missing_lists(self):
        summary = normalize_summary_response(
            {
                "post_meeting_summary": "Good renewal discussion.",
                "action_items": "Send pricing\nBook follow-up",
            }
        )

        self.assertEqual(summary["post_meeting_summary"], "Good renewal discussion.")
        self.assertEqual(summary["action_items"], ["Send pricing", "Book follow-up"])
        self.assertEqual(summary["risks"], [])

    def test_save_meeting_intelligence_creates_ai_notes(self):
        save_meeting_intelligence(
            self.meeting,
            {
                "post_meeting_summary": "Customer is likely to renew.",
                "action_items": ["Send pricing"],
                "follow_up_email_draft": "Thanks for meeting.",
                "client_context_summary": "Renewal conversation.",
                "risks": ["Budget timing"],
                "opportunities": ["Expansion"],
                "customer_pain_points": ["Manual process"],
                "objections_or_concerns": ["Price"],
                "buying_signals": ["Asked for timeline"],
                "next_steps": ["Schedule follow-up"],
                "key_discussion_points": ["Renewal"],
                "deal_update_suggestion": "Move deal to proposal.",
                "client_health_signal": "Positive",
            },
            user=self.user,
        )

        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.processing_status, "completed")
        self.assertIn("Send pricing", self.meeting.action_items)
        self.assertEqual(MeetingAINote.objects.filter(meeting=self.meeting).count(), 9)
        self.assertTrue(
            MeetingAINote.objects.filter(
                meeting=self.meeting,
                note_type="risks",
                content__icontains="Budget timing",
            ).exists()
        )


class RAGChatbotSerializerTests(SimpleTestCase):
    @override_settings(RAG_DEFAULT_LIMIT=5, RAG_MAX_LIMIT=10)
    def test_ask_serializer_defaults_and_validates_source_types(self):
        serializer = RAGAskSerializer(
            data={
                "question": "Which clients need follow up?",
                "source_types": ["client", "meeting"],
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["limit"], 5)

        invalid_serializer = RAGAskSerializer(
            data={
                "question": "Which clients need follow up?",
                "source_types": ["unknown"],
            }
        )

        self.assertFalse(invalid_serializer.is_valid())
        self.assertIn("source_types", invalid_serializer.errors)

    @override_settings(RAG_MAX_LIMIT=10)
    def test_ask_serializer_rejects_limit_above_max(self):
        serializer = RAGAskSerializer(
            data={
                "question": "Which clients need follow up?",
                "limit": 11,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("limit", serializer.errors)


class RAGChatbotServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rag-user", password="test")

    @override_settings(RAG_CONTEXT_MAX_CHARS=120)
    def test_context_builder_truncates_to_budget(self):
        context = build_context_block(
            [
                {
                    "title": "Long Client",
                    "source_type": "client",
                    "source_id": 1,
                    "chunk_index": 0,
                    "similarity": 0.9,
                    "content": "x" * 500,
                }
            ]
        )

        self.assertLessEqual(len(context), 123)
        self.assertIn("[Source 1]", context)

    def test_no_indexed_documents_saves_messages_without_sources(self):
        result = ask_rag_chatbot(
            user=self.user,
            question="What should I do next?",
            source_types=["client"],
            limit=5,
        )

        self.assertEqual(result["answer_data"]["confidence"], "low")
        self.assertIn("No indexed Deal IQ context", result["answer_data"]["answer"])
        self.assertEqual(RAGChatMessage.objects.count(), 2)
        self.assertEqual(RAGChatSource.objects.count(), 0)

    @patch("app.apis.rag_chatbot.services.generate_rag_answer")
    @patch("app.apis.rag_chatbot.services.retrieve_context_for_question")
    def test_ask_saves_session_messages_and_sources(self, mock_retrieve, mock_answer):
        semantic_document = SemanticDocument.objects.create(
            source_type="client",
            source_id=10,
            chunk_index=0,
            title="Acme",
            content="Client: Acme\nStatus: Retention Risk",
            content_hash="hash-rag-test",
            embedding=[0.0] * 768,
            embedding_model="gemini-embedding-001",
            metadata={"url": "/clients/?q=Acme"},
        )
        mock_retrieve.return_value = {
            "documents": [
                {
                    "semantic_document_id": semantic_document.id,
                    "title": "Acme",
                    "source_type": "client",
                    "source_id": 10,
                    "chunk_index": 0,
                    "content": "Client: Acme\nStatus: Retention Risk",
                    "similarity": 0.91,
                    "preview": "Client: Acme Status: Retention Risk",
                    "metadata": {"url": "/clients/?q=Acme"},
                    "url": "/clients/?q=Acme",
                }
            ],
            "usage": {"input_tokens": 7, "total_tokens": 7},
            "warning": None,
        }
        mock_answer.return_value = {
            "answer": "Acme is marked as retention risk. Follow up with a renewal plan.",
            "confidence": "high",
            "used_sources": [{"source_number": 1, "reason": "Client status"}],
            "suggested_follow_up_questions": ["What deals are open for Acme?"],
        }

        result = ask_rag_chatbot(
            user=self.user,
            question="Which clients have retention risk?",
            source_types=["client"],
            limit=5,
        )

        self.assertEqual(result["answer_data"]["confidence"], "high")
        self.assertEqual(RAGChatMessage.objects.count(), 2)
        self.assertEqual(RAGChatSource.objects.count(), 1)
        source = RAGChatSource.objects.get()
        self.assertEqual(source.semantic_document, semantic_document)
        self.assertEqual(source.source_type, "client")


# ─── Activity Feature Tests ───────────────────────────────────────────────────

class ActivityCreationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="sales", password="test")
        self.client_obj = Client.objects.create(name="Acme Corp")
        self.product = Product.objects.create(name="Hyrdd")
        self.deal = Deal.objects.create(
            client=self.client_obj,
            product=self.product,
            name="Q3 Expansion",
        )
        self.contact = Contact.objects.create(
            client=self.client_obj,
            name="Jane Doe",
            email="jane@acme.com",
        )

    def _make_payload(self, **overrides):
        payload = {
            "title": "Follow-up Call",
            "type": "call",
            "due_date": timezone.now() + timezone.timedelta(days=1),
            "linked_type": "deal",
            "linked_id": self.deal.id,
            "guests": [],
        }
        payload.update(overrides)
        return payload

    def test_creates_activity_with_correct_fields(self):
        activity = create_activity(self._make_payload(), user=self.user)

        self.assertEqual(activity.title, "Follow-up Call")
        self.assertEqual(activity.type, "call")
        self.assertEqual(activity.status, "scheduled")
        self.assertEqual(activity.owner, self.user)

    def test_create_activity_linked_to_deal_auto_links_organization(self):
        activity = create_activity(self._make_payload(), user=self.user)

        link_types = set(activity.links.values_list("linked_type", flat=True))
        self.assertIn("deal", link_types)
        self.assertIn("organization", link_types)

        org_link = activity.links.get(linked_type="organization")
        self.assertEqual(org_link.linked_id, self.client_obj.id)

    def test_create_activity_with_extra_contact_link(self):
        payload = self._make_payload(
            extra_linked_type="contact",
            extra_linked_id=self.contact.id,
        )
        activity = create_activity(payload, user=self.user)

        link_types = set(activity.links.values_list("linked_type", flat=True))
        self.assertIn("contact", link_types)

    def test_create_activity_linked_to_contact_auto_links_organization(self):
        payload = self._make_payload(linked_type="contact", linked_id=self.contact.id)
        activity = create_activity(payload, user=self.user)

        link_types = set(activity.links.values_list("linked_type", flat=True))
        self.assertIn("contact", link_types)
        self.assertIn("organization", link_types)

    def test_create_activity_linked_to_organization_only(self):
        payload = self._make_payload(linked_type="organization", linked_id=self.client_obj.id)
        activity = create_activity(payload, user=self.user)

        link_types = list(activity.links.values_list("linked_type", flat=True))
        self.assertEqual(link_types, ["organization"])

    def test_duplicate_link_not_created(self):
        """Linking the same deal twice should not create duplicate ActivityLink rows."""
        activity = create_activity(self._make_payload(), user=self.user)
        apply_linking_rules(activity, "deal", self.deal.id)

        deal_links = activity.links.filter(linked_type="deal", linked_id=self.deal.id)
        self.assertEqual(deal_links.count(), 1)


class ActivityMarkDoneTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rep", password="test")
        self.client_obj = Client.objects.create(name="Beta Ltd")
        self.product = Product.objects.create(name="Inviews")
        self.deal = Deal.objects.create(
            client=self.client_obj,
            product=self.product,
            name="Beta Deal",
        )

    def test_mark_done_sets_status_and_marked_done_at(self):
        activity = create_activity(
            {
                "title": "Demo",
                "type": "meeting",
                "due_date": timezone.now() + timezone.timedelta(hours=2),
                "linked_type": "deal",
                "linked_id": self.deal.id,
                "guests": [],
            },
            user=self.user,
        )

        before = timezone.now()
        mark_activity_done(activity)

        activity.refresh_from_db()
        self.assertEqual(activity.status, "done")
        self.assertIsNotNone(activity.marked_done_at)
        self.assertGreaterEqual(activity.marked_done_at, before)

    def test_mark_done_updates_deal_last_activity_date(self):
        activity = create_activity(
            {
                "title": "Check-in",
                "type": "call",
                "due_date": timezone.now() + timezone.timedelta(hours=1),
                "linked_type": "deal",
                "linked_id": self.deal.id,
                "guests": [],
            },
            user=self.user,
        )

        mark_activity_done(activity)

        self.deal.refresh_from_db()
        self.assertIsNotNone(self.deal.last_activity_date)


class ActivityRollupTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="mgr", password="test")
        self.client_obj = Client.objects.create(name="Gamma Inc")
        self.product = Product.objects.create(name="Jobbit")
        self.deal = Deal.objects.create(
            client=self.client_obj,
            product=self.product,
            name="Gamma Deal",
        )

    def _create_linked_activity(self, status, due_delta_hours, marked_done_at=None):
        due = timezone.now() + timezone.timedelta(hours=due_delta_hours)
        activity = Activity.objects.create(
            title="Activity",
            type="task",
            status=status,
            due_date=due,
            owner=self.user,
            marked_done_at=marked_done_at,
        )
        ActivityLink.objects.create(
            activity=activity,
            linked_type="deal",
            linked_id=self.deal.id,
        )
        return activity

    def test_next_activity_date_is_nearest_scheduled(self):
        self._create_linked_activity("scheduled", due_delta_hours=24)
        self._create_linked_activity("scheduled", due_delta_hours=48)

        recalculate_activity_rollups_for_link("deal", self.deal.id)

        self.deal.refresh_from_db()
        self.assertIsNotNone(self.deal.next_activity_date)

    def test_last_activity_date_is_most_recent_done(self):
        done_at = timezone.now() - timezone.timedelta(hours=1)
        self._create_linked_activity("done", due_delta_hours=-2, marked_done_at=done_at)

        recalculate_activity_rollups_for_link("deal", self.deal.id)

        self.deal.refresh_from_db()
        self.assertIsNotNone(self.deal.last_activity_date)

    def test_no_activities_clears_rollup_dates(self):
        self.deal.last_activity_date = timezone.now()
        self.deal.next_activity_date = timezone.now()
        self.deal.save()

        recalculate_activity_rollups_for_link("deal", self.deal.id)

        self.deal.refresh_from_db()
        self.assertIsNone(self.deal.last_activity_date)
        self.assertIsNone(self.deal.next_activity_date)


class ActivityAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="apiuser", password="test")
        self.client_obj = Client.objects.create(name="Delta SA")
        self.product = Product.objects.create(name="Hyrdd")
        self.deal = Deal.objects.create(
            client=self.client_obj,
            product=self.product,
            name="Delta Deal",
        )
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def _post_activity(self, **overrides):
        payload = {
            "title": "API Test Call",
            "type": "call",
            "due_date": (timezone.now() + timezone.timedelta(days=1)).isoformat(),
            "linked_type": "deal",
            "linked_id": self.deal.id,
        }
        payload.update(overrides)
        return self.api.post("/api/v1/activities/", payload, format="json")

    def test_create_activity_returns_201(self):
        resp = self._post_activity()
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["status"], "success")
        self.assertEqual(resp.data["activity"]["title"], "API Test Call")

    def test_missing_title_returns_400(self):
        resp = self._post_activity(title="")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.data["status"], "error")

    def test_list_activities_returns_200(self):
        self._post_activity()
        resp = self.api.get("/api/v1/activities/")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(len(resp.data["activities"]), 1)

    def test_filter_by_type(self):
        self._post_activity(type="call")
        self._post_activity(title="Meeting with client", type="meeting")

        resp = self.api.get("/api/v1/activities/?type=call")
        self.assertTrue(all(a["type"] == "call" for a in resp.data["activities"]))

    def test_filter_by_status(self):
        self._post_activity()
        resp = self.api.get("/api/v1/activities/?status=scheduled")
        self.assertTrue(all(a["status"] == "scheduled" for a in resp.data["activities"]))

    def test_filter_by_linked_type_and_id(self):
        self._post_activity()
        resp = self.api.get(f"/api/v1/activities/?linked_type=deal&linked_id={self.deal.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(len(resp.data["activities"]), 1)

    def test_mark_done_endpoint(self):
        create_resp = self._post_activity()
        activity_id = create_resp.data["activity"]["id"]

        done_resp = self.api.patch(f"/api/v1/activities/{activity_id}/done/")
        self.assertEqual(done_resp.status_code, 200)
        self.assertEqual(done_resp.data["activity"]["status"], "done")

    def test_mark_done_twice_returns_400(self):
        create_resp = self._post_activity()
        activity_id = create_resp.data["activity"]["id"]

        self.api.patch(f"/api/v1/activities/{activity_id}/done/")
        second = self.api.patch(f"/api/v1/activities/{activity_id}/done/")
        self.assertEqual(second.status_code, 400)

    def test_delete_activity(self):
        create_resp = self._post_activity()
        activity_id = create_resp.data["activity"]["id"]

        del_resp = self.api.delete(f"/api/v1/activities/{activity_id}/")
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(Activity.objects.filter(pk=activity_id).exists())

    def test_unauthenticated_request_returns_401(self):
        anon = APIClient()
        resp = anon.get("/api/v1/activities/")
        self.assertEqual(resp.status_code, 401)

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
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
from app.models import (
    Client,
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

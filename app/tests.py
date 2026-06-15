from django.test import SimpleTestCase, override_settings

from app.apis.semantic_search.serializers import SemanticSearchSerializer
from app.apis.semantic_search.services import (
    build_client_document,
    build_deal_document,
    build_lead_company_document,
    build_proposal_document,
    get_content_hash,
)
from app.models import Client, Deal, LeadCompany, Product, Proposal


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

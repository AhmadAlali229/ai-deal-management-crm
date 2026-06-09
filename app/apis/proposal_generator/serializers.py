from rest_framework import serializers


class ProposalGeneratorRequestSerializer(serializers.Serializer):
    user_request = serializers.CharField()


class ProposalGeneratorResponseSerializer(serializers.Serializer):
    proposal_title = serializers.CharField(allow_null=True)
    client_summary = serializers.CharField(allow_null=True)
    problem_statement = serializers.CharField(allow_null=True)
    proposed_solution = serializers.CharField(allow_null=True)
    expected_value = serializers.CharField(allow_null=True)
    next_step = serializers.CharField(allow_null=True)

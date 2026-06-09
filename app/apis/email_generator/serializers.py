from rest_framework import serializers


class EmailGeneratorRequestSerializer(serializers.Serializer):
    user_request = serializers.CharField()


class EmailGeneratorResponseSerializer(serializers.Serializer):
    subject = serializers.CharField(allow_null=True)
    email_content = serializers.CharField(allow_null=True)
    contact_email = serializers.EmailField(allow_null=True)

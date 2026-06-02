from django.urls import include, path

urlpatterns = [
    path("ai/email-generator/", include("app.apis.email_generator.urls")),
]
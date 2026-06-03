from django.urls import include, path

urlpatterns = [
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
]
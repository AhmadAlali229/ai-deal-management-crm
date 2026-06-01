from django.urls import include, path

urlpatterns = [
    path("ai/summary-email/", include("app.apis.summary_email.urls")),
]
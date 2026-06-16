from django.urls import path

from .views import (
    rag_chatbot_ask_api,
    rag_chatbot_session_detail_api,
    rag_chatbot_sessions_api,
)

urlpatterns = [
    path("ask/", rag_chatbot_ask_api, name="rag-chatbot-ask"),
    path("sessions/", rag_chatbot_sessions_api, name="rag-chatbot-sessions"),
    path("sessions/<int:session_id>/", rag_chatbot_session_detail_api, name="rag-chatbot-session-detail"),
]

from django.urls import path

from .views import semantic_reindex_api, semantic_search_api

urlpatterns = [
    path("", semantic_search_api, name="semantic-search"),
    path("reindex/", semantic_reindex_api, name="semantic-search-reindex"),
]

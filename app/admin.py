from django.contrib import admin
from .models import UserProfile, Client, Contact, Product

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "department")
    list_filter = ("role", "department")
    search_fields = ("user__username", "user__email", "department")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "segment", "status", "country", "city", "created_at")
    search_fields = ("name", "industry", "segment", "country", "city")
    list_filter = ("status", "industry", "segment", "country")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "client", "title", "email", "phone", "is_primary", "is_decision_maker")
    search_fields = ("name", "email", "phone", "client__name", "title")
    list_filter = ("is_primary", "is_decision_maker", "client")

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    search_fields = ("name", "description")
    list_filter = ("is_active",)
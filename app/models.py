from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("sales_rep", "Sales Rep"),
        ("sales_manager", "Sales Manager"),
        ("kabi_admin", "KABI Admin"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default="sales_rep")
    department = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Client(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("upsell_ready", "Upsell Ready"),
        ("stable", "Stable"),
        ("retention_risk", "Retention Risk"),
        ("inactive", "Inactive"),
    ]

    name = models.CharField(max_length=255)
    industry = models.CharField(max_length=100, blank=True, null=True)
    segment = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="active")
    main_profile = models.TextField(blank=True, null=True)

    website = models.URLField(blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Contact(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="contacts")

    name = models.CharField(max_length=255)
    title = models.CharField(max_length=150, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)

    is_primary = models.BooleanField(default=False)
    is_decision_maker = models.BooleanField(default=False)

    notes = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["client", "name"]

    def __str__(self):
        return f"{self.name} - {self.client.name}"

class Product(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class Deal(models.Model):
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    STAGE_CHOICES = [
        ("discovery", "Discovery"),
        ("proposal", "Proposal"),
        ("technical_review", "Technical Review"),
        ("negotiation", "Negotiation"),
        ("closed_won", "Closed Won"),
        ("closed_lost", "Closed Lost"),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="deals")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="deals")
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="owned_deals")

    name = models.CharField(max_length=255)
    value = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    stage = models.CharField(max_length=50, choices=STAGE_CHOICES, default="discovery")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=100, blank=True, null=True)
    outside_signal = models.CharField(max_length=255, blank=True, null=True)
    expected_close_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.client.name} - {self.product.name} - {self.name}"
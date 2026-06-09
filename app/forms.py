from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class DirectPasswordResetForm(forms.Form):
    username = forms.CharField(max_length=150)
    old_password = forms.CharField(widget=forms.PasswordInput)
    new_password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        old_password = cleaned_data.get("old_password")
        new_password = cleaned_data.get("new_password")

        if not username or not old_password or not new_password:
            return cleaned_data

        User = get_user_model()

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise ValidationError("Invalid username or old password.")

        if not user.check_password(old_password):
            raise ValidationError("Invalid username or old password.")

        validate_password(new_password, user=user)
        self.user = user
        return cleaned_data

    def save(self):
        new_password = self.cleaned_data["new_password"]
        self.user.set_password(new_password)
        self.user.save(update_fields=["password"])
        return self.user

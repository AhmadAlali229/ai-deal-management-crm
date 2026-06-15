from rest_framework_simplejwt.tokens import RefreshToken


def save_jwt_tokens_to_session(backend, user, request, *args, **kwargs):
    """Issue SimpleJWT tokens for the social-auth user and store them in the session."""
    refresh = RefreshToken.for_user(user)
    request.session["access_token"] = str(refresh.access_token)
    request.session["refresh_token"] = str(refresh)

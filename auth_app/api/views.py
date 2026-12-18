"""Views for registration, login and email check."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    LoginSerializer,
    RegistrationSerializer,
    UserShortSerializer,
    get_fullname,
)


def token_response(user, status_code):
    """Build the auth response the frontend expects."""
    token, _ = Token.objects.get_or_create(user=user)
    data = {
        "token": token.key,
        "fullname": get_fullname(user),
        "email": user.email,
        "user_id": user.id,
    }
    return Response(data, status=status_code)


class RegistrationView(APIView):
    """POST /api/registration/ – create an account and return a token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Handle the POST request and return token and user data."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return token_response(user, status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /api/login/ – log in with email and password."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Handle the POST request and return token and user data."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return token_response(
            serializer.validated_data["user"], status.HTTP_200_OK
        )


class EmailCheckView(APIView):
    """GET /api/email-check/?email=... – find a user by email."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return id, email and full name for the given email."""
        email = request.query_params.get("email", "").strip()
        if not email:
            return Response(
                {"detail": "Query parameter 'email' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            return Response(
                {"detail": "Email not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(UserShortSerializer(user).data)

"""Serializers for registration, login and user data."""

from django.contrib.auth.models import User
from rest_framework import serializers


def get_fullname(user):
    """Return the full name of a user, falling back to the username."""
    return f"{user.first_name} {user.last_name}".strip() or user.username


class UserShortSerializer(serializers.ModelSerializer):
    """Compact user representation used in boards, tasks and email check."""

    fullname = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "fullname"]

    def get_fullname(self, obj):
        """Return the user's full name."""
        return get_fullname(obj)


class RegistrationSerializer(serializers.Serializer):
    """Validate registration data and create a new user."""

    fullname = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    repeated_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        """Reject emails that are already registered."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email is already registered."
            )
        return value.lower()

    def validate(self, data):
        """Check that both passwords match."""
        if data["password"] != data["repeated_password"]:
            raise serializers.ValidationError(
                {"repeated_password": "Passwords do not match."}
            )
        return data

    def create(self, validated_data):
        """Create the user; the email is also the username."""
        first, _, last = validated_data["fullname"].strip().partition(" ")
        return User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=first,
            last_name=last,
        )


class LoginSerializer(serializers.Serializer):
    """Validate login credentials (email and password)."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        """Check email and password and attach the user."""
        user = User.objects.filter(email__iexact=data["email"]).first()
        if user is None or not user.check_password(data["password"]):
            raise serializers.ValidationError("Invalid email or password.")
        data["user"] = user
        return data

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Customer


class CustomerSerializer(serializers.ModelSerializer):

    class Meta:
        model = Customer

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "password",
        ]

        read_only_fields = ["id"]
        extra_kwargs = {
            "password": {"write_only": True},
        }

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")

        customer = Customer.objects.create_user(
            password=password,
            **validated_data
        )

        return customer


class CustomerProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = Customer
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
        ]
        read_only_fields = ["id", "email"]


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value):
        try:
            self.token = RefreshToken(value)
        except TokenError as exc:
            raise serializers.ValidationError("Invalid or expired refresh token.") from exc
        return value

    def save(self, **kwargs):
        try:
            self.token.blacklist()
        except TokenError as exc:
            raise serializers.ValidationError({"refresh": "Token is already blacklisted or invalid."}) from exc
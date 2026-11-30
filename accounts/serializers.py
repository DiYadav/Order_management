from rest_framework import serializers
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

    def create(self, validated_data):
        password = validated_data.pop("password")

        customer = Customer.objects.create_user(
            password=password,
            **validated_data
        )

        return customer
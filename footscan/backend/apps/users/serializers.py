from rest_framework import serializers
from .models import Profile, Address, ConsentRecord


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model  = Profile
        fields = ["id", "email", "first_name", "last_name", "phone",
                  "date_of_birth", "created_at", "updated_at"]
        read_only_fields = ["id", "email", "created_at", "updated_at"]


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Address
        fields = ["id", "label", "line1", "line2", "city", "state",
                  "postcode", "country", "is_default", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_country(self, value):
        if len(value) != 2:
            raise serializers.ValidationError("Country must be ISO 3166-1 alpha-2 (e.g. 'US', 'GB').")
        return value.upper()


class ConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ConsentRecord
        fields = ["id", "consent_type", "is_granted", "granted_at", "revoked_at", "version"]
        read_only_fields = fields


class ConsentGrantSerializer(serializers.Serializer):
    consent_types = serializers.MultipleChoiceField(
        choices=ConsentRecord.ConsentType.choices
    )


class ConsentRevokeSerializer(serializers.Serializer):
    consent_type = serializers.ChoiceField(choices=ConsentRecord.ConsentType.choices)
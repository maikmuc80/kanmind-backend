from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers


def get_fullname(user):
    """Join first and last name back into one display name."""
    return f'{user.first_name} {user.last_name}'.strip()


class UserSerializer(serializers.ModelSerializer):
    """Short user representation: id, email and full name."""

    fullname = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'fullname']

    def get_fullname(self, obj):
        """Full name of the user, e.g. 'Max Mustermann'."""
        return get_fullname(obj)


class EmailQuerySerializer(serializers.Serializer):
    """Validates the ?email= query parameter of the email check."""

    email = serializers.EmailField()


class RegistrationSerializer(serializers.ModelSerializer):
    """Validates sign-up data and creates a user with email as username."""

    fullname = serializers.CharField(write_only=True)
    repeated_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['fullname', 'email', 'password', 'repeated_password']
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'required': True, 'allow_blank': False},
        }

    def validate_email(self, value):
        """Reject emails that already belong to an account."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                'This email is already registered.'
            )
        return value.lower()

    def validate(self, attrs):
        """Both password fields must match."""
        if attrs['password'] != attrs['repeated_password']:
            raise serializers.ValidationError(
                {'repeated_password': 'Passwords do not match.'}
            )
        return attrs

    def create(self, validated_data):
        """Split fullname into first/last name and store a hashed password."""
        first, _, last = validated_data['fullname'].strip().partition(' ')
        email = validated_data['email']
        return User.objects.create_user(
            username=email,
            email=email,
            password=validated_data['password'],
            first_name=first,
            last_name=last,
        )


class LoginSerializer(serializers.Serializer):
    """Checks email and password and hands the user to the view."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate with the email, which is stored as username."""
        user = authenticate(
            username=attrs['email'].lower(), password=attrs['password']
        )
        if user is None:
            raise serializers.ValidationError('Invalid email or password.')
        attrs['user'] = user
        return attrs

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Customer
from .serializers import (
    ChangePasswordSerializer,
    CustomerProfileSerializer,
    CustomerSerializer,
    LogoutSerializer,
)


class CustomerRegistrationAPIView(generics.CreateAPIView):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class CustomerLoginAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {
                    "success": False,
                    "message": "Email and password are required.",
                    "errors": {"detail": "Email and password are required."},
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        customer = Customer.objects.filter(email__iexact=email).first()

        if customer is None or not customer.check_password(password):
            return Response(
                {
                    "success": False,
                    "message": "Invalid email or password.",
                    "errors": {"detail": "Invalid email or password."},
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not customer.is_active:
            return Response(
                {
                    "success": False,
                    "message": "This account is inactive.",
                    "errors": {"detail": "This account is inactive."},
                },
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = RefreshToken.for_user(customer)

        return Response({
            "message": "Login successful.",
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "customer": {
                "id": customer.id,
                "email": customer.email,
                "first_name": customer.first_name,
                "last_name": customer.last_name
            }
        })


class CustomerProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class CustomerLogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK
        )


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )

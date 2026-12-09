from django.urls import path
from .views import (
    CustomerLoginAPIView,
    CustomerLogoutAPIView,
    CustomerProfileAPIView,
    CustomerRegistrationAPIView,
)

urlpatterns = [
    path("register/", CustomerRegistrationAPIView.as_view(), name="customer-register"),
    path("login/", CustomerLoginAPIView.as_view(), name="customer-login"),
    path("logout/", CustomerLogoutAPIView.as_view(), name="customer-logout"),
    path("me/", CustomerProfileAPIView.as_view(), name="customer-profile"),
]
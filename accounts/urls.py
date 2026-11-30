from django.urls import path
from .views import (
    CustomerRegistrationAPIView,
    CustomerLoginAPIView
)

urlpatterns = [
    path("register/", CustomerRegistrationAPIView.as_view(), name="customer-register"),
    path("login/", CustomerLoginAPIView.as_view(), name="customer-login"),
]
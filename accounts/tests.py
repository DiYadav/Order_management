from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Customer


class CustomerAccountTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.register_url = reverse("customer-register")
        self.login_url = reverse("customer-login")
        self.logout_url = reverse("customer-logout")
        self.profile_url = reverse("customer-profile")
        self.change_password_url = reverse("customer-change-password")
        self.refresh_url = reverse("token-refresh")
        self.password = "StrongPass@123"
        self.customer = Customer.objects.create_user(
            email="existing@example.com",
            password=self.password,
            first_name="Existing",
            last_name="User",
            phone_number="9876543210",
        )

    def tearDown(self):
        cache.clear()

    def test_registration_hides_password_and_creates_user(self):
        payload = {
            "email": "newuser@example.com",
            "first_name": "New",
            "last_name": "Customer",
            "phone_number": "9123456789",
            "password": self.password,
        }
        response = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertEqual(response.data["email"], payload["email"])
        created = Customer.objects.get(email=payload["email"])
        self.assertTrue(created.check_password(self.password))

    def test_registration_rejects_weak_password(self):
        payload = {
            "email": "weak@example.com",
            "password": "123",
        }
        response = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("message", response.data)
        self.assertIn("password", response.data["errors"])

    def test_login_case_insensitive_and_inactive_guard(self):
        response = self.client.post(
            self.login_url,
            {"email": "EXISTING@EXAMPLE.COM", "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        self.customer.is_active = False
        self.customer.save(update_fields=["is_active"])
        inactive_resp = self.client.post(
            self.login_url,
            {"email": self.customer.email, "password": self.password},
            format="json",
        )
        self.assertEqual(inactive_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_profile_retrieve_and_update(self):
        unauth_resp = self.client.get(self.profile_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.customer)
        get_resp = self.client.get(self.profile_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["email"], self.customer.email)

        patch_resp = self.client.patch(
            self.profile_url,
            {"first_name": "Updated", "email": "hacked@example.com"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.first_name, "Updated")
        self.assertEqual(self.customer.email, "existing@example.com")

    def test_logout_blacklists_refresh_token(self):
        login_resp = self.client.post(
            self.login_url,
            {"email": self.customer.email, "password": self.password},
            format="json",
        )
        access = login_resp.data["access"]
        refresh = login_resp.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_resp = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        refresh_resp = self.client.post(
            self.refresh_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_change_password_and_revokes_outstanding_tokens(self):
        login_resp = self.client.post(
            self.login_url,
            {"email": self.customer.email, "password": self.password},
            format="json",
        )
        access = login_resp.data["access"]
        refresh = login_resp.data["refresh"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        # Wrong current password
        wrong_old = self.client.post(
            self.change_password_url,
            {
                "old_password": "WrongPassword@1",
                "new_password": "NewStrongPass@456",
                "confirm_password": "NewStrongPass@456",
            },
            format="json",
        )
        self.assertEqual(wrong_old.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(wrong_old.data["success"])

        # Mismatched confirmation
        mismatch = self.client.post(
            self.change_password_url,
            {
                "old_password": self.password,
                "new_password": "NewStrongPass@456",
                "confirm_password": "DifferentPass@789",
            },
            format="json",
        )
        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid change updates password and blacklists old refresh token
        success_resp = self.client.post(
            self.change_password_url,
            {
                "old_password": self.password,
                "new_password": "NewStrongPass@456",
                "confirm_password": "NewStrongPass@456",
            },
            format="json",
        )
        self.assertEqual(success_resp.status_code, status.HTTP_200_OK)

        self.client.credentials()
        self.assertEqual(
            self.client.post(
                self.refresh_url, {"refresh": refresh}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                self.login_url,
                {"email": self.customer.email, "password": "NewStrongPass@456"},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_auth_rate_limiting_returns_429(self):
        for _ in range(10):
            resp = self.client.post(
                self.login_url,
                {"email": self.customer.email, "password": "WrongPassword"},
                format="json",
            )
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

        throttled = self.client.post(
            self.login_url,
            {"email": self.customer.email, "password": "WrongPassword"},
            format="json",
        )
        self.assertEqual(throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertFalse(throttled.data["success"])

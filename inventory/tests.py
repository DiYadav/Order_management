from decimal import Decimal
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from products.models import Product
from .models import Inventory

Customer = get_user_model()


class InventoryAPITests(APITestCase):
    def setUp(self):
        self.list_url = reverse("inventory-list-create")
        self.customer = Customer.objects.create_user(
            email="customer@example.com",
            password="StrongPass@123",
        )
        self.admin = Customer.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass@123",
        )
        self.product = Product.objects.create(name="Laptop", price=Decimal("999.99"))
        self.other_product = Product.objects.create(name="Mouse", price=Decimal("29.99"))
        self.inventory = Inventory.objects.create(product=self.product, available_quantity=10)

    def test_inventory_permissions_and_updates(self):
        unauth_resp = self.client.get(self.list_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.customer)
        list_resp = self.client.get(self.list_url)
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 1)

        create_forbidden = self.client.post(
            self.list_url,
            {"product": self.other_product.id, "available_quantity": 25},
            format="json",
        )
        self.assertEqual(create_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        create_resp = self.client.post(
            self.list_url,
            {"product": self.other_product.id, "available_quantity": 25},
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

        detail_url = reverse("inventory-detail", kwargs={"pk": self.inventory.id})
        reassign_resp = self.client.patch(
            detail_url,
            {"product": self.other_product.id},
            format="json",
        )
        self.assertEqual(reassign_resp.status_code, status.HTTP_400_BAD_REQUEST)

        patch_resp = self.client.patch(
            detail_url,
            {"available_quantity": 40},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.available_quantity, 40)

        filtered = self.client.get(
            self.list_url,
            {"product_id": self.product.id, "in_stock": "true"},
        )
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filtered.data), 1)
        self.assertEqual(filtered.data[0]["product"], self.product.id)

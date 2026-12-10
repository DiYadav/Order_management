from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Inventory
from .serializers import InventorySerializer


class InventoryListCreateAPIView(APIView):
    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    def get(self, request):
        inventory = Inventory.objects.select_related("product").all().order_by("id")

        product_id = request.query_params.get("product_id")
        if product_id:
            if not product_id.isdigit():
                raise ValidationError({"product_id": "Product ID must be a number."})
            inventory = inventory.filter(product_id=int(product_id))

        in_stock = request.query_params.get("in_stock")
        if in_stock is not None:
            normalized = in_stock.strip().lower()
            if normalized in ("true", "1"):
                inventory = inventory.filter(available_quantity__gt=0)
            elif normalized in ("false", "0"):
                inventory = inventory.filter(available_quantity=0)
            else:
                raise ValidationError({"in_stock": "Must be 'true' or 'false'."})

        serializer = InventorySerializer(inventory, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = InventorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class InventoryDetailAPIView(APIView):
    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    def get_object(self, pk):
        return get_object_or_404(Inventory, pk=pk)

    def get(self, request, pk):
        inventory = self.get_object(pk)
        serializer = InventorySerializer(inventory)
        return Response(serializer.data)

    def patch(self, request, pk):
        inventory = self.get_object(pk)
        serializer = InventorySerializer(inventory, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

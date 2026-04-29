from django.urls import path

from inventory.views import InventoryView


urlpatterns = [
    path("inventory/<int:user_id>/", InventoryView.as_view(), name="user-inventory"),
]

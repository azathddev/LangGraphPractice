from rest_framework.response import Response
from rest_framework.views import APIView

from inventory.services import DjangoInventoryService


class InventoryView(APIView):
    def get(self, request, user_id: int):
        inventory = DjangoInventoryService.get_user_inventory(user_id)
        return Response({"user_id": user_id, "inventory": inventory})

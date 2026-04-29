from inventory.models import UserInventory


class DjangoInventoryService:
    @staticmethod
    def get_user_inventory(user_id: int) -> list[str]:
        queryset = UserInventory.objects.filter(user_id=user_id).values_list("ingredient", flat=True)
        return sorted({item.lower().strip() for item in queryset})

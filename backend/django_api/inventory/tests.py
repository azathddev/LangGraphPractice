from django.test import TestCase

from inventory.models import UserInventory
from inventory.services import DjangoInventoryService


class DjangoInventoryServiceTest(TestCase):
    def test_get_user_inventory(self):
        UserInventory.objects.create(user_id=7, ingredient="Eggs")
        UserInventory.objects.create(user_id=7, ingredient="Tomato")
        UserInventory.objects.create(user_id=8, ingredient="Rice")

        inventory = DjangoInventoryService.get_user_inventory(7)
        assert inventory == ["eggs", "tomato"]

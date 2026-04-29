from django.contrib import admin

from inventory.models import UserInventory


@admin.register(UserInventory)
class UserInventoryAdmin(admin.ModelAdmin):
    list_display = ("user_id", "ingredient", "quantity", "updated_at")
    list_filter = ("user_id",)
    search_fields = ("ingredient",)

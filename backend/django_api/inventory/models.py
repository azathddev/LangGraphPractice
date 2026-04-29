from django.db import models


class UserInventory(models.Model):
    user_id = models.IntegerField(db_index=True)
    ingredient = models.CharField(max_length=120)
    quantity = models.CharField(max_length=60, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user_id", "ingredient")

    def __str__(self) -> str:
        return f"{self.user_id}: {self.ingredient}"

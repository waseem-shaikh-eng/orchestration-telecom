import uuid

from django.db import models
from django.utils import timezone


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey("Authentication.User", on_delete=models.SET_NULL, null=True)

    class Meta:
        abstract = True


class BlockNumber(BaseModel):
    msisdn = models.CharField(max_length=13)

    def __str__(self):
        return self.msisdn

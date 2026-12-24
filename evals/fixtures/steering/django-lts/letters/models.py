from django.db import models


class Letter(models.Model):
    title = models.CharField(max_length=200)
    written = models.DateField()
    scan = models.FileField(upload_to="letters/")

    class Meta:
        ordering = ["written"]

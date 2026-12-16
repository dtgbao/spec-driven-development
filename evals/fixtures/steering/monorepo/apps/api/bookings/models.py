from django.db import models


class Slot(models.Model):
    """Times are in UTC. The page shows them in the clinic time zone."""

    starts = models.DateTimeField()
    taken = models.BooleanField(default=False)

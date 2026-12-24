from django.http import JsonResponse

from .models import Slot


def slots(request):
    free = Slot.objects.filter(taken=False).order_by("starts")
    return JsonResponse({"slots": [s.starts.isoformat() for s in free]})

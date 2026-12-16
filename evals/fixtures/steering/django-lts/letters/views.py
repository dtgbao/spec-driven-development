from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .models import Letter


def letter(request, pk):
    obj = get_object_or_404(Letter, pk=pk)
    return JsonResponse({"title": obj.title, "written": obj.written.isoformat()})

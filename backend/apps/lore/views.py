from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import LoreEntry


@require_GET
def lore_list(_request):
    entries = LoreEntry.objects.filter(is_published=True, is_restricted=False).values(
        "slug", "title", "category", "summary", "content"
    )
    records = [
        {
            "id": entry["slug"],
            "title": entry["title"],
            "category": entry["category"],
            "summary": entry["summary"],
            "content": entry["content"],
            "visibility": "public",
        }
        for entry in entries
    ]
    response = JsonResponse(records, safe=False)
    response["Cache-Control"] = "no-store"
    return response

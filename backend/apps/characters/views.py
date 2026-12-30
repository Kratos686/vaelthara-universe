from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import Character


@require_GET
def character_list(_request):
    records = []
    for character in Character.objects.filter(is_published=True):
        records.append(
            {
                "id": character.slug,
                "name": character.name,
                "title": character.title,
                "category": character.category,
                "classification": character.classification or character.category,
                "proposed": character.proposed,
                "portrait": character.portrait.url if character.portrait else None,
                "species": character.species or None,
                "origin": character.origin or None,
                "faction": character.faction or None,
                "abilities": character.abilities,
                "personality": character.personality or None,
                "background_story": character.background_story or None,
                "relationships": character.relationships,
                "historical_appearances": character.historical_appearances,
                "current_status": character.current_status or None,
            }
        )
    response = JsonResponse(records, safe=False)
    response["Cache-Control"] = "no-store"
    return response

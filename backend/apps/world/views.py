from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import Location


@require_GET
def location_list(_request):
    records = [
        {
            "id": location.slug,
            "name": location.name,
            "description": location.description,
            "map_position": {"x": location.map_x, "y": location.map_y},
            "territory_description": location.territory_description or None,
            "important_locations": location.important_locations,
            "historical_events": location.historical_events,
            "faction_territories": location.faction_territories,
            "proposed": location.proposed,
        }
        for location in Location.objects.filter(is_published=True)
    ]
    response = JsonResponse(records, safe=False)
    response["Cache-Control"] = "no-store"
    return response

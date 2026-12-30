from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def trailer(request):
    from apps.publications.models import TrailerAsset

    asset = TrailerAsset.objects.filter(is_active=True, is_published=True).first()
    if asset is None:
        response = JsonResponse({"detail": "No replacement trailer has been published."}, status=404)
    else:
        response = JsonResponse(
            {
                "title": asset.title,
                "video_url": request.build_absolute_uri(asset.video_file.url),
            }
        )
    response["Cache-Control"] = "no-store"
    return response

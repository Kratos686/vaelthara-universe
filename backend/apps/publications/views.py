from django.http import JsonResponse
from django.db.models import Prefetch
from django.views.decorators.http import require_GET

from .models import PreviewPage, Publication


@require_GET
def publication_list(request):
    records = []
    public_pages = PreviewPage.objects.filter(is_published=True)
    for publication in Publication.objects.filter(is_published=True).prefetch_related(
        Prefetch("preview_pages", queryset=public_pages)
    ):
        planned_price = publication.planned_price_inr
        preview_pages = [
            {
                "src": request.build_absolute_uri(page.image.url),
                "alt": page.alt_text,
            }
            for page in publication.preview_pages.all()
        ]
        records.append(
            {
                "id": publication.slug,
                "title": publication.title,
                "description": publication.description,
                "edition": publication.edition,
                "edition_number": publication.edition_number,
                "publication_status": publication.publication_status,
                "release_date": publication.release_date.isoformat() if publication.release_date else None,
                "planned_price_inr": (
                    int(planned_price)
                    if planned_price == planned_price.to_integral_value()
                    else float(planned_price)
                ),
                "cover": (
                    request.build_absolute_uri(publication.cover.url)
                    if publication.cover
                    else "../assets/images/title-impact-preview.jpg"
                ),
                "preview_pages": preview_pages,
                "purchase_available": False,
            }
        )
    response = JsonResponse(records, safe=False)
    response["Cache-Control"] = "no-store"
    return response

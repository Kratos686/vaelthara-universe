from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers


class PublicApiCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") and request.method == "OPTIONS":
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)

        origin = request.headers.get("Origin")
        auth_origin_allowed = origin in settings.AUTH_CORS_ALLOWED_ORIGINS
        content_origin_allowed = origin in settings.CONTENT_CORS_ALLOWED_ORIGINS
        if request.path.startswith("/api/") and (auth_origin_allowed or content_origin_allowed):
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Methods"] = (
                "GET, POST, OPTIONS" if auth_origin_allowed else "GET, OPTIONS"
            )
            response["Access-Control-Allow-Headers"] = (
                "Accept, Content-Type, X-CSRFToken" if auth_origin_allowed else "Accept, Content-Type"
            )
            response["Access-Control-Max-Age"] = "600"
            if auth_origin_allowed:
                response["Access-Control-Allow-Credentials"] = "true"
            patch_vary_headers(response, ("Origin",))
        return response

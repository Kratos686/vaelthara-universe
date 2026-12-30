import json
from functools import wraps
from typing import Any

from django.http import JsonResponse


def parse_json_body(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return body if isinstance(body, dict) else None


def json_response(data: Any, status: int = 200) -> JsonResponse:
    response = JsonResponse(data, status=status, safe=isinstance(data, dict))
    response["Cache-Control"] = "no-store"
    return response


def authenticated_json_view(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return json_response({"detail": "Sign in to continue."}, status=401)
        return view(request, *args, **kwargs)

    return wrapped

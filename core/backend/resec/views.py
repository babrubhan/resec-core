import os
import mimetypes
from pathlib import Path

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.conf import settings


@login_required
def serve_protected_media(request, path):
    """
    Serve media files through NGINX X-Accel-Redirect.
    Prevents direct access and provides auth-based protection.
    """
    base_dir = Path(settings.MEDIA_ROOT).resolve()
    requested = (base_dir / path).resolve()

    # Prevent directory traversal attempts
    if not str(requested).startswith(str(base_dir)):
        raise Http404("Invalid path")

    # Block directory access
    if requested.is_dir():
        raise Http404("File not found")

    if not requested.exists():
        raise Http404("File not found")

    content_type, _ = mimetypes.guess_type(requested)
    content_type = content_type or "application/octet-stream"

    response = HttpResponse()
    response["Content-Type"] = content_type
    response["X-Accel-Redirect"] = f"/protected_media/{path}"

    return response

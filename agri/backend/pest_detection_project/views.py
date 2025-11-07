from django.http import HttpResponse, Http404
import os


def index(request):
    """Serve the frontend index.html from the project root if present.

    This is a lightweight dev-only handler so the Django server can preview the
    React/Vite `index.html` without a separate static server.
    """
    # The frontend `index.html` lives at the workspace root (one level above `backend`)
    index_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'index.html'))
    if not os.path.exists(index_path):
        raise Http404('Frontend index.html not found')
    with open(index_path, 'r', encoding='utf-8') as fh:
        return HttpResponse(fh.read(), content_type='text/html')

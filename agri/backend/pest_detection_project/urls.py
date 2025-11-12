
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views as project_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('classifier_app.urls')), # Include app URLs under 'api/'
    # Combined model info for both pest and yield models
    path('api/model_info/', project_views.CombinedModelInfoView.as_view(), name='combined_model_info'),
    path('api/yield/', include('yield_predictor.urls')),
    # Serve frontend index.html at root for a quick preview during local dev
    path('', project_views.index),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

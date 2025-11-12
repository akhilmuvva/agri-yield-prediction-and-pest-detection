from django.urls import path
from django.urls import path
from django.views.generic.base import RedirectView
from .views import YieldPredictView, UploadModelView, PresetListView, SetDefaultPresetView, PresetDetailView

urlpatterns = [
    path('', YieldPredictView.as_view(), name='yield_predict'),
    path('upload_model/', UploadModelView.as_view(), name='yield_upload_model'),
    # Redirect per-app model_info to the combined endpoint
    path('model_info/', RedirectView.as_view(url='/api/model_info/', permanent=False), name='yield_model_info_redirect'),
    path('presets/', PresetListView.as_view(), name='yield_presets'),
    path('presets/set_default/', SetDefaultPresetView.as_view(), name='yield_presets_set_default'),
    path('presets/<int:pk>/', PresetDetailView.as_view(), name='yield_presets_detail'),
]

from django.urls import path
from .views import YieldPredictView, UploadModelView, ModelInfoView, PresetListView, SetDefaultPresetView, PresetDetailView

urlpatterns = [
    path('', YieldPredictView.as_view(), name='yield_predict'),
    path('upload_model/', UploadModelView.as_view(), name='yield_upload_model'),
    path('model_info/', ModelInfoView.as_view(), name='yield_model_info'),
    path('presets/', PresetListView.as_view(), name='yield_presets'),
    path('presets/set_default/', SetDefaultPresetView.as_view(), name='yield_presets_set_default'),
    path('presets/<int:pk>/', PresetDetailView.as_view(), name='yield_presets_detail'),
]

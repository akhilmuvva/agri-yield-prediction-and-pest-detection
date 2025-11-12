from django.urls import path
from django.views.generic.base import RedirectView
from .views import PredictImageView, StatusView, UploadModelView

# Per-app model_info now redirects to the combined discovery endpoint so clients
# have a single canonical place to query available inference capabilities.
urlpatterns = [
    path('predict/', PredictImageView.as_view(), name='predict_image'),
    path('detect/', PredictImageView.as_view(), name='detect_image'),
    path('status/', StatusView.as_view(), name='model_status'),
    path('model_info/', RedirectView.as_view(url='/api/model_info/', permanent=False), name='model_info_redirect'),
    # allow uploading a classifier model at the app-level (mirrors yield upload)
    path('upload_model/', UploadModelView.as_view(), name='classifier_upload_model'),
]
 
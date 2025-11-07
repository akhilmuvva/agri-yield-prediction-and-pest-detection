from django.urls import path
from .views import PredictImageView, StatusView

urlpatterns = [
    path('predict/', PredictImageView.as_view(), name='predict_image'),
    path('detect/', PredictImageView.as_view(), name='detect_image'),
    path('status/', StatusView.as_view(), name='model_status'),
]
 
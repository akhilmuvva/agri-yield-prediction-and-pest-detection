from django.urls import path
from .views import YieldPredictView, UploadModelView, ModelInfoView

urlpatterns = [
    path('', YieldPredictView.as_view(), name='yield_predict'),
    path('upload_model/', UploadModelView.as_view(), name='yield_upload_model'),
    path('model_info/', ModelInfoView.as_view(), name='yield_model_info'),
]

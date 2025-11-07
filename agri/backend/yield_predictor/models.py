from django.db import models
import json


class YieldPredictionResult(models.Model):
    # store the raw input as JSON for traceability
    input_data = models.JSONField(blank=True, null=True)
    predicted_yield = models.FloatField(blank=True, null=True)
    confidence = models.FloatField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"YieldPrediction(id={self.id}, predicted={self.predicted_yield})"


class ModelMetadata(models.Model):
    """Stores metadata about uploaded yield models (feature names/order)."""
    filename = models.CharField(max_length=255)
    expected_features = models.IntegerField(blank=True, null=True)
    # feature_names: ordered list of feature names (first two could be fertilizer,rainfall)
    feature_names = models.JSONField(blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ModelMetadata(id={self.id}, file={self.filename}, expected={self.expected_features})"

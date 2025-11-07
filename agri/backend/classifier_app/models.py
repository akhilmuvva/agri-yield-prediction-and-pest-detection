from django.db import models


class PredictionResult(models.Model):
    """
    Model to store uploaded images and their prediction results.
    Uses standard Django fields so SQLite works for local development.
    """
    image = models.ImageField(upload_to='uploaded_images/')
    predicted_diseases = models.JSONField()  # list of predicted labels
    prediction_scores = models.JSONField()   # list of scores
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'prediction_results'

    def __str__(self):
        return f"Prediction for {self.image.name} at {self.timestamp}"

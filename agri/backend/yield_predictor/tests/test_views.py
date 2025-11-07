from rest_framework.test import APITestCase
from django.urls import reverse
from yield_predictor import views as yv
from yield_predictor.models import YieldPredictionResult


class YieldEndpointTests(APITestCase):
    def setUp(self):
        self.url = '/api/yield/'

    def test_heuristic_when_no_model(self):
        """If no model is loaded, the endpoint should return a heuristic prediction."""
        # ensure no model is present
        orig = yv.yield_model
        yv.yield_model = None
        try:
            resp = self.client.post(self.url, {'crop': 'Wheat', 'fertilizer_quantity': 50, 'rainfall': 200}, format='json')
            self.assertEqual(resp.status_code, 200)
            data = resp.json() if hasattr(resp, 'json') else resp.data
            self.assertFalse(data.get('model_loaded'))
            self.assertFalse(data.get('model_used'))
            self.assertIn('predicted_yield', data)
            # DB record must exist
            self.assertTrue(YieldPredictionResult.objects.filter(id=data['id']).exists())
        finally:
            yv.yield_model = orig

    def test_model_exception_fallback(self):
        """If a model is present but raises during predict, endpoint should fall back and still return 200."""
        class BadModel:
            def predict(self, x):
                raise ValueError('simulated bad shape')

        orig = yv.yield_model
        yv.yield_model = BadModel()
        try:
            resp = self.client.post(self.url, {'crop': 'Maize', 'fertilizer_quantity': 80, 'rainfall': 500}, format='json')
            self.assertEqual(resp.status_code, 200)
            data = resp.json() if hasattr(resp, 'json') else resp.data
            # Model object present but prediction failed
            self.assertTrue(data.get('model_loaded'))
            self.assertFalse(data.get('model_used'))
            self.assertIn('model_error', data)
            self.assertIn('simulated bad shape', data['model_error'])
            self.assertIn('predicted_yield', data)
            self.assertTrue(YieldPredictionResult.objects.filter(id=data['id']).exists())
        finally:
            yv.yield_model = orig

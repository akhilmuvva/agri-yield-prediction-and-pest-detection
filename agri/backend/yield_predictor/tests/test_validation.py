from rest_framework.test import APITestCase
from yield_predictor import views as yv
from yield_predictor.models import YieldPredictionResult


class YieldValidationTests(APITestCase):
    def setUp(self):
        self.url = '/api/yield/'

    def test_missing_fields_returns_400(self):
        resp = self.client.post(self.url, {'crop': 'Wheat', 'rainfall': 100}, format='json')
        self.assertEqual(resp.status_code, 400)
        data = resp.json() if hasattr(resp, 'json') else resp.data
        # fertilizer_quantity is required
        self.assertIn('errors', data)
        self.assertIn('fertilizer_quantity', data['errors'])

    def test_model_shape_mismatch_detected_and_fallback(self):
        class ShapeModel:
            # Simulate a Keras model that expects 58 features
            input_shape = (None, 58)

            def predict(self, x):
                # If called, that's a bug for this test
                raise RuntimeError('predict should not be called when shapes mismatch')

        orig = yv.yield_model
        yv.yield_model = ShapeModel()
        try:
            resp = self.client.post(self.url, {'crop': 'Maize', 'fertilizer_quantity': 80, 'rainfall': 500}, format='json')
            self.assertEqual(resp.status_code, 200)
            data = resp.json() if hasattr(resp, 'json') else resp.data
            self.assertTrue(data.get('model_loaded'))
            self.assertFalse(data.get('model_used'))
            self.assertIn('model_error', data)
            self.assertIn('expects', data['model_error'])
            # DB record created
            self.assertTrue(YieldPredictionResult.objects.filter(id=data['id']).exists())
        finally:
            yv.yield_model = orig

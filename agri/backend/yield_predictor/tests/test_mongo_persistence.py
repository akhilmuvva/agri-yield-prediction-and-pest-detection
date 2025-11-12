import os
import tempfile
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient
from django.urls import reverse

TORCH_AVAILABLE = True
try:
    import torch
    import torch.nn as nn
except Exception:
    TORCH_AVAILABLE = False


class MongoPersistenceTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('yield_upload_model')

    def _post_file(self, path):
        with open(path, 'rb') as fh:
            return self.client.post(self.url, {'model': fh}, format='multipart')

    def test_save_model_metadata_called_and_response_uses_mongo(self):
        if not TORCH_AVAILABLE:
            self.skipTest('PyTorch not available')

        # prepare a tiny scripted model
        class Toy(nn.Module):
            def __init__(self):
                super().__init__()
                self.fc = nn.Linear(2, 1)
            def forward(self, x):
                return self.fc(x)

        m = Toy()
        example = torch.randn(1, 2)
        scripted = torch.jit.trace(m, example)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.pt')

        try:
            scripted.save(tmp.name)

            captured = {}

            def fake_save_model_metadata(filename, expected_features=None, feature_names=None, runtime=None):
                # simulate a Mongo document being returned
                captured['called'] = True
                captured['args'] = dict(filename=filename, expected_features=expected_features, feature_names=feature_names, runtime=runtime)
                return {
                    'filename': filename,
                    'model_filename': filename,
                    'expected_features': expected_features,
                    'feature_names': feature_names,
                    'runtime': runtime,
                    'model_uploaded_at': '2025-11-12T00:00:00Z'
                }

            # Patch the views to make the app think Mongo is available and use our fake saver
            with patch('yield_predictor.views.MONGO_AVAILABLE', True), patch('yield_predictor.views.save_model_metadata', fake_save_model_metadata):
                resp = self._post_file(tmp.name)

            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            # our fake should have been called and its values surfaced in the response
            self.assertTrue(captured.get('called', False), 'save_model_metadata was not called')
            self.assertEqual(data.get('model_filename'), os.path.basename(tmp.name))
            # runtime should match what the server returned and what we received in captured args
            self.assertEqual(data.get('runtime'), captured['args']['runtime'])

        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

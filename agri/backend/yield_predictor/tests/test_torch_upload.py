import os
import tempfile
import json
import unittest

from django.urls import reverse
from rest_framework.test import APITestCase, APIClient


class TorchUploadTest(APITestCase):
    """Integration test: ensure backend accepts a TorchScript upload and reports runtime 'torch'."""

    @unittest.skipUnless(os.environ.get('RUN_TORCH_TESTS', '1') == '1', 'Torch tests disabled')
    def test_upload_torchscript_model_reports_torch_runtime(self):
        try:
            import torch
            import torch.nn as nn
        except Exception as e:
            self.skipTest(f'Torch not available: {e}')

        # create a tiny model and a TorchScript traced artifact
        class ToyModel(nn.Module):
            def __init__(self):
                super(ToyModel, self).__init__()
                self.net = nn.Sequential(nn.Linear(2, 8), nn.ReLU(), nn.Linear(8, 1))

            def forward(self, x):
                return self.net(x)

        model = ToyModel()
        model.eval()

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.pt')
        tmp.close()
        try:
            example = torch.randn(1, 2)
            traced = torch.jit.trace(model, example)
            torch.jit.save(traced, tmp.name)

            client = APIClient()
            with open(tmp.name, 'rb') as fh:
                resp = client.post('/api/yield/upload_model/', {'model': fh}, format='multipart')

            # ensure we got a successful upload and runtime was detected as torch
            self.assertIn(resp.status_code, (200, 201))
            data = resp.json() if hasattr(resp, 'json') else resp.data
            self.assertTrue(data.get('ok', False))
            self.assertTrue(data.get('model_loaded') in (True, 1))
            self.assertEqual(data.get('runtime'), 'torch')
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

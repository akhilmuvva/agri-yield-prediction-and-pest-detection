import os
import tempfile

from django.test import TestCase
from rest_framework.test import APIClient
from django.urls import reverse

from ..models import ModelMetadata
from ..mongo import MONGO_AVAILABLE, get_latest_model_metadata

TORCH_AVAILABLE = True
try:
    import torch
    import torch.nn as nn
except Exception:
    TORCH_AVAILABLE = False


class ModelMetadataPersistenceTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('yield_upload_model')

    def _post_file(self, path):
        with open(path, 'rb') as fh:
            return self.client.post(self.url, {'model': fh}, format='multipart')

    def test_runtime_field_persisted(self):
        """Upload a TorchScript model and verify runtime is persisted in metadata."""
        if not TORCH_AVAILABLE:
            self.skipTest('PyTorch not available')

        # create tiny scripted model
        class Toy(nn.Module):
            def __init__(self):
                super().__init__()
                self.fc = nn.Linear(2, 1)
            def forward(self, x):
                return self.fc(x)

        m = Toy()
        example = torch.randn(1, 2)
        scripted = torch.jit.trace(m, example)
        tf = tempfile.NamedTemporaryFile(delete=False, suffix='.pt')
        try:
            scripted.save(tf.name)
            resp = self._post_file(tf.name)
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            # server should report runtime when model loaded
            if data.get('model_loaded'):
                self.assertEqual(data.get('runtime'), 'torch')

            # Now verify persistence layer: prefer Mongo when available
            if MONGO_AVAILABLE:
                doc = get_latest_model_metadata()
                self.assertIsNotNone(doc, 'Expected metadata in MongoDB')
                # runtime may be stored under 'runtime' key
                self.assertEqual(doc.get('runtime'), data.get('runtime'))
            else:
                md = ModelMetadata.objects.order_by('-uploaded_at').first()
                self.assertIsNotNone(md, 'Expected ModelMetadata record in Django DB')
                # runtime field should match reported runtime (may be None)
                self.assertEqual(md.runtime, data.get('runtime'))
        finally:
            try:
                os.unlink(tf.name)
            except Exception:
                pass

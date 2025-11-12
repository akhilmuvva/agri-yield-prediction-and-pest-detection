import os
import io
import tempfile
import json
import unittest

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

# We'll programmatically create small model artifacts for each runtime.
# Torch and ONNX via PyTorch. Keras via TensorFlow (if available).

TF_AVAILABLE = True
try:
    import tensorflow as tf
    from tensorflow.keras import Sequential
    from tensorflow.keras.layers import Dense
except Exception:
    TF_AVAILABLE = False

ORT_AVAILABLE = True
try:
    import onnxruntime as ort
except Exception:
    ORT_AVAILABLE = False

TORCH_AVAILABLE = True
try:
    import torch
    import torch.nn as nn
except Exception:
    TORCH_AVAILABLE = False


class ModelUploadVariantsTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('yield_upload_model')

    def _post_file(self, path):
        with open(path, 'rb') as fh:
            resp = self.client.post(self.url, {'model': fh}, format='multipart')
        return resp

    def test_torchscript_upload(self):
        if not TORCH_AVAILABLE:
            self.skipTest('PyTorch not available')
        # create a tiny Torch model and script it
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
            self.assertTrue(data.get('ok'))
            # If server had torch available it should load and report runtime
            if data.get('model_loaded'):
                self.assertEqual(data.get('runtime'), 'torch')
        finally:
            try:
                os.unlink(tf.name)
            except Exception:
                pass

    def test_onnx_upload(self):
        if not TORCH_AVAILABLE:
            self.skipTest('PyTorch not available to export ONNX')
        # create tiny torch model and export to ONNX
        class Toy(nn.Module):
            def __init__(self):
                super().__init__()
                self.fc = nn.Linear(2, 1)
            def forward(self, x):
                return self.fc(x)

        m = Toy()
        example = torch.randn(1, 2)
        onnx_path = tempfile.NamedTemporaryFile(delete=False, suffix='.onnx')
        try:
            try:
                # Request a modern opset to match recent PyTorch exporter behavior
                torch.onnx.export(m, example, onnx_path.name, input_names=['input'], output_names=['output'], opset_version=18)
            except ModuleNotFoundError:
                self.skipTest('onnxscript or ONNX exporter dependencies not available')
            except Exception as e:
                # If export fails for other reasons, skip the ONNX export test to keep CI stable
                self.skipTest(f'Skipping ONNX export: {e}')

            resp = self._post_file(onnx_path.name)
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data.get('ok'))
            # If server supports ONNX runtime it should report 'onnx'
            if data.get('model_loaded'):
                if ORT_AVAILABLE:
                    # when onnxruntime is available on the server we expect the loader
                    # to expose the onnx runtime string
                    self.assertEqual(data.get('runtime'), 'onnx')
                else:
                    # otherwise loading may succeed but runtime may be None
                    self.assertIn(data.get('runtime'), [None, 'onnx'])
        finally:
            try:
                os.unlink(onnx_path.name)
            except Exception:
                pass

    def test_keras_upload(self):
        if not TF_AVAILABLE:
            self.skipTest('TensorFlow/Keras not available')
        model = Sequential([Dense(8, activation='relu', input_shape=(2,)), Dense(1)])
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.h5')
        try:
            model.save(tmp.name)
            resp = self._post_file(tmp.name)
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data.get('ok'))
            if data.get('model_loaded'):
                self.assertEqual(data.get('runtime'), 'keras')
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

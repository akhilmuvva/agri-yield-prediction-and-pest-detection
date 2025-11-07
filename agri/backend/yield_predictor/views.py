from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import YieldPredictionSerializer, YieldRequestSerializer
from .models import YieldPredictionResult, ModelMetadata
from rest_framework.permissions import IsAdminUser
from rest_framework.parsers import MultiPartParser, FormParser

import os
import logging
import numpy as np

# Optional TensorFlow import for real model inference
TF_AVAILABLE = True
try:
    import tensorflow as tf
    from tensorflow.keras.models import load_model
except Exception as e:
    TF_AVAILABLE = False
    tf = None
    load_model = None
    logging.getLogger(__name__).warning(f"TensorFlow not available for yield predictor: {e}")

logger = logging.getLogger(__name__)

# Model path configurable via environment variable
YIELD_MODEL_PATH = os.environ.get('YIELD_MODEL_PATH', os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'model_yield.h5'))

yield_model = None
if TF_AVAILABLE:
    try:
        if os.path.exists(YIELD_MODEL_PATH):
            yield_model = load_model(YIELD_MODEL_PATH)
            logger.info(f"Yield model loaded from {YIELD_MODEL_PATH}")
        else:
            logger.warning(f"Yield model not found at {YIELD_MODEL_PATH}")
    except Exception as e:
        yield_model = None
        logger.error(f"Error loading yield model: {e}", exc_info=True)


def simple_predict_from_inputs(data):
    # Very small heuristic: use fertilizer and rainfall as predictors
    try:
        f = float(data.get('fertilizer_quantity') or 0)
        r = float(data.get('rainfall') or 0)
    except Exception:
        f = 0.0; r = 0.0
    base = {'Wheat': 3.2, 'Rice': 4.0, 'Maize': 5.5, 'Cotton': 2.1, 'Sugarcane': 7.0}.get(data.get('crop'), 3.0)
    mult = max(0.6, min(1.4, 0.8 + (f / 200.0) + (r / 2000.0)))
    predicted = round(base * mult, 2)
    confidence = min(99.0, max(10.0, 60.0 + min(30.0, f / 5.0 + r / 50.0)))
    return predicted, confidence


class YieldPredictView(APIView):
    def post(self, request, *args, **kwargs):
        # Accept form-data or JSON and validate inputs
        raw = request.data.dict() if hasattr(request.data, 'dict') else dict(request.data or {})
        req_ser = YieldRequestSerializer(data=raw)
        if not req_ser.is_valid():
            return Response({'errors': req_ser.errors}, status=status.HTTP_400_BAD_REQUEST)

        input_data = req_ser.validated_data

        # Try model-based prediction if model available
        predicted = None
        confidence = None
        model_used = False
        model_error = None
        # Build feature vector from known fields (this code assumes model expects [fertilizer, rainfall])
        f = float(input_data.get('fertilizer_quantity') or 0)
        r = float(input_data.get('rainfall') or 0)
        features = [f, r]

        if yield_model is not None:
            # Try to inspect expected input shape to avoid predict-time shape errors
            expected_features = None
            try:
                shape = getattr(yield_model, 'input_shape', None)
                if shape is not None:
                    # Common Keras shapes: (None, N) or (N,)
                    if isinstance(shape, (list, tuple)):
                        # If list of shapes (multiple inputs), skip strict shape check
                        if isinstance(shape[0], (list, tuple)):
                            expected_features = None
                        else:
                            if len(shape) >= 2:
                                expected_features = int(shape[1])
                            elif len(shape) == 1:
                                expected_features = int(shape[0])
                else:
                    # Some models expose inputs with shapes
                    if hasattr(yield_model, 'inputs') and yield_model.inputs:
                        try:
                            ish = yield_model.inputs[0].shape
                            if ish is not None and len(ish) >= 2:
                                expected_features = int(ish[1])
                        except Exception:
                            expected_features = None
            except Exception:
                expected_features = None

            # If extra_features provided in input_data, append them
            extra = input_data.get('extra_features') or []
            if extra and isinstance(extra, (list, tuple)):
                try:
                    extra_vals = [float(x) for x in extra]
                except Exception:
                    extra_vals = []
            else:
                extra_vals = []

            features = features + extra_vals

            if expected_features is not None and expected_features != len(features):
                model_error = (
                    f"Model expects {expected_features} features but request produced {len(features)}; "
                    "skipping model.predict and falling back to heuristic"
                )
                logger.error(model_error)
                predicted, confidence = simple_predict_from_inputs(input_data)
            else:
                try:
                    x = np.array([features])
                    preds = yield_model.predict(x)
                    predicted = float(preds[0][0]) if hasattr(preds[0], '__len__') else float(preds[0])
                    confidence = 90.0
                    model_used = True
                except Exception as e:
                    model_error = str(e)
                    logger.error(f"Yield model prediction failed, falling back to heuristic: {e}", exc_info=True)
                    predicted, confidence = simple_predict_from_inputs(input_data)
        else:
            predicted, confidence = simple_predict_from_inputs(input_data)

        # Save result
        pr = YieldPredictionResult(input_data=input_data, predicted_yield=predicted, confidence=confidence)
        pr.save()

        serializer = YieldPredictionSerializer(pr)
        # Build response payload and include model usage info when relevant
        resp = dict(serializer.data)
        resp['model_loaded'] = bool(yield_model)
        resp['model_used'] = bool(model_used)
        # include expected_features and feature_names when we could determine them (helps the UI)
        try:
            resp['expected_features'] = expected_features if 'expected_features' in locals() else None
        except Exception:
            resp['expected_features'] = None
        # attach persisted metadata if available
        try:
            meta = ModelMetadata.objects.order_by('-uploaded_at').first()
            resp['feature_names'] = meta.feature_names if meta and meta.feature_names else None
        except Exception:
            resp['feature_names'] = None
        if model_error:
            resp['model_error'] = model_error

        return Response(resp, status=status.HTTP_200_OK)


class UploadModelView(APIView):
    """Admin-only endpoint to upload a Keras model file and validate its input shape.

    Expects multipart/form-data with a file field named 'model'. On success the
    server saves the model to `YIELD_MODEL_PATH`, attempts to load it, updates
    the in-memory `yield_model` and returns `expected_features`.
    """
    permission_classes = [IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        global yield_model, YIELD_MODEL_PATH

        if 'model' not in request.FILES:
            return Response({'error': 'no file field named "model" found'}, status=status.HTTP_400_BAD_REQUEST)

        model_file = request.FILES['model']
        # Basic validation: ensure filename ends with .h5 or .keras
        fname = model_file.name
        if not fname.lower().endswith(('.h5', '.keras')):
            return Response({'error': 'unsupported file type; expected .h5 or .keras'}, status=status.HTTP_400_BAD_REQUEST)

        # Save the uploaded file to the configured path (overwrite if exists)
        save_path = YIELD_MODEL_PATH
        try:
            with open(save_path, 'wb') as fh:
                for chunk in model_file.chunks():
                    fh.write(chunk)
        except Exception as e:
            logger.error(f"Failed to save uploaded model: {e}", exc_info=True)
            return Response({'error': 'failed to save uploaded model'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Try to load the model (if TF is available)
        if not TF_AVAILABLE:
            return Response({'ok': True, 'model_loaded': False, 'message': 'TensorFlow not available on server; saved but not loaded.'}, status=status.HTTP_200_OK)

        try:
            m = load_model(save_path)
            yield_model = m
            # inspect expected features similar to prediction view
            expected_features = None
            try:
                shape = getattr(yield_model, 'input_shape', None)
                if shape is not None:
                    if isinstance(shape, (list, tuple)):
                        if isinstance(shape[0], (list, tuple)):
                            expected_features = None
                        else:
                            if len(shape) >= 2:
                                expected_features = int(shape[1])
                            elif len(shape) == 1:
                                expected_features = int(shape[0])
                else:
                    if hasattr(yield_model, 'inputs') and yield_model.inputs:
                        try:
                            ish = yield_model.inputs[0].shape
                            if ish is not None and len(ish) >= 2:
                                expected_features = int(ish[1])
                        except Exception:
                            expected_features = None
            except Exception:
                expected_features = None

            # Persist metadata if provided in the POST (feature_names JSON or comma list)
            feature_names = None
            try:
                fn_raw = request.data.get('feature_names') or request.POST.get('feature_names') if hasattr(request, 'POST') else None
                if fn_raw:
                    # accept JSON array or comma-separated string
                    if isinstance(fn_raw, str):
                        try:
                            import json as _json
                            parsed = _json.loads(fn_raw)
                            if isinstance(parsed, (list, tuple)):
                                feature_names = list(parsed)
                        except Exception:
                            # fallback to comma-split
                            feature_names = [x.strip() for x in fn_raw.split(',') if x.strip()]
                    elif isinstance(fn_raw, (list, tuple)):
                        feature_names = list(fn_raw)
            except Exception:
                feature_names = None

            try:
                md = ModelMetadata.objects.create(filename=fname, expected_features=expected_features, feature_names=feature_names)
            except Exception:
                # ignore DB failure but log
                logger.exception('Failed to save model metadata')

            return Response({'ok': True, 'model_loaded': True, 'expected_features': expected_features, 'feature_names': feature_names}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Uploaded model failed to load: {e}", exc_info=True)
            # keep previous model (do not overwrite in-memory) — but we already saved file
            return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ModelInfoView(APIView):
    """Public endpoint to return whether a yield model is loaded and its expected feature count."""

    def get(self, request, *args, **kwargs):
        info = {'model_loaded': False, 'expected_features': None}
        if yield_model is None:
            return Response(info, status=status.HTTP_200_OK)

        expected_features = None
        try:
            shape = getattr(yield_model, 'input_shape', None)
            if shape is not None:
                if isinstance(shape, (list, tuple)):
                    if isinstance(shape[0], (list, tuple)):
                        expected_features = None
                    else:
                        if len(shape) >= 2:
                            expected_features = int(shape[1])
                        elif len(shape) == 1:
                            expected_features = int(shape[0])
            else:
                if hasattr(yield_model, 'inputs') and yield_model.inputs:
                    try:
                        ish = yield_model.inputs[0].shape
                        if ish is not None and len(ish) >= 2:
                            expected_features = int(ish[1])
                    except Exception:
                        expected_features = None
        except Exception:
            expected_features = None

        # try to load persisted metadata (latest) if available to get feature names
        meta = None
        try:
            meta = ModelMetadata.objects.order_by('-uploaded_at').first()
        except Exception:
            meta = None

        info['model_loaded'] = True
        info['expected_features'] = expected_features
        info['feature_names'] = meta.feature_names if meta and meta.feature_names else None
        return Response(info, status=status.HTTP_200_OK)

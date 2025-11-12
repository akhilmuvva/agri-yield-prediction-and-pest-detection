from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import YieldPredictionSerializer, YieldRequestSerializer, CategoryPresetSerializer
from .models import YieldPredictionResult, ModelMetadata, CategoryPreset
from .mongo import MONGO_AVAILABLE, save_model_metadata, get_latest_model_metadata
# Admin permission checks removed to make model upload and preset APIs public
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

# Optional ONNX and PyTorch runtimes
ORT_AVAILABLE = True
TORCH_AVAILABLE = True
try:
    import onnxruntime as ort
except Exception:
    ORT_AVAILABLE = False

try:
    import torch
except Exception:
    TORCH_AVAILABLE = False

logger = logging.getLogger(__name__)


class ONNXModelWrapper:
    """Wrap an onnxruntime InferenceSession to provide a predict(x) API
    that returns a numpy-compatible array similar to Keras predict.
    """
    def __init__(self, session):
        self.session = session
        # pick first input name
        try:
            self.input_name = session.get_inputs()[0].name
        except Exception:
            self.input_name = None

    def predict(self, x):
        import numpy as _np
        if self.input_name is None:
            raise RuntimeError('ONNX model has no usable input name')
        # ensure float32
        arr = _np.array(x, dtype=_np.float32)
        feed = {self.input_name: arr}
        out = self.session.run(None, feed)
        # return as numpy array similar to Keras
        return _np.array(out[0]) if isinstance(out, (list, tuple)) and len(out) > 0 else _np.array(out)


class TorchModelWrapper:
    """Wrap a PyTorch model object to expose a predict(x) method.
    Note: model should be saved as a full model object (not only state_dict).
    """
    def __init__(self, model):
        self.model = model
        try:
            self.model.eval()
        except Exception:
            pass

    def predict(self, x):
        import numpy as _np
        import torch as _torch
        arr = _np.array(x)
        # convert to tensor, ensure batch dimension
        t = _torch.from_numpy(arr).float()
        # If shape is (N,) or (N,features) we want batch
        if t.dim() == 1:
            t = t.unsqueeze(0)
        with _torch.no_grad():
            out = self.model(t)
        try:
            return out.cpu().numpy()
        except Exception:
            return _np.array(out)

# define known/default presets on the server so we can recognize them by config
DEFAULT_PRESETS = {
    'relative': {
        'mode': 'ratio',
        'buckets': [
            { 'threshold': 0.75, 'label': 'Very Poor', 'color': '#c9302c' },
            { 'threshold': 0.9, 'label': 'Poor', 'color': '#d9534f' },
            { 'threshold': 1.0, 'label': 'Below average', 'color': '#f0ad4e' },
            { 'threshold': 1.1, 'label': 'Average', 'color': '#5bc0de' },
            { 'threshold': 1.25, 'label': 'Above average', 'color': '#5cb85c' },
            { 'threshold': float('inf'), 'label': 'Excellent', 'color': '#4a8a0f' }
        ]
    },
    'absolute': {
        'mode': 'absolute',
        'buckets': [
            { 'threshold': 2.0, 'label': 'Very Low', 'color': '#c9302c' },
            { 'threshold': 3.5, 'label': 'Low', 'color': '#f0ad4e' },
            { 'threshold': 5.0, 'label': 'Average', 'color': '#5bc0de' },
            { 'threshold': 7.0, 'label': 'High', 'color': '#5cb85c' },
            { 'threshold': float('inf'), 'label': 'Outstanding', 'color': '#4a8a0f' }
        ]
    },
    'crop': {
        'mode': 'crop',
        'map': {
            'Wheat': [0.75,0.9,1.0,1.1,1.25],
            'Rice': [0.75,0.9,1.0,1.1,1.25],
            'Maize': [0.75,0.9,1.0,1.1,1.25],
            'Cotton': [0.75,0.9,1.0,1.1,1.25],
            'Sugarcane': [0.75,0.9,1.0,1.1,1.25]
        },
        'labels': ['Very Poor','Poor','Below average','Average','Above average','Excellent'],
        'colors': ['#c9302c','#d9534f','#f0ad4e','#5bc0de','#5cb85c','#4a8a0f']
    }
}

# Model path configurable via environment variable
YIELD_MODEL_PATH = os.environ.get('YIELD_MODEL_PATH', os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'model_yield.h5'))

yield_model = None
# runtime string for the currently-loaded model: 'keras', 'onnx', 'torch' or None
yield_model_runtime = None
if TF_AVAILABLE:
    try:
        if os.path.exists(YIELD_MODEL_PATH):
            yield_model = load_model(YIELD_MODEL_PATH)
            yield_model_runtime = 'keras'
            logger.info(f"Yield model loaded from {YIELD_MODEL_PATH} (keras)")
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
        # Finalize and return the prediction response
        return Response(resp, status=status.HTTP_200_OK)


class UploadModelView(APIView):
    """Endpoint to upload a yield model file. Accepts multipart form-data.

    Supported extensions: .h5/.keras (Keras), .onnx (ONNX), .pt/.pth (PyTorch full model).
    """
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        global yield_model
        # expect file in 'model' or 'file'
        fobj = None
        if 'model' in request.FILES:
            fobj = request.FILES['model']
        elif 'file' in request.FILES:
            fobj = request.FILES['file']
        else:
            return Response({'error': 'no file uploaded; provide multipart form field "model" or "file"'}, status=status.HTTP_400_BAD_REQUEST)

        # save to configured path (overwrite)
        fname = os.path.basename(fobj.name)
        # derive save_path: place next to configured YIELD_MODEL_PATH but keep original extension
        base_dir = os.path.dirname(YIELD_MODEL_PATH)
        save_path = os.path.join(base_dir, fname)
        try:
            with open(save_path, 'wb') as fh:
                for chunk in fobj.chunks():
                    fh.write(chunk)
        except Exception as e:
            logger.exception('Failed to save uploaded model file')
            return Response({'ok': False, 'error': 'failed to save uploaded file', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Now try loading depending on filetype (this may be slow)
        ext = os.path.splitext(fname)[1].lower()

        # If none of the supported runtimes are available, return early
        if ext in ('.h5', '.keras') and not TF_AVAILABLE:
            return Response({'ok': True, 'model_loaded': False, 'message': 'TensorFlow not available on server; saved but not loaded.'}, status=status.HTTP_200_OK)
        if ext == '.onnx' and not ORT_AVAILABLE:
            return Response({'ok': True, 'model_loaded': False, 'message': 'ONNX runtime not available on server; saved but not loaded.'}, status=status.HTTP_200_OK)
        if ext in ('.pt', '.pth') and not TORCH_AVAILABLE:
            return Response({'ok': True, 'model_loaded': False, 'message': 'PyTorch not available on server; saved but not loaded.'}, status=status.HTTP_200_OK)

        try:
            expected_features = None
            feature_names = None

            # Keras/TensorFlow models
            if ext in ('.h5', '.keras'):
                try:
                    m = load_model(save_path)
                    yield_model = m
                    yield_model_runtime = 'keras'
                except Exception as e:
                    logger.warning(f"Initial load_model failed, retrying with compile=False: {e}")
                    try:
                        m = load_model(save_path, compile=False)
                        yield_model = m
                        yield_model_runtime = 'keras'
                    except Exception as e2:
                        logger.error(f"Uploaded model failed to load with both standard and compile=False: {e2}", exc_info=True)
                        return Response({'ok': False, 'model_loaded': False, 'model_error': str(e2)}, status=status.HTTP_400_BAD_REQUEST)

                # inspect expected features similar to prediction view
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

            # ONNX models
            elif ext == '.onnx':
                try:
                    sess = ort.InferenceSession(save_path)
                    yield_model = ONNXModelWrapper(sess)
                    yield_model_runtime = 'onnx'
                    # infer expected features from input shape if available
                    try:
                        ish = sess.get_inputs()[0].shape
                        if ish is not None and len(ish) >= 2:
                            expected_features = int(ish[1]) if ish[1] is not None else None
                    except Exception:
                        expected_features = None
                except Exception as e:
                    logger.exception('Failed to load ONNX model')
                    return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

            # PyTorch models
            elif ext in ('.pt', '.pth'):
                try:
                    # Prefer loading TorchScript artifacts (safe and portable)
                    try:
                        scripted = torch.jit.load(save_path, map_location='cpu')
                        yield_model = TorchModelWrapper(scripted)
                        yield_model_runtime = 'torch'
                    except Exception:
                        # Fallback: try to load full module. For newer PyTorch versions
                        # torch.load may default to weights_only=True which rejects
                        # certain archive types; explicitly request weights_only=False
                        # when loading a full object saved via torch.save(module).
                        try:
                            obj = torch.load(save_path, map_location='cpu', weights_only=False)
                        except TypeError:
                            # older PyTorch versions don't accept weights_only arg
                            obj = torch.load(save_path, map_location='cpu')

                        import torch.nn as _nn
                        if isinstance(obj, _nn.Module):
                            yield_model = TorchModelWrapper(obj)
                            yield_model_runtime = 'torch'
                        elif isinstance(obj, dict):
                            msg = 'Uploaded PyTorch file looks like a state_dict; please save a full model object or provide model class to load.'
                            logger.error(msg)
                            return Response({'ok': False, 'model_loaded': False, 'model_error': msg}, status=status.HTTP_400_BAD_REQUEST)
                        else:
                            try:
                                yield_model = TorchModelWrapper(obj)
                                yield_model_runtime = 'torch'
                            except Exception as e:
                                logger.exception('Failed to wrap loaded PyTorch object')
                                return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
                except Exception as e:
                    logger.exception('Failed to load PyTorch model')
                    return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

            else:
                return Response({'error': 'unsupported file type; expected .h5/.keras/.onnx/.pt/.pth'}, status=status.HTTP_400_BAD_REQUEST)

            # Persist metadata: accept feature_names from POST
            try:
                fn_raw = request.data.get('feature_names') or (request.POST.get('feature_names') if hasattr(request, 'POST') else None)
                if fn_raw:
                    if isinstance(fn_raw, str):
                        try:
                            import json as _json
                            parsed = _json.loads(fn_raw)
                            if isinstance(parsed, (list, tuple)):
                                feature_names = list(parsed)
                        except Exception:
                            feature_names = [x.strip() for x in fn_raw.split(',') if x.strip()]
                    elif isinstance(fn_raw, (list, tuple)):
                        feature_names = list(fn_raw)
            except Exception:
                feature_names = None

            md = None
            # Prefer to persist metadata into MongoDB when available
            try:
                if MONGO_AVAILABLE:
                    mdoc = save_model_metadata(filename=fname, expected_features=expected_features, feature_names=feature_names, runtime=yield_model_runtime)
                    if mdoc:
                        md = mdoc
                else:
                    # fallback to Django model persistence
                    try:
                        md = ModelMetadata.objects.create(filename=fname, expected_features=expected_features, feature_names=feature_names, runtime=yield_model_runtime)
                    except Exception:
                        logger.exception('Failed to save model metadata to Django DB')
                        md = None
            except Exception:
                logger.exception('Failed to persist model metadata')
                md = None
            # Optionally update the canonical YIELD_MODEL_PATH file (overwrite)
            try:
                # if desired, keep a canonical file at YIELD_MODEL_PATH
                if os.path.abspath(save_path) != os.path.abspath(YIELD_MODEL_PATH):
                    try:
                        import shutil
                        shutil.copyfile(save_path, YIELD_MODEL_PATH)
                    except Exception:
                        # non-fatal
                        pass
            except Exception:
                pass

            # include runtime string and persisted metadata so frontends can show details
            resp = {'ok': True, 'model_loaded': True, 'expected_features': expected_features, 'feature_names': feature_names, 'runtime': yield_model_runtime}
            try:
                if md:
                    # md may be either a Django model instance or a Mongo document dict
                    if isinstance(md, dict):
                        resp['model_filename'] = md.get('filename') or md.get('model_filename')
                        resp['model_uploaded_at'] = md.get('model_uploaded_at') or md.get('uploaded_at')
                    else:
                        resp['model_filename'] = getattr(md, 'filename', None)
                        try:
                            resp['model_uploaded_at'] = md.uploaded_at.isoformat() if getattr(md, 'uploaded_at', None) else None
                        except Exception:
                            resp['model_uploaded_at'] = str(getattr(md, 'uploaded_at', ''))
                else:
                    # fallback: use saved file timestamp
                    try:
                        ts = os.path.getmtime(save_path)
                        import datetime as _dt
                        resp['model_filename'] = fname
                        resp['model_uploaded_at'] = _dt.datetime.fromtimestamp(ts).isoformat()
                    except Exception:
                        pass
            except Exception:
                pass

            return Response(resp, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Uploaded model failed to load: {e}", exc_info=True)
            return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ModelInfoView(APIView):
    """Public endpoint to return whether a yield model is loaded and its expected feature count."""

    def get(self, request, *args, **kwargs):
        info = {'model_loaded': False, 'expected_features': None, 'runtime': None}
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
            # prefer MongoDB metadata when available
            if MONGO_AVAILABLE:
                meta = get_latest_model_metadata()
            if not meta:
                meta = ModelMetadata.objects.order_by('-uploaded_at').first()
        except Exception:
            meta = None

        info['model_loaded'] = True
        info['expected_features'] = expected_features
        info['feature_names'] = meta.feature_names if meta and meta.feature_names else None
        info['runtime'] = yield_model_runtime
        # also provide an expected_input_shape key for frontend normalization
        try:
            expected_input_shape = None
            try:
                ish = getattr(yield_model, 'input_shape', None)
                if ish is None and hasattr(yield_model, 'inputs') and yield_model.inputs:
                    try:
                        ish = yield_model.inputs[0].shape
                    except Exception:
                        ish = None
                if ish is not None:
                    try:
                        expected_input_shape = tuple(int(x) if x is not None else None for x in ish)
                    except Exception:
                        expected_input_shape = str(ish)
            except Exception:
                expected_input_shape = None
            info['expected_input_shape'] = expected_input_shape
        except Exception:
            info['expected_input_shape'] = None
        # include active category preset if available
        try:
            active = CategoryPreset.objects.filter(is_default=True).order_by('-updated_at').first()
            if not active:
                active = CategoryPreset.objects.order_by('-updated_at').first()
            if active:
                ap = CategoryPresetSerializer(active).data
                # try to map the active config to a well-known preset name
                try:
                    cfg = ap.get('config')
                    well_known = None
                    for k, v in DEFAULT_PRESETS.items():
                        # simple equality check; works if structure matches
                        if cfg == v:
                            well_known = k
                            break
                    if well_known:
                        ap['well_known_name'] = well_known
                except Exception:
                    pass
                info['active_preset'] = ap
            else:
                info['active_preset'] = None
        except Exception:
            info['active_preset'] = None
        return Response(info, status=status.HTTP_200_OK)





class PresetListView(APIView):
    """List presets (GET) and create/update presets (POST).

    This endpoint is public in the current project configuration. If you need
    to restrict who can create or modify presets, add appropriate
    authentication/permission classes.
    """
    permission_classes = []

    def get(self, request, *args, **kwargs):
        try:
            presets = CategoryPreset.objects.order_by('-is_default', '-updated_at').all()
            ser = CategoryPresetSerializer(presets, many=True)
            return Response({'presets': ser.data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to list presets')
            return Response({'error': 'failed to list presets'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request, *args, **kwargs):
        # previously admin-only; now public. Caller should take care when using this in production.
        data = request.data
        name = data.get('name')
        config = data.get('config')
        is_default = bool(data.get('is_default'))
        if not name or not config:
            return Response({'error': 'name and config are required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            # if making default, clear existing default flags
            if is_default:
                CategoryPreset.objects.filter(is_default=True).update(is_default=False)
            obj, created = CategoryPreset.objects.update_or_create(name=name, defaults={'config': config, 'is_default': is_default})
            return Response({'ok': True, 'created': created, 'preset': CategoryPresetSerializer(obj).data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to save preset')
            return Response({'error': 'failed to save preset'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SetDefaultPresetView(APIView):
    """Set an existing preset as the default. Accepts JSON with 'id' or 'name'.

    This endpoint is public in the current project configuration. Use caution
    when allowing public callers to change default presentation behavior.
    """

    def post(self, request, *args, **kwargs):
        data = request.data
        pid = data.get('id')
        name = data.get('name')
        if not pid and not name:
            return Response({'error': 'id or name required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            if pid:
                preset = CategoryPreset.objects.get(id=pid)
            else:
                preset = CategoryPreset.objects.get(name=name)
        except CategoryPreset.DoesNotExist:
            return Response({'error': 'preset not found'}, status=status.HTTP_404_NOT_FOUND)

        try:
            CategoryPreset.objects.filter(is_default=True).update(is_default=False)
            preset.is_default = True
            preset.save()
            return Response({'ok': True, 'preset': CategoryPresetSerializer(preset).data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to set default preset')
            return Response({'error': 'failed to set default'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PresetDetailView(APIView):
    """Retrieve, update (rename/config), or delete a preset.

    Note: PATCH/DELETE are public in the current configuration. Restrict them
    with permission classes if you need admin-only control.
    """

    def get_object(self, pk):
        try:
            return CategoryPreset.objects.get(id=pk)
        except CategoryPreset.DoesNotExist:
            return None

    def get(self, request, pk, *args, **kwargs):
        obj = self.get_object(pk)
        if not obj:
            return Response({'error': 'not found'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CategoryPresetSerializer(obj).data, status=status.HTTP_200_OK)

    def patch(self, request, pk, *args, **kwargs):
        # previously admin-only; now public
        obj = self.get_object(pk)
        if not obj:
            return Response({'error': 'not found'}, status=status.HTTP_404_NOT_FOUND)
        data = request.data
        name = data.get('name')
        config = data.get('config')
        is_default = data.get('is_default')
        try:
            if name:
                obj.name = name
            if config is not None:
                obj.config = config
            if is_default is not None:
                if bool(is_default):
                    CategoryPreset.objects.filter(is_default=True).update(is_default=False)
                obj.is_default = bool(is_default)
            obj.save()
            return Response({'ok': True, 'preset': CategoryPresetSerializer(obj).data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to update preset')
            return Response({'error': 'failed to update preset'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, pk, *args, **kwargs):
        # previously admin-only; now public
        obj = self.get_object(pk)
        if not obj:
            return Response({'error': 'not found'}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
            return Response({'ok': True}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to delete preset')
            return Response({'error': 'failed to delete preset'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

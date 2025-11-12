from django.http import HttpResponse, Http404
import os
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Import model state from the apps so we can aggregate their metadata.
try:
    from classifier_app import views as classifier_views
except Exception:
    classifier_views = None
try:
    from classifier_app import models as classifier_models
except Exception:
    classifier_models = None

try:
    from yield_predictor import views as yield_views
except Exception:
    yield_views = None


def index(request):
    """Serve the frontend index.html from the project root if present.

    This is a lightweight dev-only handler so the Django server can preview the
    React/Vite `index.html` without a separate static server.
    """
    # The frontend `index.html` lives at the workspace root (one level above `backend`)
    index_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'index.html'))
    if not os.path.exists(index_path):
        raise Http404('Frontend index.html not found')
    with open(index_path, 'r', encoding='utf-8') as fh:
        return HttpResponse(fh.read(), content_type='text/html')



class CombinedModelInfoView(APIView):
    """
    Aggregated model info for both pest (image classifier) and yield models.
    Returns a JSON object with `pest` and `yield` keys containing the
    respective model metadata. This endpoint is useful for frontends that
    need a single call to discover available inference capabilities.
    """
    def get(self, request, *args, **kwargs):
        out = {'pest': None, 'yield': None}

        # Build pest info from classifier_app if available
        try:
            if classifier_views is None:
                out['pest'] = {'model_loaded': False}
            else:
                pest_info = {
                    'model_loaded': bool(getattr(classifier_views, 'image_classification_model', None) is not None),
                    'img_height': getattr(classifier_views, 'img_height', None),
                    'img_width': getattr(classifier_views, 'img_width', None),
                    'labels': getattr(classifier_views, 'labels', None),
                    'num_classes': getattr(classifier_views, 'num_classes', None),
                    'expected_input_shape': None,
                }

                try:
                    model = getattr(classifier_views, 'image_classification_model', None)
                    expected_shape = None
                    if model is not None:
                        ish = getattr(model, 'input_shape', None)
                        if ish is None and hasattr(model, 'inputs') and model.inputs:
                            try:
                                ish = model.inputs[0].shape
                            except Exception:
                                ish = None
                        if ish is not None:
                            try:
                                tup = tuple(int(x) if x is not None else None for x in ish)
                                expected_shape = tup
                            except Exception:
                                expected_shape = str(ish)
                    pest_info['expected_input_shape'] = expected_shape
                except Exception:
                    pest_info['expected_input_shape'] = None

                # try to enrich labels from persisted metadata if available
                try:
                    if classifier_models is not None and hasattr(classifier_models, 'ClassifierModelMetadata'):
                        try:
                            meta = classifier_models.ClassifierModelMetadata.objects.order_by('-uploaded_at').first()
                        except Exception:
                            meta = None
                        if meta:
                            if getattr(meta, 'labels', None):
                                pest_info['labels'] = meta.labels
                            if getattr(meta, 'expected_input_shape', None):
                                pest_info['expected_input_shape'] = meta.expected_input_shape
                            if getattr(meta, 'keras_version', None):
                                pest_info['keras_version'] = meta.keras_version
                            if getattr(meta, 'uploaded_by', None):
                                pest_info['uploaded_by'] = meta.uploaded_by
                except Exception:
                    # ignore persistence errors
                    pass
                out['pest'] = pest_info
        except Exception as e:
            out['pest'] = {'model_loaded': False, 'error': str(e)}

        # Build yield info by delegating to yield_predictor's ModelInfoView
        try:
            if yield_views is None:
                out['yield'] = {'model_loaded': False}
            else:
                try:
                    # Reuse the existing ModelInfoView logic if available
                    mv = getattr(yield_views, 'ModelInfoView', None)
                    if mv is not None:
                        resp = mv().get(request)
                        # DRF Response may include .data
                        out['yield'] = resp.data if hasattr(resp, 'data') else resp
                    else:
                        # Fallback: inspect yield_model directly
                        ym = getattr(yield_views, 'yield_model', None)
                        out['yield'] = {'model_loaded': bool(ym is not None)}
                except Exception as e:
                    out['yield'] = {'model_loaded': False, 'error': str(e)}
        except Exception as e:
            out['yield'] = {'model_loaded': False, 'error': str(e)}

        return Response(out, status=status.HTTP_200_OK)

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from django.core.files.base import File
from .serializers import PredictionResultSerializer
from .models import PredictionResult, ClassifierModelMetadata

import os
import logging
import numpy as np

# Try to import TensorFlow/Keras; make it optional for local dev so the server can run
# without installing heavy TensorFlow packages. If unavailable, model-based prediction
# will be disabled and the frontend will fall back to mock behavior.
TF_AVAILABLE = True
try:
    import tensorflow as tf
    from tensorflow.keras.models import load_model
    from tensorflow.keras.preprocessing import image
except Exception as e:
    TF_AVAILABLE = False
    load_model = None
    image = None
    tf = None
    logging.getLogger(__name__).warning(f"TensorFlow not available: {e}. Model predictions will be disabled.")

# Set up logging
logger = logging.getLogger(__name__)

# Define image dimensions (should match training)
img_height, img_width = 128, 128
labels = ['healthy', 'multiple_diseases', 'rust', 'scab']
num_classes = len(labels)

# For upload validation allow any image/* content type. Specific raster formats
# (jpeg/png) will be handled for prediction, but we still accept other image
# types (e.g. svg) so uploads can be saved and inspected even when the model
# is not present.
ACCEPTABLE_IMAGE_MIME_PREFIX = 'image/'
# Common, explicit MIME types consumers/tests expect to see in messages.
ACCEPTABLE_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/gif']


# Variable to hold the loaded model
# Load the model once when the application starts
# TODO: Replace with the actual path to your saved model file
# Ensure the model file exists in this location or a location accessible by the Django app
MODEL_PATH = os.environ.get('MODEL_PATH', os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'model.h5'))

# Load the model only if TensorFlow is available and a model file exists.
image_classification_model = None
if TF_AVAILABLE:
    try:
        if os.path.exists(MODEL_PATH):
            image_classification_model = load_model(MODEL_PATH)
            print(f"Model loaded successfully from {MODEL_PATH}")
            logger.info(f"Model loaded successfully from {MODEL_PATH}")
        else:
            image_classification_model = None
            logger.warning(f"Model file not found at {MODEL_PATH}. Predictions will be unavailable until a model is provided.")
            print(f"Model file not found at {MODEL_PATH}. Predictions will be unavailable until a model is provided.")
    except Exception as e:
        image_classification_model = None
        print(f"Error loading model from {MODEL_PATH}: {e}")
        logger.error(f"Error loading model from {MODEL_PATH}: {e}", exc_info=True)
        print("Model will not be available for predictions.")
else:
    logger.warning("TensorFlow is not installed; skipping model loading. Provide TensorFlow and a model for real predictions.")


def perform_prediction(uploaded_image, img_height, img_width, labels, model):
    """
    Loads, preprocesses, and makes a prediction on an uploaded image.

    Args:
        uploaded_image: The uploaded image file object.
        img_height (int): The target image height for preprocessing.
        img_width (int): The target image width for preprocessing.
        labels (list): A list of class labels.
        model: The loaded TensorFlow/Keras model.

    Returns:
        tuple: A tuple containing:
            - predicted_classes (list): A list of predicted class labels (strings).
            - prediction_scores (list): A list of raw prediction scores (floats).

    Raises:
        Exception: If there is an error during image loading, preprocessing, or prediction.
    """
    try:
        # Reset the file pointer to the beginning before loading
        uploaded_image.seek(0)
        # image.load_img expects a path or a file-like object (BytesIO). If Django
        # passed an InMemoryUploadedFile, convert it to BytesIO so keras can read it.
        from io import BytesIO
        if hasattr(uploaded_image, 'read') and not isinstance(uploaded_image, (str, bytes)):
            uploaded_image.seek(0)
            data = uploaded_image.read()
            bio = BytesIO(data)
            img = image.load_img(bio, target_size=(img_height, img_width))
        else:
            img = image.load_img(uploaded_image, target_size=(img_height, img_width))
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0) / 255.0  # Convert to batch format and normalize

    except Exception as e:
        logger.error(f"Error loading or preprocessing image in perform_prediction: {e}", exc_info=True)
        raise Exception(f"Error loading or preprocessing image: {e}") # Re-raise with a more general message

    try:
        # Make prediction
        predictions = model.predict(img_array)
        # Ensure predictions is a numpy array before accessing elements
        if not isinstance(predictions, np.ndarray) or predictions.ndim == 0:
             raise ValueError("Model prediction did not return a valid numpy array.")

        predicted_classes = [labels[i] for i, score in enumerate(predictions[0]) if score > 0.5] # Example threshold
        prediction_scores = predictions[0].tolist() # Convert numpy array to list

        return predicted_classes, prediction_scores

    except Exception as e:
        logger.error(f"Error during model prediction in perform_prediction: {e}", exc_info=True)
        raise Exception(f"Error during model prediction: {e}. This might indicate an issue with the model or input data.") # Re-raise


class PredictImageView(APIView):
    """
    API endpoint to handle image uploads and return prediction results.
    """
    def post(self, request, *args, **kwargs):
        """
        Handle POST requests for image uploads.
        Receive the uploaded image, preprocess it,
        make a prediction using the loaded model,
        store the results in the MongoDB database,
        and return the prediction results in the requested format.
        """
        # Record whether a runnable model is loaded. If not, we will still
        # accept and save valid image uploads but skip prediction. This lets
        # front-end and upload testing proceed without requiring TensorFlow
        # or a model file to be present.
        model_loaded = image_classification_model is not None

        if 'image' not in request.FILES:
            logger.warning("No image file provided in prediction request.")
            return Response(
                {"error": "No image file provided in the request."},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_image = request.FILES['image']

        # Basic validation: require an image MIME type. We intentionally allow
        # a broad range (image/*) so vector images like SVG can be saved for
        # inspection. Prediction will only be attempted when a model is loaded
        # and the uploaded content can be handled by the image preprocessing
        # utilities.
        if not uploaded_image.content_type or not uploaded_image.content_type.startswith(ACCEPTABLE_IMAGE_MIME_PREFIX):
            logger.warning(f"Unsupported file type uploaded: {uploaded_image.content_type}")
            expected_list = ','.join(ACCEPTABLE_IMAGE_TYPES)
            return Response(
                {"error": f"Unsupported file type: {uploaded_image.content_type}. Expected one of: {expected_list}"},
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
            )

        predicted_classes = []
        prediction_scores = []

        # If a model is loaded, attempt prediction; otherwise skip prediction
        # but continue to save the uploaded file so users can inspect uploads.
        predicted_classes = []
        prediction_scores = []
        if model_loaded:
            try:
                predicted_classes, prediction_scores = perform_prediction(
                    uploaded_image, img_height, img_width, labels, image_classification_model
                )
            except Exception as e:
                logger.error(f"Prediction failed: {e}", exc_info=True)
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


        try:
            # Store the image and prediction results in the database
            prediction_result = PredictionResult(
                image=uploaded_image, # Assign the uploaded file
                predicted_diseases=predicted_classes, # Assign the list of predicted classes
                prediction_scores=prediction_scores # Assign the list of raw scores
            )
            prediction_result.save() # Save the instance to MongoDB

            # Determine the requested response format
            response_format = request.query_params.get('format', 'detailed').lower() # Default to 'detailed'

            # Prepare the response data based on the requested format
            if response_format == 'simple':
                response_data = {
                    "filename": uploaded_image.name,
                    "predicted_diseases": predicted_classes,
                    "model_loaded": model_loaded,
                }
            elif response_format == 'detailed':
                 response_data = {
                    "message": "Image processed and prediction saved.",
                    "saved_object_id": str(prediction_result.id),
                    "filename": uploaded_image.name,
                    "predicted_diseases": predicted_classes,
                    "prediction_scores": prediction_scores,
                    "model_loaded": model_loaded,
                }
            else:
                 # Handle unknown format
                 return Response(
                     {"error": f"Invalid format parameter '{response_format}'. Accepted formats are 'simple' and 'detailed'."},
                     status=status.HTTP_400_BAD_REQUEST
                 )

            logger.info(f"Prediction saved for {uploaded_image.name} with ID {prediction_result.id}. Responding with '{response_format}' format.")
            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as db_error:
            # Handle database saving errors
            logger.error(f"Error saving prediction results to database: {db_error}", exc_info=True)
            return Response(
                {"error": f"Error saving prediction results to database: {db_error}. Please check database connection and configuration."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR # Internal server error if database saving fails
            )


class StatusView(APIView):
    """
    Simple status endpoint to report whether the image classification model
    is loaded. Frontends can poll this endpoint to show whether inference is
    available.
    """
    def get(self, request, *args, **kwargs):
        try:
            model_loaded = image_classification_model is not None
            return Response({"model_loaded": bool(model_loaded)}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error reading model status: {e}", exc_info=True)
            return Response({"model_loaded": False, "error": str(e)}, status=status.HTTP_200_OK)


class ModelInfoView(APIView):
    """
    Returns metadata about the image classification model so frontends can
    adapt (image size, labels, class count, and an approximate input shape).
    This is intentionally lightweight and works even if TensorFlow is not
    installed - `model_loaded` will be False in that case.
    """
    def get(self, request, *args, **kwargs):
        info = {
            'model_loaded': False,
            'img_height': img_height,
            'img_width': img_width,
            'labels': labels,
            'num_classes': num_classes,
            'expected_input_shape': None,
            'expected_features': None,
        }

        try:
            if image_classification_model is None:
                return Response(info, status=status.HTTP_200_OK)

            info['model_loaded'] = True

            # Try to extract an expected input shape from the model
            expected_shape = None
            try:
                ish = getattr(image_classification_model, 'input_shape', None)
                if ish is None and hasattr(image_classification_model, 'inputs') and image_classification_model.inputs:
                    try:
                        ish = image_classification_model.inputs[0].shape
                    except Exception:
                        ish = None

                if ish is not None:
                    try:
                        tup = tuple(int(x) if x is not None else None for x in ish)
                        expected_shape = tup
                    except Exception:
                        expected_shape = str(ish)
            except Exception:
                expected_shape = None

            info['expected_input_shape'] = expected_shape

            # Derive expected_features if the model accepts a flat vector input
            try:
                if expected_shape and isinstance(expected_shape, (list, tuple)):
                    # if shape is (None, N) or (N,) or (None, H, W, C) try to infer
                    if len(expected_shape) == 2 and expected_shape[1] is not None:
                        info['expected_features'] = int(expected_shape[1])
                    elif len(expected_shape) >= 3:
                        # image model: features count not applicable
                        info['expected_features'] = None
                    else:
                        info['expected_features'] = None
                else:
                    info['expected_features'] = None
            except Exception:
                info['expected_features'] = None

            return Response(info, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Failed to build model info')
            return Response({'model_loaded': False, 'error': str(e)}, status=status.HTTP_200_OK)


class UploadModelView(APIView):
    """
    Upload an image classification model (Keras .h5/.keras) and attempt to
    load it into memory. Mirrors the yield predictor upload behavior.

    Accepts multipart/form-data with field 'model' and optional 'labels'
    (JSON array or comma-separated string) to update class labels.
    """
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        global image_classification_model, MODEL_PATH, labels

        # Ensure we can access uploaded files
        if 'model' not in request.FILES:
            return Response({'error': 'no file field named "model" found'}, status=status.HTTP_400_BAD_REQUEST)

        model_file = request.FILES['model']
        fname = model_file.name
        if not fname.lower().endswith(('.h5', '.keras')):
            return Response({'error': 'unsupported file type; expected .h5 or .keras'}, status=status.HTTP_400_BAD_REQUEST)

        save_path = MODEL_PATH
        try:
            with open(save_path, 'wb') as fh:
                for chunk in model_file.chunks():
                    fh.write(chunk)
        except Exception as e:
            logger.error(f"Failed to save uploaded model: {e}", exc_info=True)
            return Response({'error': 'failed to save uploaded model'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Try to parse optional labels
        new_labels = None
        try:
            raw = request.data.get('labels') if hasattr(request, 'data') else None
            if raw:
                if isinstance(raw, str):
                    import json as _json
                    try:
                        parsed = _json.loads(raw)
                        if isinstance(parsed, (list, tuple)):
                            new_labels = list(parsed)
                    except Exception:
                        # fallback to comma-split
                        new_labels = [x.strip() for x in raw.split(',') if x.strip()]
                elif isinstance(raw, (list, tuple)):
                    new_labels = list(raw)
        except Exception:
            new_labels = None

        # Attempt to load model if TF is installed
        if not TF_AVAILABLE:
            return Response({'ok': True, 'model_loaded': False, 'message': 'TensorFlow not available on server; saved but not loaded.'}, status=status.HTTP_200_OK)

        try:
            m = load_model(save_path)
            image_classification_model = m

            # try to extract expected input shape
            expected_shape = None
            try:
                ish = getattr(image_classification_model, 'input_shape', None)
                if ish is None and hasattr(image_classification_model, 'inputs') and image_classification_model.inputs:
                    try:
                        ish = image_classification_model.inputs[0].shape
                    except Exception:
                        ish = None
                if ish is not None:
                    try:
                        tup = tuple(int(x) if x is not None else None for x in ish)
                        expected_shape = tup
                    except Exception:
                        expected_shape = str(ish)
            except Exception:
                expected_shape = None

            # update labels if provided
            if new_labels and isinstance(new_labels, list):
                labels = new_labels

            # derive serializable expected_input_shape
            expected_input_shape_serializable = None
            if isinstance(expected_shape, (list, tuple)):
                try:
                    expected_input_shape_serializable = list(expected_shape)
                except Exception:
                    expected_input_shape_serializable = None
            else:
                expected_input_shape_serializable = expected_shape

            # detect keras/tf version when available
            keras_ver = None
            try:
                if TF_AVAILABLE and 'tf' in globals() and tf is not None:
                    keras_ver = getattr(tf.keras, '__version__', None) or getattr(tf, '__version__', None)
            except Exception:
                keras_ver = None

            # uploaded_by: prefer authenticated username if present
            uploaded_by = None
            try:
                if hasattr(request, 'user') and getattr(request, 'user') is not None and getattr(request.user, 'is_authenticated', False):
                    uploaded_by = getattr(request.user, 'username', None)
                else:
                    uploaded_by = request.META.get('REMOTE_USER') or None
            except Exception:
                uploaded_by = None

            # persist metadata about the uploaded classifier model
            try:
                md = ClassifierModelMetadata.objects.create(
                    filename=fname,
                    labels=labels,
                    expected_input_shape=expected_input_shape_serializable,
                    keras_version=keras_ver,
                    uploaded_by=uploaded_by
                )
            except Exception:
                logger.exception('Failed to save classifier model metadata')

            return Response({'ok': True, 'model_loaded': True, 'expected_input_shape': expected_shape, 'labels': labels, 'keras_version': keras_ver}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Uploaded classifier model failed to load: {e}", exc_info=True)
            return Response({'ok': False, 'model_loaded': False, 'model_error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

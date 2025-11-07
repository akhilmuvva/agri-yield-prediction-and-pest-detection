from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.files.base import File
from .serializers import PredictionResultSerializer
from .models import PredictionResult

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
            return Response(
                {"error": f"Unsupported file type: {uploaded_image.content_type}. Expected an image/* MIME type."},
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

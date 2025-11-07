
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
import os
import json # Import json for parsing response data
import io # Import io for handling binary data
import numpy as np # Import numpy for comparing arrays

# Import your model and view
from .models import PredictionResult
# Import necessary components from views
# Make sure these variables/objects are accessible at the module level in views.py
from .views import image_classification_model, labels, img_height, img_width, ACCEPTABLE_IMAGE_TYPES

# Import Pillow for creating dummy images
try:
    from PIL import Image
    pillow_installed = True
except ImportError:
    pillow_installed = False
    print("Pillow not installed. Image creation tests will be skipped.")


class PredictImageViewTests(APITestCase):
    """
    Test suite for the PredictImageView API endpoint.
    Inherits from APITestCase for API-specific test functionality.
    """
    def setUp(self):
        """
        Set up the test client and data before each test method.
        """
        self.client = APIClient()
        self.predict_url = reverse('predict_image') # Get the URL name from your urls.py

        # Create a dummy image file for testing valid uploads
        # This requires Pillow (PIL) to be installed: pip install Pillow
        self.valid_image = None
        if pillow_installed:
            try:
                # Create a {img_width}x{img_height} red JPEG image
                img = Image.new('RGB', (img_width, img_height), color = 'red') # Use defined dimensions
                img_byte_arr = io.BytesIO()
                img.save(img_byte_arr, format='JPEG')
                img_byte_arr.seek(0) # Rewind the stream to the beginning
                self.valid_image = SimpleUploadedFile("test_image.jpg", img_byte_arr.read(), content_type="image/jpeg")
            except Exception as e:
                self.valid_image = None
                print(f"Error creating dummy image: {e}")


        # Create a dummy invalid file for testing unsupported types
        self.invalid_file = SimpleUploadedFile("test_file.txt", b"this is a text file", content_type="text/plain")

        # Check if the model is loaded. If not, skip tests that require the model.
        self.model_loaded = (image_classification_model is not None)
        if not self.model_loaded:
            print("\nWarning: Image classification model not loaded. Skipping tests that require model prediction.")


    def tearDown(self):
        """
        Clean up after each test method.
        """
        # Close the file handles for uploaded files
        if self.valid_image and not self.valid_image.closed:
            self.valid_image.close()
        if self.invalid_file and not self.invalid_file.closed:
            self.invalid_file.close()


        # Clean up any created PredictionResult objects
        PredictionResult.objects.all().delete()



    def test_valid_image_upload_detailed_format(self):
        """
        Test uploading a valid image and receiving a detailed response.
        Also verifies that a database object is created with correct data.
        """
        if not self.valid_image or not self.model_loaded:
            self.skipTest("Skipping test due to missing dummy image or unloaded model.")

        # Get initial count of objects in the database
        initial_count = PredictionResult.objects.count()

        # Reset the file pointer for the uploaded file before sending
        self.valid_image.seek(0)

        response = self.client.post(self.predict_url, {'image': self.valid_image}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('message', response.data)
        self.assertIn('saved_object_id', response.data)
        self.assertIn('filename', response.data)
        self.assertIn('predicted_diseases', response.data)
        self.assertIn('prediction_scores', response.data)

        # Get the count of objects after the request
        final_count = PredictionResult.objects.count()

        # Assert that exactly one new object was created
        self.assertEqual(final_count, initial_count + 1, "Exactly one new PredictionResult object should be created.")

        # Verify the data of the newly created object in the database
        try:
            saved_object_id = response.data.get('saved_object_id')
            self.assertIsNotNone(saved_object_id, "saved_object_id should be present in the response.")

            # Retrieve the specific object using its ID
            saved_prediction = PredictionResult.objects.get(id=saved_object_id)

            # Verify object attributes match response data
            # Note: Checking image content might be complex and is often skipped in unit tests.
            # We can verify the filename or other stored metadata if applicable.
            # self.assertEqual(saved_prediction.image.name, 'uploaded_images/' + self.valid_image.name) # This path might vary

            self.assertEqual(saved_prediction.predicted_diseases, response.data['predicted_diseases'])
            # Compare lists of floats - allow for small floating point differences using numpy.allclose
            self.assertTrue(np.allclose(saved_prediction.prediction_scores, response.data['prediction_scores']),
                            "Prediction scores in database should match response data.")

        except PredictionResult.DoesNotExist:
            self.fail(f"PredictionResult object with id {saved_object_id} was not found in the database.")
        except Exception as e:
            self.fail(f"Error verifying saved object in database: {e}")

    def test_valid_image_upload_simple_format(self):
        """
        Test uploading a valid image and receiving a simple response.
        """
        if not self.valid_image or not self.model_loaded:
            self.skipTest("Skipping test due to missing dummy image or unloaded model.")

        # Reset the file pointer for the uploaded file before sending
        self.valid_image.seek(0)

        response = self.client.post(f'{self.predict_url}?format=simple', {'image': self.valid_image}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('message', response.data)
        self.assertNotIn('saved_object_id', response.data)
        self.assertIn('filename', response.data)
        self.assertIn('predicted_diseases', response.data)
        self.assertNotIn('prediction_scores', response.data)

        # Verify the data was saved to the database (detailed format is always saved)
        # Check if any object was created.
        self.assertTrue(PredictionResult.objects.count() > 0)


    def test_invalid_file_type_upload(self):
        """
        Test uploading a file with an unsupported content type.
        """
        # Reset the file pointer for the invalid file before sending
        self.invalid_file.seek(0)

        response = self.client.post(self.predict_url, {'image': self.invalid_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTABLE_MEDIA_TYPE)
        self.assertIn('error', response.data)
        self.assertIn('Unsupported file type', response.data['error'])
        self.assertIn(','.join(ACCEPTABLE_IMAGE_TYPES), response.data['error']) # Check if acceptable types are mentioned


    def test_no_image_file_provided(self):
        """
        Test sending a request without providing an image file.
        """
        response = self.client.post(self.predict_url, {}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('No image file provided', response.data['error'])

        # Verify no object was saved to the database
        self.assertEqual(PredictionResult.objects.count(), 0)

    def test_invalid_format_parameter(self):
        """
        Test sending a request with an invalid format query parameter.
        """
        if not self.valid_image or not self.model_loaded:
            self.skipTest("Skipping test due to missing dummy image or unloaded model.")

        # Reset the file pointer for the uploaded file before sending
        self.valid_image.seek(0)

        response = self.client.post(f'{self.predict_url}?format=invalid', {'image': self.valid_image}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn("Invalid format parameter", response.data['error'])

        # Verify the data was still saved to the database even with invalid format parameter
        # The view code saves the object before checking the format parameter,
        # so we expect an object to be created in the database.
        self.assertTrue(PredictionResult.objects.count() > 0)

    # Add more tests as needed, e.g., for large files, etc.



    def test_invalid_file_type_upload(self):
        """
        Test uploading a file with an unsupported content type.
        """
        # Reset the file pointer for the invalid file before sending
        self.invalid_file.seek(0)

        response = self.client.post(self.predict_url, {'image': self.invalid_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTABLE_MEDIA_TYPE)
        self.assertIn('error', response.data)
        self.assertIn('Unsupported file type', response.data['error'])
        self.assertIn(','.join(ACCEPTABLE_IMAGE_TYPES), response.data['error']) # Check if acceptable types are mentioned





    def test_invalid_file_type_upload(self):
        """
        Test uploading a file with an unsupported content type.
        """
        # Reset the file pointer for the invalid file before sending
        self.invalid_file.seek(0)

        response = self.client.post(self.predict_url, {'image': self.invalid_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTABLE_MEDIA_TYPE)
        self.assertIn('error', response.data)
        self.assertIn('Unsupported file type', response.data['error'])
        self.assertIn(','.join(ACCEPTABLE_IMAGE_TYPES), response.data['error']) # Check if acceptable types are mentioned

        # Verify no object was saved to the database
        self.assertEqual(PredictionResult.objects.count(), 0)




    def test_no_image_file_provided(self):
        """
        Test sending a request without providing an image file.
        """
        response = self.client.post(self.predict_url, {}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('No image file provided', response.data['error'])

        # Verify no object was saved to the database
        self.assertEqual(PredictionResult.objects.count(), 0)




    def test_no_image_file_provided(self):
        """
        Test sending a request without providing an image file.
        Check for 400 Bad Request and error message.
        """
        response = self.client.post(self.predict_url, {}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('No image file provided', response.data['error'])

        # Verify no object was saved to the database
        self.assertEqual(PredictionResult.objects.count(), 0)

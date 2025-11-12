import os
import time
from datetime import datetime

from django.test import TestCase

from yield_predictor import mongo


class MongoIntegrationTest(TestCase):
    def setUp(self):
        # Only run when a real MONGODB_URI is provided in the environment
        self.mongo_uri = os.environ.get('MONGODB_URI')
        if not self.mongo_uri:
            self.skipTest('MONGODB_URI not set; skipping MongoDB integration test')

        if not getattr(mongo, 'MONGO_AVAILABLE', False) or mongo.client is None:
            self.skipTest('Mongo helper not available or not connected; skipping integration test')

        # Use a unique collection prefix (optionally controlled by env MONGODB_TEST_COLLECTION_PREFIX)
        self.collection_prefix = os.environ.get('MONGODB_TEST_COLLECTION_PREFIX')
        if not self.collection_prefix:
            pid = os.getpid()
            self.collection_prefix = f"mm_test_{int(time.time())}_{pid}"

        # concrete collection name the helper will write to
        self.test_collection = f"{self.collection_prefix}_model_metadata"

        # remember original get_collection to restore later
        self._orig_get_collection = mongo.db.get_collection

        # replace get_collection so calls for 'model_metadata' map to our unique collection
        def _get_collection_replacer(name, *args, **kwargs):
            # route the helper's 'model_metadata' collection to our unique test collection
            if name == 'model_metadata':
                return self._orig_get_collection(self.test_collection, *args, **kwargs)
            return self._orig_get_collection(name, *args, **kwargs)

        mongo.db.get_collection = _get_collection_replacer

    def tearDown(self):
        # cleanup: drop the test collection and restore original get_collection
        try:
            # drop the specific test collection
            mongo.db.drop_collection(self.test_collection)
        except Exception:
            pass

        # restore original get_collection
        try:
            mongo.db.get_collection = self._orig_get_collection
        except Exception:
            pass

        # Verify no leftover collections with our prefix exist in the DB
        try:
            remaining = [name for name in mongo.db.list_collection_names() if name.startswith(self.collection_prefix)]
            self.assertFalse(remaining, f'Leftover test collections present: {remaining}')
        except Exception:
            # if listing fails, don't mask test result; re-raise
            raise

    def test_save_and_get_latest_model_metadata_roundtrip(self):
        # Insert a document via the real helper into the isolated test DB
        filename = f'integration-test-{int(datetime.utcnow().timestamp())}.pt'
        expected_features = 3
        feature_names = ['f1', 'f2', 'f3']
        runtime = 'torch'

        doc = mongo.save_model_metadata(filename, expected_features=expected_features, feature_names=feature_names, runtime=runtime)
        self.assertIsNotNone(doc, 'save_model_metadata returned None')
        self.assertIn('_id', doc)

        latest = mongo.get_latest_model_metadata()
        self.assertIsNotNone(latest, 'get_latest_model_metadata returned None')
        self.assertEqual(latest.get('model_filename'), filename)
        self.assertEqual(latest.get('runtime'), runtime)
        self.assertEqual(latest.get('expected_features'), expected_features)

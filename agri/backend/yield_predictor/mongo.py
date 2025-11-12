"""Simple MongoDB helper for storing model metadata when available.

This module is optional — if `pymongo` is not installed or MONGODB_URI is not set,
the rest of the app will continue to work using the Django models.
"""
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

MONGO_URI = os.environ.get('MONGODB_URI', None)
MONGO_DB = os.environ.get('MONGODB_DB', 'agri_db')

MONGO_AVAILABLE = True
client = None
db = None
try:
    if not MONGO_URI:
        raise RuntimeError('MONGODB_URI not configured')
    import pymongo
    client = pymongo.MongoClient(MONGO_URI)
    db = client[MONGO_DB]
except Exception as e:
    MONGO_AVAILABLE = False
    logger.info(f'MongoDB not available for model metadata: {e}')


def save_model_metadata(filename, expected_features=None, feature_names=None, runtime=None):
    """Insert a metadata document into MongoDB and return the saved document dict.
    Returns None if Mongo isn't available.
    """
    if not MONGO_AVAILABLE or db is None:
        return None
    try:
        coll = db.get_collection('model_metadata')
        doc = {
            'filename': filename,
            'expected_features': int(expected_features) if expected_features is not None else None,
            'feature_names': list(feature_names) if feature_names else None,
            'runtime': runtime,
            'uploaded_at': datetime.utcnow(),
        }
        res = coll.insert_one(doc)
        doc['_id'] = res.inserted_id
        # convert datetime to isoformat for convenience
        doc['model_uploaded_at'] = doc['uploaded_at'].isoformat()
        return doc
    except Exception as e:
        logger.exception('Failed to save metadata to MongoDB')
        return None


def get_latest_model_metadata():
    """Return the most recent model metadata document from MongoDB, or None."""
    if not MONGO_AVAILABLE or db is None:
        return None
    try:
        coll = db.get_collection('model_metadata')
        doc = coll.find_one(sort=[('uploaded_at', -1)])
        if not doc:
            return None
        # normalize keys
        out = {
            'model_filename': doc.get('filename'),
            'expected_features': doc.get('expected_features'),
            'feature_names': doc.get('feature_names'),
            'runtime': doc.get('runtime'),
            'model_uploaded_at': doc.get('uploaded_at').isoformat() if doc.get('uploaded_at') else None,
        }
        return out
    except Exception as e:
        logger.exception('Failed to read metadata from MongoDB')
        return None

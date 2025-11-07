import os
import numpy as np

# Train a tiny Keras model mapping (fertilizer, rainfall) -> yield
try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
except Exception as e:
    print('TensorFlow import failed:', e)
    raise

# Synthetic data
rng = np.random.RandomState(42)
N = 2000
fertilizer = rng.uniform(0, 200, size=(N, 1))
rainfall = rng.uniform(0, 2000, size=(N, 1))
# Base crop factor (we'll just assume Wheat-like base)
base = 3.2
# Create a synthetic target with some nonlinearity and noise
X = np.hstack([fertilizer, rainfall])
y = base * (0.8 + (fertilizer[:,0] / 200.0) + (rainfall[:,0] / 2000.0)) + rng.normal(0, 0.2, size=N)

# Build model
model = models.Sequential([
    layers.Input(shape=(2,)),
    layers.Dense(8, activation='relu'),
    layers.Dense(4, activation='relu'),
    layers.Dense(1)
])
model.compile(optimizer='adam', loss='mse')

# Train briefly
model.fit(X, y, epochs=30, batch_size=32, verbose=2)

# Save model to project root so backend can pick it up when uploaded
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
save_path = os.path.join(project_root, 'model_2feat.h5')
model.save(save_path)
print('Saved model to', save_path)

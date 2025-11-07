import os
import numpy as np

try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
except Exception as e:
    print('TensorFlow import failed:', e)
    raise

rng = np.random.RandomState(123)
N = 2000
fertilizer = rng.uniform(0, 200, size=(N, 1))
rainfall = rng.uniform(0, 2000, size=(N, 1))
X = np.hstack([fertilizer, rainfall])
y = 3.2 * (0.8 + (fertilizer[:,0] / 200.0) + (rainfall[:,0] / 2000.0)) + rng.normal(0, 0.2, size=N)

model = models.Sequential([
    layers.Input(shape=(2,)),
    layers.Dense(8, activation='relu'),
    layers.Dense(4, activation='relu'),
    layers.Dense(1)
])
model.compile(optimizer='adam', loss='mse')

model.fit(X, y, epochs=15, batch_size=32, verbose=2)

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
save_path = os.path.join(project_root, 'model_2feat.keras')
model.save(save_path, save_format='keras')
print('Saved model to', save_path)

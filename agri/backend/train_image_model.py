import os
import numpy as np
try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
except Exception as e:
    print('TensorFlow import failed:', e)
    raise

# Simple dummy image classifier to enable end-to-end testing.
IMG_H, IMG_W = 128, 128
NUM_CLASSES = 4

rng = np.random.RandomState(1)
N = 200
X = rng.randint(0, 256, size=(N, IMG_H, IMG_W, 3)).astype('float32') / 255.0
y = rng.randint(0, NUM_CLASSES, size=(N,))
y = np.eye(NUM_CLASSES)[y]

model = models.Sequential([
    layers.Input(shape=(IMG_H, IMG_W, 3)),
    layers.Conv2D(8, 3, activation='relu'),
    layers.MaxPool2D(),
    layers.Conv2D(16, 3, activation='relu'),
    layers.MaxPool2D(),
    layers.Flatten(),
    layers.Dense(32, activation='relu'),
    layers.Dense(NUM_CLASSES, activation='softmax')
])
model.compile(optimizer='adam', loss='categorical_crossentropy')
model.fit(X, y, epochs=3, batch_size=16, verbose=2)

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
out = os.path.join(project_root, 'model_image.keras')
model.save(out)
print('Saved image model to', out)

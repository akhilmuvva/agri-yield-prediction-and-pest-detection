import os
from tensorflow.keras.models import load_model
p = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'model_2feat.h5'))
if not os.path.exists(p):
    raise SystemExit('model_2feat.h5 not found at ' + p)
print('Loading', p)
m = load_model(p)
out = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'model_2feat.keras'))
print('Saving to', out)
m.save(out, save_format='keras')
print('Done')

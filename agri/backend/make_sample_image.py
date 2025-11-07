from PIL import Image
import os
img = Image.new('RGB', (128,128), color=(73,109,137))
path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'sample_test.jpg'))
img.save(path)
print('Saved sample image to', path)

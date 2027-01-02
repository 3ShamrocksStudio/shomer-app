import glob,base64,os,io
from PIL import Image
for f in sorted(set(glob.glob('out/*-place-*.png')+glob.glob('/tmp/**/*-place-*.png',recursive=True)+glob.glob('out-old/*-place-*.png'))):
    i=Image.open(f).convert('RGB'); i.thumbnail((780,1700)); o=io.BytesIO(); i.save(o,'JPEG',quality=70); print('PIC',('old-' if 'out-old' in f else '')+os.path.basename(f)[:-4],base64.b64encode(o.getvalue()).decode())

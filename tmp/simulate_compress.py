"""Estimate total image size for a given max dimension and WebP quality."""
import glob, io, os, sys
from PIL import Image

ROOT = 'assets/images'
MAXDIM = int(sys.argv[1]) if len(sys.argv) > 1 else 1400
QUALITY = int(sys.argv[2]) if len(sys.argv) > 2 else 85

files = [f.replace('\\', '/') for f in glob.glob(ROOT + '/**/*', recursive=True)
         if f.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]
total_orig = 0
total_new = 0
saved = 0
for f in files:
    orig = os.path.getsize(f)
    total_orig += orig
    try:
        im = Image.open(f).convert('RGB')
    except Exception:
        total_new += orig
        continue
    if max(im.size) > MAXDIM:
        im.thumbnail((MAXDIM, MAXDIM), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=QUALITY, method=2)
    data = b.getvalue()
    out = len(data) if len(data) < orig else orig
    total_new += out
    if out < orig:
        saved += 1
print(f'maxdim={MAXDIM} quality={QUALITY}')
print(f'orig={total_orig/1048576:.1f}MB new={total_new/1048576:.1f}MB shrink={saved}/{len(files)}')

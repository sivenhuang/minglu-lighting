import glob, os, io, json
from PIL import Image

ROOT = 'assets/images'
MAXDIM = 1300
QUALITY = 85

files = [f.replace('\\', '/') for f in glob.glob(ROOT + '/**/*', recursive=True)
         if f.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]

mapping = {}
sz_before = sum(os.path.getsize(f) for f in files)

for f in files:
    rel = f[len(ROOT) + 1:]
    im = Image.open(f).convert('RGB')
    if max(im.size) > MAXDIM:
        im.thumbnail((MAXDIM, MAXDIM), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=QUALITY, method=2)
    data = b.getvalue()
    if len(data) >= os.path.getsize(f):
        continue
    new_rel = rel.rsplit('.', 1)[0] + '.webp'
    if new_rel != rel:
        new_path = ROOT + '/' + new_rel
        os.makedirs(os.path.dirname(new_path), exist_ok=True)
        if os.path.exists(new_path) and new_path != f:
            continue
        with open(new_path, 'wb') as fh:
            fh.write(data)
        os.remove(f)
        mapping[rel] = new_rel
    else:
        with open(f, 'wb') as fh:
            fh.write(data)

sz_after = sum(os.path.getsize(f) for f in glob.glob(ROOT + '/**/*', recursive=True)
               if os.path.isfile(f))
print(f'size {sz_before/1048576:.1f}MB -> {sz_after/1048576:.1f}MB')
print('renamed files:', len(mapping))
json.dump(mapping, open('tmp/image_rename_map_v85.json', 'w', encoding='utf-8'), ensure_ascii=False)

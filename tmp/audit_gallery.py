"""Audit each product page gallery: thumbs vs images in the SAME lb dir as first thumb.
Only product-specific dirs ending in /lb are compared; shared dirs (all-products, led-street, etc.) are skipped."""
import glob, os, re, collections
from urllib.parse import unquote

rows = []
for f in sorted(glob.glob('product/*.html')):
    f = f.replace('\\', '/')
    s = open(f, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<div class="gallery-thumbs"[^>]*>(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
    if not m:
        m = re.search(r'<div class="gallery-thumbs"[^>]*>(.*?)</div>', s, re.S)
    if not m:
        rows.append((f, None, 0, 0, 'NO_GALLERY', ''))
        continue
    block = m.group(1)
    thumbs = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', block)]
    if not thumbs:
        rows.append((f, None, 0, 0, 'NO_THUMBS', ''))
        continue
    lbdir = os.path.dirname(thumbs[0])
    if not lbdir.endswith('/lb'):
        rows.append((f, lbdir, len(thumbs), 0, 'SHARED', ''))
        continue
    disk = []
    dp = 'assets/images/' + lbdir
    if os.path.isdir(dp):
        disk = [lbdir + '/' + x for x in os.listdir(dp)
                if x.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]
    rel = [os.path.basename(x) for x in thumbs if os.path.dirname(x) == lbdir]
    tset = set(x.rsplit('.', 1)[0] for x in rel)
    dset = set(os.path.basename(x).rsplit('.', 1)[0] for x in disk)
    missing = dset - tset
    extra = tset - dset
    status = 'OK' if not missing and not extra else 'MISMATCH'
    rows.append((f, lbdir, len(thumbs), len(disk), status,
                 'missing=' + ','.join(sorted(missing)) + ' extra=' + ','.join(sorted(extra))))

print('total pages:', len(rows))
cnt = collections.Counter(r[4] for r in rows)
print('status:', dict(cnt))
print('--- lb dir mismatches (excluding shared) ---')
for r in rows:
    if r[4] == 'MISMATCH':
        print(r[0], '|', r[1], '| thumbs', r[2], 'disk', r[3], '|', r[5])

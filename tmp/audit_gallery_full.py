"""Full audit: find product pages where og:image or disk lb images are missing from gallery.
Uses og:image as canonical first image signal (it was 1.jpg in all affected pages)."""
import glob, os, re, collections
from urllib.parse import unquote

rows = []
for f in sorted(glob.glob('product/*.html')):
    f = f.replace('\\', '/')
    s = open(f, encoding='utf-8', errors='ignore').read()
    # canonical og image
    ogm = re.search(r'<meta property="og:image" content="([^"]+)"', s)
    og = unquote(ogm.group(1).split('/assets/images/')[-1]) if ogm else None
    # gallery thumbs
    m = re.search(r'<div class="gallery-thumbs"[^>]*>(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
    if not m:
        m = re.search(r'<div class="gallery-thumbs"[^>]*>(.*?)</div>', s, re.S)
    thumbs = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1))] if m else []
    thumbnames = [os.path.basename(x) for x in thumbs]
    # main image
    mainm = re.search(r'<img id="productMainImg" src="\.\./assets/images/([^"]+)"', s)
    mainname = os.path.basename(unquote(mainm.group(1))) if mainm else None
    # primary lb dir (from og path, else first thumb)
    ogdir = os.path.dirname(og) if og and '/' in og else None
    lbdir = ogdir if ogdir and ogdir.endswith('/lb') else (os.path.dirname(thumbs[0]) if thumbs else None)
    # disk images in that dir
    disk = []
    if lbdir and os.path.isdir('assets/images/' + lbdir):
        disk = [x for x in os.listdir('assets/images/' + lbdir) if x.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]
    # normalize stems
    def stem(x): return os.path.splitext(x)[0]
    tset = set(stem(x) for x in thumbnames)
    dset = set(stem(x) for x in disk)
    ogmiss = og and stem(og) not in tset
    dismis = dset - tset if dset else set()
    if ogmiss or dismis:
        rows.append((f, lbdir, og, mainname, len(thumbs), 'ogNotInThumbs=' + str(bool(ogmiss)),
                     'diskMissing=' + ','.join(sorted(dismis))))

print('pages with issues:', len(rows))
for r in rows:
    print(r[0], '| dir', r[1], '| og', r[2], 'main', r[3], 'thumbs', r[4], '|', r[5], '|', r[6][:200])

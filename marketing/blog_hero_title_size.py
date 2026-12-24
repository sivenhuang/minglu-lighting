#!/usr/bin/env python3
"""Keep every blog hero H1 within two lines on desktop (idempotent)."""
import glob
import re

MARK_START = '/* === Blog hero title sizing === */'
MARK_END = '/* === /Blog hero title sizing === */'
RULE = """/* === Blog hero title sizing === */
body .page-hero h1 { font-size: clamp(1.35rem, 2.5vw, 2.1rem); font-weight: 800; line-height: 1.28; letter-spacing: -.015em; margin-bottom: 14px; }
body .page-hero p { font-size: 1.05rem; }
/* === /Blog hero title sizing === */"""

BLOCK = re.compile(re.escape(MARK_START) + r'.*?' + re.escape(MARK_END), re.S)


def main():
    files = sorted(glob.glob('blog/*.html'))
    changed = 0
    for path in files:
        orig = open(path, encoding='utf-8', newline='').read()
        s = orig.replace('\r\n', '\n')
        if not re.search(r'<section class="page-hero">\s*<div class="container">\s*<h1>', s, re.S):
            raise RuntimeError(path + ': page-hero H1 未命中')
        if BLOCK.search(s):
            new = BLOCK.sub(lambda _: RULE, s, count=1)
        else:
            m = re.search(r'</style>', s)
            if not m:
                raise RuntimeError(path + ': </style> 未命中')
            new = s[:m.start()] + '\n' + RULE + '\n' + s[m.start():]
        if new != orig.replace('\r\n', '\n'):
            open(path, 'w', encoding='utf-8', newline='\n').write(new)
            changed += 1
    print('blogs: %d, changed: %d' % (len(files), changed))


if __name__ == '__main__':
    main()

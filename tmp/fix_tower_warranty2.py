fixes = {
    'product/p98.html': [
        ('certified and come with a 1-year warranty', 'certified and comes with a 1-year warranty'),
        ('certified and come with a <strong>1-year warranty</strong>', 'certified and comes with a <strong>1-year warranty</strong>'),
        ('<div class="pfq-answer">The Solar is <strong>RoHS', '<div class="pfq-answer">The Solar light tower is <strong>RoHS'),
    ],
    'product/p154.html': [
        ('certified and come with a 1-year warranty', 'certified and comes with a 1-year warranty'),
        ('certified and come with a <strong>1-year warranty</strong>', 'certified and comes with a <strong>1-year warranty</strong>'),
        ('<div class="pfq-answer">The Solar is <strong>RoHS', '<div class="pfq-answer">The XY-350 is <strong>RoHS'),
    ],
}

for path, pairs in fixes.items():
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('!! miss', path, old[:50])
        s = s.replace(old, new)
    open(path, 'w', encoding='utf-8', newline='').write(s)
    print(path, 'ok')

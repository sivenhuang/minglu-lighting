# -*- coding: utf-8 -*-
"""按产品圈中文本审查表写回页面文本。

用法：
    python marketing/apply_circled_edits.py          # dry-run
    python marketing/apply_circled_edits.py --apply  # 写入
"""
import re, os, glob, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, 'output', '产品圈中文本审查表-2026-12-09.xlsx')
FIELDS = ['卡片标题', '卡片描述', 'Hero 标题', 'Hero 副标题', '详情标题', 'About 小标题', '概述段落']

CARD_PATS = {
    '卡片标题': r'(class="product-card-title"[^>]*>)([^<]*)(</a>)',
    '卡片描述': r'(class="product-card-overlay"><p>)(.*?)(</p>)',
}
PAGE_PATS = {
    'Hero 标题': r'(<section class="page-hero">.*?<h1[^>]*>)([^<]*)(</h1>)',
    'Hero 副标题': r'(<section class="page-hero">.*?</h1>\s*<p>)([^<]*)(</p>)',
    '详情标题': r'(<h2 class="product-title-detail">)([^<]*)(</h2>)',
    'About 小标题': r'(<h2 class="section-title">About the )([^<]*)(</h2>)',
    '概述段落': r'(<p class="overview-intro">)(.*?)(</p>)',
}


def esc(v):
    """裸 & 转义为实体，避免破坏 HTML。已解码文本写回需转义。"""
    return re.sub(r'&(?!amp;|lt;|gt;|quot;|nbsp;|deg;|times;|#\d+;)', '&amp;', v)


def load_edits():
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    out = []
    for sn in ['太阳能产品圈中文本', '非太阳能产品圈中文本']:
        ws = wb[sn]
        hdr = [c.value for c in ws[1]]
        idx = {h: i for i, h in enumerate(hdr)}
        for r in ws.iter_rows(min_row=2, values_only=True):
            for f in FIELDS:
                v = r[idx['更正_' + f]]
                if v is None or not str(v).strip():
                    continue
                out.append((r[idx['产品ID']], f, str(v)))
    return out


def find_card_file(pid):
    for f in glob.glob(os.path.join(ROOT, 'category', '*.html')) + glob.glob(os.path.join(ROOT, '*.html')):
        s = open(f, encoding='utf-8', errors='ignore').read()
        if re.search(r'(?:\.\./)?product/' + re.escape(pid) + r'\.html', s) and 'product-card-title' in s:
            return f
    return None


def replace_card(s, pid, field, newval):
    """定位 pid 所属卡片块，块内精确替换一次。"""
    pat = CARD_PATS[field]
    out = []
    pos = 0
    changed = 0
    card_re = re.compile(r'<div class="product-card">')
    for m in card_re.finditer(s):
        start = m.start()
        if start < pos:
            continue
        nxt = card_re.search(s, m.end())
        end = nxt.start() if nxt else len(s)
        block = s[start:end]
        if not re.search(r'(?:\.\./)?product/' + re.escape(pid) + r'\.html', block):
            out.append(s[pos:start])
            pos = start
            continue
        block2, k = re.subn(pat, lambda mm: mm.group(1) + esc(newval) + mm.group(3), block, count=1)
        if k:
            changed += 1
        out.append(s[pos:start])
        out.append(block2)
        pos = end
    out.append(s[pos:])
    return ''.join(out), changed


def replace_page(s, field, newval):
    pat = PAGE_PATS[field]
    s2, k = re.subn(pat, lambda mm: mm.group(1) + esc(newval) + mm.group(3), s, count=1, flags=re.S)
    return s2, k


def main():
    apply = '--apply' in sys.argv
    edits = load_edits()
    changed_files = {}
    problems = []
    changes = 0

    for pid, field, val in edits:
        if field in CARD_PATS:
            f = find_card_file(pid)
            if not f:
                problems.append((pid, field, '无卡片文件'))
                continue
        else:
            f = os.path.join(ROOT, 'product', pid + '.html')
        if f not in changed_files:
            changed_files[f] = open(f, encoding='utf-8', errors='ignore').read()
        s = changed_files[f]
        if field in CARD_PATS:
            s2, k = replace_card(s, pid, field, val)
        else:
            s2, k = replace_page(s, field, val)
        if k != 1:
            problems.append((pid, field, '命中 %d 次' % k))
        else:
            changed_files[f] = s2
            changes += 1

    print('更正值:', len(edits), '命中:', changes, '异常:', len(problems))
    for x in problems[:20]:
        print('  ', x)

    if apply:
        n = 0
        for f, s in changed_files.items():
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(s)
            n += 1
        print('已写入文件:', n)
    else:
        print('DRY-RUN，未写入。加 --apply 执行。')


if __name__ == '__main__':
    main()

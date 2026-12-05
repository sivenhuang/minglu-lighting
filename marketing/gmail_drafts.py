#!/usr/bin/env python3
"""Write Minglu outreach emails directly into Gmail Drafts via IMAP.

No GUI, no typing. Each draft carries To / Subject / body / PDF attachment.
Drafts are NOT sent. User reviews in MailMaster and sends manually.

Usage:
  set GMAIL_APP_PASSWORD=xxxxxxxxxxxxxxxx
  python gmail_drafts.py --dry-run          # parse only, no connection
  python gmail_drafts.py --limit 1          # create 1 draft as a test
  python gmail_drafts.py                    # create all missing drafts
  python gmail_drafts.py --force            # ignore existing-draft check

Env:
  GMAIL_APP_PASSWORD  required for real runs (16-char Google app password)
  GMAIL_USER          optional, default minglulighting@gmail.com
"""
import argparse
import imaplib
import json
import os
import re
import ssl
import sys
import time
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '_review_all.json')
PDF = r'E:\报价表\Product Catalog 中性.pdf'
ATTACH_NAME = 'Minglu-Lighting-Product-Catalog.pdf'
USER = os.environ.get('GMAIL_USER', 'minglulighting@gmail.com')
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')

SIGNATURE_HTML = """\
<p style="margin:24px 0 0 0">Best regards,</p>
<p style="margin:12px 0 0 0;font-size:16px;font-weight:600">Siven</p>
<p style="margin:8px 0 0 0;font-size:12px;line-height:1.75;color:#333333">
<span style="color:#f59e0b">Direct line (WhatsApp):</span>
<a href="https://wa.me/8618098910947" style="color:#1a73e8">wa.me/8618098910947</a><br>
<span style="color:#f59e0b">Email:</span>
<a href="mailto:minglulighting@gmail.com" style="color:#1a73e8">minglulighting@gmail.com</a><br>
Shenzhen minglu lighting co.,ltd.<br>
<span style="color:#f59e0b">Add:</span> 5F, Building 2, No.12, Xichong East Road,
Henglan Town, Zhongshan City, Guangdong Province, China<br>
<span style="color:#f59e0b">Web:</span>
<a href="https://www.minglulighting.com" style="color:#1a73e8">www.minglulighting.com</a><br>
<span style="color:#f59e0b">Mobile:</span>
<a href="https://wa.me/8618098910947" style="color:#1a73e8">+86 18098910947</a> (WhatsApp/WeChat)
</p>"""

SIG_TEXT = """\
Best regards,

Siven
Direct line (WhatsApp): wa.me/8618098910947 | Email: minglulighting@gmail.com
Shenzhen minglu lighting co.,ltd.
Add: 5F, Building 2, No.12, Xichong East Road, Henglan Town, Zhongshan City, Guangdong Province, China
Web: www.minglulighting.com
Mobile: +86 18098910947 (WhatsApp/WeChat)"""


def load_targets():
    with open(DATA, encoding='utf-8') as fh:
        rows = json.load(fh)
    out = []
    for c in rows:
        if c.get('developed') or not c.get('email'):
            continue
        letter = (c.get('ltr_email') or '').strip()
        if not letter:
            continue
        lines = letter.split('\n')
        subject = lines[0]
        if subject.lower().startswith('subject:'):
            subject = subject.split(':', 1)[1].strip()
        body = '\n'.join(lines[1:]).strip('\n')
        if not subject or not body:
            continue
        out.append({'company': c['company'], 'email': c['email'].lower().strip(),
                    'subject': subject, 'body': body})
    return out


INTRO_LINE = 'Siven, Minglu Lighting, Shenzhen, China.'


def text_to_html(body):
    # Blank lines in the source become paragraph breaks. The intro line keeps
    # extra breathing room before and after, matching the plain-text version.
    paras = [p.strip() for p in body.split('\n') if p.strip()]
    parts = []
    for p in paras:
        if p == INTRO_LINE:
            parts.append(f'<p style="margin:20px 0 20px 0">{p}</p>')
        else:
            parts.append(f'<p style="margin:0 0 12px 0">{p}</p>')
    html = ''.join(parts)
    return ('<html><body style="font-family:Arial,Helvetica,sans-serif;'
            'font-size:14px;color:#222222;line-height:1.6">'
            + html + SIGNATURE_HTML + '</body></html>')


def build_message(rec, pdf_bytes):
    msg = EmailMessage()
    msg['From'] = formataddr(('Siven', USER))
    msg['To'] = rec['email']
    msg['Subject'] = rec['subject']
    msg['Date'] = formatdate(localtime=True)
    msg['Message-ID'] = make_msgid(domain='minglulighting.com')
    msg.set_content(rec['body'] + '\n\n' + SIG_TEXT)
    msg.add_alternative(text_to_html(rec['body']), subtype='html')
    if pdf_bytes:
        msg.add_attachment(pdf_bytes, maintype='application', subtype='pdf',
                           filename=ATTACH_NAME)
    return msg


def drafts_mailbox(M):
    typ, boxes = M.list()
    names = []
    for raw in boxes or []:
        line = raw.decode('utf-8', 'ignore') if isinstance(raw, bytes) else str(raw)
        m = re.search(r'"([^"]*)"\s*$', line)
        name = m.group(1) if m else line.split()[-1]
        names.append((name, line))
    for name, line in names:
        if '\\Drafts' in line or name.lower() in ('drafts', '[gmail]/drafts'):
            return name
    return '[Gmail]/Drafts'


def find_uids(M, box, rec):
    """Find drafts by subject + recipient. Gmail rewrites headers on APPEND,
    so matching must stay fuzzy."""
    try:
        typ, data = M.search(None, 'SUBJECT', '"%s"' % rec['subject'].replace('"', ''))
        if typ != 'OK':
            return []
        out = []
        for uid in data[0].split()[-20:]:
            typ, parts = M.fetch(uid, '(BODY.PEEK[HEADER.FIELDS (TO SUBJECT)])')
            if typ != 'OK':
                continue
            head = b''.join(p[1] for p in parts if isinstance(p, tuple))
            h = head.decode('utf-8', 'ignore').lower()
            if rec['email'].lower() in h and rec['subject'].lower()[:40] in h:
                out.append(uid)
        return out
    except Exception:
        return []


def exists(M, box, rec):
    return bool(find_uids(M, box, rec))


def mark_draft_flag(M, box, rec):
    """Gmail strips \\Draft on APPEND. Some IMAP clients (MailMaster) only
    list messages carrying that flag, so add it back explicitly."""
    for uid in find_uids(M, box, rec):
        try:
            M.store(uid, '+FLAGS', r'(\Draft)')
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--no-attachment', action='store_true')
    ap.add_argument('--eml', default='', help='write one sample message as .eml, no IMAP login')
    args = ap.parse_args()

    targets = load_targets()
    print('targets: %d' % len(targets))
    for i, t in enumerate(targets[:5], 1):
        print('  %d) %s | %s | %s' % (i, t['company'][:34], t['email'], t['subject'][:64]))

    if args.dry_run:
        print('dry-run only, no connection made.')
        return 0

    if args.eml:
        rec = targets[0]
        pdf_bytes = b''
        if not args.no_attachment:
            if not os.path.exists(PDF):
                print('ERROR: attachment not found: %s' % PDF, file=sys.stderr)
                return 2
            with open(PDF, 'rb') as fh:
                pdf_bytes = fh.read()
            print('attachment: %.2f MB' % (len(pdf_bytes) / 1024 / 1024))
        msg = build_message(rec, pdf_bytes)
        out = args.eml
        if not os.path.isabs(out):
            out = os.path.join(HERE, out)
        with open(out, 'wb') as fh:
            fh.write(msg.as_bytes())
        print('WROTE %s (%.2f MB)' % (out, os.path.getsize(out) / 1024 / 1024))
        print('  To      : %s' % rec['email'])
        print('  Subject : %s' % rec['subject'])
        print('  Company : %s' % rec['company'])
        print('  Lines   : %d' % len(rec['body'].split('\n')))
        return 0

    if not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD is not set.', file=sys.stderr)
        return 2
    if not os.path.exists(PDF) and not args.no_attachment:
        print('ERROR: attachment not found: %s' % PDF, file=sys.stderr)
        return 2

    pdf_bytes = b''
    if not args.no_attachment:
        with open(PDF, 'rb') as fh:
            pdf_bytes = fh.read()
        print('attachment: %.2f MB' % (len(pdf_bytes) / 1024 / 1024))

    ctx = ssl.create_default_context()
    M = imaplib.IMAP4_SSL('imap.gmail.com', 993, ssl_context=ctx)
    M.login(USER, PASSWORD)
    box = drafts_mailbox(M)
    print('drafts mailbox:', box)
    M.select('"%s"' % box)

    done = skipped = failed = 0
    for i, rec in enumerate(targets, 1):
        if args.limit and done >= args.limit:
            break
        if not args.force and exists(M, box, rec):
            skipped += 1
            print('  [skip] %s already drafted' % rec['company'][:32])
            continue
        try:
            msg = build_message(rec, pdf_bytes)
            raw = msg.as_bytes()
            typ, resp = M.append('"%s"' % box, '\\Draft',
                                 imaplib.Time2Internaldate(time.time()), raw)
            if typ != 'OK':
                raise RuntimeError(resp)
            mark_draft_flag(M, box, rec)
            done += 1
            print('  [%d/%d] %s -> %s' % (done, len(targets), rec['company'][:32], rec['email']))
        except Exception as exc:
            failed += 1
            print('  [FAIL] %s: %s' % (rec['company'][:32], exc))
            time.sleep(1)

    try:
        M.close()
    except Exception:
        pass
    M.logout()
    print('created=%d skipped=%d failed=%d total=%d' % (done, skipped, failed, len(targets)))
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

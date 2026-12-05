#!/usr/bin/env python3
"""Wait out Gmail IMAP throttling, then delete the 34 already-sent drafts.

Probes IMAP every 90s. Once connected, single-pass scans all drafts, matches
recipients against _batch1_log.json (34 sent), and expunges only those.
Safety: default dry-run unless --confirm. Prints exactly what it will delete.
"""
import argparse
import imaplib
import json
import os
import re
import socket
import ssl
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, '_batch1_log.json')
USER = os.environ.get('GMAIL_USER', 'minglulighting@gmail.com')
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')


def probe():
    try:
        s = socket.create_connection(('imap.gmail.com', 993), timeout=12)
        s.close()
        return True
    except Exception:
        return False


def connect():
    ctx = ssl.create_default_context()
    m = imaplib.IMAP4_SSL('imap.gmail.com', 993, ssl_context=ctx, timeout=25)
    m.login(USER, PASSWORD)
    return m


def drafts_box(m):
    typ, boxes = m.list()
    for raw in boxes or []:
        line = raw.decode('utf-8', 'ignore') if isinstance(raw, bytes) else str(raw)
        mm = re.search(r'"([^"]*)"\s*$', line)
        name = mm.group(1) if mm else line.split()[-1]
        if '\\Drafts' in line or name.lower() in ('drafts', '[gmail]/drafts'):
            return name
    return '[Gmail]/Drafts'


def scan(m):
    typ, data = m.search(None, 'ALL')
    ids = data[0].split()
    result = {}
    for i in range(0, len(ids), 30):
        chunk = ids[i:i + 30]
        typ, parts = m.fetch(b','.join(chunk),
                             '(BODY.PEEK[HEADER.FIELDS (TO SUBJECT)])')
        if typ != 'OK':
            continue
        for p in parts:
            if not isinstance(p, tuple):
                continue
            head = p[1].decode('utf-8', 'ignore')
            uid = p[0].split()[0] if isinstance(p[0], bytes) else None
            tos = [x.lower() for x in re.findall(
                r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', head)]
            if uid and tos:
                for e in tos:
                    result.setdefault(e, []).append(uid)
    return ids, result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirm', action='store_true')
    ap.add_argument('--max-wait', type=int, default=20, help='minutes')
    args = ap.parse_args()

    if not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD not set', file=sys.stderr)
        return 2
    sent = json.load(open(LOG, encoding='utf-8'))
    sent_emails = set(e.lower().strip() for e in sent)
    print('sent recipients to delete: %d' % len(sent_emails), flush=True)

    deadline = time.time() + args.max_wait * 60
    while time.time() < deadline:
        if not probe():
            print('[%s] IMAP throttled, retry in 90s' % time.strftime('%H:%M:%S'),
                  flush=True)
            time.sleep(90)
            continue
        try:
            m = connect()
        except Exception as exc:
            print('[%s] login failed: %s, retry in 90s'
                  % (time.strftime('%H:%M:%S'), str(exc)[:60]), flush=True)
            time.sleep(90)
            continue

        box = drafts_box(m)
        m.select('"%s"' % box)
        ids, drafts = scan(m)
        print('[%s] connected: %d drafts total, %d unique recipients'
              % (time.strftime('%H:%M:%S'), len(ids), len(drafts)), flush=True)

        to_delete = []
        for e in sent_emails:
            to_delete.extend(drafts.get(e, []))
        matched = sum(1 for e in sent_emails if e in drafts)
        print('sent recipients found in drafts: %d/%d' % (matched, len(sent_emails)),
              flush=True)
        print('draft UIDs to delete: %d' % len(to_delete), flush=True)

        if args.confirm and to_delete:
            for i in range(0, len(to_delete), 30):
                m.store(b','.join(to_delete[i:i + 30]), '+FLAGS', r'(\Deleted)')
            m.expunge()
            print('EXPUNGED %d drafts' % len(to_delete), flush=True)
            ids2, drafts2 = scan(m)
            left = sum(1 for e in sent_emails if e in drafts2)
            print('VERIFY: %d drafts remain, %d sent-recipient drafts left'
                  % (len(ids2), left), flush=True)
            m.logout()
            return 0 if left == 0 else 1
        else:
            print('DRY-RUN only. Pass --confirm to delete.', flush=True)
            m.logout()
            return 0

    print('TIMEOUT: IMAP never recovered within %d min' % args.max_wait, flush=True)
    return 3


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Delete Gmail drafts whose recipients were successfully SENT in batch 1.

Reads recipients live from _batch1_log.json (populated by send_batch.py).
Only deletes drafts in [Gmail]/Drafts whose To exactly matches a sent recipient.
Default is dry-run; --confirm performs expunge.

Usage:
  GMAIL_APP_PASSWORD=xxxxxxxx python delete_sent_drafts.py            # dry-run
  GMAIL_APP_PASSWORD=xxxxxxxx python delete_sent_drafts.py --confirm  # delete
"""
import argparse
import imaplib
import json
import os
import re
import ssl
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, '_batch1_log.json')
USER = os.environ.get('GMAIL_USER', 'minglulighting@gmail.com')
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')


def load_sent():
    d = json.load(open(LOG, encoding='utf-8'))
    return [(e.lower().strip(), v.get('company', '')) for e, v in d.items()]


def drafts_mailbox(M):
    typ, boxes = M.list()
    for raw in boxes or []:
        line = raw.decode('utf-8', 'ignore') if isinstance(raw, bytes) else str(raw)
        m = re.search(r'"([^"]*)"\s*$', line)
        name = m.group(1) if m else line.split()[-1]
        if '\\Drafts' in line or name.lower() in ('drafts', '[gmail]/drafts'):
            return name
    return '[Gmail]/Drafts'


def scan_all_drafts(M):
    """Single-pass scan: return {email_lower: [uid,...]} for all drafts."""
    typ, data = M.search(None, 'ALL')
    if typ != 'OK':
        return {}
    ids = data[0].split()
    result = {}
    for i in range(0, len(ids), 30):
        chunk = ids[i:i + 30]
        typ, parts = M.fetch(b','.join(chunk),
                             '(BODY.PEEK[HEADER.FIELDS (TO SUBJECT)])')
        if typ != 'OK':
            continue
        cur_uid = None
        for p in parts:
            if isinstance(p, tuple):
                head = p[1].decode('utf-8', 'ignore')
                m = re.match(r'^\s*(\d+)\s', head)
                # Gmail FETCH tuples include uid bytes in p[0]
                cur_uid = p[0].split()[0] if isinstance(p[0], bytes) else None
                tos = [x.lower() for x in re.findall(
                    r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', head)]
                if cur_uid and tos:
                    for e in tos:
                        result.setdefault(e, []).append(cur_uid)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirm', action='store_true')
    args = ap.parse_args()

    sent = load_sent()
    print('sent recipients in log: %d' % len(sent))
    if not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD not set.', file=sys.stderr)
        return 2

    ctx = ssl.create_default_context()
    M = None
    for attempt in range(1, 8):
        try:
            M = imaplib.IMAP4_SSL('imap.gmail.com', 993, ssl_context=ctx, timeout=20)
            M.login(USER, PASSWORD)
            print('IMAP connected (attempt %d)' % attempt, flush=True)
            break
        except Exception as exc:
            print('IMAP connect attempt %d failed: %s' % (attempt, str(exc)[:60]),
                  flush=True)
            M = None
            time.sleep(5)
    if M is None:
        print('ERROR: could not connect to IMAP after retries', file=sys.stderr)
        return 3
    box = drafts_mailbox(M)
    print('drafts mailbox:', box)
    M.select('"%s"' % box)

    all_drafts = scan_all_drafts(M)
    print('scanned recipient map: %d emails' % len(all_drafts))

    total = 0
    to_delete = []
    for email, company in sent:
        uids = all_drafts.get(email, [])
        total += len(uids)
        if uids:
            print('  %-40s -> %d draft(s) | %s' % (email, len(uids), company[:30]))
            to_delete.extend(uids)
    if args.confirm and to_delete:
        # delete in chunks to keep command short
        for i in range(0, len(to_delete), 30):
            M.store(b','.join(to_delete[i:i + 30]), '+FLAGS', r'(\Deleted)')
        M.expunge()
        print('EXPUNGED %d draft(s)' % len(to_delete))
    elif not args.confirm:
        print('DRY-RUN only. Pass --confirm to delete %d draft(s).' % total)

    M.logout()
    return 0


if __name__ == '__main__':
    sys.exit(main())

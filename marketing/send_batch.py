#!/usr/bin/env python3
"""Send batch 1 (50%) of the 68 clean outreach drafts via Gmail SMTP.

- Source queue: _clean_queue.json (68 clean, no historical send, no dup email)
- Balanced split across regions, first 34 = batch 1 (today), rest = batch 2 (tomorrow)
- Idempotent: _batch1_log.json records each successfully sent recipient
- Deletes the matching Gmail draft after a successful send (avoids duplicates)
- Password passed ONLY as env var GMAIL_APP_PASSWORD (never written to disk)

Usage:
  GMAIL_APP_PASSWORD=xxxxxxxx python send_batch.py            # dry-run, list batch 1
  GMAIL_APP_PASSWORD=xxxxxxxx python send_batch.py --confirm  # really send
  GMAIL_APP_PASSWORD=xxxxxxxx python send_batch.py --confirm --limit 1
"""
import argparse
import imaplib
import json
import os
import smtplib
import ssl
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmail_drafts as G

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(HERE, '_clean_queue.json')
LOG = os.path.join(HERE, '_batch1_log.json')
PDF = G.PDF
USER = G.USER
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')
BATCH_SIZE = 34


def load_queue():
    with open(QUEUE, encoding='utf-8') as fh:
        rows = json.load(fh)
    out = []
    for c in rows:
        letter = (c.get('ltr_email') or '').strip()
        if not letter:
            continue
        lines = letter.split('\n')
        subj = lines[0]
        if subj.lower().startswith('subject:'):
            subj = subj.split(':', 1)[1].strip()
        body = '\n'.join(lines[1:]).strip('\n')
        if not subj or not body:
            continue
        out.append({'company': c['company'], 'email': c['email'].lower().strip(),
                    'subject': subj, 'body': body,
                    'region': c.get('region', ''), 'country': c.get('country', '')})
    return out


def balanced_split(records, n):
    """Round-robin across regions so each batch covers all regions."""
    groups = defaultdict(list)
    for r in records:
        groups[r['region']].append(r)
    result, i = [], 0
    while len(result) < n:
        added = False
        for region in sorted(groups):
            if i < len(groups[region]):
                result.append(groups[region][i])
                added = True
                if len(result) >= n:
                    break
        if not added:
            break
        i += 1
    return result


def load_log():
    if not os.path.exists(LOG):
        return {}
    with open(LOG, encoding='utf-8') as fh:
        return json.load(fh)


def save_log(log):
    with open(LOG, 'w', encoding='utf-8') as fh:
        json.dump(log, fh, ensure_ascii=False, indent=2)


def delete_draft(rec):
    """Remove the matching Gmail draft after a successful SMTP send."""
    m = imaplib.IMAP4_SSL('imap.gmail.com', 993,
                          ssl_context=ssl.create_default_context(), timeout=45)
    m.login(USER, PASSWORD)
    box = G.drafts_mailbox(m)
    m.select('"%s"' % box)
    uids = G.find_uids(m, box, rec)
    for uid in uids:
        m.store(uid, '+FLAGS', r'(\Deleted)')
    if uids:
        m.expunge()
    m.logout()
    return len(uids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirm', action='store_true')
    ap.add_argument('--interval', type=int, default=20, help='seconds between emails')
    ap.add_argument('--limit', type=int, default=0, help='cap number sent this run')
    ap.add_argument('--no-delete', action='store_true',
                    help='skip draft deletion (use when IMAP is unreachable)')
    args = ap.parse_args()

    queue = load_queue()
    log = load_log()
    # Skip recipients already sent in earlier batches before splitting.
    pending = [r for r in queue if r['email'] not in log]
    batch = balanced_split(pending, BATCH_SIZE)

    if args.confirm and not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD not set', file=sys.stderr)
        return 2
    if args.confirm and not os.path.exists(PDF):
        print('ERROR: attachment not found: %s' % PDF, file=sys.stderr)
        return 2

    print('queue=%d batch1=%d already_sent=%d' % (len(queue), len(batch), len(log)))
    for i, r in enumerate(batch, 1):
        status = 'SENT' if r['email'] in log else 'pending'
        print('  %2d) [%-7s] %-38s | %-8s | %s'
              % (i, status, r['email'], r['region'], r['company'][:32]))

    if not args.confirm:
        print('\nDRY RUN only - no email sent. Use --confirm with GMAIL_APP_PASSWORD set.')
        return 0

    with open(PDF, 'rb') as fh:
        pdf_bytes = fh.read()
    print('\nattachment: %.2f MB' % (len(pdf_bytes) / 1024 / 1024), flush=True)

    ctx = ssl.create_default_context()
    done = skip = fail = 0
    for i, rec in enumerate(batch, 1):
        if args.limit and done >= args.limit:
            break
        if rec['email'] in log:
            skip += 1
            print('  [skip] already sent: %s' % rec['email'], flush=True)
            continue
        try:
            msg = G.build_message(rec, pdf_bytes)
            with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ctx, timeout=90) as s:
                s.login(USER, PASSWORD)
                s.send_message(msg)
            log[rec['email']] = {'company': rec['company'], 'subject': rec['subject'],
                                 'sent_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                 'region': rec['region'], 'batch': 1}
            save_log(log)
            done += 1
            print('  [%d/%d] SENT %s -> %s'
                  % (done, len(batch) - len(log) + done, rec['company'][:28], rec['email']),
                  flush=True)
            if not args.no_delete:
                try:
                    d = delete_draft(rec)
                    print('        draft deleted: %d' % d, flush=True)
                except Exception as exc:
                    print('        WARN draft delete failed: %s' % str(exc)[:80], flush=True)
            else:
                print('        draft deletion DEFERRED (--no-delete)', flush=True)
            if i < len(batch):
                time.sleep(args.interval)
        except Exception as exc:
            fail += 1
            print('  [FAIL] %s: %s' % (rec['email'], str(exc)[:140]), flush=True)
            time.sleep(3)

    print('DONE sent=%d skipped=%d failed=%d' % (done, skip, fail), flush=True)
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

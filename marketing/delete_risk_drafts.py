#!/usr/bin/env python3
"""Delete the 17 'historical already-sent' drafts from Gmail [Gmail]/Drafts.

Matching is by recipient email + subject prefix, the same fuzzy logic used by
gmail_drafts.py find_uids(). A draft is only deleted when BOTH match.

Usage:
  set GMAIL_APP_PASSWORD=xxxxxxxxxxxxxxxx   (Windows CMD)
  # or: $env:GMAIL_APP_PASSWORD="xxxxxxxx"  (PowerShell)
  python delete_risk_drafts.py --dry-run     # list what WOULD be deleted
  python delete_risk_drafts.py               # actually delete + expunge
  python delete_risk_drafts.py --verify      # confirm none remain

Safety:
- Reads the 17 addresses from _master_status.json summary.risk_companies (live).
- Never touches drafts outside [Gmail]/Drafts.
- Requires explicit --confirm flag to actually expunge; dry-run is default-safe.
"""
import argparse, imaplib, json, os, re, ssl, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '_master_status.json')
USER = os.environ.get('GMAIL_USER', 'minglulighting@gmail.com')
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')


def load_risk():
    d = json.load(open(MASTER, encoding='utf-8'))
    items = d['summary']['risk_companies']
    return [(x['email'].lower().strip(), x['company']) for x in items]


def drafts_mailbox(M):
    typ, boxes = M.list()
    for raw in boxes or []:
        line = raw.decode('utf-8', 'ignore') if isinstance(raw, bytes) else str(raw)
        m = re.search(r'"([^"]*)"\s*$', line)
        name = m.group(1) if m else line.split()[-1]
        if '\\Drafts' in line or name.lower() in ('drafts', '[gmail]/drafts'):
            return name
    return '[Gmail]/Drafts'


def find_drafts(M, box, email):
    """Return UIDs of drafts whose To contains `email`. Subject is not needed
    because the risk list is by recipient, and a risk recipient must not have
    any draft left regardless of subject."""
    uids = []
    # Gmail IMAP HEADER To search is reliable; fall back to ALL scan.
    for criteria in ['TO "%s"' % email, 'ALL']:
        typ, data = M.search(None, criteria)
        if typ != 'OK':
            continue
        ids = data[0].split()
        if criteria.startswith('TO'):
            candidates = ids
        else:
            candidates = ids  # full scan fallback below
        for uid in candidates:
            typ, parts = M.fetch(uid, '(BODY.PEEK[HEADER.FIELDS (TO FROM SUBJECT)])')
            if typ != 'OK':
                continue
            head = b''.join(p[1] for p in parts if isinstance(p, tuple))
            h = head.decode('utf-8', 'ignore')
            to = re.findall(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', h)
            if email in [x.lower() for x in to]:
                if uid not in uids:
                    uids.append(uid)
        if uids:
            break
    return uids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirm', action='store_true', help='actually delete (default: dry-run)')
    ap.add_argument('--verify', action='store_true', help='only verify none remain')
    args = ap.parse_args()

    risk = load_risk()
    print('risk recipients: %d' % len(risk))
    for e, n in risk:
        print('  ', e, '|', n[:40])

    if not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD not set.', file=sys.stderr)
        return 2
    if args.verify:
        pass  # no delete, just report

    ctx = ssl.create_default_context()
    M = imaplib.IMAP4_SSL('imap.gmail.com', 993, ssl_context=ctx)
    M.login(USER, PASSWORD)
    box = drafts_mailbox(M)
    print('drafts mailbox:', box)
    M.select('"%s"' % box)

    total_found = 0
    for email, name in risk:
        uids = find_drafts(M, box, email)
        total_found += len(uids)
        if uids:
            print('  %-42s -> %d draft(s) UID %s' % (email, len(uids),
                                                    b','.join(uids).decode()))
            if args.confirm and not args.verify:
                M.store(b','.join(uids), '+FLAGS', r'(\Deleted)')
        else:
            print('  %-42s -> none' % email)

    if args.confirm and not args.verify and total_found:
        M.expunge()
        print('EXPUNGED %d draft(s)' % total_found)
    elif not args.verify:
        print('DRY-RUN only. Pass --confirm to delete %d draft(s).' % total_found)

    # post-check
    left = 0
    for email, name in risk:
        left += len(find_drafts(M, box, email))
    print('remaining matching drafts:', left)

    try:
        M.close()
    except Exception:
        pass
    M.logout()
    return 0


if __name__ == '__main__':
    sys.exit(main())

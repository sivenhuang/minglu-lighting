#!/usr/bin/env python3
"""Retry the remaining un-sent batch-1 emails, waiting out Gmail SMTP throttling.

Probes SMTP every 60s; once reachable, runs send_batch.py --confirm --no-delete
(idempotent: only un-sent recipients are attempted). Caps at N attempts.
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PASSWORD = os.environ.get('GMAIL_APP_PASSWORD', '')


def smtp_ok():
    try:
        s = socket.create_connection(('smtp.gmail.com', 465), timeout=10)
        s.close()
        return True
    except Exception:
        return False


def main():
    if not PASSWORD:
        print('ERROR: GMAIL_APP_PASSWORD not set', file=sys.stderr)
        return 2
    max_wait_cycles = 20  # up to ~20 min
    for cycle in range(1, max_wait_cycles + 1):
        if smtp_ok():
            print('[%s] SMTP reachable, sending remaining...' % time.strftime('%H:%M:%S'),
                  flush=True)
            break
        print('[%s] SMTP throttled, waiting 60s (%d/%d)'
              % (time.strftime('%H:%M:%S'), cycle, max_wait_cycles), flush=True)
        time.sleep(60)
    else:
        print('SMTP never recovered. Aborting.', flush=True)
        return 1

    env = os.environ.copy()
    cmd = [sys.executable, '-u', 'send_batch.py', '--confirm', '--no-delete',
           '--interval', '30']
    r = subprocess.run(cmd, cwd=HERE, env=env)
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())

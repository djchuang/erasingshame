#!/usr/bin/env python3
"""Download any /wp-content/uploads files listed in scripts/media-manifest.txt that are
not yet in public/. Runs in GitHub Actions while the old WordPress site is still online.
Missing files are reported but never fail the build."""
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = os.environ.get("MEDIA_SOURCE", "https://erasingshame.com").rstrip("/")
UA = "Mozilla/5.0 (compatible; erasingshame-migration/1.0)"

paths = [p.strip() for p in (ROOT / "scripts/media-manifest.txt").read_text().splitlines() if p.strip()]
got = failed = 0
for p in paths:
    dest = ROOT / "public" / p.lstrip("/")
    if dest.exists() and dest.stat().st_size > 0:
        continue
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request(SOURCE + urllib.request.quote(p), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "")
            if "text/html" in ctype:
                raise RuntimeError(f"got HTML instead of a file ({ctype})")
            dest.write_bytes(data)
            got += 1
            break
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                failed += 1
                print(f"  could not fetch {p}: {e}", file=sys.stderr)
            time.sleep(1.5)
print(f"media: {got} downloaded, {failed} failed, {len(paths)} listed")

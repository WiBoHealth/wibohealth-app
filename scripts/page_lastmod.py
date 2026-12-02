"""Sitemap <lastmod> from what a page says, not from the day it was rebuilt (2026-12-02).

A <lastmod> tells Google which pages to crawl again. Stamping every page with the build date (as the fixed
PAGE_CONTENT_CHANGED dates did on 2026-11-23) tells it that ~4,600 pages changed at once, also when only the
template moved. This manifest keeps, per URL, a fingerprint of the page's indexable content (<title>, meta
description and the text of <main>, markup removed) and the date that fingerprint last changed:

- same fingerprint as last time -> the stored date stays;
- a new fingerprint -> today's date;
- a URL seen for the first time -> the generator's own date (review date and the like).
The generator's own date is also a floor: a newer review date always wins.

The manifest lives in scripts/page_lastmod.json (scripts/ is not deployed). Commit it with the pages.
Seed it from the live sitemaps before a first run:  python -X utf8 scripts/page_lastmod.py --seed
"""
import hashlib
import html as htmllib
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = Path(__file__).with_name('page_lastmod.json')
SITE = 'https://wibohealth.com'
TODAY = date.today().isoformat()


def fingerprint(page_html):
    """sha1 of the title, the meta description and the visible text of <main> (scripts, styles and tags removed)."""
    head, _, body = page_html.partition('</head>')
    title = re.search(r'<title[^>]*>(.*?)</title>', head, re.S)
    desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', head)
    main = re.search(r'<main\b.*?</main>', body, re.S)
    text = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', main.group(0) if main else body, flags=re.S | re.I)
    text = ' '.join(htmllib.unescape(re.sub(r'<[^>]+>', ' ', text)).split())
    parts = [title.group(1).strip() if title else '', desc.group(1) if desc else '', text]
    return hashlib.sha1('\n'.join(parts).encode('utf-8')).hexdigest()[:16]


class Manifest:
    def __init__(self):
        self.data = json.loads(PATH.read_text(encoding='utf-8')) if PATH.exists() else {}

    def lastmod(self, url, page_html, floor):
        """The date for <lastmod>: when this page's content last changed, never older than `floor`."""
        h = fingerprint(page_html)
        rec = self.data.get(url)
        if rec is None:
            rec = {'h': h, 'd': floor}
        elif rec['h'] != h:
            rec = {'h': h, 'd': TODAY}
        self.data[url] = rec
        return max(rec['d'], floor)

    def save(self):
        rows = [f'{json.dumps(u)}: {json.dumps(r, separators=(",", ":"))}' for u, r in sorted(self.data.items())]
        PATH.write_text('{\n' + ',\n'.join(rows) + '\n}\n', encoding='utf-8', newline='\n')     # one URL per line


def path_of(url):
    rest = url[len(SITE):].lstrip('/')
    return ROOT / (rest or 'index.html')


def seed(sitemaps):
    """Record the pages as they stand now with the <lastmod> the sitemaps already give them."""
    m = Manifest()
    ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    n = 0
    for name in sitemaps:
        for u in ET.parse(ROOT / name).getroot().findall('s:url', ns):
            loc, lm = u.find('s:loc', ns).text, u.find('s:lastmod', ns)
            page = path_of(loc)
            if lm is None or not page.exists():
                continue
            m.data[loc] = {'h': fingerprint(page.read_text(encoding='utf-8')), 'd': lm.text[:10]}
            n += 1
    m.save()
    print(f'page_lastmod: seeded {n} URLs from {", ".join(sitemaps)}')


if __name__ == '__main__':
    if '--seed' in sys.argv:
        seed(['sitemap-foods.xml', 'sitemap-supplements.xml'])
    else:
        print(__doc__)

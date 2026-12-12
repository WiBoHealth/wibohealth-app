"""Validate the JSON-LD of the live site pages.

Checks every <script type="application/ld+json"> block in foods.html, food-details.html, the
static food pages (foods/, en/foods/, nl/foods/), the supplement pages (supplements/, en/..., nl/...) and the
article pages (articles/, en/..., nl/...):
  - the block parses as JSON (an empty block is an error too)
  - no "Product" type (nor a schema.org Product subtype such as DietarySupplement, see PRODUCT_TYPES) anywhere, and no offers / aggregateRating / review / price fields
  - the food and supplement index pages (foods/index.html, ...) carry a CollectionPage
  - every static food page carries a MedicalWebPage with author (Dr. Wassim Habib) and publisher
  - every supplement, article and calculator page carries a MedicalWebPage authored by the WiBo Health organisation,
    cites its sources, and never names a personal reviewer (legal requirement for supplement and article content);
    the only exception is NAMED_AUTHOR_PAGES, which must carry Dr. Wassim Habib as Person author and reviewedBy
  - JSON-LD may be a single node or an @graph of nodes
  - an app node (MobileApplication, SoftwareApplication, WebApplication, VideoGame) must carry offers.price: Google and
    Bing ask a price (and a rating) for app markup, so an app that is not on sale gets no app node at all (2026-12-12)
  - every other deployed page (root pages and their en/nl/sv copies, Swedish supplements and calculators, legal and
    info pages; DEV_PAGES excepted) gets the general checks: valid JSON-LD, no Product type, no commerce field, no app
    without a price (2026-12-12: these ~280 pages were not scanned before)
It also scans the .js / .html sources for a schema "@type": "Product" built at runtime.

Usage: python scripts/validate_schema.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Articles the user explicitly chose to sign with the doctor's name (2026-10-20): Person author + reviewedBy instead of the organisation
# and the prediabetes guide (2026-10-22, second exception)
NAMED_AUTHOR_PAGES = {'diabetes/gestational-diabetes.html', 'en/diabetes/gestational-diabetes.html', 'nl/diabetes/zwangerschapsdiabetes.html',
                      'diabetes/prediabetes.html', 'en/diabetes/prediabetes.html', 'nl/diabetes/prediabetes.html',
                      'sv/diabetes/prediabetes.html', 'sv/diabetes/graviditetsdiabetes.html',   # Swedish versions (2026-10-23)
                      # the fatty liver guide (2026-10-27, third exception)
                      'articles/fatty-liver-and-visceral-fat.html', 'en/articles/fatty-liver-and-visceral-fat.html',
                      'nl/articles/fatty-liver-and-visceral-fat.html',
                      # the high blood pressure and insulin article (2026-10-30, fourth exception)
                      'articles/high-blood-pressure-sugar-insulin.html', 'en/articles/high-blood-pressure-sugar-insulin.html',
                      'nl/articles/hoge-bloeddruk-suiker-insuline.html',
                      # the fructose article (2026-10-31, fifth exception: medical review line by Dr. Wassim Habib)
                      'articles/fructose-fruit-vs-processed-sugar.html', 'en/articles/fructose-fruit-vs-processed-sugar.html',
                      'nl/articles/fructose-fruit-vs-bewerkte-suiker.html',
                      # the sugar gates article (2026-12-05, sixth exception: byline by Dr. Wassim Habib, as in the approved file)
                      'articles/sugar-gates-insulin-resistance.html', 'en/articles/sugar-gates-insulin-resistance.html',
                      'nl/articles/suikerpoorten-insulineresistentie.html'}
# every Swedish article is signed by Dr. Wassim Habib (decision 2026-10-23)
NAMED_AUTHOR_PAGES |= {f'sv/articles/{p.name}' for p in (ROOT / 'sv' / 'articles').glob('*.html')}
BANNED_KEYS = {'offers', 'aggregateRating', 'review', 'price', 'priceCurrency'}
LD_RE = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
# Product and its schema.org subtypes: Google checks every one of them against the Product snippet rules (offers,
# review or aggregateRating required), which an information site cannot give. DietarySupplement on the supplement
# pages (2026-10-22 to 2026-12-02) slipped past a check that knew only "Product".
PRODUCT_TYPES = {'Product', 'DietarySupplement', 'Drug', 'IndividualProduct', 'ProductModel', 'Vehicle',
                 'ProductCollection', 'ProductGroup', 'SomeProducts'}
RUNTIME_PRODUCT_RE = re.compile(r'["\']@type["\']\s*:\s*["\'](' + '|'.join(sorted(PRODUCT_TYPES)) + r')["\']')
# app types: allowed only with offers.price (see the docstring); the boodi app node was removed on 2026-12-12
APP_TYPES = {'MobileApplication', 'SoftwareApplication', 'WebApplication', 'VideoGame'}
RUNTIME_APP_RE = re.compile(r'["\']@type["\']\s*:\s*["\'](' + '|'.join(sorted(APP_TYPES)) + r')["\']')
# folders and files that are never deployed (.vercelignore) or are not site pages
SKIP_DIRS = {'.git', '.vercel', '.vscode', 'node_modules', 'drafts', 'scripts', 'scratchpad', 'screenshots',
             'WiboHealth-NEW', 'WiboHealthApp', 'wibo_health', 'C_', '__pycache__'}
SKIP_FILES = {'index-old-backup.html', 'screenshot-generator.html', 'feature-graphic.html'}


# foods pilot (branch foods-pilot-20, user decision 2026-12-09): these 20 foods are signed by the medical team,
# author and reviewedBy = the team Organization named in the visible review line; every other food page keeps the doctor
sys.path.insert(0, str(ROOT / 'scripts'))
import food_pilot
_SLUGS = json.loads(re.search(r'FOOD_PAGES = (\{.*?\});', (ROOT / 'js' / 'food-pages.js').read_text(encoding='utf-8')).group(1))
PILOT_PAGES = {f'{d}{_SLUGS[str(i)]}.html' for i in food_pilot.PILOT_IDS for d in ('foods/', 'en/foods/', 'nl/foods/', 'sv/foods/')}
TEAM_NAMES = set(food_pilot.TEAM_NAME.values())


def walk(node, path='$'):
    if isinstance(node, dict):
        for k, v in node.items():
            yield path, k, v
            yield from walk(v, f'{path}.{k}')
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f'{path}[{i}]')


def app_price(node):
    offers = node.get('offers')
    offers = offers if isinstance(offers, list) else [offers]
    return any(isinstance(o, dict) and o.get('price') not in (None, '') for o in offers)


def check_apps(data, rel, errors):
    """App nodes need offers.price; returns data with the offers of priced app nodes taken out, so the commerce-field
    check does not flag them."""
    def strip(node, path):
        if isinstance(node, dict):
            t = node.get('@type')
            if (set(t) if isinstance(t, list) else {t}) & APP_TYPES:
                if not app_price(node):
                    errors.append(f'{rel}: app node {t} without offers.price at {path}')
                else:
                    node = {k: v for k, v in node.items() if k != 'offers'}
            return {k: strip(v, f'{path}.{k}') for k, v in node.items()}
        if isinstance(node, list):
            return [strip(v, f'{path}[{i}]') for i, v in enumerate(node)]
        return node
    return strip(data, '$')


def main():
    pages = [ROOT / 'foods.html', ROOT / 'food-details.html']
    # index.html in the food and supplement folders is the static index (generate_directory_pages.py): a CollectionPage
    indexes = [ROOT / d / 'index.html' for d in ('foods', 'en/foods', 'nl/foods', 'sv/foods', 'supplements', 'en/supplements', 'nl/supplements',
                                                 'sv/supplements')]
    static = [p for d in ('foods', 'en/foods', 'nl/foods', 'sv/foods') for p in sorted((ROOT / d).glob('*.html')) if p not in indexes]
    # supplement and article pages are authored by the WiBo Health organisation and must never name a person
    supp = [p for d in ('supplements', 'en/supplements', 'nl/supplements', 'sv/supplements', 'articles', 'en/articles', 'nl/articles',
                        'diabetes', 'en/diabetes', 'nl/diabetes', 'sv/diabetes', 'sv/articles')
            for p in sorted((ROOT / d).glob('*.html')) if p not in indexes]
    # the standalone calculator pages follow the same organisation-only authorship rule
    supp += [p for d in ('.', 'en', 'nl', 'sv') for p in sorted((ROOT / d).glob('*-calculator.html'))]
    # every other deployed page: general checks only (valid JSON-LD, no Product, no commerce field, no unpriced app)
    known = {p.resolve() for p in pages + static + supp + indexes}
    general = [p for p in sorted(ROOT.rglob('*.html'))
               if not set(p.relative_to(ROOT).parts[:-1]) & SKIP_DIRS and p.name not in SKIP_FILES
               and p.resolve() not in known]
    errors, blocks = [], 0
    for page in pages + static + supp + [p for p in indexes if p.exists()] + general:
        rel = page.relative_to(ROOT).as_posix()
        found_types = set()
        text = page.read_text(encoding='utf-8')
        named = rel in NAMED_AUTHOR_PAGES
        if page in supp and not named and re.search(r'Wassim|وسيم', text):
            errors.append(f'{rel}: supplement/article page names a personal reviewer')
        for raw in LD_RE.findall(text):
            blocks += 1
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as e:
                errors.append(f'{rel}: invalid JSON-LD ({e})')
                continue
            nodes = data.get('@graph', [data]) if isinstance(data, dict) else [data]
            found_types.update(n.get('@type') for n in nodes if isinstance(n, dict))
            for path, k, v in walk(check_apps(data, rel, errors)):
                bad = (set(v) if isinstance(v, list) else {v}) & PRODUCT_TYPES if k == '@type' else set()
                if bad:
                    errors.append(f'{rel}: Product type {", ".join(sorted(bad))} at {path}')
                if k in BANNED_KEYS:
                    errors.append(f'{rel}: commerce field {k!r} at {path}')
            for node in nodes:
                if not isinstance(node, dict) or node.get('@type') != 'MedicalWebPage':
                    continue
                if page in static:
                    if rel in PILOT_PAGES:
                        for role in ('author', 'reviewedBy'):
                            org = node.get(role) or {}
                            if org.get('@type') != 'Organization' or org.get('name') not in TEAM_NAMES:
                                errors.append(f'{rel}: pilot page {role} must be the medical team Organization')
                    elif (node.get('author') or {}).get('name') != 'Dr. Wassim Habib':
                        errors.append(f'{rel}: author missing')
                    if (node.get('publisher') or {}).get('name') != 'WiBo Health':
                        errors.append(f'{rel}: publisher missing')
                if page in supp:
                    author = node.get('author') or {}
                    if named:
                        for role in ('author', 'reviewedBy'):
                            person = node.get(role) or {}
                            if person.get('@type') != 'Person' or person.get('name') != 'Dr. Wassim Habib':
                                errors.append(f'{rel}: {role} must be Dr. Wassim Habib (named-author article)')
                    elif author.get('@type') != 'Organization' or author.get('name') != 'WiBo Health':
                        errors.append(f'{rel}: author must be the WiBo Health organisation')
                    if not node.get('citation'):
                        if 'content="noindex' in text:   # a draft placeholder may wait for its sources
                            print(f'note {rel}: draft without citation (required before publishing)')
                        else:
                            errors.append(f'{rel}: no citation')
        if page in static + supp and 'MedicalWebPage' not in found_types:
            errors.append(f'{rel}: no MedicalWebPage block')
        if page in indexes and 'CollectionPage' not in found_types:
            errors.append(f'{rel}: no CollectionPage block')

    sources = [p for p in ROOT.glob('*.html')] + [p for p in (ROOT / 'js').glob('*.js')] + \
              [p for d in ('en', 'nl', 'sv') for p in (ROOT / d).glob('*.html')]
    for src in sources:
        text = src.read_text(encoding='utf-8', errors='replace')
        for m in RUNTIME_PRODUCT_RE.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            errors.append(f'{src.relative_to(ROOT).as_posix()}:{line}: runtime "@type": "{m.group(1)}"')
        for m in RUNTIME_APP_RE.finditer(LD_RE.sub('', text)):   # JSON-LD blocks were checked above
            line = text.count('\n', 0, m.start()) + 1
            errors.append(f'{src.relative_to(ROOT).as_posix()}:{line}: runtime app "@type": "{m.group(1)}" (needs offers.price)')

    print(f'{len(pages) + len(static) + len(supp)} pages + {sum(p.exists() for p in indexes)} index pages + '
          f'{len(general)} other pages, {blocks} JSON-LD blocks, {len(sources)} source files scanned')
    for e in errors:
        print('ERROR', e)
    print('OK: no Product (or Product subtype) schema, no unpriced app schema, all JSON-LD valid' if not errors else f'{len(errors)} problem(s)')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())

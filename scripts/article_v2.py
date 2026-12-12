"""Article v2 (branch articles-redesign-3, 2026-12-12): the calm block design of homepage v2 on the 3 newest articles only.

    python -X utf8 scripts/article_v2.py           # rewrites the 12 pages below + builds css/article-v2.css

Design only (plus emoji removal, user 2026-12-12). The article text, <title>, meta description, canonical/hreflang, Open Graph, JSON-LD, every date and the
URLs stay byte-identical; the script checks this on every page and stops if anything in those parts would change.
What it changes per page:
  - head: the old inline design CSS, unified-header.css and the icon font go; css/article-v2.css comes in; the theme boot
    is the homepage one (light by default, key wibo_theme_pref).
  - header, mobile drawer, footer and chat button: copied from the homepage of the same language (css/home-v2.css look),
    with the language menu pointing at this article's own language versions (hreflang kept).
  - emoji are removed from the article (headings, table of contents, text); only emoji and the spaces around them go.
  - main: hero block (breadcrumb, group, H1, doctor byline / review line, date) + reading column with a table of contents
    built from the existing H2 headings (each H2 gets an id).
The pages are written by generate_article_pages.py: running that generator puts the old design back on these 12 pages,
so run this script again after it (until the design moves into the generator itself).
"""
import json
import re
import sys
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = [
    {'ar': 'articles/sugar-gates-insulin-resistance.html', 'en': 'en/articles/sugar-gates-insulin-resistance.html',
     'nl': 'nl/articles/suikerpoorten-insulineresistentie.html', 'sv': 'sv/articles/sockerportar-insulinresistens.html'},
    {'ar': 'articles/fructose-fruit-vs-processed-sugar.html', 'en': 'en/articles/fructose-fruit-vs-processed-sugar.html',
     'nl': 'nl/articles/fructose-fruit-vs-bewerkte-suiker.html', 'sv': 'sv/articles/fruktos-frukt-vs-tillsatt-socker.html'},
    {'ar': 'articles/high-blood-pressure-sugar-insulin.html', 'en': 'en/articles/high-blood-pressure-sugar-insulin.html',
     'nl': 'nl/articles/hoge-bloeddruk-suiker-insuline.html', 'sv': 'sv/articles/hogt-blodtryck-socker-insulin.html'},
]
HOME = {'ar': 'index.html', 'en': 'en/index.html', 'nl': 'nl/index.html', 'sv': 'sv/index.html'}
HOME_ARTICLES = {'ar': '/#articles', 'en': '/en/index.html#articles', 'nl': '/nl/index.html#articles', 'sv': '/sv/index.html#articles'}
LANG_NAMES = (('ar', 'AR', 'العربية'), ('en', 'EN', 'English'), ('nl', 'NL', 'Nederlands'), ('sv', 'SV', 'Svenska'))
TOC = {'ar': 'في هذا المقال', 'en': 'In this article', 'nl': 'In dit artikel', 'sv': 'I den här artikeln'}
CSS_VERSION = 1

THEME_BOOT = ('    <!-- Critical canvas + theme boot (article v2, as homepage v2): light unless the visitor chose dark with the sun/moon button -->\n'
              '    <style>html{background-color:#F8FAFC;color-scheme:light}html[data-theme="dark"]{background-color:#0F1412;color-scheme:dark}</style>\n'
              """    <script>(function(h){var p;try{p=localStorage.getItem('wibo_theme_pref')}catch(e){}h.setAttribute('data-theme',p==='dark'?'dark':'light')})(document.documentElement);</script>\n""")

PAGE_SCRIPT = """    <script>
        // article v2: header menus, mobile drawer, sun/moon theme button (same behaviour and keys as homepage v2), table of contents
        (function () {
            var h = document.documentElement, b = document.body;
            function closeAll(except) {
                document.querySelectorAll('.hv-drop.is-open').forEach(function (d) {
                    if (d === except) return;
                    d.classList.remove('is-open');
                    d.querySelector('[data-hv-drop]').setAttribute('aria-expanded', 'false');
                });
            }
            document.querySelectorAll('[data-hv-drop]').forEach(function (btn) {
                btn.addEventListener('click', function (e) {
                    e.stopPropagation();
                    var d = btn.parentNode, open = !d.classList.contains('is-open');
                    closeAll(d);
                    d.classList.toggle('is-open', open);
                    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
                });
            });
            document.addEventListener('click', function (e) { if (!e.target.closest('.hv-menu')) closeAll(); });
            var burger = document.getElementById('hvBurger');
            function drawer(open) {
                b.classList.toggle('hv-drawer-open', open);
                burger.setAttribute('aria-expanded', open ? 'true' : 'false');
                if (open) { var f = document.querySelector('#hvDrawer [data-hv-close]'); if (f) f.focus(); }
            }
            burger.addEventListener('click', function () { drawer(true); });
            document.querySelectorAll('[data-hv-close]').forEach(function (el) { el.addEventListener('click', function () { drawer(false); }); });
            document.addEventListener('keydown', function (e) {
                if (e.key !== 'Escape') return;
                if (b.classList.contains('hv-drawer-open')) { drawer(false); burger.focus(); }
                var open = document.querySelector('.hv-drop.is-open [data-hv-drop]');
                closeAll();
                if (open) open.focus();
            });
            var tbtn = document.getElementById('hvThemeBtn');
            function isDark() { return h.getAttribute('data-theme') === 'dark'; }
            function sync() { if (tbtn) tbtn.setAttribute('aria-pressed', isDark() ? 'true' : 'false'); }
            if (tbtn) tbtn.addEventListener('click', function () {
                var next = isDark() ? 'light' : 'dark';
                h.setAttribute('data-theme', next);
                try { localStorage.setItem('wibo_theme_pref', next); localStorage.setItem('wibo_theme', next); } catch (e) {}
                sync();
            });
            sync();
            // table of contents: open beside the text on wide screens, folded above it on phones; marks the section in view
            var toc = document.querySelector('.av-toc details'), wide = window.matchMedia('(min-width: 1100px)');
            function fit() { if (toc) toc.open = wide.matches; }
            fit();
            if (wide.addEventListener) wide.addEventListener('change', fit);
            var links = document.querySelectorAll('.av-toc a');
            if (toc && 'IntersectionObserver' in window) {
                var byId = {};
                links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
                var io = new IntersectionObserver(function (entries) {
                    entries.forEach(function (en) {
                        if (!en.isIntersecting) return;
                        links.forEach(function (a) { a.classList.remove('is-active'); });
                        var a = byId[en.target.id]; if (a) a.classList.add('is-active');
                    });
                }, { rootMargin: '-80px 0px -70% 0px' });
                document.querySelectorAll('.about-card h2[id]').forEach(function (s) { io.observe(s); });
            }
            links.forEach(function (a) { a.addEventListener('click', function () { if (!wide.matches) toc.open = false; }); });
        })();
        try { localStorage.setItem('preferred_language', '%LANG%'); localStorage.setItem('wibo_language', '%LANG%'); } catch (e) {}
    </script>
    <script src="/js/nav-diabetes.js"></script>
"""


# emoji (user, 2026-12-12: none in the headings, the table of contents or the text of these articles); the old head CSS
# that used one (food-chip::before) is removed anyway. Pictographs, symbols/dingbats, skin tones, ZWJ, variation selectors.
EMOJI_RUN = re.compile('[ \t]*[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]+'
                       '(?:[ \t]*[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]+)*[ \t]*')
FACE = re.compile('[\U0001F600-\U0001F64F\U0001F910-\U0001F92F\U0001F970-\U0001F97F]')
NO_SPACE_BEFORE = set('.,;:!?؟،؛)]»…"\'”')


def strip_emoji(html):
    """Remove emoji from the text between tags, leaving one space between words and none before punctuation or at the
    edge of an element ('Bob 😄).' -> 'Bob).', '<h3>🌿 Stevia' -> '<h3>Stevia', 'door 🚌 and' -> 'door and')."""
    tokens = re.split(r'(<[^>]+>)', html)
    for i, seg in enumerate(tokens):
        if seg.startswith('<') or not EMOJI_RUN.search(seg):
            continue
        prev_tok = next((t for t in reversed(tokens[:i]) if t), '')
        next_tok = next((t for t in tokens[i + 1:] if t), '')

        def rep(m):
            start, end = m.start() == 0, m.end() == len(seg)
            right = seg[m.end():m.end() + 1]
            if start and prev_tok.startswith('<') and not prev_tok.startswith('</'):
                return ''                      # first thing inside an element
            if end and next_tok.startswith('</'):
                return ''                      # last thing inside an element
            if right and right in NO_SPACE_BEFORE:
                return ''
            # a face emoji between two sentences closed the first one ('small print 😄 The boodi app'): a full stop
            # takes its place, unless the text before it already ends with punctuation
            if FACE.search(m.group(0)) and m.group(0)[-1:] in ' \t':
                before = re.sub(r'<[^>]+>', '', ''.join(tokens[:i]) + seg[:m.start()]).rstrip()[-1:]
                if before and (before.isalnum() or before in '"”»)'):
                    return '. '
            return ' ' if (m.group(0)[:1] in ' \t' or m.group(0)[-1:] in ' \t') else ''
        tokens[i] = EMOJI_RUN.sub(rep, seg)
    return ''.join(tokens)


def chars(text):
    """Multiset of the visible characters, emoji and whitespace left out: the text guard."""
    from collections import Counter
    visible = unescape(re.sub(r'<[^>]+>', ' ', text))
    return Counter(re.sub(r'\s+', '', EMOJI_RUN.sub('', visible)))


def one(pattern, text, what, flags=re.S):
    m = list(re.finditer(pattern, text, flags))
    if len(m) != 1:
        sys.exit(f'{what}: expected 1 match, found {len(m)}')
    return m[0]


def home_parts(lang):
    t = (ROOT / HOME[lang]).read_text(encoding='utf-8')
    parts = {
        'skip': one(r'<a class="hv-skip"[^>]*>.*?</a>', t, f'{lang} skip').group(0),
        'header': one(r'<header class="hv-header">.*?</header>', t, f'{lang} header').group(0),
        'drawer': one(r'<div class="hv-drawer-overlay".*?<nav class="hv-drawer".*?</nav>', t, f'{lang} drawer').group(0),
        'footer': one(r'<footer class="hv-footer">.*?</footer>', t, f'{lang} footer').group(0),
        'chat': one(r'<!-- chat:.*?</script>', t, f'{lang} chat').group(0),
    }
    for k in ('header', 'drawer', 'footer'):
        parts[k] = parts[k].replace('href="#articles"', f'href="{HOME_ARTICLES[lang]}"')
        # the Arabic homepage links relatively (href="foods.html"): from /articles/ that would be /articles/foods.html
        parts[k] = re.sub(r'href="(?![/#]|https?:|mailto:|tel:)([^"]+)"', r'href="/\1"', parts[k])
    return parts


def lang_menu(alts, lang):
    rows = []
    for code, label, name in LANG_NAMES:
        cur = ' active' if code == lang else ''
        aria = ' aria-current="page"' if code == lang else ''
        rows.append(f'                    <a class="lang-btn{cur}" href="{alts[code]}" hreflang="{code}" lang="{code}" title="{name}"{aria}>{label}</a>')
    return '\n'.join(rows)


def protected(t):
    """Everything that must not change: head SEO tags, JSON-LD, dates, and the article text."""
    head = t.split('</head>', 1)[0]
    keep = re.findall(r'<title>.*?</title>|<meta (?:name|property)="[^"]+" content="[^"]*">|<link rel="(?:canonical|alternate)"[^>]*>'
                      r'|<script type="application/ld\+json">.*?</script>', head, re.S)
    body = re.search(r'<article class="about-card">(.*?)</article>', t, re.S)
    words = re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', body.group(1) if body else ''))).strip() if body else ''
    if '<div class="av-hero">' in t:      # already converted: the hero text sits before the article
        hero = re.search(r'<div class="av-hero-inner">(.*?)</div>\s*</div>', t, re.S).group(1)
        words = re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', hero))).strip() + ' ' + words
    return keep, words


def convert(path, lang, alts, parts):
    p = ROOT / path
    t = p.read_text(encoding='utf-8')
    if 'class="article-v2"' in t:
        print(f'{path}: already article v2, skipped')
        return False
    before_keep, before_words = protected(t)
    head, body = t.split('</head>', 1)

    # ---- head: drop the old design CSS / icon font / old theme boot, add the v2 stylesheet and theme boot
    head = head.replace('data-theme="dark"', 'data-theme="light"', 1)
    head = re.sub(r'\n\s*<style>.*?</style>', '', head, flags=re.S)
    head = re.sub(r'\n\s*<link rel="stylesheet" href="https://cdnjs\.cloudflare\.com/ajax/libs/font-awesome[^\n]*', '', head)
    head = re.sub(r'\n\s*<link rel="stylesheet" href="/css/unified-header\.css">', '', head)
    head = re.sub(r"\n\s*<!-- Theme boot:[^\n]*", '', head)
    head = re.sub(r"\n\s*<script>\(function\(h\)\{var t;try\{t=localStorage\.getItem\('wibo_theme'\).*?</script>", '', head, flags=re.S)
    head = re.sub(r"\n\s*<script>document\.addEventListener\('click',function\(e\)\{var t=e\.target.*?</script>", '', head, flags=re.S)
    if '<style' in head or 'wibo_theme' in head or 'font-awesome' in head:
        sys.exit(f'{path}: unexpected old style/theme code left in <head>')
    head = head.replace('    <meta charset="UTF-8">\n', '    <meta charset="UTF-8">\n' + THEME_BOOT, 1)
    head += f'    <link rel="stylesheet" href="/css/article-v2.css?v={CSS_VERSION}">\n'

    # ---- header + drawer
    hdr = re.sub(r'(<div class="hv-menu hv-lang-menu[^"]*" id="hvLangMenu">).*?(\n\s*</div>)',
                 lambda m: m.group(1) + '\n' + lang_menu(alts, lang) + m.group(2), parts['header'], count=1, flags=re.S)
    old_hdr = one(r'<header>.*?</header>', body, f'{path} header')
    body = body[:old_hdr.start()] + hdr + '\n\n    ' + parts['drawer'] + body[old_hdr.end():]
    body = body.replace('<body>', '<body class="article-v2">\n    ' + parts['skip'], 1)

    # ---- main: hero + table of contents + reading column
    m = one(r'<main class="page-wrapper food-page article-page">\s*<article class="about-card">(.*?)</article>\s*</main>', body, f'{path} main')
    inner = strip_emoji(m.group(1))
    cut = inner.index('<img class="article-hero-img"')
    hero, rest = inner[:cut].strip(), inner[cut:]
    if 'article-byline' not in hero:          # fructose: the review line with the doctor's name moves up into the hero
        rv = one(r'\n\s*<p class="reviewed">.*?</p>', rest, f'{path} review line')
        rest = rest[:rv.start()] + rest[rv.end():]
        hero = re.sub(r'(<h1>.*?</h1>(?:\s*<p class="article-subtitle">.*?</p>)?)', lambda x: x.group(1) + '\n            ' + rv.group(0).strip(), hero, count=1, flags=re.S)
    items, n = [], 0

    def add_id(mm):
        nonlocal n
        n += 1
        label = re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', '', mm.group(2)))).strip()
        items.append(f'                    <li><a href="#s{n}">{label.replace("&", "&amp;").replace("<", "&lt;")}</a></li>')
        return f'<h2 class="section-title" id="s{n}">{mm.group(2)}</h2>'
    rest = re.sub(r'<h2 class="section-title"( id="s\d+")?>(.*?)</h2>', add_id, rest, flags=re.S)
    toc = (f'            <nav class="av-toc" aria-label="{TOC[lang]}">\n                <details>\n'
           f'                <summary>{TOC[lang]}</summary>\n                <ol>\n' + '\n'.join(items) +
           '\n                </ol>\n                </details>\n            </nav>\n')
    hero_html = ('<div class="av-hero">\n            <div class="av-hero-inner">\n            ' + hero +
                 '\n            </div>\n        </div>\n')
    new_main = ('<main class="article-page" id="main">\n        ' + hero_html + '        <div class="av-layout">\n' + toc +
                '            <article class="about-card">\n            ' + rest.strip() + '\n            </article>\n        </div>\n    </main>')
    body = body[:m.start()] + new_main + body[m.end():]

    # ---- footer + chat, and the page script instead of the old theme script
    old_ftr = one(r'<footer>.*?</footer>', body, f'{path} footer')
    body = body[:old_ftr.start()] + parts['footer'] + '\n\n    ' + parts['chat'] + body[old_ftr.end():]
    old_js = one(r'\n\s*<script>\s*function applyTheme\(theme\).*?</script>\n', body, f'{path} theme script')
    body = body[:old_js.start()] + '\n' + PAGE_SCRIPT.replace('%LANG%', lang) + body[old_js.end():]

    out = head + '</head>' + body
    after_keep, after_words = protected(out)
    if after_keep != before_keep:
        sys.exit(f'{path}: head SEO tags / JSON-LD would change: stopped')
    # the text may only lose emoji and the spaces around them: every other visible character must stay
    # (a face emoji that ended a sentence becomes a full stop: up to a few added '.' are allowed, nothing else)
    ca, cb = chars(after_words), chars(before_words)
    added_stops = ca.pop('.', 0) - cb.pop('.', 0)
    if ca != cb or not 0 <= added_stops <= 5:
        sys.exit(f'{path}: article text would change beyond emoji removal: stopped')
    if added_stops:
        print(f'   {path}: {added_stops} full stop(s) where a face emoji closed a sentence')
    if EMOJI_RUN.search(re.search(r'<main.*?</main>', out, re.S).group(0)):
        sys.exit(f'{path}: emoji left in the article: stopped')
    p.write_text(out, encoding='utf-8', newline='\r\n')      # the working copies use CRLF (git autocrlf)
    print(f'{path}: article v2 ({n} sections in the table of contents)')
    return True


def build_css():
    src = (ROOT / 'css' / 'home-v2.css').read_text(encoding='utf-8').split('\n')
    def block(start, end):          # lines start..end-1 (1-based start), by the section markers of home-v2.css
        return src[start - 1:end - 1]
    idx = {name: next(i + 1 for i, l in enumerate(src) if l.startswith('/* ' + '-' * 10) and name in l)
           for name in ('tokens', 'Block 1: header', 'Block 2:', 'sun / moon', 'shared section', 'Block 6', 'chat: one')}
    # footer rules only: from the .hv-footer rule on (the video slot rules above it are homepage-only)
    ftr = next(i + 1 for i, l in enumerate(src) if l.startswith('body.home-v2 .hv-footer {'))
    footer = block(ftr, idx['chat: one'])
    lines = (block(idx['tokens'], idx['Block 2:']) + block(idx['sun / moon'], idx['shared section']) + footer + src[idx['chat: one'] - 1:])
    shared = '\n'.join(lines).replace('body.home-v2', 'body.article-v2')
    head = ('/* WiBo Health article v2 (branch articles-redesign-3, 2026-12-12). Built by scripts/article_v2.py: do not edit by hand.\n'
            '   Part 1 = the header, menus, drawer, sun/moon button, footer and chat button of css/home-v2.css, scoped to body.article-v2.\n'
            '   Part 2 = the article layout (scripts/article_v2_body.css). Loaded only by the pages listed in article_v2.py. */\n\n')
    body = (ROOT / 'scripts' / 'article_v2_body.css').read_text(encoding='utf-8')
    (ROOT / 'css' / 'article-v2.css').write_text(head + shared.rstrip() + '\n' + body, encoding='utf-8', newline='\n')
    print('css/article-v2.css built')


def main():
    build_css()
    homes = {l: home_parts(l) for l in HOME}
    for art in ARTICLES:
        alts = {l: '/' + art[l] for l in art}
        for lang, path in art.items():
            convert(path, lang, alts, homes[lang])


if __name__ == '__main__':
    main()

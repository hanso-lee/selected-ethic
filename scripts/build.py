"""Render repository Markdown into the docs/ GitHub Pages directory."""
from pathlib import Path
import os
import re
import sys
import json
from html import escape
from urllib.parse import urlsplit
from html import unescape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.build-deps'))
import markdown
from markdown.extensions import Extension
from markdown.inlinepatterns import InlineProcessor
from markdown.treeprocessors import Treeprocessor
from markdown.preprocessors import Preprocessor
from xml.etree.ElementTree import Element

class PlainUrlProcessor(InlineProcessor):
    ANCESTOR_EXCLUDES = ('a', 'code', 'pre')

    def handleMatch(self, match, data):
        url = match.group(0).rstrip('.,;:!?')
        link = Element('a', {'href': url})
        link.text = url
        return link, match.start(0), match.start(0) + len(url)

class PlainUrlExtension(Extension):
    def extendMarkdown(self, md):
        md.inlinePatterns.register(PlainUrlProcessor(r'https?://[^\s<>()]+', md), 'plain-url', 85)

class FootnoteNumbers(Treeprocessor):
    def run(self, root):
        for section in root.iter('div'):
            if section.get('class') != 'footnote':
                continue
            for listing in section.findall('ol'):
                for number, item in enumerate(listing.findall('li'), 1):
                    paragraph = item.find('p')
                    if paragraph is None:
                        paragraph = item
                    marker = Element('span', {'class': 'footnote-number'})
                    marker.text = f'{number}.\u00a0'
                    marker.tail = paragraph.text
                    paragraph.text = None
                    paragraph.insert(0, marker)

class CopyableFootnotesExtension(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(FootnoteNumbers(md), 'copyable-footnote-numbers', 5)

class SeparateQuotes(Preprocessor):
    def run(self, lines):
        # A bare blank line separates quotations; a quoted blank line (>)
        # keeps paragraphs and attribution within the same quotation.
        text = '\n'.join(lines)
        text = re.sub(r'(?m)(^ {0,3}>[^\n]*\n)(\n+)(?= {0,3}>)', r'\1\2<!-- separate quotation -->\n\n', text)
        return text.split('\n')

class SeparateQuotesExtension(Extension):
    def extendMarkdown(self, md):
        # Run after fenced-code extraction so code examples remain untouched.
        md.preprocessors.register(SeparateQuotes(md), 'separate-quotes', 24)

OUT = ROOT / 'docs'
SITE = 'The Selected Ethic | 선택된 윤리'
GA_MEASUREMENT_ID = 'G-2MV2X3CK10'
REPO = 'https://github.com/hanso-lee/selected-ethic'
SITE_URL = os.environ.get('SITE_URL', '').rstrip('/')
if SITE_URL:
    parsed = urlsplit(SITE_URL)
    if parsed.scheme not in ('https', 'http') or not parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError('SITE_URL must be an absolute HTTP(S) website URL without a query or fragment')
PAGES = [
    ('README.md', '', 'Home', 'en', 'The Selected Ethic: How the Meta-Advanced Country Works — by Hanso Lee. 선택된 윤리: 메타선진국은 어떻게 작동하는가 — 이한소 지음.'),
    ('uidc/UIDC White Paper.md', 'uidc/en/', 'UIDC White Paper', 'en', 'Explore UIDC (Universal Issuance Demurrage Currency): daily universal issuance, currency demurrage, and automated welfare. An appendix to The Selected Ethic by Hanso Lee.'),
    ('uidc/UIDC 백서.md', 'uidc/ko/', 'UIDC 백서', 'ko', '매일 모두에게 발행되고 일정 비율로 소멸하는 UIDC(보편적 발행 감가 화폐)의 원리와 자동화된 복지, 기술적 실업에 대한 제안을 읽어보세요. 이한소의 『선택된 윤리』 부록 전문입니다.'),
]

def icon(name):
    if name in ('top', 'bottom'):
        path = 'M5 4h14M12 20V8m-5 5 5-5 5 5' if name == 'top' else 'M5 20h14M12 4v12m-5-5 5 5 5-5'
        return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg>'
    paths = {'home': '<path d="m3 10 9-7 9 7v10H3Z"/><path d="M9 20v-7h6v7"/>', 'file': '<path d="M14 2H5v20h14V7Z"/><path d="M14 2v6h5M8 12h8M8 16h8"/>', 'menu': '<path d="M4 6h16M4 12h16M4 18h16"/>', 'moon': '<path d="M20.5 13A8.5 8.5 0 0 1 11 3.5 8.5 8.5 0 1 0 20.5 13Z"/>', 'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M5 19l1-1M18 6l1-1"/>'}
    return f'<svg class="{name}" viewBox="0 0 24 24" aria-hidden="true">{paths[name]}</svg>'

def render(source, route, label, lang, description):
    prefix = '../' * route.count('/') or './'
    text = (ROOT / source).read_text(encoding='utf-8-sig')
    # Rewrite links to the three documents while retaining all source wording.
    def local_link(match):
        target = match.group(1)
        from urllib.parse import unquote
        decoded = unquote(target)
        for other_source, other_route, *_ in PAGES:
            if decoded in (f'{REPO}/blob/main/{other_source}', other_source):
                return '](' + prefix + other_route + ')'
        return match.group(0)
    text = re.sub(r'\]\(([^)]+)\)', local_link, text)
    body = markdown.markdown(text, extensions=['extra', 'toc', 'sane_lists', PlainUrlExtension(), CopyableFootnotesExtension(), SeparateQuotesExtension()], extension_configs={'toc': {'permalink': False}, 'footnotes': {'BACKLINK_TEXT': '↩'}})
    nav = ''.join(f'<a href="{prefix}{r}"' + (' aria-current="page"' if r == route else '') + f'>{icon("home" if not r else "file")}<span>{escape(l)}</span></a>' for _, r, l, *_ in PAGES)
    title = SITE if not route else f'{label} | {SITE}'
    verification = '<meta name="naver-site-verification" content="b6bf4207e18836b0b3e695055bd3de8d4eaaf254">' if not route else ''
    canonical = f'<link rel="canonical" href="{escape(SITE_URL + "/" + route, quote=True)}">' if SITE_URL else ''
    alternates = ''
    analytics = ''
    if SITE_URL:
        hostname = json.dumps(urlsplit(SITE_URL).hostname)
        analytics = f'''<!-- Google Analytics -->
<script>
if (location.hostname === {hostname} && location.protocol === 'https:') {{
  window.dataLayer = window.dataLayer || [];
  function gtag() {{ window.dataLayer.push(arguments); }}
  gtag('js', new Date());
  gtag('config', '{GA_MEASUREMENT_ID}');
  const tag = document.createElement('script');
  tag.async = true;
  tag.src = 'https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}';
  document.head.appendChild(tag);
}}
</script>'''
    favicons = ''
    if all((ROOT / 'site' / name).is_file() for name in ('favicon-light.png', 'favicon-dark.png')):
        favicons = f'<link id="favicon" rel="icon" type="image/png" href="{prefix}assets/favicon-light.png" data-light="{prefix}assets/favicon-light.png" data-dark="{prefix}assets/favicon-dark.png">'
    if route.startswith('uidc/') and SITE_URL:
        alternates = ''.join(f'<link rel="alternate" hreflang="{lng}" href="{escape(SITE_URL + "/" + r, quote=True)}">' for _, r, _, lng, _ in PAGES if r)
        alternates += f'<link rel="alternate" hreflang="x-default" href="{escape(SITE_URL + "/uidc/en/", quote=True)}">'
    html = f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
{analytics}
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description, quote=True)}">
{verification}
{canonical}{alternates}
{favicons}
<script>try{{const t=localStorage.getItem('theme');document.documentElement.dataset.theme=t==='dark'||t==='light'?t:matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'}}catch{{document.documentElement.dataset.theme=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'}}</script>
<link rel="stylesheet" href="{prefix}assets/style.css">
<script src="{prefix}assets/app.js" defer></script>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="header">
<div class="header-start"><button class="icon-button menu-toggle" type="button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded="false">{icon('menu')}</button><a class="brand" href="{prefix}">The Selected Ethic <span class="brand-ko">| 선택된 윤리</span></a></div>
<div class="header-actions"><div class="scroll-controls" role="group" aria-label="페이지 이동"><button class="icon-button scroll-top" type="button" aria-label="맨 위로" title="맨 위로">{icon('top')}</button><button class="icon-button scroll-bottom" type="button" aria-label="맨 아래로" title="맨 아래로">{icon('bottom')}</button></div><div class="scroll-controls font-controls" role="group" aria-label="글자 크기"><button class="icon-button font-decrease" type="button" aria-label="글자 작게" title="글자 작게"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button><button class="icon-button font-increase" type="button" aria-label="글자 크게" title="글자 크게"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M12 5v14"/></svg></button></div><button class="icon-button theme-toggle" type="button" aria-label="Switch theme">{icon('moon')}{icon('sun')}</button></div>
</header>
<aside class="sidebar" id="sidebar" aria-label="Site navigation"><nav class="nav" aria-label="Documents">{nav}</nav><div class="sidebar-copyright"><div>© 2022 Hanso Lee</div><div><a class="privacy-link" href="{prefix}privacy/"{' aria-current="page"' if route == 'privacy/' else ''}>Privacy Policy</a></div><a class="sidebar-github" href="{REPO}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div></aside>
<div class="backdrop" aria-hidden="true"></div>
<main class="main" id="content" tabindex="-1"><div class="document">
<article class="markdown" lang="{lang}">{body}</article>
</div></main>
</body></html>
'''
    def new_tab(match):
        tag = re.sub(r'\s+(?:target|rel)="[^"]*"', '', match.group(0))
        href = re.search(r'\bhref="([^"]*)"', tag)
        target = urlsplit(unescape(href.group(1))) if href else None
        # Keep navigation on the current host, including during a domain outage.
        if target and target.scheme in ('http', 'https'):
            path = target.path
            if target.netloc.lower() == 'hanso-lee.github.io' and (path == '/selected-ethic' or path.startswith('/selected-ethic/')):
                path = path[len('/selected-ethic'):]
            elif target.netloc.lower() not in ('selected-ethic.hansolee2022.workers.dev', 'selectedethic.com', 'www.selectedethic.com'):
                path = None
            if path is not None:
                routes = {'/' + r.rstrip('/'): r for _, r, *_ in PAGES}
                key = path.rstrip('/') or '/'
                if key in routes:
                    url = target._replace(scheme='', netloc='', path=prefix + routes[key]).geturl()
                    return tag[:href.start(1)] + escape(url, quote=True) + tag[href.end(1):]
        # Relative links and fragments stay in the current tab. Absolute links
        # to the configured website origin also stay in the current tab.
        legacy_internal = target and target.scheme == 'https' and target.netloc.lower() == 'hanso-lee.github.io' and (target.path == '/selected-ethic' or target.path.startswith('/selected-ethic/'))
        external = target and (target.scheme in ('http', 'https') or target.netloc) and not legacy_internal and (not SITE_URL or target.netloc.lower() != urlsplit(SITE_URL).netloc.lower())
        return tag[:-1] + ' target="_blank" rel="noopener noreferrer">' if external else tag
    return re.sub(r'<a\b[^>]*>', new_tab, html)

def build():
    (OUT / 'assets').mkdir(parents=True, exist_ok=True)
    for name in ('style.css', 'app.js'):
        (OUT / 'assets' / name).write_text((ROOT / 'site' / name).read_text(encoding='utf-8'), encoding='utf-8')
    for name in ('favicon-light.png', 'favicon-dark.png'):
        source = ROOT / 'site' / name
        if source.is_file():
            (OUT / 'assets' / name).write_bytes(source.read_bytes())
    # Workers reads these rules; GitHub Pages uses the legacy HTML fallback.
    (OUT / '_headers').write_text(
        '/*\n'
        '  X-Content-Type-Options: nosniff\n'
        '  Referrer-Policy: strict-origin-when-cross-origin\n'
        '  Permissions-Policy: camera=(), microphone=(), geolocation=()\n\n'
        'https://selectedethic.com/*\n'
        '  Access-Control-Allow-Origin: https://selected-ethic.hansolee2022.workers.dev\n'
        '  Access-Control-Expose-Headers: X-Selected-Ethic\n'
        '  X-Selected-Ethic: ready\n', encoding='utf-8')
    redirects = ROOT / 'site' / '_redirects'
    if redirects.is_file():
        (OUT / '_redirects').write_bytes(redirects.read_bytes())
    for page in PAGES:
        target = OUT / page[1] / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(*page), encoding='utf-8')
        print(f'Built {target.relative_to(OUT)}')
    privacy = OUT / 'privacy' / 'index.html'
    privacy.parent.mkdir(parents=True, exist_ok=True)
    privacy.write_text(render('site/privacy.md', 'privacy/', 'Privacy Policy', 'en',
        'How The Selected Ethic uses analytics, cookies and browser storage. 개인정보 처리방침'), encoding='utf-8')
    legacy = OUT / 'wcc_en' / 'index.html'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    canonical = f'<link rel="canonical" href="{escape(SITE_URL + "/uidc/en/", quote=True)}">' if SITE_URL else ''
    legacy.write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UIDC White Paper | {escape(SITE)}</title>
{canonical}
<meta http-equiv="refresh" content="0;url=../uidc/en/">
<script>const destination=new URL('../uidc/en/',location.href);destination.search=location.search;destination.hash=location.hash;location.replace(destination.href);</script>
</head><body><p>This page has moved to <a href="../uidc/en/">UIDC White Paper</a>.</p></body></html>
''', encoding='utf-8')
    home_path = urlsplit(SITE_URL).path.rstrip('/') + '/' if SITE_URL else '/'
    (OUT / '404.html').write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Page not found | {escape(SITE)}</title>
<meta http-equiv="refresh" content="0;url={escape(home_path, quote=True)}">
<script>location.replace({json.dumps(home_path)});</script>
</head><body><p>Page not found. <a href="{escape(home_path, quote=True)}">Go to homepage</a>.</p></body></html>
''', encoding='utf-8')
    (OUT / '.nojekyll').touch()
    if SITE_URL:
        urls = ''.join(f'<url><loc>{escape(SITE_URL + "/" + p[1])}</loc></url>' for p in PAGES)
        (OUT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding='utf-8')
        (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n', encoding='utf-8')
    else:
        for name in ('sitemap.xml', 'robots.txt'):
            (OUT / name).unlink(missing_ok=True)

if __name__ == '__main__':
    build()

"""Check generated search metadata without publishing or changing docs/."""
import importlib.util
import json
import os
import re
from pathlib import Path
import tempfile
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.meta = {}
        self.h1 = 0
        self.json = []
        self.in_json = False
        self.article_text = ''
        self.in_article = False
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'link': self.links.append(a)
        if tag == 'meta': self.meta[a.get('name', a.get('property'))] = a.get('content')
        if tag == 'h1': self.h1 += 1
        if tag == 'article': self.in_article = True
        if tag == 'script' and a.get('type') == 'application/ld+json': self.in_json = True
    def handle_endtag(self, tag):
        if tag == 'script': self.in_json = False
        if tag == 'article': self.in_article = False
    def handle_data(self, data):
        if self.in_json: self.json.append(data)
        if self.in_article: self.article_text += data

spec = importlib.util.spec_from_file_location('site_build', Path(__file__).with_name('build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
for base in ('', 'https://hanso-lee.github.io/selected-ethic', 'https://ethic.example'):
    with tempfile.TemporaryDirectory() as folder:
        build.OUT = Path(folder)
        build.SITE_URL = base
        build.build()
        missing = (build.OUT / '404.html').read_text(encoding='utf-8')
        expected_home = build.urlsplit(base).path.rstrip('/') + '/' if base else '/'
        assert 'location.replace(' + json.dumps(expected_home) + ')' in missing
        assert 'content="noindex"' in missing
        urls = []
        for source, route, label, lang, description in build.PAGES:
            text = (build.OUT / route / 'index.html').read_text(encoding='utf-8')
            page = Page(text)
            assert page.h1 == 1
            source_text = (build.ROOT / source).read_text(encoding='utf-8')
            quote_count = len(re.findall(r'(?m)^>[^\n]*(?:\n>[^\n]*)*', source_text))
            assert text.count('<blockquote>') == quote_count, 'Keep independent source quotations separate'
            assert len(page.article_text) > 9000, 'Document must exist before JavaScript runs'
            assert page.meta['description'] == description
            assert 'noindex' not in page.meta.get('robots', '')
            assert not page.json
            assert not any(key and key.startswith('og:') for key in page.meta)
            canonical = [a for a in page.links if a.get('rel') == 'canonical']
            alternates = [a for a in page.links if a.get('hreflang')]
            if base:
                assert text.count("gtag('config', 'G-2MV2X3CK10')") == 1
                assert 'location.hostname === ' in text
                assert "location.protocol === 'https:'" in text
                url = base + '/' + route
                urls.append(url)
                assert canonical == [{'rel': 'canonical', 'href': url}]
                if route:
                    assert {a['hreflang']: a['href'] for a in alternates} == {'en': base + '/uidc/en/', 'ko': base + '/uidc/ko/', 'x-default': base + '/uidc/en/'}
                else: assert not alternates, 'Home is not a white paper translation'
            else:
                assert 'googletagmanager.com/gtag/js' not in text
                assert not canonical and not alternates
            assert 'href="./index.html"' not in text
            assert 'href="../../index.html"' not in text
        if base:
            xml = ET.parse(build.OUT / 'sitemap.xml')
            assert [e.text for e in xml.findall('.//{*}loc')] == urls
            assert 'Sitemap: ' + base + '/sitemap.xml' in (build.OUT / 'robots.txt').read_text()
        else:
            assert not (build.OUT / 'sitemap.xml').exists()
print('PASS: static body, metadata, canonical, reciprocal hreflang, clean home links, sitemap and robots; local, project URL and custom domain.')
sample = '> First quotation\n>\n> Second paragraph\n>\n> — Author A\n\n> Second quotation\n>\n> — Author B\n\n```\n> code\n\n> still code\n```'
rendered = build.markdown.markdown(sample, extensions=['extra', build.SeparateQuotesExtension()])
assert rendered.count('<blockquote>') == 2
assert '&gt; code\n\n&gt; still code' in rendered
print('PASS: separate quotations; paragraphs and attribution preserved; fenced code unchanged.')

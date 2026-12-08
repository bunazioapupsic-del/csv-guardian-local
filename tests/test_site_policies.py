import re
import unittest
from html.parser import HTMLParser
from pathlib import Path


DOCS = Path(__file__).resolve().parent.parent / 'docs'


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def contrast(a, b):
    def luminance(color):
        rgb = [int(color[i:i+2], 16)/255 for i in (0, 2, 4)]
        rgb = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return sum(v*w for v,w in zip(rgb, (.2126,.7152,.0722)))
    low, high = sorted((luminance(a), luminance(b)))
    return (high+.05)/(low+.05)


class SitePolicyTests(unittest.TestCase):
    def test_policy_links_and_sections(self):
        home = Page((DOCS/'index.html').read_text(encoding='utf-8'))
        policies = Page((DOCS/'policies.html').read_text(encoding='utf-8'))
        ids = {a.get('id') for _,a in policies.tags}
        for section in ('privacy','terms','refunds','cookies','accessibility','contact'):
            self.assertIn(section, ids)
            self.assertTrue(any(a.get('href') == 'policies.html#'+section for _,a in home.tags))

    def test_skip_links_and_alt(self):
        for name in ('index.html','policies.html'):
            page = Page((DOCS/name).read_text(encoding='utf-8'))
            ids = {a.get('id') for _,a in page.tags}
            skip = [a for t,a in page.tags if t=='a' and a.get('class')=='skip-link']
            self.assertEqual(len(skip),1)
            self.assertIn(skip[0]['href'][1:],ids)
            for tag, attrs in page.tags:
                if tag=='img':
                    self.assertIn('alt',attrs)

    def test_no_embedded_tracking_or_forms(self):
        for name in ('index.html','policies.html'):
            page = Page((DOCS/name).read_text(encoding='utf-8'))
            for tag, attrs in page.tags:
                self.assertNotIn(tag, ('script','iframe','form','object','embed'))
                for key in ('src','srcset'):
                    self.assertFalse(re.search(r'https?:|//',attrs.get(key,'')))

    def test_key_palette_pairs(self):
        for fg,bg in [('eef6f4','0d171e'),('a8bdbd','14232b'),
                      ('a8bdbd','1a3038'),('a8bdbd','16343a'),
                      ('75ecd0','0d171e'),('0b2527','75ecd0'),
                      ('ffffff','215a9e'),('f7c47b','0d171e')]:
            with self.subTest(fg=fg,bg=bg):
                self.assertGreaterEqual(contrast(fg,bg),4.5)

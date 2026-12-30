"""Catalog consistency and native message tests; no headset or Windows needed."""
import json
import re
import string
import unittest
from html.parser import HTMLParser
from pathlib import Path

import localization as loc

ROOT = Path(__file__).resolve().parents[1]


class Labels(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys = set()

    def handle_starttag(self, tag, attrs):
        self.keys.update(v for k, v in attrs if k in ('data-i18n', 'data-i18n-aria'))


class LocalizationTest(unittest.TestCase):
    def test_default_and_invalid_language(self):
        for value in (None, '', 'de', [], 'PL'):
            self.assertEqual(loc.normalize_language(value), 'pl')
        for language in loc.LANGUAGES:
            self.assertEqual(loc.normalize_language(language), language)
        self.assertEqual(loc.tr('Overview'), 'Przegląd')
        self.assertEqual(loc.tr('Overview', 'en'), 'Overview')
        self.assertEqual(loc.tr('Overview', 'tr'), 'Genel bakış')

    def test_all_placeholders_and_catalog_keys(self):
        catalog = json.loads((ROOT / 'ui/locales.json').read_text(encoding='utf-8'))
        fields = lambda s: {name for _, name, _, _ in string.Formatter().parse(s) if name is not None}
        for key, entry in catalog.items():
            self.assertEqual(set(entry), {'pl', 'tr'}, key)
            for lang, value in entry.items():
                self.assertTrue(value.strip(), (lang, key))
                self.assertEqual(fields(key), fields(value), (lang, key))
        html = Labels()
        html.feed((ROOT / 'ui/index.html').read_text(encoding='utf-8'))
        js = (ROOT / 'ui/app.js').read_text(encoding='utf-8')
        keys = html.keys | set(re.findall(r'\bt\("([^"]+)"', js)) | set(re.findall(r"\bt\('([^']+)'", js))
        self.assertFalse(keys - catalog.keys(), keys - catalog.keys())

    def test_status_compatibility(self):
        self.assertEqual(loc.status_message('no_dongle', 'USB alıcı takılı değil', 'pl'),
                         'Odbiornik USB nie jest podłączony')
        self.assertEqual(loc.status_message('error', 'Bu alıcı desteklenmiyor: Barracuda X (2021) (USB 1532:0536)', 'en'),
                         'Unsupported receiver: Barracuda X (2021) (USB 1532:0536)')
        self.assertEqual(loc.status_message('error', 'Error: device busy', 'tr'), 'Hata: device busy')
        self.assertEqual(loc.status_message('ok', '', 'pl'), '')

    def test_percentage_format(self):
        self.assertEqual(loc.percent(20, 'pl'), '20%')
        self.assertEqual(loc.percent(20, 'en'), '20%')
        self.assertEqual(loc.percent(20, 'tr'), '%20')


if __name__ == '__main__':
    unittest.main()

"""Shared UI and native-message localization. English keys are readable fallbacks."""
import json
import sys
from functools import lru_cache
from pathlib import Path

DEFAULT_LANGUAGE = 'pl'
LANGUAGES = ('pl', 'en', 'tr')


def normalize_language(language):
    return language if language in LANGUAGES else DEFAULT_LANGUAGE


@lru_cache(maxsize=1)
def _catalog():
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    with (root / 'ui' / 'locales.json').open(encoding='utf-8') as file:
        return json.load(file)


def translations(language):
    language = normalize_language(language)
    if language == 'en':
        return {}
    return {key: values[language] for key, values in _catalog().items()}


def tr(key, language=DEFAULT_LANGUAGE, **values):
    return translations(language).get(key, key).format(**values)


def percent(value, language=DEFAULT_LANGUAGE):
    return f'%{value}' if language == 'tr' else f'{value}%'


def status_message(state, message, language):
    """Translate persisted error details, including messages from the Turkish-only release."""
    if state == 'no_dongle':
        return tr('USB receiver not connected', language)
    if state != 'error' or not message:
        return message
    for prefix in ('Unsupported receiver: ', 'Bu alıcı desteklenmiyor: ', 'Nieobsługiwany odbiornik: '):
        if message.startswith(prefix):
            model, sep, pid = message[len(prefix):].rpartition(' (USB 1532:')
            if sep and pid.endswith(')'):
                return tr('Unsupported receiver: {model} (USB 1532:{pid})', language,
                          model=model, pid=pid[:-1])
    for prefix in ('Error: ', 'Hata: ', 'Błąd: '):
        if message.startswith(prefix):
            return tr('Error: {detail}', language, detail=message[len(prefix):])
    return message

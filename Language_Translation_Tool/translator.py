"""Translation providers and validation, independent of the desktop UI."""
from dataclasses import dataclass
import os

import requests

LANGUAGES = {
    'English': 'en', 'Spanish': 'es', 'French': 'fr', 'German': 'de',
    'Hindi': 'hi', 'Arabic': 'ar', 'Bengali': 'bn', 'Chinese (Simplified)': 'zh-CN',
    'Dutch': 'nl', 'Greek': 'el', 'Gujarati': 'gu', 'Indonesian': 'id',
    'Italian': 'it', 'Japanese': 'ja', 'Kannada': 'kn', 'Korean': 'ko',
    'Malayalam': 'ml', 'Marathi': 'mr', 'Polish': 'pl', 'Portuguese': 'pt',
    'Punjabi': 'pa', 'Romanian': 'ro', 'Russian': 'ru', 'Swedish': 'sv',
    'Tamil': 'ta', 'Telugu': 'te', 'Thai': 'th', 'Turkish': 'tr',
    'Ukrainian': 'uk', 'Urdu': 'ur', 'Vietnamese': 'vi',
}


class TranslationError(Exception):
    """An actionable error safe to display in the interface."""


@dataclass(frozen=True)
class Settings:
    provider: str = 'mymemory'
    key: str = ''
    region: str = ''

    @classmethod
    def from_env(cls):
        return cls(os.getenv('TRANSLATION_PROVIDER', 'mymemory').strip().lower(),
                   os.getenv('AZURE_TRANSLATOR_KEY', '').strip(),
                   os.getenv('AZURE_TRANSLATOR_REGION', '').strip())

    @property
    def max_bytes(self):
        return 20000 if self.provider == 'microsoft' else 500

    @property
    def name(self):
        return 'Microsoft Translator' if self.provider == 'microsoft' else 'MyMemory'


class Translator:
    def __init__(self, settings=None, http=None):
        self.settings = settings or Settings.from_env()
        self.http = http or requests

    def validate(self, text, source, target):
        if self.settings.provider not in {'mymemory', 'microsoft'}:
            raise TranslationError('Set TRANSLATION_PROVIDER to mymemory or microsoft in .env.')
        if not isinstance(text, str) or not text.strip():
            raise TranslationError('Enter some text to translate.')
        if source not in LANGUAGES.values() or target not in LANGUAGES.values():
            raise TranslationError('Choose a supported source and target language.')
        if len(text) > 5000 or len(text.encode('utf-8')) > self.settings.max_bytes:
            raise TranslationError(f'Use at most {self.settings.max_bytes:,} UTF-8 bytes and 5,000 characters.')

    def translate(self, text, source, target):
        self.validate(text, source, target)
        if source == target:
            return text
        try:
            if self.settings.provider == 'microsoft':
                if not self.settings.key:
                    raise TranslationError('Add AZURE_TRANSLATOR_KEY to .env and restart the app.')
                headers = {'Ocp-Apim-Subscription-Key': self.settings.key,
                           'Content-Type': 'application/json'}
                if self.settings.region:
                    headers['Ocp-Apim-Subscription-Region'] = self.settings.region
                azure_code = lambda code: 'zh-Hans' if code == 'zh-CN' else code
                response = self.http.post(
                    'https://api.cognitive.microsofttranslator.com/translate',
                    params={'api-version': '3.0', 'from': azure_code(source), 'to': azure_code(target)},
                    headers=headers, json=[{'Text': text}], timeout=(5, 15))
            else:
                response = self.http.get('https://api.mymemory.translated.net/get',
                                         params={'q': text, 'langpair': f'{source}|{target}'}, timeout=(5, 15))
            if response.status_code == 429:
                raise TranslationError('Translation quota reached. Please try again later.')
            if response.status_code in {401, 403}:
                raise TranslationError('The provider denied access. Check your API key, region, or quota.')
            if not response.ok:
                raise TranslationError('The translation provider is unavailable. Please try again.')
            data = response.json()
            if self.settings.provider == 'mymemory':
                if data.get('quotaFinished') or str(data.get('responseStatus')) == '429':
                    raise TranslationError('Free translation quota reached. Try later or configure Microsoft Translator.')
                if str(data.get('responseStatus')) != '200':
                    raise TranslationError('This text could not be translated. Try another language pair.')
                result = data['responseData']['translatedText']
            else:
                result = data[0]['translations'][0]['text']
            if not isinstance(result, str) or not result.strip():
                raise TranslationError('The provider returned an empty translation. Please try again.')
            return result
        except requests.Timeout as exc:
            raise TranslationError('Translation timed out. Please try again.') from exc
        except requests.RequestException as exc:
            raise TranslationError('Cannot reach the provider. Check your internet connection.') from exc
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise TranslationError('The provider returned an unexpected response. Please try again.') from exc

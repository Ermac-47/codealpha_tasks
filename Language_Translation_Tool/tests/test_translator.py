import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import requests

from translator import Settings, Translator, TranslationError
from speech import voice_matches


def response(data, status=200):
    return SimpleNamespace(status_code=status, ok=status < 400, json=lambda: data)


class TranslatorTests(unittest.TestCase):
    def setUp(self):
        self.http = Mock()
        self.translator = Translator(Settings(), self.http)

    def test_mymemory_request_and_result(self):
        self.http.get.return_value = response({'responseStatus': 200, 'responseData': {'translatedText': 'Hola mundo'}})
        self.assertEqual(self.translator.translate('Hello & world?', 'en', 'es'), 'Hola mundo')
        self.assertEqual(self.http.get.call_args.kwargs['params'], {'q': 'Hello & world?', 'langpair': 'en|es'})
        self.assertEqual(self.http.get.call_args.kwargs['timeout'], (5, 15))

    def test_validation_and_multibyte_limit(self):
        for text, source, target in [('', 'en', 'es'), ('   ', 'en', 'es'), ('Hi', 'bad', 'es'), ('अ' * 167, 'hi', 'en')]:
            with self.subTest(text=text):
                with self.assertRaises(TranslationError):
                    self.translator.translate(text, source, target)
        self.http.get.assert_not_called()

    def test_same_language_avoids_network(self):
        self.assertEqual(self.translator.translate('Hello', 'en', 'en'), 'Hello')
        self.http.get.assert_not_called()

    def test_quota_and_provider_errors(self):
        for data, status in [({}, 429), ({'responseStatus': 429}, 200), ({'quotaFinished': True}, 200), ({}, 503), ({}, 403)]:
            self.http.get.return_value = response(data, status)
            with self.assertRaises(TranslationError):
                self.translator.translate('Hello', 'en', 'es')

    def test_invalid_or_empty_response(self):
        for data in [None, [], {}, {'responseStatus': 200, 'responseData': {'translatedText': ''}}]:
            self.http.get.return_value = response(data)
            with self.assertRaises(TranslationError):
                self.translator.translate('Hello', 'en', 'es')

    def test_network_errors(self):
        for exception, message in [(requests.Timeout(), 'timed out'), (requests.ConnectionError(), 'internet')]:
            self.http.get.side_effect = exception
            with self.assertRaisesRegex(TranslationError, message):
                self.translator.translate('Hello', 'en', 'es')

    def test_microsoft_credentials_and_language_mapping(self):
        translator = Translator(Settings('microsoft', 'test-key', 'centralindia'), self.http)
        self.http.post.return_value = response([{'translations': [{'text': '你好'}]}])
        self.assertEqual(translator.translate('Hello', 'en', 'zh-CN'), '你好')
        arguments = self.http.post.call_args.kwargs
        self.assertEqual(arguments['params']['to'], 'zh-Hans')
        self.assertEqual(arguments['headers']['Ocp-Apim-Subscription-Key'], 'test-key')
        self.assertEqual(arguments['headers']['Ocp-Apim-Subscription-Region'], 'centralindia')
        self.assertEqual(arguments['json'], [{'Text': 'Hello'}])

    def test_bad_configuration(self):
        for settings in [Settings('microsoft'), Settings('unknown')]:
            with self.assertRaises(TranslationError):
                Translator(settings, self.http).translate('Hello', 'en', 'es')

    def test_voice_language_matching(self):
        voice = SimpleNamespace(languages=[b'\x05en_US'], id='', name='Voice')
        self.assertTrue(voice_matches(voice, 'en', 'English'))
        self.assertFalse(voice_matches(voice, 'hi', 'Hindi'))
        voice.languages = ['409']
        self.assertTrue(voice_matches(voice, 'en', 'English'))


if __name__ == '__main__':
    unittest.main()

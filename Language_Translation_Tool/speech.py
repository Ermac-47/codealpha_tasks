"""Offline speech playback. Called on a dedicated background thread."""
import locale
import re


def voice_matches(voice, language, display_name):
    base = language.split('-')[0].lower()
    for value in getattr(voice, 'languages', []) or []:
        if isinstance(value, bytes):
            value = value.decode('utf-8', errors='ignore')
        value = str(value).lstrip(''.join(chr(i) for i in range(32))).replace('_', '-').lower()
        # Some SAPI voices report a hexadecimal Windows language identifier.
        try:
            value = locale.windows_locale.get(int(value, 16), value).replace('_', '-').lower()
        except ValueError:
            pass
        if value.split('-')[0] == base:
            return True
    description = f'{getattr(voice, "id", "")} {getattr(voice, "name", "")}'.lower()
    return display_name.split(' (')[0].lower() in description or bool(re.search(rf'\b{re.escape(base)}[-_][a-z]{{2}}\b', description))


def speak(text, language, display_name):
    import pyttsx3
    engine = pyttsx3.init()
    try:
        voice = next((v for v in engine.getProperty('voices') if voice_matches(v, language, display_name)), None)
        if voice is None:
            raise RuntimeError(f'No {display_name} voice is installed. Add a matching system speech voice to listen.')
        engine.setProperty('voice', voice.id)
        engine.setProperty('rate', 165)
        engine.say(text)
        engine.runAndWait()
    finally:
        engine.stop()

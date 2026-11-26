# Lingua - Python Translation Studio

A Python desktop application for the CodeAlpha language translation project. The interface uses CustomTkinter with a dark green theme, side-by-side editors, language selectors, and clear progress/error messages. **No Node.js, JavaScript, web server, or browser is required.**

[Back to repository overview](../README.md)

## Features

- Translate between 31 languages, including English, Hindi, Spanish, French, Arabic, Bengali, Tamil, and Japanese.
- MyMemory translation API works without a key; Microsoft Translator is optional.
- Copy translated text to the system clipboard.
- Listen to source or translated text using offline system voices through pyttsx3.
- Swap languages, clear text, and try sample phrases.
- Ctrl+Enter / Command+Enter shortcut.
- UTF-8 byte counter with provider-specific limits.
- Background translation and speech workers keep the interface responsive.
- Changes to input invalidate pending results; an outdated response cannot replace the current text.
- No saved translation history or API-key logging.

## Requirements

- Python 3.10 or later with Tk support.
- A graphical desktop session.
- Internet access for translation requests and initial dependency installation.
- A matching installed system voice for speech playback.

## Setup and run (Windows PowerShell)

From the repository root:

```powershell
cd Language_Translation_Tool
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

After setup, run only the last command from this folder. The Lingua desktop window opens directly. Close the window to exit.

On macOS/Linux, create the environment with `python3 -m venv .venv`, then use `.venv/bin/python` instead. Linux may require distribution packages for Tk and eSpeak (for example, `python3-tk`, `espeak-ng`, and its shared library). Native font rendering and speech support vary by OS.

## Use the app

1. Select the source and target languages.
2. Enter text in the left editor or choose a sample phrase.
3. Click **Translate text** or press **Ctrl+Enter**.
4. Read the result on the right. Click **Copy translation** to copy it.
5. Click **Listen** beneath either editor to play its text with a matching system voice.
6. Use **Swap** to exchange languages and place an existing result in the input, or **Clear** to reset.

Source language is chosen manually. The input can be edited during translation, but the current request must finish or time out before another begins. Results for changed input are discarded. Speech plays one utterance at a time; editing text does not interrupt an utterance already playing. Close the application to end playback early.

## Translation provider configuration

The default is MyMemory, with no `.env` required. Its per-request limit is **500 UTF-8 bytes**, which can be fewer than 500 characters for languages such as Hindi. Free-provider quotas and translation quality vary.

To use Microsoft Translator, copy the example configuration:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```dotenv
TRANSLATION_PROVIDER=microsoft
AZURE_TRANSLATOR_KEY=your-resource-key
AZURE_TRANSLATOR_REGION=your-resource-region
```

Restart the app. Microsoft mode allows up to 5,000 characters and 20,000 UTF-8 bytes. Region is needed for regional/multi-service resources. The integration uses the global v3.0 translation endpoint; private/custom endpoints require changes in `translator.py`. Existing environment variables take precedence over `.env` values.

Do not commit `.env`; it is ignored by Git. Text is sent to the selected provider only when you translate (same-language requests are handled locally). Provider retention policies apply. This app does not save submitted text or results.

## Speech and language support

Translation support does not imply an installed speech voice. The app checks installed voices for the chosen language and displays a helpful message if none matches. Offline speech uses your OS speech engine; it does not send text to a speech API. Complex-script display depends on Tk and installed fonts; Arabic/Urdu bidirectional layout may vary by platform.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests cover API request formatting, language mapping, validation, UTF-8 limits, quota/errors, network failures, missing credentials, and speech voice matching. They mock translation providers and do not speak aloud or require API credentials.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| Missing Python module | Install requirements using the same virtual-environment Python used to launch the app. |
| Tk cannot open | Run in a graphical desktop session and ensure Tk is installed. |
| Translate is disabled | Enter nonempty text within the displayed byte limit; wait for the active request to finish. |
| Request times out | Check your internet connection and retry. |
| Provider quota reached | Wait for the quota to reset or configure Microsoft Translator. |
| No matching voice | Install a system speech voice for that language. |
| No sound | Check your audio output and installed speech engine. |
| Microsoft access denied | Check key/region and restart after changing `.env`. |

## Project structure

```text
app.py                    CustomTkinter interface and background job coordination
translator.py             Provider requests, configuration, and validation
speech.py                 Offline speech and installed-voice selection
requirements.txt          Python dependencies
.env.example              Optional provider configuration
tests/test_translator.py  Unit tests with mocked providers
```

References: [CustomTkinter](https://customtkinter.tomschimansky.com/), [MyMemory API](https://mymemory.translated.net/doc/spec.php), [Microsoft Translator](https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/reference/v3/translate), [pyttsx3](https://pyttsx3.readthedocs.io/en/latest/).

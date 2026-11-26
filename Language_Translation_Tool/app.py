"""Lingua: a Python desktop translation studio. Run: python app.py."""
from pathlib import Path
import queue
import threading
import tkinter as tk

import customtkinter as ctk
from dotenv import load_dotenv

from translator import LANGUAGES, Settings, TranslationError, Translator
from speech import speak

BG = '#101a19'
PANEL = '#192725'
CARD = '#20332e'
MUTED = '#9cafa7'
INK = '#edf5ee'
ACCENT = '#b8e394'


class LinguaApp(ctk.CTk):
    def __init__(self, translator=None):
        super().__init__()
        self.translator = translator or Translator()
        self.title('Lingua | Translation Studio')
        self.geometry('1120x790')
        self.minsize(880, 680)
        self.configure(fg_color=BG)
        self.events = queue.Queue()
        self.revision = 0
        self.busy = False
        self.speaking = False
        self.result = ''
        self.closed = False
        self.source = tk.StringVar(value='English')
        self.target = tk.StringVar(value='Spanish')
        self._build()
        self.source.trace_add('write', self._changed)
        self.target.trace_add('write', self._changed)
        self.bind('<Control-Return>', lambda _: self.translate())
        self.bind('<Command-Return>', lambda _: self.translate())
        self.protocol('WM_DELETE_WINDOW', self.close)
        self._controls()
        self.after(80, self._drain)

    def label(self, parent, text, size=13, color=INK, **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=color, font=('Segoe UI', size), **kwargs)

    def button(self, parent, text, command, primary=False, **kwargs):
        return ctk.CTkButton(parent, text=text, command=command, height=38,
                            fg_color=ACCENT if primary else CARD,
                            hover_color='#c9efa7' if primary else '#30483e',
                            text_color=BG if primary else INK,
                            text_color_disabled='#718177', corner_radius=9, **kwargs)

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        header = ctk.CTkFrame(self, fg_color='transparent')
        header.grid(row=0, column=0, sticky='ew', padx=36, pady=(22, 0))
        self.label(header, '◉  lingua.', 28, ACCENT).pack(side='left')
        self.label(header, 'PYTHON DESKTOP  /  CODEALPHA', 11, MUTED).pack(side='right')
        intro = ctk.CTkFrame(self, fg_color='transparent')
        intro.grid(row=1, column=0, sticky='ew', padx=36, pady=(22, 20))
        self.label(intro, 'WORDS WITHOUT BORDERS', 11, ACCENT).pack(anchor='w')
        self.label(intro, 'A world of understanding.', 36).pack(anchor='w', pady=(4, 0))
        self.label(intro, 'From a simple hello to your next big idea. Find the right words.', 14, MUTED).pack(anchor='w', pady=(4, 0))
        workspace = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=18, border_width=1, border_color='#34483e')
        workspace.grid(row=2, column=0, sticky='nsew', padx=36)
        workspace.grid_columnconfigure((0, 2), weight=1, uniform='panels')
        workspace.grid_rowconfigure(2, weight=1)
        self.label(workspace, 'Text translator', 15).grid(row=0, column=0, sticky='w', padx=22, pady=17)
        self.label(workspace, f'●  {self.translator.settings.name}', 12, ACCENT).grid(row=0, column=2, sticky='e', padx=22)
        names = sorted(LANGUAGES)
        for column, title, variable in [(0, 'TRANSLATE FROM', self.source), (2, 'TRANSLATE TO', self.target)]:
            field = ctk.CTkFrame(workspace, fg_color='transparent')
            field.grid(row=1, column=column, sticky='ew', padx=22, pady=(0, 12))
            self.label(field, title, 10, MUTED).pack(anchor='w', pady=(0, 6))
            ctk.CTkComboBox(field, variable=variable, values=names, state='readonly', height=38,
                           fg_color=CARD, border_color='#3c5446', button_color='#3c5446',
                           button_hover_color='#506c59', dropdown_fg_color=PANEL,
                           dropdown_hover_color=CARD, text_color=INK).pack(fill='x')
        self.button(workspace, '⇄', self.swap, width=40).grid(row=1, column=1, pady=(12, 0))
        self.input = ctk.CTkTextbox(workspace, wrap='word', font=('Segoe UI', 19), fg_color='#15211f', text_color=INK, corner_radius=10, border_spacing=16, undo=True)
        self.input.grid(row=2, column=0, sticky='nsew', padx=(22, 0), pady=(0, 8))
        self.input.bind('<<Modified>>', self._text_modified)
        self.output = ctk.CTkTextbox(workspace, wrap='word', font=('Segoe UI', 19), fg_color='#24362c', text_color=INK, corner_radius=10, border_spacing=16, state='disabled')
        self.output.grid(row=2, column=2, sticky='nsew', padx=(0, 22), pady=(0, 8))
        self._output('Your words, in a new language.\n\nYour translation will appear here.', placeholder=True)
        left_tools = ctk.CTkFrame(workspace, fg_color='transparent')
        left_tools.grid(row=3, column=0, sticky='ew', padx=22, pady=(0, 16))
        self.listen_source = self.button(left_tools, 'Listen', lambda: self.listen(False), width=70)
        self.listen_source.pack(side='left')
        self.button(left_tools, 'Clear', self.clear, width=60).pack(side='left', padx=8)
        self.counter = self.label(left_tools, '', 10, MUTED)
        self.counter.pack(side='right')
        right_tools = ctk.CTkFrame(workspace, fg_color='transparent')
        right_tools.grid(row=3, column=2, sticky='ew', padx=22, pady=(0, 16))
        self.listen_result = self.button(right_tools, 'Listen', lambda: self.listen(True), width=70)
        self.listen_result.pack(side='left')
        self.copy_button = self.button(right_tools, 'Copy translation', self.copy, width=130)
        self.copy_button.pack(side='right')
        actions = ctk.CTkFrame(self, fg_color='transparent')
        actions.grid(row=3, column=0, sticky='ew', padx=36, pady=(18, 0))
        self.label(actions, 'TRY A PHRASE', 10, MUTED).pack(side='left', padx=(0, 10))
        for name, text, target in [('Hello', 'Hello! It is wonderful to meet you.', 'Spanish'), ('Travel', 'Excuse me, how do I get to the train station?', 'French'), ('Thank you', 'Thank you for your kindness. You made my day.', 'Hindi')]:
            self.button(actions, name, lambda t=text, lang=target: self.example(t, lang), width=84).pack(side='left', padx=4)
        self.translate_button = self.button(actions, 'Translate text  ↗', self.translate, primary=True, width=180)
        self.translate_button.pack(side='right')
        self.progress = ctk.CTkProgressBar(self, height=3, fg_color=BG, progress_color=ACCENT, mode='indeterminate')
        self.progress.grid(row=4, column=0, sticky='ew', padx=36, pady=(16, 0))
        self.progress.set(0)
        self.status = self.label(self, 'Ready when you are. Enter text and press Translate or Ctrl+Enter.', 12, MUTED, anchor='w', wraplength=850)
        self.status.grid(row=5, column=0, sticky='ew', padx=36, pady=(9, 5))
        self.label(self, '31 languages  •  Copy in one click  •  Offline speech with installed voices', 11, ACCENT).grid(row=6, column=0, pady=(6, 3))
        self.label(self, 'Text is sent to your selected translation provider. This app does not save translations.', 10, MUTED).grid(row=7, column=0, pady=(0, 18))

    def text(self):
        return self.input.get('1.0', 'end-1c')

    def _output(self, text, placeholder=False):
        self.output.configure(state='normal', text_color=MUTED if placeholder else INK)
        self.output.delete('1.0', 'end')
        self.output.insert('1.0', text)
        self.output.configure(state='disabled')

    def _text_modified(self, _event=None):
        if self.input.edit_modified():
            self.input.edit_modified(False)
            self._changed()

    def _changed(self, *_):
        self.revision += 1
        self.result = ''
        self._output('Your translation will appear here.', True)
        self.status.configure(text='Text or language changed. Translate when ready.', text_color=MUTED)
        self._controls()

    def _controls(self):
        text = self.text()
        size = len(text.encode('utf-8'))
        over = size > self.translator.settings.max_bytes or len(text) > 5000
        self.counter.configure(text=f'{size:,} / {self.translator.settings.max_bytes:,} bytes', text_color='#f1a38c' if over else MUTED)
        self.translate_button.configure(state='normal' if text.strip() and not over and not self.busy else 'disabled')
        self.copy_button.configure(state='normal' if self.result else 'disabled')
        self.listen_source.configure(state='normal' if text.strip() and not over and not self.speaking else 'disabled')
        self.listen_result.configure(state='normal' if self.result and not self.speaking else 'disabled')

    def example(self, text, language):
        self.source.set('English')
        self.target.set(language)
        self.input.delete('1.0', 'end')
        self.input.insert('1.0', text)
        self.input.edit_modified(False)
        self._changed()
        self.input.focus_set()

    def clear(self):
        self.input.delete('1.0', 'end')
        self.input.edit_modified(False)
        self._changed()
        self.input.focus_set()

    def swap(self):
        result, previous = self.result, self.source.get()
        self.source.set(self.target.get())
        self.target.set(previous)
        if result:
            self.input.delete('1.0', 'end')
            self.input.insert('1.0', result)
        self.input.edit_modified(False)
        self._changed()

    def translate(self):
        if self.busy:
            return
        # Flush pending text modifications before recording the revision.
        self._text_modified()
        text, source, target = self.text(), LANGUAGES[self.source.get()], LANGUAGES[self.target.get()]
        try:
            self.translator.validate(text, source, target)
        except TranslationError as exc:
            self.status.configure(text=str(exc), text_color='#f1a38c')
            return
        self.busy = True
        revision = self.revision
        self.progress.start()
        self.translate_button.configure(text='Translating…')
        self.status.configure(text='Finding the right words…', text_color=ACCENT)
        self._controls()

        def work():
            try:
                result = self.translator.translate(text, source, target)
                self.events.put(('translated', revision, result))
            except Exception as exc:
                self.events.put(('error', revision, str(exc) if isinstance(exc, TranslationError) else 'Translation failed. Please try again.'))
        threading.Thread(target=work, daemon=True).start()

    def copy(self):
        if self.result:
            self.clipboard_clear()
            self.clipboard_append(self.result)
            self.status.configure(text='Translation copied to your clipboard.', text_color=ACCENT)

    def listen(self, translated):
        if self.speaking:
            return
        text = self.result if translated else self.text()
        name = self.target.get() if translated else self.source.get()
        if not text.strip():
            return
        self.speaking = True
        self._controls()
        self.status.configure(text=f'Playing {name} using an installed system voice…', text_color=ACCENT)
        def work():
            try:
                speak(text, LANGUAGES[name], name)
                self.events.put(('speech', None, 'Playback finished.'))
            except Exception as exc:
                message = str(exc) if isinstance(exc, RuntimeError) else 'Speech is unavailable. Check your installed system voices and audio output.'
                self.events.put(('speech_error', None, message))
        threading.Thread(target=work, daemon=True).start()

    def _drain(self):
        if self.closed:
            return
        while not self.events.empty():
            kind, revision, message = self.events.get_nowait()
            if kind.startswith('speech'):
                self.speaking = False
                self.status.configure(text=message, text_color='#f1a38c' if kind == 'speech_error' else ACCENT)
            else:
                self.busy = False
                self.progress.stop()
                self.progress.set(0)
                self.translate_button.configure(text='Translate text  ↗')
                if revision == self.revision:
                    if kind == 'translated':
                        self.result = message
                        self._output(message)
                        self.status.configure(text='Translation ready. Listen, copy, or keep exploring.', text_color=ACCENT)
                    else:
                        self.status.configure(text=message, text_color='#f1a38c')
            self._controls()
        self.after(80, self._drain)

    def close(self):
        self.closed = True
        self.destroy()


def main():
    load_dotenv(Path(__file__).resolve().parent / '.env')
    ctk.set_appearance_mode('dark')
    ctk.set_default_color_theme('green')
    LinguaApp(Translator(Settings.from_env())).mainloop()


if __name__ == '__main__':
    main()

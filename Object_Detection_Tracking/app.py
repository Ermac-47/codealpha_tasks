"""Orbit: an entirely Python desktop computer-vision workspace."""
from pathlib import Path
import time
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from tracking import Options, TrackingEngine

BG, PANEL, CARD = '#101719', '#1a2527', '#263735'
TEXT, MUTED, ACCENT = '#ecf3ed', '#9baea7', '#b8e394'


class OrbitApp(ctk.CTk):
    def __init__(self, engine=None):
        super().__init__()
        self.title('Orbit | Object Detection & Tracking')
        self.geometry('1180x780')
        self.minsize(940, 680)
        self.configure(fg_color=BG)
        self.engine = engine or TrackingEngine()
        self.video_path = ''
        self.display_image = None
        self.last_image_key = None
        self.last_objects = None
        self.local_notice = ''
        self.closing = False
        self.close_started = 0
        self.source = tk.StringVar(value='Webcam')
        self.camera = tk.StringVar(value='0')
        self.category = tk.StringVar(value='All objects')
        self.resolution = tk.StringVar(value='640')
        self.trails = tk.BooleanVar(value=True)
        self.controls = []
        self._build()
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(80, self._poll)

    def label(self, parent, text, size=13, color=TEXT, **kwargs):
        return ctk.CTkLabel(parent, text=text, font=('Segoe UI', size), text_color=color, **kwargs)

    def button(self, parent, text, command, primary=False, **kwargs):
        return ctk.CTkButton(parent, text=text, command=command, height=37, corner_radius=8,
                            fg_color=ACCENT if primary else CARD,
                            hover_color='#c9efa7' if primary else '#3a5047',
                            text_color=BG if primary else TEXT, **kwargs)

    def menu(self, parent, variable, values):
        widget = ctk.CTkOptionMenu(parent, variable=variable, values=values, height=33,
                                   fg_color=CARD, button_color='#3d5548', button_hover_color='#4e6c5c',
                                   dropdown_fg_color=PANEL, dropdown_hover_color=CARD)
        widget.pack(fill='x', padx=18, pady=(0, 12))
        self.controls.append(widget)
        return widget

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, fg_color='transparent')
        header.grid(row=0, column=0, sticky='ew', padx=28, pady=22)
        self.label(header, '◉  orbit', 30, ACCENT).pack(side='left')
        self.label(header, 'VISION WORKSPACE  /  PYTHON DESKTOP', 11, MUTED).pack(side='right')
        body = ctk.CTkFrame(self, fg_color='transparent')
        body.grid(row=1, column=0, sticky='nsew', padx=28)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color='transparent')
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 20))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)
        self.label(left, 'See more. Track everything.', 28).grid(row=0, column=0, sticky='w', pady=(0, 4))
        self.label(left, 'YOLO11 Nano + ByteTrack  •  80 object classes', 12, MUTED).grid(row=1, column=0, sticky='w', pady=(0, 18))
        stage = ctk.CTkFrame(left, fg_color='#111d1f', border_color='#344744', border_width=1, corner_radius=15)
        stage.grid(row=2, column=0, sticky='nsew')
        stage.grid_columnconfigure(0, weight=1)
        stage.grid_rowconfigure(1, weight=1)
        self.stage_status = self.label(stage, 'LIVE WORKSPACE     /     STANDBY', 11, ACCENT)
        self.stage_status.grid(row=0, column=0, sticky='w', padx=18, pady=12)
        self.canvas = self.label(stage, '◎\n\nYour next perspective starts here.\n\nConnect a camera or choose a video file.', 18, MUTED)
        self.canvas.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
        self.frame_label = self.label(stage, 'FRAME 000000     •     00:00', 10, MUTED)
        self.frame_label.grid(row=2, column=0, sticky='e', padx=18, pady=10)
        self.progress = ctk.CTkProgressBar(left, height=4, progress_color=ACCENT, fg_color=CARD)
        self.progress.grid(row=3, column=0, sticky='ew', pady=(10, 15))
        self.progress.set(0)
        stats = ctk.CTkFrame(left, fg_color='transparent')
        stats.grid(row=4, column=0, sticky='ew')
        stats.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform='stats')
        self.metrics = {}
        for col, (key, title) in enumerate([('active', 'ACTIVE TRACKS'), ('unique', 'UNIQUE IDS'), ('fps', 'PROCESSING FPS'), ('inference_ms', 'INFERENCE / MS')]):
            card = ctk.CTkFrame(stats, fg_color=PANEL, corner_radius=10)
            card.grid(row=0, column=col, sticky='ew', padx=(0, 8) if col < 3 else 0)
            self.label(card, title, 9, MUTED).pack(pady=(12, 0))
            self.metrics[key] = self.label(card, '0', 27, ACCENT if col == 0 else TEXT)
            self.metrics[key].pack(pady=(3, 12))
        self.object_list = ctk.CTkTextbox(left, height=105, fg_color=PANEL, text_color=MUTED, font=('Consolas', 12), corner_radius=10, state='disabled')
        self.object_list.grid(row=5, column=0, sticky='ew', pady=(15, 0))
        side = ctk.CTkScrollableFrame(body, width=260, fg_color=PANEL, corner_radius=14)
        side.grid(row=0, column=1, sticky='ns')
        self.label(side, 'Session setup', 19).pack(anchor='w', padx=18, pady=(16, 18))
        self.label(side, 'VIDEO SOURCE', 10, MUTED).pack(anchor='w', padx=18, pady=(0, 8))
        source_menu = self.menu(side, self.source, ['Webcam', 'Video file'])
        source_menu.configure(command=lambda _: self._source_controls())
        self.label(side, 'Camera index', 12).pack(anchor='w', padx=18, pady=(0, 6))
        self.camera_menu = self.menu(side, self.camera, [str(i) for i in range(10)])
        self.browse = self.button(side, 'Choose video file…', self.choose_video)
        self.browse.pack(fill='x', padx=18, pady=(0, 7))
        self.controls.append(self.browse)
        self.file_label = self.label(side, 'No file selected', 10, MUTED, wraplength=215)
        self.file_label.pack(padx=18, pady=(0, 18))
        self.conf_label = self.label(side, 'Confidence threshold   35%', 12)
        self.conf_label.pack(anchor='w', padx=18, pady=(0, 8))
        self.confidence = ctk.CTkSlider(side, from_=10, to=90, number_of_steps=80, progress_color=ACCENT, button_color=ACCENT, command=lambda v: self.conf_label.configure(text=f'Confidence threshold   {int(v)}%'))
        self.confidence.set(35)
        self.confidence.pack(fill='x', padx=18, pady=(0, 18))
        self.controls.append(self.confidence)
        self.label(side, 'Object filter', 12).pack(anchor='w', padx=18, pady=(0, 6))
        self.menu(side, self.category, ['All objects', 'People', 'Vehicles', 'Animals'])
        self.label(side, 'Inference resolution', 12).pack(anchor='w', padx=18, pady=(0, 6))
        self.menu(side, self.resolution, ['640', '320'])
        toggle = ctk.CTkSwitch(side, text='Show motion trails', variable=self.trails, progress_color='#609b45')
        toggle.pack(anchor='w', padx=18, pady=(2, 18))
        self.controls.append(toggle)
        self.start_button = self.button(side, '▶  Start tracking', self.start, primary=True)
        self.start_button.pack(fill='x', padx=18, pady=(0, 8))
        self.stop_button = self.button(side, '■  Stop session', self.stop, state='disabled')
        self.stop_button.pack(fill='x', padx=18, pady=(0, 8))
        self.export_button = self.button(side, 'Export session CSV', self.export, state='disabled')
        self.export_button.pack(fill='x', padx=18, pady=(0, 12))
        self.label(side, 'Settings apply to the next session.\n320 px is faster on a CPU.', 10, MUTED).pack(pady=(0, 12))
        self.status = self.label(self, 'Choose a source to begin.', 12, MUTED, anchor='w', wraplength=900)
        self.status.grid(row=2, column=0, sticky='ew', padx=28, pady=(15, 6))
        self.label(self, 'LOCAL PROCESSING  •  Your video stays on this computer  •  CODEALPHA TASK 04', 10, ACCENT).grid(row=3, column=0, pady=(0, 16))
        self._source_controls()

    def _source_controls(self):
        if not self.engine.running():
            self.camera_menu.configure(state='normal' if self.source.get() == 'Webcam' else 'disabled')
            self.browse.configure(state='normal' if self.source.get() == 'Video file' else 'disabled')

    def choose_video(self):
        path = filedialog.askopenfilename(parent=self, title='Choose a video', filetypes=[('Video files', '*.mp4 *.avi *.mov *.mkv *.webm *.m4v'), ('All files', '*.*')])
        if path:
            self.video_path = path
            self.file_label.configure(text=Path(path).name)
            self.local_notice = ''

    def start(self):
        try:
            options = Options(source=self.source.get(), camera=int(self.camera.get()), video=self.video_path,
                              confidence=self.confidence.get() / 100, resolution=int(self.resolution.get()),
                              category=self.category.get(), trails=self.trails.get())
            self.engine.start(options)
            self.local_notice = ''
            self.canvas.configure(image=None, text='Preparing your session…\n\nThe first run may download model weights.')
            self.display_image = None
            self.last_image_key = None
        except (ValueError, RuntimeError) as exc:
            self.local_notice = str(exc)

    def stop(self):
        self.local_notice = ''
        self.engine.stop()

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, title='Export tracking report', defaultextension='.csv', initialfile='orbit-session.csv', filetypes=[('CSV report', '*.csv')])
        if path:
            try:
                Path(path).write_text(self.engine.report(), encoding='utf-8', newline='')
                self.local_notice = f'Saved report: {path}'
            except OSError as exc:
                self.local_notice = f'Could not save report: {exc}'

    def _poll(self):
        if self.closing:
            if not self.engine.running() or time.monotonic() - self.close_started > 4:
                self.destroy()
                return
            self.after(100, self._poll)
            return
        state, image, sequence = self.engine.snapshot()
        running = self.engine.running()
        for widget in self.controls:
            widget.configure(state='disabled' if running else 'normal')
        self._source_controls()
        self.start_button.configure(state='disabled' if running else 'normal')
        self.stop_button.configure(state='normal' if running and state['status'] != 'stopping' else 'disabled')
        self.export_button.configure(state='normal' if state['unique'] else 'disabled')
        self.status.configure(text=self.local_notice or state['message'], text_color='#efb09b' if state['status'] == 'error' else MUTED)
        self.stage_status.configure(text=f'LIVE WORKSPACE     /     {state["status"].upper()}')
        self.progress.set(state['progress'])
        for key, widget in self.metrics.items():
            widget.configure(text=str(state[key]))
        seconds = int(state['elapsed'])
        self.frame_label.configure(text=f'FRAME {state["frame"]:06d}     •     {seconds // 60:02d}:{seconds % 60:02d}')
        if image is not None:
            # Use the parent viewport to avoid image-driven label growth after resizing.
            scaling = self.canvas._get_widget_scaling()
            width = max(50, int(self.canvas.master.winfo_width() / scaling) - 32)
            height = max(50, int(self.canvas.master.winfo_height() / scaling) - 100)
            key = sequence, width, height
            if key != self.last_image_key:
                ratio = min(width / image.width, height / image.height)
                size = max(1, int(image.width * ratio)), max(1, int(image.height * ratio))
                self.display_image = ctk.CTkImage(light_image=image, dark_image=image, size=size)
                self.canvas.configure(image=self.display_image, text='')
                self.last_image_key = key
        objects = state['objects']
        signature = [(o['id'], o['label'], round(o['confidence'], 2)) for o in objects]
        if signature != self.last_objects:
            lines = ['OBJECT / TRACK ID                         CONFIDENCE']
            lines.extend(f'{o["label"]:16} #{str(o["id"]) if o["id"] is not None else "pending":<12} {o["confidence"]:.0%}' for o in objects)
            if not objects:
                lines.append('Tracked objects will appear here.')
            self.object_list.configure(state='normal')
            self.object_list.delete('1.0', 'end')
            self.object_list.insert('1.0', '\n'.join(lines))
            self.object_list.configure(state='disabled')
            self.last_objects = signature
        self.after(80, self._poll)

    def close(self):
        self.engine.stop()
        self.closing = True
        self.close_started = time.monotonic()
        self.withdraw()


def main():
    ctk.set_appearance_mode('dark')
    ctk.set_default_color_theme('green')
    OrbitApp().mainloop()


if __name__ == '__main__':
    main()

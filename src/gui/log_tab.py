import logging
import queue
import tkinter as tk
from collections import deque
from contextlib import suppress
from datetime import datetime

import customtkinter as ctk

from src.gui.styles import (COLORS, MONO_FONT, create_button, create_card,
                            create_section_title, pick_color)

LOG_LINES_LIMIT = 500
LOG_LEVEL_TAGS = {
    logging.WARNING: "warning",
    logging.ERROR: "error",
    logging.CRITICAL: "error",
}


# Custom logging handler that puts records into a queue; the tab shows them from the Tk main loop
class LogTabHandler(logging.Handler):
    def __init__(self, incoming):
        super().__init__()
        self.incoming = incoming

    # Logs may come from other threads, so nothing of Tk is touched here
    def emit(self, record):
        try:
            self.incoming.put((
                record.levelno,
                datetime.fromtimestamp(record.created).strftime("%H:%M:%S"),
                record.getMessage(),
            ))
        except Exception:
            self.handleError(record)


# "Журнал" tab: what happens inside the assistant, warnings and errors are colored
class LogTab:
    def __init__(self, parent, lines=None):
        self.tab = parent
        # Page background follows the window theme
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.lines = deque(lines or [], maxlen=LOG_LINES_LIMIT)
        self.log_textbox = None
        self.log_handler = None
        self.incoming = queue.Queue()
        self.poll_job = None

        self.create_widgets()
        self.restore_lines()
        self.setup_logging()

    def create_widgets(self):
        self.tab.grid_columnconfigure(0, weight=1)
        self.tab.grid_rowconfigure(0, weight=0)
        self.tab.grid_rowconfigure(1, weight=1)

        create_section_title(
            self.tab,
            "Журнал",
            "Что происходит внутри ассистента",
            grid_kw={"row": 0, "column": 0, "sticky": "ew", "padx": 24, "pady": (18, 14)}
        )

        clear_button = create_button(self.tab, "Очистить", self.clear, 110, "secondary")
        clear_button.configure(height=34, corner_radius=17)
        clear_button.grid(row=0, column=1, sticky="e", padx=(0, 24))

        logs_frame = create_card(self.tab)
        logs_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=24, pady=(0, 20))

        self.log_textbox = ctk.CTkTextbox(
            logs_frame,
            wrap="word",
            corner_radius=18,
            fg_color="transparent",
            text_color=COLORS["text"],
            font=(MONO_FONT, 12)
        )
        self.log_textbox.pack(fill="both", expand=True, padx=8, pady=8)

        # Tags take plain colors (not pairs), so the ones of the theme that is shown are picked here
        self.log_textbox.tag_config("time", foreground=pick_color(COLORS["muted"]))
        self.log_textbox.tag_config("warning", foreground=pick_color(COLORS["warning"]))
        self.log_textbox.tag_config("error", foreground=pick_color(COLORS["danger_text"]))
        self.log_textbox.configure(state="disabled")

    # Put back the lines that were shown before the interface was built again
    def restore_lines(self):
        for line in self.lines:
            self.insert_line(line)
        self.trim()
        self.finish()

    def insert_line(self, line):
        level, time_text, message = line
        textbox = self.log_textbox
        textbox.configure(state="normal")
        textbox.insert("end", time_text + "  ", "time")

        tag = LOG_LEVEL_TAGS.get(level)
        if tag:
            textbox.insert("end", message + "\n", tag)
        else:
            textbox.insert("end", message + "\n")

    # Do not let the log grow endlessly
    def trim(self):
        count = int(self.log_textbox.index("end-1c").split(".")[0])
        if count > LOG_LINES_LIMIT:
            self.log_textbox.delete("1.0", f"{count - LOG_LINES_LIMIT + 1}.0")

    def finish(self):
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    # Add a new line to the end of the log
    def append(self, line):
        self.lines.append(line)
        self.insert_line(line)
        self.trim()
        self.finish()

    def clear(self):
        self.lines.clear()
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def setup_logging(self):
        self.log_handler = LogTabHandler(self.incoming)

        root_logger = logging.getLogger()
        root_logger.addHandler(self.log_handler)
        root_logger.setLevel(logging.INFO)

        self.poll()

    # Show the records that came from any thread, then look again a moment later
    def poll(self):
        with suppress(queue.Empty):
            while True:
                self.append(self.incoming.get_nowait())
        self.poll_job = self.log_textbox.after(100, self.poll)

    # Detach the log handler and stop looking for new records before the tab is destroyed
    def close(self):
        logging.getLogger().removeHandler(self.log_handler)
        if self.poll_job is not None:
            with suppress(tk.TclError):
                self.log_textbox.after_cancel(self.poll_job)
            self.poll_job = None

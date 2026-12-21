import tkinter as tk
from contextlib import suppress

import customtkinter as ctk

from src.gui.styles import COLORS, FONT, pick_color


# Read-only list of commands; a click selects the whole block under the cursor
class CommandsList:
    # Block borders are found by this header line
    COMMAND_PREFIX = "Команда: "

    def __init__(self, parent):
        self.selected_name = None
        self._names = set()

        self.textbox = ctk.CTkTextbox(
            parent,
            wrap="word",
            corner_radius=12,
            border_width=0,
            fg_color="transparent",
            text_color=COLORS["text"],
            font=(FONT, 13),
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["muted"]
        )
        self.textbox.pack(fill="both", expand=True, padx=12, pady=12)

        # Bound on the inner tk.Text: the handler needs its index() and get()
        self.textbox._textbox.bind("<Button-1>", self._on_click, add="+")
        self.textbox._textbox.tag_configure("selected", background=pick_color(COLORS["accent_soft"]))

    def show(self, commands):
        self._names = {cmd.get("command") for cmd in commands}
        self.selected_name = None

        textbox = self.textbox
        textbox.configure(state="normal")
        textbox.delete("1.0", "end")

        if not commands:
            textbox.insert("end", "\n\n          Команды пока не добавлены.\n          Нажмите «Добавить команду», чтобы создать первую.")

        for cmd in commands:
            triggers = ", ".join(str(t) for t in cmd.get("triggers", []))
            parameters = ", ".join(str(p) for p in cmd.get("parameters", []))
            textbox.insert("end", (
                f"{self.COMMAND_PREFIX}{cmd.get('command', '')}\n"
                f"Триггеры: {triggers}\n"
                f"Действие: {cmd.get('make', '')}\n"
                f"Обработчик: {cmd.get('handler', '')}\n"
                f"Параметры: {parameters}\n"
                f"Ответ: {cmd.get('say', '')}\n"
                f"{'─' * 55}\n\n"
            ))

        # Disabled so the user can click and select but not type
        textbox.configure(state="disabled")

    def _on_click(self, event):
        widget = event.widget
        # A click outside the text can give an index tk can't parse
        with suppress(tk.TclError, ValueError):
            clicked_line = int(widget.index(f"@{event.x},{event.y}").split(".")[0])

            header = self._find_header(widget, clicked_line)
            if header is None or header[1] not in self._names:
                return

            header_line, name = header
            self.selected_name = name

            widget.tag_remove("selected", "1.0", "end")
            widget.tag_add("selected", f"{header_line}.0", f"{self._block_end(widget, header_line)}.0")

    def _find_header(self, widget, line):
        for number in range(line, 0, -1):
            text = widget.get(f"{number}.0", f"{number}.end")
            if text.startswith(self.COMMAND_PREFIX):
                return number, text[len(self.COMMAND_PREFIX):].strip()
        return None

    # Exclusive end: the next header line, or just past the last line
    def _block_end(self, widget, header_line):
        last_line = int(widget.index("end-1c").split(".")[0])
        end = header_line + 1
        while end <= last_line and not widget.get(f"{end}.0", f"{end}.end").startswith(self.COMMAND_PREFIX):
            end += 1
        return end

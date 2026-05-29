#!/usr/bin/env python3
"""
Desktop UI for ash.py.
"""

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import anthropic
except ImportError:
    anthropic = None

from ash import EXAMPLES, LANGUAGES


MODEL = "claude-sonnet-4-20250514"


class CodeGeneratorApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("AI Code Generator")
        self.geometry("1120x760")
        self.minsize(880, 620)

        self.events = queue.Queue()
        self.generated_code = ""
        self.worker = None

        self._build_theme()
        self._build_layout()
        self._poll_events()

    def _build_theme(self):
        self.configure(bg="#f6f7f9")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("SF Pro Text", 13), background="#f6f7f9", foreground="#18202a")
        style.configure("TFrame", background="#f6f7f9")
        style.configure("Panel.TFrame", background="#ffffff", borderwidth=1, relief="solid")
        style.configure("TLabel", background="#f6f7f9")
        style.configure("Panel.TLabel", background="#ffffff")
        style.configure("Title.TLabel", font=("SF Pro Display", 22, "bold"), background="#f6f7f9")
        style.configure("Muted.TLabel", foreground="#687385", background="#f6f7f9")
        style.configure("PanelMuted.TLabel", foreground="#687385", background="#ffffff")
        style.configure("TButton", padding=(14, 9))
        style.configure("Primary.TButton", background="#1769e0", foreground="#ffffff", padding=(16, 10))
        style.map("Primary.TButton", background=[("active", "#0f58c7"), ("disabled", "#9bb8e8")])
        style.configure("TCombobox", padding=(8, 7))

    def _build_layout(self):
        shell = ttk.Frame(self, padding=24)
        shell.pack(fill=tk.BOTH, expand=True)
        shell.columnconfigure(0, weight=0, minsize=350)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(1, weight=1)

        ttk.Label(shell, text="AI Code Generator", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(
            shell,
            text="Describe the code you need, pick a language, and generate a ready-to-run file.",
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="e", padx=(20, 0))

        controls = ttk.Frame(shell, style="Panel.TFrame", padding=18)
        controls.grid(row=1, column=0, sticky="nsew", pady=(22, 0), padx=(0, 18))
        controls.columnconfigure(0, weight=1)

        ttk.Label(controls, text="Language", style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        self.language = tk.StringVar(value="Python")
        language_box = ttk.Combobox(
            controls,
            textvariable=self.language,
            values=LANGUAGES,
            state="readonly",
        )
        language_box.grid(row=1, column=0, sticky="ew", pady=(6, 18))

        ttk.Label(controls, text="Prompt", style="Panel.TLabel").grid(row=2, column=0, sticky="w")
        self.prompt = tk.Text(
            controls,
            height=10,
            wrap="word",
            relief="solid",
            borderwidth=1,
            padx=10,
            pady=10,
            font=("SF Pro Text", 13),
            bg="#fbfcfe",
            fg="#18202a",
            insertbackground="#18202a",
        )
        self.prompt.grid(row=3, column=0, sticky="ew", pady=(6, 18))

        ttk.Label(controls, text="Examples", style="Panel.TLabel").grid(row=4, column=0, sticky="w")
        examples = ttk.Frame(controls, style="Panel.TFrame")
        examples.grid(row=5, column=0, sticky="ew", pady=(8, 18))
        examples.columnconfigure(0, weight=1)

        for index, (label, example_prompt) in enumerate(EXAMPLES):
            button = ttk.Button(
                examples,
                text=label,
                command=lambda value=example_prompt: self._use_example(value),
            )
            button.grid(row=index, column=0, sticky="ew", pady=(0, 6))

        api_frame = ttk.Frame(controls, style="Panel.TFrame")
        api_frame.grid(row=6, column=0, sticky="ew", pady=(4, 18))
        api_frame.columnconfigure(0, weight=1)
        ttk.Label(api_frame, text="API key", style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        self.api_key = tk.StringVar(value=os.environ.get("ANTHROPIC_API_KEY", ""))
        self.key_entry = ttk.Entry(api_frame, textvariable=self.api_key, show="*", width=32)
        self.key_entry.grid(row=1, column=0, sticky="ew", pady=(6, 0))

        actions = ttk.Frame(controls, style="Panel.TFrame")
        actions.grid(row=7, column=0, sticky="ew")
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)

        self.generate_button = ttk.Button(
            actions,
            text="Generate",
            style="Primary.TButton",
            command=self._start_generation,
        )
        self.generate_button.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.save_button = ttk.Button(actions, text="Save", command=self._save_code, state=tk.DISABLED)
        self.save_button.grid(row=1, column=0, sticky="ew", pady=(10, 0), padx=(0, 5))

        self.clear_button = ttk.Button(actions, text="Clear", command=self._clear)
        self.clear_button.grid(row=1, column=1, sticky="ew", pady=(10, 0), padx=(5, 0))

        output_panel = ttk.Frame(shell, style="Panel.TFrame", padding=0)
        output_panel.grid(row=1, column=1, sticky="nsew", pady=(22, 0))
        output_panel.columnconfigure(0, weight=1)
        output_panel.rowconfigure(1, weight=1)

        output_header = ttk.Frame(output_panel, style="Panel.TFrame", padding=(16, 14))
        output_header.grid(row=0, column=0, sticky="ew")
        output_header.columnconfigure(0, weight=1)
        ttk.Label(output_header, text="Generated code", style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        self.status = tk.StringVar(value="Ready")
        ttk.Label(output_header, textvariable=self.status, style="PanelMuted.TLabel").grid(row=0, column=1, sticky="e")

        code_frame = ttk.Frame(output_panel, style="Panel.TFrame")
        code_frame.grid(row=1, column=0, sticky="nsew")
        code_frame.columnconfigure(0, weight=1)
        code_frame.rowconfigure(0, weight=1)

        self.output = tk.Text(
            code_frame,
            wrap="none",
            relief="flat",
            padx=16,
            pady=16,
            font=("Menlo", 12),
            bg="#101722",
            fg="#e7eef7",
            insertbackground="#e7eef7",
        )
        self.output.grid(row=0, column=0, sticky="nsew")

        y_scroll = ttk.Scrollbar(code_frame, orient=tk.VERTICAL, command=self.output.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll = ttk.Scrollbar(code_frame, orient=tk.HORIZONTAL, command=self.output.xview)
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.output.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

    def _use_example(self, value):
        self.prompt.delete("1.0", tk.END)
        self.prompt.insert("1.0", value)

    def _set_busy(self, busy):
        self.generate_button.configure(state=tk.DISABLED if busy else tk.NORMAL)
        self.save_button.configure(state=tk.DISABLED if busy or not self.generated_code else tk.NORMAL)
        self.status.set("Generating..." if busy else "Ready")

    def _start_generation(self):
        if anthropic is None:
            messagebox.showerror("Missing dependency", "Install the Anthropic package with: pip install anthropic")
            return

        prompt = self.prompt.get("1.0", tk.END).strip()
        if not prompt:
            messagebox.showwarning("Prompt required", "Describe what you want to build first.")
            return

        api_key = self.api_key.get().strip()
        if not api_key:
            messagebox.showwarning("API key required", "Enter your Anthropic API key first.")
            return

        self.generated_code = ""
        self.output.delete("1.0", tk.END)
        self._set_busy(True)

        language = self.language.get()
        self.worker = threading.Thread(
            target=self._generate_code,
            args=(prompt, language, api_key),
            daemon=True,
        )
        self.worker.start()

    def _generate_code(self, prompt, language, api_key):
        try:
            client = anthropic.Anthropic(api_key=api_key)
            system = (
                f"You are an expert {language} programmer. "
                "Output ONLY raw code -- no markdown fences, no backticks, "
                "no preamble, no explanation. Just the code, ready to run."
            )
            user_msg = f"Write {language} code for: {prompt}"

            with client.messages.stream(
                model=MODEL,
                max_tokens=2048,
                system=system,
                messages=[{"role": "user", "content": user_msg}],
            ) as stream:
                for text in stream.text_stream:
                    self.events.put(("chunk", text))
            self.events.put(("done", None))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _poll_events(self):
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "chunk":
                    self.generated_code += payload
                    self.output.insert(tk.END, payload)
                    self.output.see(tk.END)
                elif event == "done":
                    self.status.set("Generated")
                    self._set_busy(False)
                    self.save_button.configure(state=tk.NORMAL if self.generated_code else tk.DISABLED)
                elif event == "error":
                    self.status.set("Failed")
                    self._set_busy(False)
                    messagebox.showerror("Generation failed", payload)
        except queue.Empty:
            pass

        self.after(80, self._poll_events)

    def _save_code(self):
        if not self.generated_code:
            return

        ext_map = {
            "Python": "py",
            "JavaScript": "js",
            "TypeScript": "ts",
            "Rust": "rs",
            "Go": "go",
            "Java": "java",
            "C++": "cpp",
            "C#": "cs",
            "Kotlin": "kt",
            "Swift": "swift",
            "Ruby": "rb",
            "PHP": "php",
            "Bash": "sh",
            "SQL": "sql",
            "R": "r",
            "Lua": "lua",
            "Haskell": "hs",
            "Elixir": "ex",
        }
        extension = ext_map.get(self.language.get(), "txt")
        filename = filedialog.asksaveasfilename(
            title="Save generated code",
            defaultextension=f".{extension}",
            filetypes=[(f"{self.language.get()} files", f"*.{extension}"), ("All files", "*.*")],
            initialfile=f"output.{extension}",
        )
        if not filename:
            return

        with open(filename, "w", encoding="utf-8") as file:
            file.write(self.generated_code)
        self.status.set(f"Saved {os.path.basename(filename)}")

    def _clear(self):
        self.prompt.delete("1.0", tk.END)
        self.output.delete("1.0", tk.END)
        self.generated_code = ""
        self.save_button.configure(state=tk.DISABLED)
        self.status.set("Ready")


def main():
    app = CodeGeneratorApp()
    app.mainloop()


if __name__ == "__main__":
    main()

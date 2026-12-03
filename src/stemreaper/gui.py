from __future__ import annotations

import os
import platform
import queue
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from shutil import which
from tkinter import filedialog, messagebox, ttk

from stemreaper import __version__
from stemreaper.download import download_cc_wav
from stemreaper.legal import ATTESTATION, RightsError
from stemreaper.names import AUDIO_EXTENSIONS, MODELS
from stemreaper.pipeline import JobResult, run_local, run_youtube
from stemreaper.process import Cancelled
from stemreaper.separate import separate


def run_gui() -> None:
    try:
        App().mainloop()
    except tk.TclError as exc:
        raise SystemExit(
            "Não consegui abrir a janela porque o Python está sem Tk. "
            "No Fedora Workstation: sudo dnf install python3-tkinter. "
            "No Fedora Atomic (Silverblue, Kinoite, Bazzite): "
            "rpm-ostree install python3-tkinter e reinicie. "
            "No Debian ou Ubuntu: sudo apt install python3-tk.\n"
            f"{exc}"
        ) from exc


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"StemReaper {__version__}")
        self.geometry("760x700")
        self.minsize(640, 580)
        self._cancel = threading.Event()
        self._worker: threading.Thread | None = None
        self._events: queue.Queue = queue.Queue()
        self._result: JobResult | None = None

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        root = ttk.Frame(self, padding=16)
        root.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(9, weight=1)

        ttk.Label(root, text="StemReaper", font=("", 18, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(
            root,
            text=(
                "Arquivo local que você pode usar, ou um vídeo do YouTube em "
                "Creative Commons. O programa recusa clipe com a licença padrão do YouTube."
            ),
            wraplength=700,
        ).grid(row=1, column=0, sticky="ew", pady=(4, 12))

        self.source = tk.StringVar(value="arquivo")
        source_row = ttk.Frame(root)
        source_row.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ttk.Radiobutton(
            source_row,
            text="Arquivo local",
            variable=self.source,
            value="arquivo",
            command=self._toggle_source,
        ).pack(side="left")
        ttk.Radiobutton(
            source_row,
            text="YouTube (só Creative Commons)",
            variable=self.source,
            value="youtube",
            command=self._toggle_source,
        ).pack(side="left", padx=(16, 0))

        self.file_row = ttk.Frame(root)
        self.file_row.grid(row=3, column=0, sticky="ew", pady=4)
        self.file_row.columnconfigure(0, weight=1)
        self.file_var = tk.StringVar()
        ttk.Entry(self.file_row, textvariable=self.file_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(self.file_row, text="Escolher arquivo", command=self._pick_file).grid(
            row=0, column=1, padx=(8, 0)
        )

        self.url_row = ttk.Frame(root)
        self.url_row.grid(row=3, column=0, sticky="ew", pady=4)
        self.url_row.grid_remove()
        self.url_row.columnconfigure(0, weight=1)
        self.url_var = tk.StringVar()
        ttk.Entry(self.url_row, textvariable=self.url_var).grid(row=0, column=0, sticky="ew")

        out_row = ttk.Frame(root)
        out_row.grid(row=4, column=0, sticky="ew", pady=4)
        out_row.columnconfigure(1, weight=1)
        ttk.Label(out_row, text="Pasta de saída").grid(row=0, column=0, padx=(0, 8))
        self.out_var = tk.StringVar()
        ttk.Entry(out_row, textvariable=self.out_var).grid(row=0, column=1, sticky="ew")
        ttk.Button(out_row, text="Escolher pasta", command=self._pick_output).grid(
            row=0, column=2, padx=(8, 0)
        )

        options = ttk.Frame(root)
        options.grid(row=5, column=0, sticky="ew", pady=(8, 4))
        ttk.Label(options, text="Modelo").grid(row=0, column=0, padx=(0, 8))
        self.model_var = tk.StringVar(value="htdemucs_6s")
        ttk.Combobox(
            options,
            textvariable=self.model_var,
            values=list(MODELS),
            state="readonly",
            width=18,
        ).grid(row=0, column=1, sticky="w")
        self.model_hint = ttk.Label(options, text=str(MODELS["htdemucs_6s"]["label"]))
        self.model_hint.grid(row=0, column=2, padx=(12, 0), sticky="w")
        self.model_var.trace_add("write", self._update_model_hint)

        ttk.Label(options, text="BPM do click").grid(row=1, column=0, padx=(0, 8), pady=(8, 0))
        self.bpm_var = tk.StringVar(value="120")
        ttk.Spinbox(options, from_=40, to=240, textvariable=self.bpm_var, width=8).grid(
            row=1, column=1, sticky="w", pady=(8, 0)
        )

        ttk.Label(root, text=ATTESTATION, wraplength=700).grid(
            row=6, column=0, sticky="ew", pady=(12, 4)
        )
        self.attest = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            root,
            text="Eu confirmo o texto acima",
            variable=self.attest,
        ).grid(row=7, column=0, sticky="w", pady=(0, 8))

        buttons = ttk.Frame(root)
        buttons.grid(row=8, column=0, sticky="ew", pady=(0, 8))
        self.start_button = ttk.Button(buttons, text="Gerar projeto", command=self._start)
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(buttons, text="Cancelar", command=self._cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=(8, 0))
        self.open_button = ttk.Button(
            buttons, text="Abrir no Reaper", command=self._open_reaper, state="disabled"
        )
        self.open_button.pack(side="left", padx=(8, 0))
        self.folder_button = ttk.Button(
            buttons, text="Mostrar pasta", command=self._reveal, state="disabled"
        )
        self.folder_button.pack(side="left", padx=(8, 0))

        self.log = tk.Text(root, height=16, wrap="word", state="disabled")
        self.log.grid(row=9, column=0, sticky="nsew")
        self._write(
            "O click entra na primeira track. Os stems seguem a ordem do ensaio: "
            "voz, guitarra, baixo, bateria, piano e resto. O mix original fica mudo."
        )
        self.after(100, self._poll)

    def _toggle_source(self) -> None:
        if self.source.get() == "arquivo":
            self.url_row.grid_remove()
            self.file_row.grid()
        else:
            self.file_row.grid_remove()
            self.url_row.grid()

    def _update_model_hint(self, *_args) -> None:
        model = MODELS.get(self.model_var.get())
        self.model_hint.configure(text="" if model is None else str(model["label"]))

    def _pick_file(self) -> None:
        patterns = " ".join(f"*{ext}" for ext in sorted(AUDIO_EXTENSIONS))
        picked = filedialog.askopenfilename(
            title="Escolher áudio",
            filetypes=[("Áudio", patterns), ("Todos os arquivos", "*.*")],
        )
        if picked:
            self.file_var.set(picked)

    def _pick_output(self) -> None:
        picked = filedialog.askdirectory(title="Pasta de saída")
        if picked:
            self.out_var.set(picked)

    def _start(self) -> None:
        if self._worker and self._worker.is_alive():
            return
        try:
            bpm = float(self.bpm_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("StemReaper", "O BPM precisa ser um número.")
            return
        if bpm <= 0:
            messagebox.showerror("StemReaper", "O BPM precisa ser maior que zero.")
            return
        output = self.out_var.get().strip()
        if not output:
            messagebox.showerror("StemReaper", "Escolha a pasta de saída.")
            return
        if not self.attest.get():
            messagebox.showerror("StemReaper", ATTESTATION)
            return
        if self.source.get() == "youtube" and not self.url_var.get().strip():
            messagebox.showerror("StemReaper", "Cole o link do vídeo em Creative Commons.")
            return
        if self.source.get() == "arquivo" and not self.file_var.get().strip():
            messagebox.showerror("StemReaper", "Escolha o arquivo de áudio.")
            return

        self._result = None
        self.open_button.configure(state="disabled")
        self.folder_button.configure(state="disabled")
        self._cancel = threading.Event()
        self.start_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")

        source_kind = self.source.get()
        file_path = self.file_var.get().strip()
        url = self.url_var.get().strip()
        model = self.model_var.get()
        attested = self.attest.get()

        def worker() -> None:
            try:
                if source_kind == "youtube":
                    result = run_youtube(
                        url,
                        Path(output),
                        model=model,
                        bpm=bpm,
                        attested=attested,
                        on_line=lambda line: self._events.put(("log", line)),
                        download=download_cc_wav,
                        separate=separate,
                        cancel=self._cancel,
                    )
                else:
                    result = run_local(
                        Path(file_path),
                        Path(output),
                        model=model,
                        bpm=bpm,
                        attested=attested,
                        on_line=lambda line: self._events.put(("log", line)),
                        separate=separate,
                        cancel=self._cancel,
                    )
            except Cancelled:
                self._events.put(("cancelled", "Cancelado."))
            except RightsError as exc:
                self._events.put(("rights", str(exc)))
            except Exception as exc:
                self._events.put(("error", str(exc)))
            else:
                self._events.put(("done", result))

        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()

    def _cancel(self) -> None:
        self._cancel.set()
        self._write("Cancelando...")

    def _poll(self) -> None:
        while True:
            try:
                kind, payload = self._events.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self._write(str(payload))
            elif kind == "done":
                self._result = payload
                self._write("Pode abrir o MultiTracks.RPP no Reaper.")
                self._idle()
                self.open_button.configure(state="normal")
                self.folder_button.configure(state="normal")
            elif kind == "cancelled":
                self._write(str(payload))
                self._idle()
            else:
                self._write(str(payload))
                messagebox.showerror("StemReaper", str(payload))
                self._idle()
        self.after(100, self._poll)

    def _idle(self) -> None:
        self.start_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")

    def _open_reaper(self) -> None:
        if self._result is None:
            return
        _open_path(self._result.rpp_path)

    def _reveal(self) -> None:
        if self._result is None:
            return
        _reveal_path(self._result.project_dir)

    def _write(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")


def _open_path(path: Path) -> None:
    system = platform.system()
    if _has("reaper"):
        subprocess.Popen(["reaper", str(path)])
    elif system == "Darwin":
        subprocess.Popen(["open", str(path)])
    elif system == "Windows":
        os_startfile(path)
    else:
        subprocess.Popen(["xdg-open", str(path)])


def _reveal_path(path: Path) -> None:
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", str(path)])
    elif system == "Windows":
        subprocess.Popen(["explorer", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def os_startfile(path: Path) -> None:
    starter = getattr(os, "startfile", None)
    if starter is None:
        raise RuntimeError("Não consegui abrir o arquivo neste sistema.")
    starter(str(path))


def _has(command: str) -> bool:
    return which(command) is not None

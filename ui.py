import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
from finder import scan_directory, get_total_wasted_space, format_size, delete_files

BG = "#0d0d1a"
BG2 = "#12122a"
BG3 = "#1a1a3e"
BG4 = "#222244"
FG = "#e8e8ff"
FG2 = "#8888aa"
ACCENT = "#7c4dff"
GREEN = "#00e676"
ERROR = "#ff5252"
WARNING = "#ffab40"
FONT_UI = ("Segoe UI", 10)
FONT_MONO = ("Consolas", 9)
FONT_TITLE = ("Segoe UI", 15, "bold")


class DupeFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DupeFinder")
        self.root.geometry("1000x680")
        self.root.configure(bg=BG)
        self.root.minsize(800, 500)
        self.directory = os.path.expanduser("~")
        self.duplicates = {}
        self.is_scanning = False
        self.checkboxes = {}
        self._build_header()
        self._build_controls()
        self._build_results()
        self._build_statusbar()

    def _build_header(self):
        header = tk.Frame(self.root, bg=BG3, pady=16)
        header.pack(fill=tk.X)
        tk.Label(header, text="🔍 DupeFinder", bg=BG3, fg=FG, font=FONT_TITLE).pack(side=tk.LEFT, padx=20)
        tk.Label(header, text="  —  Duplicate File Finder", bg=BG3, fg=FG2, font=FONT_UI).pack(side=tk.LEFT)

    def _build_controls(self):
        frame = tk.Frame(self.root, bg=BG, pady=16)
        frame.pack(fill=tk.X, padx=24)

        tk.Label(frame, text="📁", bg=BG, fg=FG2, font=FONT_UI).pack(side=tk.LEFT)
        tk.Label(frame, text=" Carpeta a escanear:", bg=BG, fg=FG2, font=FONT_UI).pack(side=tk.LEFT)

        self.dir_label = tk.Label(frame, text=self.directory, bg=BG, fg=ACCENT, font=FONT_UI, cursor="hand2")
        self.dir_label.pack(side=tk.LEFT, padx=6)
        self.dir_label.bind("<Button-1>", lambda e: self._choose_dir())

        tk.Button(
            frame, text="Cambiar", bg=BG3, fg=FG2, font=("Segoe UI", 9),
            relief=tk.FLAT, padx=8, pady=3, cursor="hand2",
            activebackground=BG4, activeforeground=FG,
            command=self._choose_dir
        ).pack(side=tk.LEFT, padx=4)

        self.scan_btn = tk.Button(
            frame, text="🔍 Escanear", bg=ACCENT, fg="white",
            font=("Segoe UI", 10, "bold"), relief=tk.FLAT,
            padx=20, pady=6, cursor="hand2",
            activebackground="#651fff", activeforeground="white",
            command=self.start_scan
        )
        self.scan_btn.pack(side=tk.RIGHT)

        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill=tk.X, padx=24)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("TProgressbar", troughcolor=BG2, background=ACCENT, thickness=4)

    def _build_results(self):
        outer = tk.Frame(self.root, bg=BG, pady=12)
        outer.pack(fill=tk.BOTH, expand=True, padx=24)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill=tk.X, pady=(0, 8))

        self.results_label = tk.Label(
            header, text="Sin resultados aún",
            bg=BG, fg=FG2, font=("Segoe UI", 9, "bold")
        )
        self.results_label.pack(side=tk.LEFT)

        tk.Button(
            header, text="Seleccionar todo menos el primero",
            bg=BG3, fg=FG2, font=("Segoe UI", 9), relief=tk.FLAT,
            padx=8, pady=3, cursor="hand2",
            activebackground=BG4, activeforeground=FG,
            command=self._select_all_but_first
        ).pack(side=tk.RIGHT, padx=4)

        tk.Button(
            header, text="Deseleccionar todo",
            bg=BG3, fg=FG2, font=("Segoe UI", 9), relief=tk.FLAT,
            padx=8, pady=3, cursor="hand2",
            activebackground=BG4, activeforeground=FG,
            command=self._deselect_all
        ).pack(side=tk.RIGHT, padx=4)

        canvas_frame = tk.Frame(outer, bg=BG2)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg=BG2, highlightthickness=0)
        scroll = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.results_frame = tk.Frame(self.canvas, bg=BG2)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.results_frame, anchor="nw")

        self.results_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        bottom = tk.Frame(outer, bg=BG, pady=8)
        bottom.pack(fill=tk.X)

        self.wasted_label = tk.Label(
            bottom, text="", bg=BG, fg=WARNING, font=FONT_UI
        )
        self.wasted_label.pack(side=tk.LEFT)

        self.delete_btn = tk.Button(
            bottom, text="🗑 Eliminar seleccionados", bg=ERROR, fg="white",
            font=("Segoe UI", 10, "bold"), relief=tk.FLAT,
            padx=20, pady=6, cursor="hand2",
            activebackground="#d32f2f", activeforeground="white",
            command=self.delete_selected, state=tk.DISABLED
        )
        self.delete_btn.pack(side=tk.RIGHT)

    def _on_canvas_resize(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=BG3, pady=6)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_label = tk.Label(bar, text="Listo", bg=BG3, fg=FG2, font=FONT_UI)
        self.status_label.pack(side=tk.LEFT, padx=12)
        tk.Label(bar, text="DupeFinder v1.0", bg=BG3, fg=FG2, font=("Segoe UI", 9)).pack(side=tk.RIGHT, padx=12)

    def _choose_dir(self):
        folder = filedialog.askdirectory(initialdir=self.directory)
        if folder:
            self.directory = folder
            self.dir_label.config(text=folder)

    def _set_status(self, text, color=None):
        self.status_label.config(text=text, fg=color or FG2)

    def start_scan(self):
        if self.is_scanning:
            return
        if not os.path.exists(self.directory):
            self._set_status("La carpeta no existe", ERROR)
            return

        self.is_scanning = True
        self.scan_btn.config(state=tk.DISABLED, text="Escaneando...")
        self.delete_btn.config(state=tk.DISABLED)
        self.progress["value"] = 0
        self._clear_results()
        self.results_label.config(text="Escaneando...")
        self._set_status("Escaneando archivos...", ACCENT)

        thread = threading.Thread(target=self._scan_thread, daemon=True)
        thread.start()

    def _scan_thread(self):
        def on_progress(current, total, filepath):
            self.root.after(0, self._update_progress, current, total, filepath)

        duplicates, total_files = scan_directory(self.directory, on_progress=on_progress)
        self.root.after(0, self._on_scan_done, duplicates, total_files)

    def _update_progress(self, current, total, filepath):
        if total > 0:
            self.progress["value"] = (current / total) * 100
        filename = os.path.basename(filepath)
        self._set_status(f"Analizando: {filename}", ACCENT)

    def _on_scan_done(self, duplicates, total_files):
        self.is_scanning = False
        self.scan_btn.config(state=tk.NORMAL, text="🔍 Escanear")
        self.progress["value"] = 100
        self.duplicates = duplicates

        if not duplicates:
            self.results_label.config(text=f"✅ No se encontraron duplicados ({total_files} archivos analizados)")
            self.wasted_label.config(text="")
            self._set_status("Escaneo completado", GREEN)
            return

        wasted = get_total_wasted_space(duplicates)
        num_groups = len(duplicates)
        num_files = sum(len(paths) for paths in duplicates.values())

        self.results_label.config(
            text=f"📦 {num_groups} grupos duplicados — {num_files} archivos"
        )
        self.wasted_label.config(text=f"💾 Espacio recuperable: {format_size(wasted)}")
        self._set_status(f"Escaneo completado — {total_files} archivos analizados", GREEN)
        self._render_results()
        self.delete_btn.config(state=tk.NORMAL)

    def _clear_results(self):
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        self.checkboxes = {}

    def _render_results(self):
        self._clear_results()

        for i, ((size, file_hash), paths) in enumerate(self.duplicates.items()):
            group_frame = tk.Frame(self.results_frame, bg=BG3, pady=8, padx=12)
            group_frame.pack(fill=tk.X, padx=8, pady=4)

            tk.Label(
                group_frame,
                text=f"Grupo {i + 1} — {format_size(size)} c/u — {len(paths)} copias",
                bg=BG3, fg=ACCENT, font=("Segoe UI", 10, "bold")
            ).pack(anchor=tk.W, pady=(0, 4))

            for j, path in enumerate(sorted(paths)):
                var = tk.BooleanVar(value=(j > 0))
                self.checkboxes[path] = var

                row = tk.Frame(group_frame, bg=BG3)
                row.pack(fill=tk.X, pady=1)

                cb = tk.Checkbutton(
                    row, variable=var, bg=BG3,
                    activebackground=BG3, selectcolor=BG4,
                    cursor="hand2"
                )
                cb.pack(side=tk.LEFT)

                label_text = f"{path}"
                if j == 0:
                    label_text += "  (original — sugerido conservar)"

                tk.Label(
                    row, text=label_text,
                    bg=BG3, fg=FG2 if j == 0 else FG,
                    font=FONT_MONO
                ).pack(side=tk.LEFT, padx=4)

    def _select_all_but_first(self):
        for (size, file_hash), paths in self.duplicates.items():
            for j, path in enumerate(sorted(paths)):
                self.checkboxes[path].set(j > 0)

    def _deselect_all(self):
        for var in self.checkboxes.values():
            var.set(False)

    def delete_selected(self):
        to_delete = [path for path, var in self.checkboxes.items() if var.get()]

        if not to_delete:
            self._set_status("No hay archivos seleccionados", WARNING)
            return

        confirm = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar {len(to_delete)} archivos? Esta acción no se puede deshacer."
        )
        if not confirm:
            return

        deleted, errors = delete_files(to_delete)

        if errors:
            self._set_status(f"Eliminados {len(deleted)}, {len(errors)} errores", WARNING)
        else:
            self._set_status(f"✅ {len(deleted)} archivos eliminados", GREEN)

        self.duplicates = {
            key: [p for p in paths if p not in deleted]
            for key, paths in self.duplicates.items()
        }
        self.duplicates = {k: v for k, v in self.duplicates.items() if len(v) > 1}

        if self.duplicates:
            wasted = get_total_wasted_space(self.duplicates)
            num_groups = len(self.duplicates)
            num_files = sum(len(paths) for paths in self.duplicates.values())
            self.results_label.config(text=f"📦 {num_groups} grupos duplicados — {num_files} archivos")
            self.wasted_label.config(text=f"💾 Espacio recuperable: {format_size(wasted)}")
            self._render_results()
        else:
            self.results_label.config(text="✅ No quedan duplicados")
            self.wasted_label.config(text="")
            self._clear_results()
            self.delete_btn.config(state=tk.DISABLED)
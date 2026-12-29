"""
Tkinter Control Panel for the EvoFox Phantom Air (Windows).
Run: python phantom_gui.py
"""
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk
from phantom_driver import (
    BUTTON_ACTIONS,
    BUTTON_LABELS,
    CUSTOM_DPI_CHOICES,
    FACTORY_PRESETS,
    LIGHTING_MODES,
    PhantomAirDriver,
)


class PhantomApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("EvoFox Phantom Air — Control Panel")
        root.configure(bg="#11131a")
        root.geometry("500x520")
        root.resizable(False, False)

        # Configure dark clam theme once so all widgets (including Comboboxes) stay readable
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#11131a", foreground="#e6edf3", font=("Segoe UI", 10))
        style.configure("TNotebook", background="#11131a", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1c212e", foreground="#9aa5b4", padding=(14, 6))
        style.map("TNotebook.Tab", background=[("selected", "#293245")], foreground=[("selected", "#00f0ff")])
        style.configure("TButton", background="#222838", foreground="#e6edf3", padding=(10, 6))
        style.map("TButton", background=[("active", "#2f384e")])
        style.configure("Accent.TButton", background="#00b8d4", foreground="#0a0c10", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#00e5ff")])
        style.configure(
            "TCombobox",
            fieldbackground="#1c212e",
            background="#222838",
            foreground="#e6edf3",
            arrowcolor="#00f0ff",
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#1c212e"), ("disabled", "#151821")],
            foreground=[("readonly", "#e6edf3"), ("disabled", "#636e7f")],
            selectbackground=[("readonly", "#293245")],
            selectforeground=[("readonly", "#00f0ff")],
        )

        self.loaded = False
        self.color = "#00f0ff"

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=14, pady=(14, 8))

        self.tab_rgb = ttk.Frame(tabs, padding=14)
        self.tab_perf = ttk.Frame(tabs, padding=14)
        self.tab_buttons = ttk.Frame(tabs, padding=14)
        tabs.add(self.tab_rgb, text="RGB Lighting")
        tabs.add(self.tab_perf, text="DPI & Polling")
        tabs.add(self.tab_buttons, text="Buttons")

        self._build_rgb_tab()
        self._build_perf_tab()
        self._build_buttons_tab()

        bar = ttk.Frame(root, padding=(14, 0, 14, 12))
        bar.pack(fill="x")
        ttk.Button(bar, text="Read Mouse", command=self.read_mouse).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Restore Buttons", command=self.restore_buttons).pack(side="left")

        self.status = tk.StringVar(value="Ready. Reading mouse state...")
        ttk.Label(root, textvariable=self.status, foreground="#7d8da3",
                  padding=(14, 0, 14, 10)).pack(fill="x", anchor="w")

        # Auto-read current hardware state shortly after the window opens
        self.root.after(150, self.read_mouse)

    def _build_rgb_tab(self):
        self.rgb_mode = tk.StringVar(value="Off")
        self.brightness = tk.IntVar(value=7)
        self.speed = tk.IntVar(value=3)
        self.direction = tk.IntVar(value=0)

        ttk.Label(self.tab_rgb, text="Effect Mode").grid(row=0, column=0, sticky="w", pady=6)
        ttk.Combobox(self.tab_rgb, textvariable=self.rgb_mode,
                     values=list(LIGHTING_MODES.keys()), state="readonly", width=22).grid(row=0, column=1, sticky="w")

        ttk.Label(self.tab_rgb, text="Static / Accent Color").grid(row=1, column=0, sticky="w", pady=6)
        self.swatch = tk.Button(self.tab_rgb, text=self.color, bg=self.color, fg="#0a0c10",
                                relief="flat", width=14, command=self.pick_color)
        self.swatch.grid(row=1, column=1, sticky="w")

        for row, (label, var, hi) in enumerate([
            ("Brightness (0–7)", self.brightness, 7),
            ("Speed (0–5)", self.speed, 5),
            ("Direction (0–1)", self.direction, 1),
        ], start=2):
            ttk.Label(self.tab_rgb, text=label).grid(row=row, column=0, sticky="w", pady=6)
            tk.Scale(self.tab_rgb, variable=var, from_=0, to=hi, orient="horizontal",
                     bg="#11131a", fg="#e6edf3", highlightthickness=0, troughcolor="#252c3d",
                     length=210).grid(row=row, column=1, sticky="w")

        ttk.Button(self.tab_rgb, text="Apply Lighting", style="Accent.TButton",
                   command=self.apply_lighting).grid(row=5, column=1, sticky="w", pady=(14, 0))

    def _build_perf_tab(self):
        self.active_stage = tk.IntVar(value=0)
        self.polling_rate = tk.IntVar(value=1000)
        self.custom_dpi = tk.IntVar(value=800)
        self.en_vars: list[tk.BooleanVar] = []

        for col, txt in enumerate(("Active", "On", "Stage", "DPI Value")):
            ttk.Label(self.tab_perf, text=txt, foreground="#8fa1b8").grid(row=0, column=col, padx=8, pady=(0, 6))

        # Stages 1–6: Fixed original factory presets
        for i, preset in enumerate(FACTORY_PRESETS):
            en = tk.BooleanVar(value=True)
            ttk.Radiobutton(self.tab_perf, variable=self.active_stage, value=i).grid(row=i + 1, column=0)
            ttk.Checkbutton(self.tab_perf, variable=en).grid(row=i + 1, column=1)
            ttk.Label(self.tab_perf, text=f"Stage {i + 1} (Preset)").grid(row=i + 1, column=2, padx=8, sticky="w")
            ttk.Label(self.tab_perf, text=f"{preset} DPI", foreground="#9aa5b4").grid(row=i + 1, column=3, pady=3, sticky="w")
            self.en_vars.append(en)

        # Stage 7: Custom DPI slot
        en7 = tk.BooleanVar(value=False)
        ttk.Radiobutton(self.tab_perf, variable=self.active_stage, value=6).grid(row=7, column=0)
        ttk.Checkbutton(self.tab_perf, variable=en7).grid(row=7, column=1)
        ttk.Label(self.tab_perf, text="Stage 7 (Custom)", foreground="#00f0ff").grid(row=7, column=2, padx=8, sticky="w")
        ttk.Combobox(self.tab_perf, textvariable=self.custom_dpi, values=CUSTOM_DPI_CHOICES,
                     state="readonly", width=10).grid(row=7, column=3, pady=4, sticky="w")
        self.en_vars.append(en7)

        ttk.Label(self.tab_perf, text="Polling Rate (Hz)").grid(row=8, column=0, columnspan=3, sticky="e", padx=8, pady=(12, 4))
        ttk.Combobox(self.tab_perf, textvariable=self.polling_rate,
                     values=(125, 250, 500, 1000), state="readonly", width=10).grid(row=8, column=3, pady=(12, 4), sticky="w")

        ttk.Button(self.tab_perf, text="Save to Mouse", style="Accent.TButton",
                   command=self.apply_perf).grid(row=9, column=3, pady=(10, 0), sticky="w")

    def _build_buttons_tab(self):
        self.button_vars: list[tk.StringVar] = []
        default_actions = ("Left Click", "Middle Click", "Right Click", "Back", "Forward", "DPI Up (Cycle)")
        action_list = list(BUTTON_ACTIONS.keys())

        ttk.Label(self.tab_buttons, text="Physical Button", foreground="#8fa1b8").grid(
            row=0, column=0, sticky="w", padx=6, pady=(0, 6)
        )
        ttk.Label(self.tab_buttons, text="Assigned Action", foreground="#8fa1b8").grid(
            row=0, column=1, sticky="w", padx=6, pady=(0, 6)
        )

        for i, label in enumerate(BUTTON_LABELS):
            var = tk.StringVar(value=default_actions[i])
            ttk.Label(self.tab_buttons, text=label).grid(row=i + 1, column=0, sticky="w", padx=6, pady=4)
            # Only Wheel Click (1) and the two side thumb buttons (3, 4) are editable
            state = "readonly" if i in (1, 3, 4) else "disabled"
            ttk.Combobox(
                self.tab_buttons, textvariable=var, values=action_list, state=state, width=20
            ).grid(row=i + 1, column=1, sticky="w", padx=6, pady=4)
            self.button_vars.append(var)

        ttk.Button(self.tab_buttons, text="Save Buttons", style="Accent.TButton",
                   command=self.apply_buttons).grid(row=7, column=1, sticky="w", padx=6, pady=(12, 6))
        ttk.Label(
            self.tab_buttons,
            text="Note: Unplug the mouse for 5 seconds and replug after changing buttons.",
            foreground="#7d8da3",
            wraplength=420,
        ).grid(row=8, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 0))

    def pick_color(self):
        chosen = colorchooser.askcolor(self.color)[1]
        if chosen:
            self.color = chosen
            self.swatch.configure(text=chosen, bg=chosen)

    def _run(self, fn, ok_msg: str):
        try:
            with PhantomAirDriver() as mouse:
                fn(mouse)
            self.status.set(ok_msg)
        except Exception as exc:
            self.status.set("Error.")
            messagebox.showerror("Phantom Air", str(exc))

    def read_mouse(self):
        def task(mouse: PhantomAirDriver):
            state = mouse.read_state()
            for i in range(7):
                self.en_vars[i].set(state["enabled"][i])
            self.active_stage.set(state["active_stage"])
            if state["custom_dpi"] in CUSTOM_DPI_CHOICES:
                self.custom_dpi.set(state["custom_dpi"])
            self.polling_rate.set(state["polling_rate"])
            for i, action in enumerate(state["buttons"]):
                self.button_vars[i].set(action)
            self.loaded = True
        self._run(task, "Mouse read successfully (first-time backup saved to backup_original.json).")

    def apply_lighting(self):
        def task(mouse: PhantomAirDriver):
            mouse.set_lighting(
                self.rgb_mode.get(),
                self.color,
                self.brightness.get(),
                self.speed.get(),
                self.direction.get(),
            )
        self._run(task, f"Applied '{self.rgb_mode.get()}' (note: RGB resets when unplugged).")

    def apply_perf(self):
        if not self.loaded:
            messagebox.showinfo("Phantom Air", "Click 'Read Mouse' first so a backup is saved.")
            return
        if not messagebox.askyesno("Confirm", "Write DPI stages and polling rate to mouse memory?"):
            return

        def task(mouse: PhantomAirDriver):
            mouse.apply_performance(
                [v.get() for v in self.en_vars],
                self.active_stage.get(),
                self.custom_dpi.get(),
                self.polling_rate.get(),
            )
        self._run(task, "Saved DPI & polling rate to mouse memory.")

    def apply_buttons(self):
        if not self.loaded:
            messagebox.showinfo("Phantom Air", "Click 'Read Mouse' first so a backup is saved.")
            return
        if not messagebox.askyesno("Confirm", "Write these button mappings to mouse memory?"):
            return

        def task(mouse: PhantomAirDriver):
            mouse.apply_buttons([v.get() for v in self.button_vars])
        self._run(task, "Buttons saved. Unplug for 5 seconds and replug to apply.")

    def restore_buttons(self):
        if not messagebox.askyesno("Restore Buttons", "Write the default 6-button layout back to the mouse?"):
            return
        self._run(lambda m: m.restore_default_buttons(),
                  "Default buttons restored. Unplug for 5 seconds, then replug.")


if __name__ == "__main__":
    root = tk.Tk()
    PhantomApp(root)
    root.mainloop()

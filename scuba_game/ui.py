from __future__ import annotations

import math
import tkinter as tk
from tkinter import Menu, filedialog, ttk

from scuba_game.game import Cell, DiveGame


class TerminalUI:
    def __init__(self, game: DiveGame) -> None:
        self.game = game

    def run(self) -> None:
        print(self.game.current_message)
        print(self.game.status_line())
        print(self.game.nearby_text)
        while True:
            print(self.render_map())
            print("Options:", " | ".join(self.game.options()))
            result = self.game.perform(input("\nDive command> "))
            print()
            print(result.message)
            if result.game_over:
                print("You win." if result.victory else "Game over.")
                break

    def render_map(self) -> str:
        rows = []
        for y in range(self.game.current_area.height):
            glyphs = [f"{self._row_label(y):>4}"]
            for x in range(self.game.current_area.width):
                pos = (x, y)
                cell = self.game.cell_at(pos)
                if pos == self.game.player.position:
                    glyphs.append("@")
                elif not self.game.is_visible(pos):
                    glyphs.append("?")
                elif pos in self.game.lantern_positions.get(self.game.player.current_area, set()):
                    glyphs.append("L")
                else:
                    glyphs.append(self._cell_glyph(cell))
            rows.append(" ".join(glyphs))
        return "\n".join(rows)

    def _row_label(self, world_y: int) -> str:
        if self.game.current_area.kind != "ocean":
            depth = (world_y + 1) * self.game.current_area.meters_per_row
            return f"{depth}m"
        depth = max(10, (world_y + 1) * self.game.current_area.meters_per_row)
        return f"{depth}m"

    @staticmethod
    def _cell_glyph(cell: Cell) -> str:
        if not cell.traversable:
            return "#"
        if cell.feature == "harpoon":
            return "H"
        if cell.feature == "oxygen_tank":
            return "T"
        if cell.feature in {"shark", "barracuda", "octopus"}:
            return "!"
        if cell.feature == "treasure":
            return "$"
        if cell.feature == "cave_entrance":
            return "C"
        if cell.feature in {"cave_return", "cave_exit"}:
            return "E"
        return {
            "open": ".",
            "reef": "*",
            "kelp": '"',
            "cave": "c",
        }.get(cell.biome, ".")


class PopupUI:
    TILE_SIZE = 52
    VIEW_WIDTH = 12
    VIEW_HEIGHT = 12
    MIN_TILE_SIZE = 36
    MAX_TILE_SIZE = 64
    LABEL_GUTTER = 58
    MAP_PADDING_X = 14
    MAP_PADDING_Y = 14
    MIN_SIDE_WIDTH = 340
    MIN_TOPBAR_HEIGHT = 58
    MIN_SIDE_HEIGHT = 430
    VIEW_CENTER_X = (VIEW_WIDTH - 1) // 2
    VIEW_CENTER_Y = (VIEW_HEIGHT - 1) // 2
    MAP_BG = "#07131f"
    COLORS = {
        "fog": "#081018",
        "grid": "#163244",
        "border": "#5c636b",
        "open": "#2b6e8c",
        "reef": "#4ab596",
        "kelp": "#7fa85c",
        "cave": "#313743",
        "rock": "#8f7a67",
        "danger": "#d85c4f",
        "item": "#d4bb5f",
        "player": "#f3f6f9",
        "text": "#dbe9f3",
        "accent": "#78bedb",
        "panel": "#102233",
        "panel_alt": "#0a1824",
    }

    def __init__(self, game: DiveGame) -> None:
        self.game = game
        self.root = tk.Tk()
        self.root.title("Darkwater Descent")
        self.root.configure(bg=self.COLORS["fog"])

        self.status_var = tk.StringVar(value=self.game.status_line())
        self.detail_var = tk.StringVar(value=self.game.nearby_text)
        self.message_var = tk.StringVar(value=self.game.current_message)
        self.options_var = tk.StringVar(value=" | ".join(self.game.options()))
        self.log_saved_var = tk.StringVar(value="Command log will be available to save when the dive ends.")
        self.depth_var = tk.StringVar()
        self.oxygen_var = tk.StringVar()
        self.tanks_var = tk.StringVar()
        self.lanterns_var = tk.StringVar()
        self.harpoon_ammo_var = tk.StringVar(value="0")
        self.viewport_x = 0
        self.viewport_y = 0
        self.command_log: list[str] = [self.game.current_message]
        self.save_log_visible = False
        self.aim_dx = 0.0
        self.aim_dy = 1.0
        self.tile_size = self.TILE_SIZE
        self.map_origin_x = self.LABEL_GUTTER + self.MAP_PADDING_X
        self.map_origin_y = self.MAP_PADDING_Y
        self._resize_job: str | None = None
        self.legend_window: tk.Toplevel | None = None
        self.minimap_window: tk.Toplevel | None = None
        self.stat_widgets: dict[str, dict[str, object]] = {}

        self._build_layout()
        self._bind_controls()
        self._apply_window_constraints()
        self.root.geometry(f"{max(self.min_window_width, 1220)}x{max(self.min_window_height, 820)}")
        self.root.update_idletasks()
        self._snap_viewport_to_player()
        self.refresh()

    def run(self) -> None:
        self.root.mainloop()

    def _build_layout(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dive.TFrame", background=self.COLORS["fog"])
        style.configure("Panel.TFrame", background=self.COLORS["panel"])
        style.configure("Dive.TLabel", background=self.COLORS["fog"], foreground=self.COLORS["text"])
        style.configure("Panel.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["text"])
        style.configure("Accent.TLabel", background=self.COLORS["fog"], foreground=self.COLORS["accent"])
        style.configure("Icon.TButton", background=self.COLORS["panel"], foreground=self.COLORS["text"], padding=6)
        style.configure("Dive.TButton", background=self.COLORS["accent"], foreground="#081018")

        outer = ttk.Frame(self.root, style="Dive.TFrame", padding=18)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=5, minsize=self._minimum_map_width())
        outer.columnconfigure(1, weight=3, minsize=self.MIN_SIDE_WIDTH)
        outer.rowconfigure(1, weight=1)
        self.outer = outer

        topbar = ttk.Frame(outer, style="Dive.TFrame")
        topbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        topbar.columnconfigure(0, weight=1)
        self.topbar = topbar

        ttk.Label(topbar, text="Darkwater Descent", style="Accent.TLabel", font=("Georgia", 22, "bold")).grid(
            row=0, column=0, sticky="w"
        )

        ttk.Button(topbar, text="[?] Legend", style="Icon.TButton", command=self._show_legend).grid(
            row=0, column=1, sticky="e", padx=(0, 8)
        )

        ttk.Button(topbar, text="[M] Map", style="Icon.TButton", command=self._show_minimap).grid(
            row=0, column=2, sticky="e"
        )

        ttk.Button(topbar, text="[R] Restart", style="Icon.TButton", command=self._restart_game).grid(
            row=0, column=3, sticky="e", padx=(8, 0)
        )

        map_frame = ttk.Frame(outer, style="Panel.TFrame", padding=14)
        map_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        map_frame.columnconfigure(0, weight=1)
        map_frame.rowconfigure(0, weight=1)
        self.map_frame = map_frame

        self.canvas = tk.Canvas(map_frame, bg=self.MAP_BG, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Motion>", self._track_mouse_aim)

        side = ttk.Frame(outer, style="Dive.TFrame")
        side.grid(row=1, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        side.rowconfigure(0, weight=0)
        side.rowconfigure(1, weight=0)
        side.rowconfigure(2, weight=1)
        self.side = side

        info = ttk.Frame(side, style="Panel.TFrame", padding=14)
        info.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        info.columnconfigure(0, weight=1)
        self.info_panel = info

        self.status_label = ttk.Label(info, textvariable=self.status_var, style="Panel.TLabel", wraplength=340)
        self.status_label.grid(
            row=0, column=0, sticky="ew", pady=(0, 8)
        )
        self.detail_label = ttk.Label(info, textvariable=self.detail_var, style="Panel.TLabel", wraplength=340)
        self.detail_label.grid(
            row=1, column=0, sticky="ew", pady=(0, 8)
        )
        self.message_label = ttk.Label(info, textvariable=self.message_var, style="Panel.TLabel", wraplength=340)
        self.message_label.grid(
            row=2, column=0, sticky="ew"
        )

        command = ttk.Frame(side, style="Panel.TFrame", padding=14)
        command.grid(row=1, column=0, sticky="ew")
        command.columnconfigure(0, weight=1)
        self.command_panel = command

        ttk.Label(command, text="Dive Command", style="Panel.TLabel", font=("Georgia", 15, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        self.options_label = ttk.Label(command, textvariable=self.options_var, style="Panel.TLabel", wraplength=340)
        self.options_label.grid(
            row=1, column=0, sticky="ew", pady=(0, 10)
        )
        self.command_hint_label = ttk.Label(
            command,
            text="Arrow keys move the diver. Use the text box for special actions.",
            style="Panel.TLabel",
            wraplength=340,
        )
        self.command_hint_label.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        self.entry = tk.Entry(
            command,
            bg=self.COLORS["panel_alt"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief="flat",
            font=("Consolas", 12),
        )
        self.entry.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        self.entry.bind("<Return>", self._submit)
        self.root.after(10, lambda: self.root.focus_force())

        ttk.Button(command, text="Submit", style="Dive.TButton", command=self._submit).grid(
            row=4, column=0, sticky="ew"
        )
        self.save_log_button = ttk.Button(command, text="Save Command Log", style="Dive.TButton", command=self._save_command_log)
        self.save_log_button.grid(row=5, column=0, sticky="w", pady=(8, 0))
        self.save_log_button.grid_remove()
        ttk.Label(command, textvariable=self.log_saved_var, style="Panel.TLabel", wraplength=340).grid(
            row=6, column=0, sticky="ew", pady=(10, 0)
        )

        stats_frame = ttk.Frame(side, style="Dive.TFrame")
        stats_frame.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        self.stats_frame = stats_frame

        self.depth_card = self._build_stat_card(stats_frame, "Depth", self.depth_var, 0, 0)
        self.oxygen_card = self._build_stat_card(stats_frame, "Oxygen", self.oxygen_var, 0, 1)
        self.tanks_card = self._build_stat_card(stats_frame, "Spare Tanks", self.tanks_var, 1, 0)
        self.lanterns_card = self._build_stat_card(stats_frame, "Lanterns", self.lanterns_var, 1, 1)
        self.harpoon_card = self._build_stat_card(stats_frame, "Harpoon Ammo", self.harpoon_ammo_var, 2, 0)

    def _bind_controls(self) -> None:
        self.root.bind("<Left>", lambda _event: self._run_quick_command("move west"))
        self.root.bind("<Right>", lambda _event: self._run_quick_command("move east"))
        self.root.bind("<Up>", lambda _event: self._run_quick_command("ascend"))
        self.root.bind("<Down>", lambda _event: self._run_quick_command("descend"))
        self.root.bind("<a>", lambda _event: self._run_quick_command("move west"))
        self.root.bind("<d>", lambda _event: self._run_quick_command("move east"))
        self.root.bind("<w>", lambda _event: self._run_quick_command("ascend"))
        self.root.bind("<s>", lambda _event: self._run_quick_command("descend"))
        self.root.bind("<A>", lambda _event: self._run_quick_command("move west"))
        self.root.bind("<D>", lambda _event: self._run_quick_command("move east"))
        self.root.bind("<W>", lambda _event: self._run_quick_command("ascend"))
        self.root.bind("<S>", lambda _event: self._run_quick_command("descend"))
        self.root.bind("<Configure>", self._schedule_responsive_refresh)
        self.canvas.bind("<Configure>", self._schedule_responsive_refresh)

    def _submit(self, _event: object = None) -> None:
        command = self.entry.get().strip()
        if not command:
            return
        self.entry.delete(0, "end")
        self._run_command(command)
        self.root.focus_force()

    def _run_quick_command(self, command: str) -> None:
        if self.entry.cget("state") == "disabled":
            return
        focused = self.root.focus_get()
        if focused == self.entry:
            return
        self._run_command(command)

    def _track_mouse_aim(self, event: tk.Event) -> None:
        if self.tile_size <= 0:
            return
        local_x = (event.x - self.map_origin_x) / self.tile_size
        local_y = (event.y - self.map_origin_y) / self.tile_size
        if local_x < 0 or local_y < 0 or local_x >= self.VIEW_WIDTH or local_y >= self.VIEW_HEIGHT:
            return
        world_x = self.viewport_x + local_x
        world_y = self.viewport_y + local_y
        px, py = self.game.player.position
        dx = world_x - px
        dy = world_y - py
        magnitude = math.hypot(dx, dy)
        if magnitude < 0.2:
            return
        self.aim_dx = dx / magnitude
        self.aim_dy = dy / magnitude
        self.refresh()

    def _run_command(self, command: str) -> None:
        self._append_log(f"> {command}")
        result = self.game.perform(command)
        self._append_log(result.message)
        self._update_viewport_after_move()
        self.refresh()
        if result.game_over:
            self.entry.configure(state="disabled")
            if not self.save_log_visible:
                self.save_log_button.grid()
                self.save_log_visible = True
            self.log_saved_var.set("The dive is over. You can save the command log now.")

    def _restart_game(self) -> None:
        self._close_legend()
        self._close_minimap()
        game_type = type(self.game)
        self.game = game_type()
        self.status_var.set(self.game.status_line())
        self.detail_var.set(self.game.nearby_text)
        self.message_var.set(self.game.current_message)
        self.options_var.set(" | ".join(self.game.options()))
        self.command_log = [self.game.current_message]
        self.viewport_x = 0
        self.viewport_y = 0
        self.aim_dx = 0.0
        self.aim_dy = 1.0
        self.save_log_visible = False
        self.save_log_button.grid_remove()
        self.log_saved_var.set("Command log will be available to save when the dive ends.")
        self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        self._snap_viewport_to_player()
        self.refresh()

    def refresh(self) -> None:
        self.status_var.set(self.game.status_line())
        self.detail_var.set(self.game.nearby_text)
        ending = " You win." if self.game.victory else ""
        self.message_var.set(self.game.current_message + ending)
        self.options_var.set(" | ".join(self.game.options()))
        self._refresh_stat_boxes()
        self._refresh_responsive_layout()
        self._draw_map()

    def _minimum_map_width(self) -> int:
        return self.LABEL_GUTTER + (self.VIEW_WIDTH * self.MIN_TILE_SIZE) + (self.MAP_PADDING_X * 2)

    def _minimum_map_height(self) -> int:
        return (self.VIEW_HEIGHT * self.MIN_TILE_SIZE) + (self.MAP_PADDING_Y * 2)

    def _apply_window_constraints(self) -> None:
        self.min_window_width = 36 + self._minimum_map_width() + 12 + self.MIN_SIDE_WIDTH + 36
        self.min_window_height = 36 + self.MIN_TOPBAR_HEIGHT + 12 + max(self._minimum_map_height(), self.MIN_SIDE_HEIGHT) + 36
        self.root.minsize(self.min_window_width, self.min_window_height)

    def _schedule_responsive_refresh(self, _event: tk.Event | None = None) -> None:
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(30, self._handle_resize)

    def _handle_resize(self) -> None:
        self._resize_job = None
        self._refresh_responsive_layout()
        self._draw_map()

    def _refresh_responsive_layout(self) -> None:
        side_width = max(self.MIN_SIDE_WIDTH, self.side.winfo_width() or self.MIN_SIDE_WIDTH)
        wrap = max(220, side_width - 34)
        for label in (
            self.status_label,
            self.detail_label,
            self.message_label,
            self.options_label,
            self.command_hint_label,
        ):
            label.configure(wraplength=wrap)
        self._layout_stats(side_width)

    def _layout_stats(self, side_width: int) -> None:
        two_column = side_width >= 390
        if two_column:
            self.stats_frame.columnconfigure(0, weight=1)
            self.stats_frame.columnconfigure(1, weight=1)
            self.stats_frame.rowconfigure(0, weight=1)
            self.stats_frame.rowconfigure(1, weight=1)
            self.stats_frame.rowconfigure(2, weight=0)
            layouts = (
                (self.depth_card, 0, 0),
                (self.oxygen_card, 0, 1),
                (self.tanks_card, 1, 0),
                (self.lanterns_card, 1, 1),
                (self.harpoon_card, 2, 1),
            )
        else:
            self.stats_frame.columnconfigure(0, weight=1)
            self.stats_frame.columnconfigure(1, weight=0)
            for row in range(5):
                self.stats_frame.rowconfigure(row, weight=1)
            layouts = (
                (self.depth_card, 0, 0),
                (self.oxygen_card, 1, 0),
                (self.tanks_card, 2, 0),
                (self.lanterns_card, 3, 0),
                (self.harpoon_card, 4, 0),
            )
        for card, row, column in layouts:
            sticky = "nsew"
            if card is self.harpoon_card and two_column:
                sticky = "ew"
            card.grid_configure(row=row, column=column, sticky=sticky)
        self._refresh_stat_card_layout(side_width, two_column)

    def _refresh_stat_card_layout(self, side_width: int, two_column: bool) -> None:
        card_width = (side_width - 18) / (2 if two_column else 1)
        title_size = 13 if card_width >= 180 else 11
        value_size = 13 if card_width >= 180 else 11
        compact_value = 12 if card_width >= 180 else 10

        for name, widgets in self.stat_widgets.items():
            card = widgets["card"]
            title_label = widgets["title"]
            colon_label = widgets["colon"]
            value_label = widgets["value"]
            wrap = max(120, int(card_width) - 48)
            padding = 12
            if name == "Harpoon Ammo":
                padding = 8
            card.configure(padding=padding)
            title_label.configure(font=("Georgia", title_size, "bold"), wraplength=wrap)
            colon_label.configure(font=("Georgia", title_size, "bold"))
            if name == "Harpoon Ammo":
                value_label.configure(font=("Consolas", compact_value, "bold"), wraplength=wrap)
            else:
                value_label.configure(font=("Consolas", value_size), wraplength=wrap)

    def _build_stat_card(
        self,
        parent: ttk.Frame,
        title: str,
        value_var: tk.StringVar,
        row: int,
        column: int,
    ) -> ttk.Frame:
        card = ttk.Frame(parent, style="Panel.TFrame", padding=14)
        card.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        card.columnconfigure(0, weight=0)
        card.columnconfigure(1, weight=0)
        card.columnconfigure(2, weight=1)
        card.rowconfigure(1, weight=1)
        title_label = ttk.Label(card, text=title, style="Panel.TLabel", font=("Georgia", 13, "bold"), justify="left")
        title_label.grid(row=0, column=0, sticky="w")
        colon_label = ttk.Label(card, text=" : ", style="Panel.TLabel", font=("Georgia", 13, "bold"), justify="left")
        colon_label.grid(row=0, column=1, sticky="w")
        value_label = ttk.Label(card, textvariable=value_var, style="Panel.TLabel", font=("Consolas", 13), justify="left")
        value_label.grid(row=0, column=2, sticky="ew")
        if title == "Oxygen":
            self.oxygen_bar = tk.Canvas(
                card,
                height=18,
                bg=self.COLORS["panel_alt"],
                highlightthickness=0,
            )
            self.oxygen_bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self.stat_widgets[title] = {
            "card": card,
            "title": title_label,
            "colon": colon_label,
            "value": value_label,
        }
        return card

    def _refresh_stat_boxes(self) -> None:
        self.depth_var.set(f"{self.game.depth}m")
        self.oxygen_var.set(f"{self.game.player.oxygen_psi} PSI")
        self.tanks_var.set(str(len(self.game.player.spare_tanks)))
        self.lanterns_var.set(str(self.game.player.lanterns))
        self.harpoon_ammo_var.set(str(self.game.player.harpoon_ammo))
        self._refresh_oxygen_bar()

    def _refresh_oxygen_bar(self) -> None:
        capacity = max(1, self.game.tank_capacity)
        ratio = max(0.0, min(1.0, self.game.player.oxygen_psi / capacity))
        fill_color = "#58cf73" if ratio > 0.2 else "#d85c4f"
        self.oxygen_bar.delete("all")
        width = max(80, self.oxygen_bar.winfo_width())
        height = max(18, self.oxygen_bar.winfo_height())
        self.oxygen_bar.create_rectangle(0, 0, width, height, fill=self.COLORS["panel_alt"], outline=self.COLORS["grid"])
        self.oxygen_bar.create_rectangle(0, 0, width * ratio, height, fill=fill_color, outline="")

    def _show_legend(self) -> None:
        if self.legend_window is not None and self.legend_window.winfo_exists():
            self.legend_window.destroy()
            self.legend_window = None
            return
        window = tk.Toplevel(self.root)
        window.title("Map Legend")
        window.configure(bg=self.COLORS["panel"])
        window.transient(self.root)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self._close_legend)
        self.legend_window = window

        frame = ttk.Frame(window, style="Panel.TFrame", padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Legend", style="Panel.TLabel", font=("Georgia", 18, "bold")).pack(anchor="w", pady=(0, 10))

        for label, meaning in self.game.legend_items():
            row = ttk.Frame(frame, style="Panel.TFrame")
            row.pack(fill="x", anchor="w", pady=4)

            icon = tk.Canvas(
                row,
                width=44,
                height=44,
                bg=self.COLORS["panel"],
                highlightthickness=0,
            )
            icon.pack(side="left", padx=(0, 10))
            self._draw_legend_icon(icon, label)

            ttk.Label(
                row,
                text=f"{label}: {meaning}",
                style="Panel.TLabel",
                wraplength=260,
                justify="left",
            ).pack(side="left", anchor="w")

    def _show_minimap(self) -> None:
        if self.minimap_window is not None and self.minimap_window.winfo_exists():
            self.minimap_window.destroy()
            self.minimap_window = None
            return
        window = tk.Toplevel(self.root)
        window.title("Dive Map")
        window.configure(bg=self.COLORS["panel"])
        window.transient(self.root)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self._close_minimap)
        self.minimap_window = window

        frame = ttk.Frame(window, style="Panel.TFrame", padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Visited Path",
            style="Panel.TLabel",
            font=("Georgia", 18, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        area = self.game.current_area
        tile = 10
        canvas = tk.Canvas(
            frame,
            width=area.width * tile + 40,
            height=area.height * tile + 20,
            bg=self.COLORS["panel_alt"],
            highlightthickness=0,
        )
        canvas.pack()

        for y in range(area.height):
            for x in range(area.width):
                x0 = 20 + x * tile
                y0 = 10 + y * tile
                x1 = x0 + tile - 2
                y1 = y0 + tile - 2
                pos = (x, y)
                cell = self.game.cell_at(pos)
                fill = self.COLORS["fog"]
                if cell.visited:
                    fill = "#9bc7da" if area.kind == "ocean" else "#8f98a8"
                if pos in self.game.lantern_positions.get(self.game.player.current_area, set()):
                    fill = "#f4d884"
                if pos == self.game.player.position:
                    fill = self.COLORS["player"]
                canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=self.COLORS["grid"], width=1)

    def _close_legend(self) -> None:
        if self.legend_window is not None and self.legend_window.winfo_exists():
            self.legend_window.destroy()
        self.legend_window = None

    def _close_minimap(self) -> None:
        if self.minimap_window is not None and self.minimap_window.winfo_exists():
            self.minimap_window.destroy()
        self.minimap_window = None

    def _draw_legend_icon(self, canvas: tk.Canvas, label: str) -> None:
        canvas.create_rectangle(4, 4, 40, 40, fill=self.COLORS["open"], outline=self.COLORS["grid"], width=2)

        if label == "Diver":
            canvas.create_oval(11, 11, 33, 33, fill="#081018", outline="")
        elif label == "Lantern":
            canvas.create_oval(13, 12, 31, 30, fill="#f4d884", outline="")
            canvas.create_rectangle(17, 28, 27, 36, fill="#c08f34", outline="")
        elif label == "Rock":
            canvas.create_rectangle(4, 4, 40, 40, fill=self.COLORS["rock"], outline=self.COLORS["grid"], width=2)
        elif label == "Harpoon":
            canvas.create_line(12, 32, 32, 12, fill=self.COLORS["item"], width=4)
        elif label == "Oxygen Tank":
            canvas.create_rectangle(14, 10, 30, 34, fill=self.COLORS["item"], outline="")
            canvas.create_rectangle(18, 6, 26, 12, fill="#f0f4f8", outline="")
        elif label == "Threat":
            canvas.create_text(22, 22, text="!", fill=self.COLORS["danger"], font=("Consolas", 18, "bold"))
        elif label == "Treasure":
            canvas.create_text(22, 22, text="$", fill=self.COLORS["item"], font=("Consolas", 16, "bold"))
        elif label == "Cave Mouth":
            canvas.create_arc(10, 12, 34, 34, start=0, extent=180, fill="#05080d", outline="")
        elif label == "Cave Exit":
            canvas.create_text(22, 22, text="OUT", fill=self.COLORS["accent"], font=("Consolas", 11, "bold"))

    def _append_log(self, line: str) -> None:
        self.command_log.append(line)

    def _save_command_log(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save Command Log",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(self.command_log) + "\n")
            self.log_saved_var.set(f"Command log saved to {path}")
        except OSError:
            self.log_saved_var.set("Could not save the command log.")

    def _draw_map(self) -> None:
        area = self.game.current_area
        view_width = min(self.VIEW_WIDTH, area.width)
        view_height = min(self.VIEW_HEIGHT, area.height)
        start_x, start_y = self.viewport_x, self.viewport_y
        self.canvas.delete("all")
        canvas_width = max(1, self.canvas.winfo_width())
        canvas_height = max(1, self.canvas.winfo_height())
        if canvas_width <= 1 or canvas_height <= 1:
            return
        available_width = max(1, canvas_width - self.LABEL_GUTTER - (self.MAP_PADDING_X * 2))
        available_height = max(1, canvas_height - (self.MAP_PADDING_Y * 2))
        tile_size = min(available_width // view_width, available_height // view_height)
        self.tile_size = max(self.MIN_TILE_SIZE, min(self.MAX_TILE_SIZE, tile_size))
        map_width = self.tile_size * view_width
        map_height = self.tile_size * view_height
        self.map_origin_x = self.LABEL_GUTTER + self.MAP_PADDING_X + max(0, (available_width - map_width) // 2)
        self.map_origin_y = self.MAP_PADDING_Y + max(0, (available_height - map_height) // 2)
        label_font = max(9, min(12, self.tile_size // 4))
        line_width = 2 if self.tile_size >= 44 else 1

        for local_y in range(view_height):
            world_y = start_y + local_y
            depth_label = self._row_label(world_y)
            self.canvas.create_text(
                self.LABEL_GUTTER - 10,
                self.map_origin_y + (local_y * self.tile_size) + (self.tile_size / 2),
                text=depth_label,
                fill=self.COLORS["text"],
                font=("Consolas", label_font),
            )
            for local_x in range(view_width):
                world_x = start_x + local_x
                x0 = self.map_origin_x + local_x * self.tile_size
                y0 = self.map_origin_y + local_y * self.tile_size
                x1 = x0 + self.tile_size
                y1 = y0 + self.tile_size
                pos = (world_x, world_y)
                if not self._world_in_bounds(pos):
                    self.canvas.create_rectangle(
                        x0,
                        y0,
                        x1,
                        y1,
                        fill=self.COLORS["border"],
                        outline=self.COLORS["grid"],
                        width=line_width,
                    )
                    continue
                cell = self.game.cell_at(pos)
                visible_fraction = self._tile_visible_fraction(pos, subdivisions=5)
                color = self._cell_color(pos, cell, visible_fraction)
                self.canvas.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=color,
                    outline=self.COLORS["grid"],
                    width=line_width,
                )
                self._draw_glyph(pos, cell, x0, y0, x1, y1)
                self._apply_fog_mask(pos, x0, y0, x1, y1, visible_fraction)

    def _is_visible(self, pos: tuple[int, int]) -> bool:
        return self._tile_visible_fraction(pos) > 0.0

    def _point_in_lantern_glow(self, world_x: float, world_y: float) -> bool:
        return self._point_light_distance(world_x, world_y, include_cone=False) is not None

    def _point_light_distance(
        self,
        world_x: float,
        world_y: float,
        include_cone: bool = True,
    ) -> float | None:
        distances: list[float] = []

        if include_cone:
            cone_distance = self._point_cone_distance(world_x, world_y)
            if cone_distance is not None:
                distances.append(cone_distance)

        lantern_radius = self.game.lantern_radius() + 0.15
        for lx, ly in self.game.lantern_positions.get(self.game.player.current_area, set()):
            distance = math.hypot(world_x - (lx + 0.5), world_y - (ly + 0.5))
            if distance <= lantern_radius:
                distances.append(distance)

        if not distances:
            return None
        return min(distances)

    def _point_cone_distance(self, world_x: float, world_y: float) -> float | None:
        px, py = self.game.player.position
        dx = world_x - (px + 0.5)
        dy = world_y - (py + 0.5)
        distance = math.hypot(dx, dy)
        if distance == 0:
            return 0.0
        if distance > (self.game.visibility_radius() + 0.15):
            return None

        direction_x = dx / distance
        direction_y = dy / distance
        dot = (direction_x * self.aim_dx) + (direction_y * self.aim_dy)
        half_angle = self.game.visibility_angle() / 2.0
        if dot < math.cos(math.radians(half_angle)):
            return None
        return distance

    def _point_in_cone(self, world_x: float, world_y: float) -> bool:
        return self._point_cone_distance(world_x, world_y) is not None

    def _tile_visible_fraction(self, pos: tuple[int, int], subdivisions: int = 7) -> float:
        if pos == self.game.player.position:
            return 1.0

        visible = 0
        total = subdivisions * subdivisions
        step = 1.0 / subdivisions
        for row in range(subdivisions):
            for col in range(subdivisions):
                sample_x = pos[0] + ((col + 0.5) * step)
                sample_y = pos[1] + ((row + 0.5) * step)
                if self._point_light_distance(sample_x, sample_y) is not None:
                    visible += 1
        return visible / total

    def _apply_fog_mask(self, pos: tuple[int, int], x0: int, y0: int, x1: int, y1: int, visible_fraction: float | None = None) -> None:
        if pos == self.game.player.position:
            return
        if visible_fraction is None:
            visible_fraction = self._tile_visible_fraction(pos, subdivisions=5)
        if visible_fraction <= 0.0:
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=self.COLORS["fog"], outline="")
            return
        if visible_fraction >= 1.0:
            return

        subdivisions = 4
        cell_width = x1 - x0
        cell_height = y1 - y0
        sub_w = cell_width / subdivisions
        sub_h = cell_height / subdivisions

        for row in range(subdivisions):
            for col in range(subdivisions):
                sample_x = pos[0] + ((col + 0.5) / subdivisions)
                sample_y = pos[1] + ((row + 0.5) / subdivisions)
                if self._point_light_distance(sample_x, sample_y) is not None:
                    continue
                sx0 = x0 + (col * sub_w)
                sy0 = y0 + (row * sub_h)
                sx1 = sx0 + sub_w + 1
                sy1 = sy0 + sub_h + 1
                self.canvas.create_rectangle(sx0, sy0, sx1, sy1, fill=self.COLORS["fog"], outline="")

    def _row_label(self, world_y: int) -> str:
        if not (0 <= world_y < self.game.current_area.height):
            return ""
        if self.game.current_area.kind != "ocean":
            depth = (world_y + 1) * self.game.current_area.meters_per_row
            return f"{depth}m"
        depth = max(10, (world_y + 1) * self.game.current_area.meters_per_row)
        return f"{depth}m"

    def _snap_viewport_to_player(self) -> None:
        px, py = self.game.player.position
        self.viewport_x = px - self.VIEW_CENTER_X
        self.viewport_y = py - self.VIEW_CENTER_Y

    def _update_viewport_after_move(self) -> None:
        self._snap_viewport_to_player()

    def _world_in_bounds(self, pos: tuple[int, int]) -> bool:
        x, y = pos
        return 0 <= x < self.game.current_area.width and 0 <= y < self.game.current_area.height

    def _cell_color(self, pos: tuple[int, int], cell: Cell, visible_fraction: float = 1.0) -> str:
        if pos == self.game.player.position:
            return self.COLORS["player"]
        if visible_fraction <= 0.0:
            return self.COLORS["fog"]

        center_x = pos[0] + 0.5
        center_y = pos[1] + 0.5
        distance = self._point_light_distance(center_x, center_y)
        if distance is None:
            samples = (
                self._point_light_distance(pos[0] + 0.25, pos[1] + 0.25),
                self._point_light_distance(pos[0] + 0.75, pos[1] + 0.25),
                self._point_light_distance(pos[0] + 0.25, pos[1] + 0.75),
                self._point_light_distance(pos[0] + 0.75, pos[1] + 0.75),
            )
            visible_samples = [sample for sample in samples if sample is not None]
            distance = min(visible_samples) if visible_samples else float(self.game.lantern_radius())

        max_distance = max(1.0, float(max(self.game.visibility_radius(), self.game.lantern_radius())))
        distance_ratio = max(0.0, min(1.0, distance / max_distance))
        murk_strength = 0.18 + (distance_ratio * 0.62)
        if not cell.traversable:
            base = self.COLORS["rock"]
        else:
            base = self.COLORS.get(cell.biome, self.COLORS["open"])
        return self._blend_color(base, self.COLORS["fog"], murk_strength)

    @staticmethod
    def _blend_color(start: str, end: str, ratio: float) -> str:
        ratio = max(0.0, min(1.0, ratio))
        start_rgb = tuple(int(start[i : i + 2], 16) for i in (1, 3, 5))
        end_rgb = tuple(int(end[i : i + 2], 16) for i in (1, 3, 5))
        blended = tuple(round(s + ((e - s) * ratio)) for s, e in zip(start_rgb, end_rgb))
        return "#" + "".join(f"{channel:02x}" for channel in blended)

    def _draw_glyph(self, pos: tuple[int, int], cell: Cell, x0: int, y0: int, x1: int, y1: int) -> None:
        cx = (x0 + x1) / 2
        cy = (y0 + y1) / 2
        tile = max(1, x1 - x0)
        pad_small = max(3, tile // 6)
        pad_medium = max(6, tile // 5)
        pad_large = max(8, tile // 4)
        text_size = max(11, tile // 2)

        if pos == self.game.player.position:
            self.canvas.create_oval(x0 + pad_medium, y0 + pad_medium, x1 - pad_medium, y1 - pad_medium, fill="#081018", outline="")
            return
        if pos in self.game.lantern_positions.get(self.game.player.current_area, set()):
            self.canvas.create_oval(x0 + (tile * 0.28), y0 + (tile * 0.22), x0 + (tile * 0.68), y0 + (tile * 0.62), fill="#f4d884", outline="")
            self.canvas.create_rectangle(x0 + (tile * 0.40), y0 + (tile * 0.58), x0 + (tile * 0.56), y0 + (tile * 0.78), fill="#c08f34", outline="")
            return

        if cell.feature == "harpoon":
            self.canvas.create_line(x0 + pad_medium, y1 - pad_medium, x1 - pad_medium, y0 + pad_medium, fill=self.COLORS["item"], width=max(2, tile // 10))
        elif cell.feature == "oxygen_tank":
            tank_left = x0 + (tile * 0.32)
            tank_right = x0 + (tile * 0.68)
            self.canvas.create_rectangle(tank_left, y0 + (tile * 0.24), tank_right, y1 - (tile * 0.22), fill=self.COLORS["item"], outline="")
            self.canvas.create_rectangle(x0 + (tile * 0.40), y0 + (tile * 0.12), x0 + (tile * 0.60), y0 + (tile * 0.26), fill="#f0f4f8", outline="")
        elif cell.feature in {"shark", "barracuda", "octopus"}:
            self.canvas.create_text(cx, cy, text="!", fill=self.COLORS["danger"], font=("Consolas", text_size, "bold"))
        elif cell.feature == "treasure":
            self.canvas.create_text(cx, cy, text="$", fill=self.COLORS["item"], font=("Consolas", max(10, text_size - 2), "bold"))
        elif cell.feature == "cave_entrance":
            self.canvas.create_arc(x0 + pad_small, y0 + pad_medium, x1 - pad_small, y1 + pad_medium, start=0, extent=180, fill="#05080d", outline="")
        elif cell.feature == "cave_return":
            self.canvas.create_text(cx, cy, text="IN", fill=self.COLORS["accent"], font=("Consolas", max(8, tile // 4), "bold"))
        elif cell.feature == "cave_exit":
            self.canvas.create_text(cx, cy, text="OUT", fill=self.COLORS["accent"], font=("Consolas", max(7, tile // 5), "bold"))
        elif cell.biome == "reef":
            self.canvas.create_oval(x0 + (tile * 0.22), y0 + (tile * 0.38), x0 + (tile * 0.46), y0 + (tile * 0.62), fill="#d9f0ad", outline="")
            self.canvas.create_oval(x0 + (tile * 0.42), y0 + (tile * 0.24), x0 + (tile * 0.68), y0 + (tile * 0.50), fill="#c3e88d", outline="")
        elif cell.biome == "kelp":
            self.canvas.create_line(x0 + (tile * 0.36), y1 - pad_small, x0 + (tile * 0.40), y0 + pad_small, fill="#d2d08a", width=max(2, tile // 18), smooth=True)
            self.canvas.create_line(x0 + (tile * 0.56), y1 - pad_small, x0 + (tile * 0.64), y0 + pad_medium, fill="#c1be74", width=max(2, tile // 18), smooth=True)
        elif cell.biome == "cave":
            self.canvas.create_arc(x0 + pad_small, y0 + pad_medium, x1 - pad_small, y1 + pad_medium, start=0, extent=180, fill="#0a121a", outline="")

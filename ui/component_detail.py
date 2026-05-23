import tkinter as tk
from tkinter import ttk, messagebox
from database import db_manager
from ui.theme import COLOR_BG, COLOR_CARD, COLOR_PRIMARY, COLOR_DANGER, COLOR_ACCENT, COLOR_TEXT, COLOR_TEXT_SECONDARY, COLOR_BORDER
from ui.component_form import ComponentForm
from utils.link_opener import open_link, open_file


class ComponentDetail:
    def __init__(self, parent, component: dict, on_update_callback=None):
        self.parent = parent
        self.component = component
        self.on_update_callback = on_update_callback

        self.window = tk.Toplevel(parent)
        self.window.title(f"📄 {component['model']} 详情")
        self.window.geometry("600x600")
        self.window.resizable(True, True)
        self.window.configure(bg=COLOR_BG)
        self.window.transient(parent)
        self.window.grab_set()

        self.center_window()
        self.build_ui()

    def center_window(self):
        w = 600
        h = 600
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.window.geometry(f"{w}x{h}+{x}+{y}")

    def build_ui(self):
        main_frame = tk.Frame(self.window, bg=COLOR_BG)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        self.build_basic_info(main_frame)
        self.build_specifications(main_frame)
        self.build_datasheet(main_frame)
        self.build_buttons(main_frame)

    def build_basic_info(self, parent):
        frame = ttk.LabelFrame(parent, text="基本信息", padding=14)
        frame.pack(fill=tk.X, pady=(0, 10))

        fields = [
            ("型号:", self.component["model"]),
            ("封装:", self.component["package"]),
            ("分类:", self.component["category"]),
        ]
        for label, value in fields:
            row = tk.Frame(frame, bg=COLOR_CARD)
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=label, bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY, width=10, anchor=tk.W).pack(side=tk.LEFT)
            tk.Label(row, text=value, bg=COLOR_CARD, fg=COLOR_TEXT, font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT, padx=(8, 0))

        qty_row = tk.Frame(frame, bg=COLOR_CARD)
        qty_row.pack(fill=tk.X, pady=2)
        tk.Label(qty_row, text="库存:", bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY, width=10, anchor=tk.W).pack(side=tk.LEFT)
        self.qty_var = tk.StringVar(self.window, value=str(self.component["quantity"]))

        minus_btn = ttk.Button(qty_row, text="−", style="Small.TButton", width=3, command=self.decrease_qty)
        minus_btn.pack(side=tk.LEFT, padx=(8, 2))

        self.qty_label = tk.Label(qty_row, textvariable=self.qty_var, bg=COLOR_CARD, fg=COLOR_ACCENT,
                                  font=("Microsoft YaHei UI", 12, "bold"))
        self.qty_label.pack(side=tk.LEFT, padx=4)

        plus_btn = ttk.Button(qty_row, text="+", style="Small.TButton", width=3, command=self.increase_qty)
        plus_btn.pack(side=tk.LEFT, padx=2)

        created = self.component.get("created_at", "")[:16] if self.component.get("created_at") else ""
        updated = self.component.get("updated_at", "")[:16] if self.component.get("updated_at") else ""

        time_row1 = tk.Frame(frame, bg=COLOR_CARD)
        time_row1.pack(fill=tk.X, pady=2)
        tk.Label(time_row1, text="添加时间:", bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY, width=10, anchor=tk.W).pack(side=tk.LEFT)
        tk.Label(time_row1, text=created, bg=COLOR_CARD, fg=COLOR_TEXT, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(8, 0))

        time_row2 = tk.Frame(frame, bg=COLOR_CARD)
        time_row2.pack(fill=tk.X, pady=2)
        tk.Label(time_row2, text="最后修改:", bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY, width=10, anchor=tk.W).pack(side=tk.LEFT)
        tk.Label(time_row2, text=updated, bg=COLOR_CARD, fg=COLOR_TEXT, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(8, 0))

    def increase_qty(self):
        new_qty = int(self.qty_var.get()) + 1
        self.qty_var.set(str(new_qty))
        db_manager.update_quantity(self.component["id"], new_qty)
        if self.on_update_callback:
            self.on_update_callback()

    def decrease_qty(self):
        current = int(self.qty_var.get())
        if current <= 0:
            return
        new_qty = current - 1
        self.qty_var.set(str(new_qty))
        db_manager.update_quantity(self.component["id"], new_qty)
        if self.on_update_callback:
            self.on_update_callback()

    def build_specifications(self, parent):
        frame = ttk.LabelFrame(parent, text="规格参数", padding=14)
        frame.pack(fill=tk.X, pady=(0, 10))

        specs = self.component.get("specifications", [])
        if not specs:
            tk.Label(frame, text="暂无规格参数", bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY,
                     font=("Microsoft YaHei UI", 9)).pack(anchor=tk.W)
        else:
            for spec in specs:
                row = tk.Frame(frame, bg=COLOR_CARD)
                row.pack(fill=tk.X, pady=2)
                name_label = tk.Label(row, text=spec["param_name"], bg=COLOR_CARD, fg=COLOR_TEXT,
                                      font=("Microsoft YaHei UI", 10), width=20, anchor=tk.W)
                name_label.pack(side=tk.LEFT)

                dash = tk.Label(row, text="—" * 20, bg=COLOR_CARD, fg=COLOR_BORDER,
                                font=("Microsoft YaHei UI", 9))
                dash.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)

                value_label = tk.Label(row, text=spec["param_value"], bg=COLOR_CARD, fg=COLOR_ACCENT,
                                       font=("Microsoft YaHei UI", 10, "bold"), anchor=tk.E)
                value_label.pack(side=tk.RIGHT, padx=(0, 4))

    def build_datasheet(self, parent):
        frame = ttk.LabelFrame(parent, text="Datasheet", padding=14)
        frame.pack(fill=tk.X, pady=(0, 10))

        link = self.component.get("datasheet_link", "")
        path = self.component.get("datasheet_path", "")

        if link:
            link_row = tk.Frame(frame, bg=COLOR_CARD)
            link_row.pack(fill=tk.X, pady=3)
            tk.Label(link_row, text="🔗", bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(0, 6))
            link_label = tk.Label(link_row, text=link, bg=COLOR_CARD, fg=COLOR_ACCENT,
                                  font=("Microsoft YaHei UI", 9), anchor=tk.W, cursor="hand2")
            link_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            link_label.bind("<Button-1>", lambda e: open_link(link))
            ttk.Button(link_row, text="🌐 在浏览器中打开", command=lambda: open_link(link)).pack(side=tk.RIGHT)

        if path:
            path_row = tk.Frame(frame, bg=COLOR_CARD)
            path_row.pack(fill=tk.X, pady=3)
            tk.Label(path_row, text="📁", bg=COLOR_CARD, fg=COLOR_TEXT, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(0, 6))
            path_label = tk.Label(path_row, text=path, bg=COLOR_CARD, fg=COLOR_TEXT,
                                  font=("Microsoft YaHei UI", 9), anchor=tk.W)
            path_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            ttk.Button(path_row, text="📄 打开PDF", command=lambda: open_file(path)).pack(side=tk.RIGHT)

        if not link and not path:
            tk.Label(frame, text="未提供 Datasheet 信息", bg=COLOR_CARD, fg=COLOR_TEXT_SECONDARY,
                     font=("Microsoft YaHei UI", 9)).pack(anchor=tk.W)

    def build_buttons(self, parent):
        btn_frame = tk.Frame(parent, bg=COLOR_BG)
        btn_frame.pack(fill=tk.X, pady=(8, 4))

        ttk.Button(btn_frame, text="关闭", command=self.window.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btn_frame, text="🗑 删除此元件", style="Danger.TButton", command=self.delete_component).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btn_frame, text="✏ 编辑", command=self.edit_component).pack(side=tk.RIGHT, padx=(6, 0))

    def edit_component(self):
        self.window.destroy()
        form = ComponentForm(self.parent, component=self.component, on_save_callback=self.on_update_callback)
        self.parent.wait_window(form.window)

    def delete_component(self):
        result = messagebox.askyesno("确认删除", f"确定要删除元件 \"{self.component['model']}\" 吗？\n此操作不可恢复。")
        if result:
            db_manager.delete_component(self.component["id"])
            if self.on_update_callback:
                self.on_update_callback()
            self.window.destroy()
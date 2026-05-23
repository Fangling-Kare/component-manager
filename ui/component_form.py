import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import db_manager
from ui.theme import COLOR_BG, COLOR_CARD, COLOR_DANGER, COLOR_ACCENT, COLOR_TEXT, COLOR_BORDER
from utils.validators import validate_required_fields, validate_quantity


class ComponentForm:
    def __init__(self, parent, on_save_callback=None, component=None):
        self.parent = parent
        self.on_save_callback = on_save_callback
        self.component = component
        self.is_edit = component is not None

        self.window = tk.Toplevel(parent)
        self.window.title(f"✏ {'编辑' if self.is_edit else '新增'}元件")
        self.window.geometry("680x620")
        self.window.resizable(False, False)
        self.window.configure(bg=COLOR_BG)
        self.window.transient(parent)
        self.window.grab_set()

        self.center_window()
        self.spec_rows = []

        self.build_ui()
        if self.is_edit:
            self.load_component_data()

    def center_window(self):
        self.window.update_idletasks()
        w = 680
        h = 620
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
        self.build_error_label(main_frame)

    def build_basic_info(self, parent):
        basic_frame = ttk.LabelFrame(parent, text="基本信息", padding=12)
        basic_frame.pack(fill=tk.X, pady=(0, 10))

        row1 = tk.Frame(basic_frame, bg=COLOR_CARD)
        row1.pack(fill=tk.X, pady=3)
        tk.Label(row1, text="* 型号/料号:", bg=COLOR_CARD, fg=COLOR_TEXT, width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.model_var = tk.StringVar(self.window)
        ttk.Entry(row1, textvariable=self.model_var, width=45).pack(side=tk.LEFT, padx=(4, 0))

        row2 = tk.Frame(basic_frame, bg=COLOR_CARD)
        row2.pack(fill=tk.X, pady=3)
        tk.Label(row2, text="* 封装:", bg=COLOR_CARD, fg=COLOR_TEXT, width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.package_var = tk.StringVar(self.window)
        ttk.Entry(row2, textvariable=self.package_var, width=45).pack(side=tk.LEFT, padx=(4, 0))

        row3 = tk.Frame(basic_frame, bg=COLOR_CARD)
        row3.pack(fill=tk.X, pady=3)
        tk.Label(row3, text="* 大分类:", bg=COLOR_CARD, fg=COLOR_TEXT, width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.root_cat_var = tk.StringVar(self.window)
        root_cats = db_manager.get_root_categories()
        root_names = [c["name"] for c in root_cats]
        self.root_cat_combo = ttk.Combobox(row3, textvariable=self.root_cat_var, values=root_names, width=20, state="readonly")
        self.root_cat_combo.pack(side=tk.LEFT, padx=(4, 0))
        self.root_cat_combo.bind("<<ComboboxSelected>>", self.on_root_category_selected)

        tk.Label(row3, text="子分类:", bg=COLOR_CARD, fg=COLOR_TEXT, width=8, anchor=tk.E).pack(side=tk.LEFT, padx=(12, 0))
        self.sub_cat_var = tk.StringVar(self.window)
        self.sub_cat_combo = ttk.Combobox(row3, textvariable=self.sub_cat_var, width=20, state="readonly")
        self.sub_cat_combo.pack(side=tk.LEFT, padx=(4, 0))

        row4 = tk.Frame(basic_frame, bg=COLOR_CARD)
        row4.pack(fill=tk.X, pady=3)
        tk.Label(row4, text="库存数量:", bg=COLOR_CARD, fg=COLOR_TEXT, width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.quantity_var = tk.StringVar(self.window, value="0")

        minus_btn = ttk.Button(row4, text="−", style="Small.TButton", width=3, command=lambda: self.adjust_qty(-1))
        minus_btn.pack(side=tk.LEFT)

        self.qty_spinbox = ttk.Spinbox(row4, from_=0, to=999999, textvariable=self.quantity_var, width=10, style="TSpinbox")
        self.qty_spinbox.pack(side=tk.LEFT, padx=4)

        plus_btn = ttk.Button(row4, text="+", style="Small.TButton", width=3, command=lambda: self.adjust_qty(1))
        plus_btn.pack(side=tk.LEFT)

    def on_root_category_selected(self, event=None):
        root_name = self.root_cat_var.get()
        root_cats = db_manager.get_root_categories()
        root_id = None
        for c in root_cats:
            if c["name"] == root_name:
                root_id = c["id"]
                break
        if root_id is not None:
            subs = db_manager.get_subcategories(root_id)
            self.sub_cat_combo["values"] = [s["name"] for s in subs]
            self.sub_cat_var.set("")
        else:
            self.sub_cat_combo["values"] = []
            self.sub_cat_var.set("")

    def adjust_qty(self, delta):
        try:
            val = int(self.quantity_var.get()) + delta
            if val < 0:
                val = 0
            self.quantity_var.set(str(val))
        except ValueError:
            self.quantity_var.set("0")

    def build_specifications(self, parent):
        spec_frame = ttk.LabelFrame(parent, text="规格参数", padding=12)
        spec_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.spec_container = tk.Frame(spec_frame, bg=COLOR_CARD)
        self.spec_container.pack(fill=tk.BOTH, expand=True)

        header = tk.Frame(self.spec_container, bg=COLOR_CARD)
        header.pack(fill=tk.X)
        tk.Label(header, text="参数名", bg=COLOR_CARD, fg=COLOR_TEXT, width=18, anchor=tk.W).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(header, text="参数值", bg=COLOR_CARD, fg=COLOR_TEXT, width=18, anchor=tk.W).pack(side=tk.LEFT)

        self.spec_scroll = tk.Frame(self.spec_container, bg=COLOR_CARD)
        self.spec_scroll.pack(fill=tk.BOTH, expand=True)

        self.spec_rows_frame = tk.Frame(self.spec_scroll, bg=COLOR_CARD)
        self.spec_rows_frame.pack(fill=tk.BOTH, expand=True)

        add_btn_frame = tk.Frame(self.spec_scroll, bg=COLOR_CARD)
        add_btn_frame.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(add_btn_frame, text="＋ 添加参数", style="Accent.TButton", command=lambda: self.add_spec_row("", "")).pack(side=tk.LEFT)

        self.add_spec_row("", "")

    def add_spec_row(self, name="", value=""):
        row_frame = tk.Frame(self.spec_rows_frame, bg=COLOR_CARD)
        row_frame.pack(fill=tk.X, pady=2)

        name_entry = ttk.Entry(row_frame, width=20)
        name_entry.insert(0, name)
        name_entry.pack(side=tk.LEFT, padx=(0, 6))

        value_entry = ttk.Entry(row_frame, width=20)
        value_entry.insert(0, value)
        value_entry.pack(side=tk.LEFT, padx=(0, 6))

        delete_btn = tk.Button(row_frame, text="🗑", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_DANGER,
                               bd=0, cursor="hand2", command=lambda: self.delete_spec_row(row_frame))
        delete_btn.pack(side=tk.LEFT, padx=(4, 0))

        self.spec_rows.append((name_entry, value_entry, row_frame))

    def delete_spec_row(self, row_frame):
        for i, (_, _, frame) in enumerate(self.spec_rows):
            if frame == row_frame:
                self.spec_rows.pop(i)
                row_frame.destroy()
                break

    def build_datasheet(self, parent):
        ds_frame = ttk.LabelFrame(parent, text="Datasheet", padding=12)
        ds_frame.pack(fill=tk.X, pady=(0, 10))

        row1 = tk.Frame(ds_frame, bg=COLOR_CARD)
        row1.pack(fill=tk.X, pady=3)
        tk.Label(row1, text="在线链接:", bg=COLOR_CARD, fg=COLOR_TEXT, width=10, anchor=tk.W).pack(side=tk.LEFT)
        self.link_var = tk.StringVar(self.window)
        ttk.Entry(row1, textvariable=self.link_var, width=52).pack(side=tk.LEFT, padx=(4, 0))

        row2 = tk.Frame(ds_frame, bg=COLOR_CARD)
        row2.pack(fill=tk.X, pady=3)
        tk.Label(row2, text="本地文件:", bg=COLOR_CARD, fg=COLOR_TEXT, width=10, anchor=tk.W).pack(side=tk.LEFT)
        self.path_var = tk.StringVar(self.window)
        path_entry = ttk.Entry(row2, textvariable=self.path_var, width=40, state="readonly")
        path_entry.pack(side=tk.LEFT, padx=(4, 0))
        ttk.Button(row2, text="📁 浏览...", command=self.browse_file).pack(side=tk.LEFT, padx=(6, 0))
        if self.path_var.get():
            clear_btn = tk.Button(row2, text="✕", font=("Segoe UI", 9), bg=COLOR_CARD, fg=COLOR_DANGER,
                                  bd=0, cursor="hand2", command=lambda: self.path_var.set(""))
            clear_btn.pack(side=tk.LEFT, padx=(4, 0))

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="选择 Datasheet 文件",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if path:
            self.path_var.set(path)

    def build_buttons(self, parent):
        btn_frame = tk.Frame(parent, bg=COLOR_BG)
        btn_frame.pack(fill=tk.X, pady=(4, 0))

        ttk.Button(btn_frame, text="取消", command=self.window.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        save_btn = ttk.Button(btn_frame, text="💾 保存元件", style="Accent.TButton", command=self.save)
        save_btn.pack(side=tk.RIGHT)

    def build_error_label(self, parent):
        self.error_var = tk.StringVar(self.window)
        self.error_label = tk.Label(parent, textvariable=self.error_var, bg=COLOR_BG, fg=COLOR_DANGER,
                                    font=("Microsoft YaHei UI", 9), wraplength=600)
        self.error_label.pack(fill=tk.X, pady=(4, 0))

    def load_component_data(self):
        category = self.component["category"]
        if "/" in category:
            parts = category.split("/", 1)
            root_name = parts[0]
            sub_name = parts[1]
        else:
            root_name = category
            sub_name = ""

        self.model_var.set(self.component["model"])
        self.package_var.set(self.component["package"])

        root_cats = db_manager.get_root_categories()
        root_names = [c["name"] for c in root_cats]
        self.root_cat_combo["values"] = root_names
        self.root_cat_var.set(root_name)

        self.on_root_category_selected()
        self.sub_cat_var.set(sub_name)

        self.quantity_var.set(str(self.component["quantity"]))
        self.link_var.set(self.component.get("datasheet_link") or "")
        self.path_var.set(self.component.get("datasheet_path") or "")

        specs = self.component.get("specifications", [])
        if specs:
            for spec in specs:
                self.add_spec_row(spec.get("param_name", ""), spec.get("param_value", ""))

    def collect_data(self):
        specs_list = []
        for name_entry, value_entry, _ in self.spec_rows:
            name = name_entry.get().strip()
            value = value_entry.get().strip()
            if name or value:
                specs_list.append((name, value))

        root_cat = self.root_cat_var.get().strip()
        sub_cat = self.sub_cat_var.get().strip()
        if sub_cat:
            category = f"{root_cat}/{sub_cat}"
        else:
            category = root_cat

        data = {
            "model": self.model_var.get().strip(),
            "package": self.package_var.get().strip(),
            "category": category,
            "quantity": self.quantity_var.get().strip(),
            "datasheet_path": self.path_var.get().strip() or None,
            "datasheet_link": self.link_var.get().strip() or None,
        }
        return data, specs_list

    def save(self):
        data, specs_list = self.collect_data()

        is_valid, errors = validate_required_fields(data)
        if not is_valid:
            self.error_var.set("；".join(errors.values()))
            return

        is_valid_qty, qty_error = validate_quantity(data["quantity"])
        if not is_valid_qty:
            self.error_var.set(qty_error)
            return

        data["quantity"] = int(data["quantity"])

        try:
            if self.is_edit:
                db_manager.update_component(self.component["id"], data, specs_list)
            else:
                db_manager.add_component(data, specs_list)
            if self.on_save_callback:
                self.on_save_callback()
            self.window.destroy()
        except Exception as e:
            error_msg = str(e)
            self.error_var.set(f"保存失败: {error_msg}")
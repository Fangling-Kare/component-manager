import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import re
import shutil
from database import db_manager
from ui.theme import COLOR_PRIMARY, COLOR_BG, COLOR_ACCENT, COLOR_DANGER, COLOR_TEXT, COLOR_TEXT_SECONDARY
from ui.component_form import ComponentForm
from ui.component_detail import ComponentDetail
from ui.category_manager import CategoryManager
from utils import exporter
from utils import importer


LOW_STOCK_THRESHOLD = 5
CONFIG_PATH = os.path.join(os.path.dirname(db_manager.DB_PATH), "config.json")


class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("个人电子元件管理系统")
        self.root.geometry("1300x700")
        self.root.minsize(1000, 500)
        self.center_window()
        self.root.configure(bg=COLOR_BG)

        self.selected_component_id = None
        self.current_search_keyword = ""
        self.current_category_filter = ""

        self._sort_column = None       # 当前排序的列名
        self._sort_ascending = True    # True=升序, False=降序
        self._category_filter_cache = None  # 分类筛选列表缓存
        self._search_debounce_id = None    # 搜索防抖定时器 ID

        self.column_widths = {
            "model":       100,
            "package":     50,
            "category":    70,
            "quantity":     30,
            "spec_summary": 220,
            "created_at":  100,
            "updated_at":  100,
        }
        self._load_column_widths()

        self.build_ui()
        self.load_components()

        # 键盘快捷键
        self.root.bind("<Control-n>", lambda e: self.open_add_form())
        self.root.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def center_window(self):
        self.root.update_idletasks()
        w = 1300
        h = 700
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def build_ui(self):
        self.build_search_bar()
        self.build_component_list()
        self.build_stats_panel()
        self.build_bottom_bar()
        self.build_status_bar()

    def build_search_bar(self):
        search_frame = tk.Frame(self.root, bg=COLOR_BG)
        search_frame.pack(fill=tk.X, padx=16, pady=(12, 6))

        tk.Label(search_frame, text="🔍", bg=COLOR_BG, fg=COLOR_TEXT, font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(0, 4))

        self.search_entry = ttk.Entry(search_frame, width=28, style="Search.TEntry")
        self.search_entry.pack(side=tk.LEFT, padx=(0, 6))
        self.search_entry.bind("<Return>", lambda e: self.on_search())
        self.search_entry.bind("<KeyRelease>", self._on_search_keyrelease)

        search_btn = ttk.Button(search_frame, text="搜索", style="Accent.TButton", command=self.on_search)
        search_btn.pack(side=tk.LEFT, padx=(0, 4))

        reset_btn = ttk.Button(search_frame, text="重置", command=self.on_reset)
        reset_btn.pack(side=tk.LEFT, padx=(0, 16))

        sep = tk.Frame(search_frame, width=1, bg=COLOR_TEXT_SECONDARY, height=24)
        sep.pack(side=tk.LEFT, padx=(0, 12))

        tk.Label(search_frame, text="分类筛选:", bg=COLOR_BG, fg=COLOR_TEXT, font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT, padx=(0, 4))

        self.category_var = tk.StringVar(value="全部")
        self.category_combo = ttk.Combobox(search_frame, textvariable=self.category_var, width=14, state="readonly", style="Category.TCombobox")
        self.category_combo["values"] = ["全部"]
        self.category_combo.pack(side=tk.LEFT, padx=(0, 6))
        self.category_combo.bind("<<ComboboxSelected>>", lambda e: self.on_category_filter())

        refresh_btn = ttk.Button(search_frame, text="🔄", width=3, command=self.load_components)
        refresh_btn.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(search_frame, text="📥 导入 DB", command=self.import_from_db_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(search_frame, text="📥 导入 CSV", command=self.import_from_csv_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(search_frame, text="📥 导出", command=self.export_data).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(search_frame, text="分类管理", command=self.open_category_manager).pack(side=tk.LEFT)

    def on_search(self):
        keyword = self.search_entry.get().strip()
        self.current_search_keyword = keyword
        self.load_components()

    def on_reset(self):
        self.current_search_keyword = ""
        self.current_category_filter = ""
        self.search_entry.delete(0, tk.END)
        self.category_combo.set("全部")
        self.load_components()

    def on_category_filter(self):
        selected = self.category_combo.get()
        if selected == "全部":
            self.current_category_filter = ""
        else:
            self.current_category_filter = selected
        self.load_components()

    def build_component_list(self):
        list_frame = tk.Frame(self.root, bg=COLOR_BG)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=(6, 6))

        columns = ("model", "package", "category", "quantity", "spec_summary", "created_at", "updated_at")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="extended", height=16)

        self.tree.heading("model", text="型号")
        self.tree.heading("package", text="封装")
        self.tree.heading("category", text="分类")
        self.tree.heading("quantity", text="数量")
        self.tree.heading("spec_summary", text="规格参数")
        self.tree.heading("created_at", text="添加时间")
        self.tree.heading("updated_at", text="修改时间")

        # 低库存 tag 配置
        self.tree.tag_configure("low_stock", foreground="#E74C3C")

        minwidths = {
            "model": 110, "package": 80, "category": 90, "quantity": 45,
            "spec_summary": 120, "created_at": 80, "updated_at": 80,
        }
        center_cols = ("quantity", "created_at", "updated_at")
        for col in columns:
            self.tree.column(col, width=self.column_widths[col], minwidth=minwidths[col],
                             anchor=tk.CENTER if col in center_cols else tk.W)

        self.scrollbar_y = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.scrollbar_x = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<Delete>", lambda e: self.delete_component())
        self.tree.bind("<Button-1>", self._on_tree_header_click, add="+")
        self.root.bind("<Configure>", lambda e: self._update_scrollbar_visibility())

        self._build_context_menu()

    def on_select(self, event):
        selected = self.tree.selection()
        if selected:
            item = self.tree.item(selected[0])
            self.selected_component_id = item["tags"][0] if item["tags"] else None
        else:
            self.selected_component_id = None

    def on_double_click(self, event):
        if self.selected_component_id:
            self.open_detail()

    def build_bottom_bar(self):
        bottom_frame = tk.Frame(self.root, bg=COLOR_BG)
        bottom_frame.pack(fill=tk.X, padx=16, pady=(4, 8))

        btn_frame = tk.Frame(bottom_frame, bg=COLOR_BG)
        btn_frame.pack(side=tk.LEFT)

        ttk.Button(btn_frame, text="+ 新增元件", style="Accent.TButton", command=self.open_add_form).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_frame, text="编辑", command=self.open_edit_form).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_frame, text="删除", style="Danger.TButton", command=self.delete_component).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_frame, text="查看详情", command=self.open_detail).pack(side=tk.LEFT)

        qty_frame = tk.Frame(bottom_frame, bg=COLOR_BG)
        qty_frame.pack(side=tk.RIGHT)

        tk.Label(qty_frame, text="库存调整:", bg=COLOR_BG, fg=COLOR_TEXT).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(qty_frame, text="−", style="Small.TButton", width=3, command=lambda: self.adjust_quantity(-1)).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(qty_frame, text="+", style="Small.TButton", width=3, command=lambda: self.adjust_quantity(1)).pack(side=tk.LEFT)

    def build_status_bar(self):
        status_bar = tk.Frame(self.root, bg=COLOR_PRIMARY, height=28)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        status_bar.pack_propagate(False)

        self.status_label = tk.Label(status_bar, text="共 0 个元件", bg=COLOR_PRIMARY, fg="white",
                                     font=("Microsoft YaHei UI", 9))
        self.status_label.pack(side=tk.LEFT, padx=16)

    def load_components(self):
        try:
            if self.current_search_keyword:
                components = db_manager.get_components_with_specs(self.current_search_keyword)
            else:
                components = db_manager.get_components_with_specs()

            if self.current_category_filter:
                filter_val = self.current_category_filter
                components = [c for c in components if c["category"] == filter_val or c["category"].startswith(filter_val + "/")]

            if self._sort_column:
                reverse = not self._sort_ascending
                if self._sort_column == "model":
                    components.sort(key=lambda c: self._parse_model_value(c.get("model") or ""), reverse=reverse)
                else:
                    components.sort(key=lambda c: (c.get(self._sort_column) or "").lower(), reverse=reverse)

            # 构建现有行映射 (id -> item_id)
            existing = {}
            for item in self.tree.get_children():
                tags = self.tree.item(item, "tags")
                if tags:
                    existing[str(tags[0])] = item

            new_ids = set()
            for i, comp in enumerate(components):
                cid = str(comp["id"])
                new_ids.add(cid)
                created = comp.get("created_at", "")[:10] if comp.get("created_at") else ""
                updated = comp.get("updated_at", "")[:10] if comp.get("updated_at") else ""
                spec_summary = (comp.get("spec_summary") or "")[:40]
                is_low = comp["quantity"] <= LOW_STOCK_THRESHOLD
                tags = (cid, "low_stock") if is_low else (cid,)
                values = (
                    comp["model"],
                    comp["package"],
                    comp["category"],
                    comp["quantity"],
                    spec_summary,
                    created,
                    updated,
                )
                if cid in existing:
                    # 原地更新已有行
                    self.tree.item(existing[cid], values=values, tags=tags)
                    self.tree.move(existing[cid], "", i)
                else:
                    # 插入新行
                    self.tree.insert("", i, values=values, tags=tags)

            # 移除不再存在的行
            for cid, item in existing.items():
                if cid not in new_ids:
                    self.tree.delete(item)

            count = len(components)
            if self.current_search_keyword:
                self.status_label.config(text=f"搜索 \"{self.current_search_keyword}\" 找到 {count} 个元件")
            else:
                self.status_label.config(text=f"共 {count} 个元件")

            # 使用缓存的分类筛选列表
            self._invalidate_category_cache()
            categories = self._build_category_filter_list()
            current_val = self.category_combo.get()
            self.category_combo["values"] = ["全部"] + categories
            if current_val not in self.category_combo["values"] and current_val != "全部":
                self.category_combo.set("全部")
                self.current_category_filter = ""

            self.root.after(50, self._update_scrollbar_visibility)
            self._update_stats(components)

        except Exception as e:
            messagebox.showerror("错误", f"load_components 异常:\n{e}")

    def _build_category_filter_list(self) -> list:
        if self._category_filter_cache is not None:
            return self._category_filter_cache
        roots = db_manager.get_root_categories()
        result = [r["name"] for r in roots]
        used = db_manager.get_all_categories()
        for cat in used:
            if cat not in result:
                result.append(cat)
        self._category_filter_cache = result
        return result

    def _invalidate_category_cache(self):
        self._category_filter_cache = None

    def _build_context_menu(self):
        self._context_menu = tk.Menu(self.root, tearoff=0)
        self._context_menu.add_command(label="编辑", command=self.open_edit_form)
        self._context_menu.add_command(label="删除", command=self.delete_component)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="复制型号", command=self._copy_model)
        self._context_menu.add_command(label="导出选中的元件", command=self._export_selected)

    def _on_right_click(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            # 如果点击的行不在当前选中中，则单选该行
            if item not in self.tree.selection():
                self.tree.selection_set(item)
        self._context_menu.post(event.x_root, event.y_root)

    def _copy_model(self):
        selected = self.tree.selection()
        if not selected:
            return
        models = []
        for sel in selected:
            values = self.tree.item(sel, "values")
            if values:
                models.append(values[0])
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(models))

    def _export_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("提示", "请先选择要导出的元件")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            title="导出选中的元件为 CSV",
        )
        if not file_path:
            return
        try:
            ids = [self.tree.item(s, "tags")[0] for s in selected if self.tree.item(s, "tags")]
            exporter.export_selected_to_csv(file_path, ids)
            messagebox.showinfo("成功", f"已导出 {len(ids)} 个元件到:\n{file_path}")
        except Exception as e:
            messagebox.showerror("导出失败", f"导出出错:\n{e}")

    def get_selected_component_ids(self) -> list:
        selected = self.tree.selection()
        ids = []
        for s in selected:
            tags = self.tree.item(s, "tags")
            if tags:
                ids.append(int(tags[0]))
        return ids

    def _update_column_headers(self):
        sort_columns = ("model", "package", "spec_summary")
        base_texts = {"model": "型号", "package": "封装", "spec_summary": "规格参数"}
        for col in sort_columns:
            text = base_texts[col]
            if col == self._sort_column:
                text += " ▲" if self._sort_ascending else " ▼"
            self.tree.heading(col, text=text)

    PREFIX_MAP = {"m": 1e-3, "R": 1, "Ω": 1, "k": 1e3, "K": 1e3, "M": 1e6, "u": 1e-6, "μ": 1e-6, "n": 1e-9, "p": 1e-12}

    @staticmethod
    def _parse_model_value(model: str) -> float:
        model = model.strip()
        match = re.match(r'([\d.]+)\s*([a-zA-ZΩμu]+)?', model)
        if not match:
            return 0.0
        try:
            value = float(match.group(1))
        except ValueError:
            return 0.0
        suffix = match.group(2) or ""
        for prefix, multiplier in sorted(MainWindow.PREFIX_MAP.items(), key=lambda x: -len(x[0])):
            if suffix.startswith(prefix):
                value *= multiplier
                break
        return value

    def _on_tree_header_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            col_id = self.tree.identify_column(event.x)
            col_index = int(col_id.replace("#", "")) - 1
            sortable_columns = {
                0: "model",
                1: "package",
                4: "spec_summary",
            }
            if col_index in sortable_columns:
                self.sort_by_column(sortable_columns[col_index])

    def sort_by_column(self, col: str):
        if self._sort_column == col:
            self._sort_ascending = not self._sort_ascending
        else:
            self._sort_column = col
            self._sort_ascending = True
        self._update_column_headers()
        self.load_components()

    def _update_scrollbar_visibility(self):
        try:
            total = sum(self.tree.column(c, "width") for c in self.tree["columns"])
            visible = self.tree.winfo_width()
            if total > visible:
                self.scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
            else:
                self.scrollbar_x.pack_forget()
        except Exception:
            pass

    def get_selected_component_id(self) -> int:
        if self.selected_component_id is None:
            messagebox.showwarning("提示", "请先选择一个元件")
            return None
        return self.selected_component_id

    def open_add_form(self):
        form = ComponentForm(self.root, on_save_callback=self.load_components)
        self.root.wait_window(form.window)

    def open_edit_form(self):
        comp_id = self.get_selected_component_id()
        if comp_id is None:
            return
        component = db_manager.get_component_by_id(comp_id)
        if component:
            form = ComponentForm(self.root, component=component, on_save_callback=self.load_components)
            self.root.wait_window(form.window)

    def open_detail(self):
        comp_id = self.get_selected_component_id()
        if comp_id is None:
            return
        component = db_manager.get_component_by_id(comp_id)
        if component:
            detail = ComponentDetail(self.root, component, on_update_callback=self.load_components)
            self.root.wait_window(detail.window)

    def delete_component(self):
        comp_ids = self.get_selected_component_ids()
        if not comp_ids:
            messagebox.showwarning("提示", "请先选择要删除的元件")
            return
        if len(comp_ids) == 1:
            component = db_manager.get_component_by_id(comp_ids[0])
            if component:
                result = messagebox.askyesno("确认删除", f"确定要删除元件 \"{component['model']}\" 吗？\n此操作不可恢复。")
                if result:
                    db_manager.delete_component(comp_ids[0])
        else:
            result = messagebox.askyesno("确认删除", f"确定要删除选中的 {len(comp_ids)} 个元件吗？\n此操作不可恢复。")
            if result:
                for cid in comp_ids:
                    db_manager.delete_component(cid)
        self.selected_component_id = None
        self.load_components()

    def adjust_quantity(self, delta: int):
        comp_id = self.get_selected_component_id()
        if comp_id is None:
            return
        component = db_manager.get_component_by_id(comp_id)
        if component:
            new_qty = component["quantity"] + delta
            if new_qty < 0:
                messagebox.showwarning("提示", "库存数量不能为负数")
                return
            db_manager.update_quantity(comp_id, new_qty)
            self.load_components()

    def export_data(self):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="导出为 CSV（推荐）", command=self.export_as_csv)
        menu.add_command(label="导出原始数据库 (.db)", command=self.export_as_db)
        menu.post(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def export_as_csv(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            title="导出为 CSV",
        )
        if not file_path:
            return
        try:
            if exporter.export_to_csv(file_path):
                messagebox.showinfo("成功", f"CSV 已导出到:\n{file_path}")
        except Exception as e:
            messagebox.showerror("导出失败", f"CSV 导出出错:\n{e}")

    def export_as_db(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("数据库文件", "*.db")],
            title="导出原始数据库",
        )
        if not file_path:
            return
        try:
            if exporter.export_raw_db(file_path):
                messagebox.showinfo("成功", f"数据库已导出到:\n{file_path}")
        except Exception as e:
            messagebox.showerror("导出失败", f"数据库导出出错:\n{e}")

    def import_from_db_file(self):
        file_path = filedialog.askopenfilename(
            title="选择要导入的数据库文件",
            filetypes=[("数据库文件", "*.db"), ("所有文件", "*.*")],
        )
        if not file_path:
            return
        result = messagebox.askyesno(
            "确认导入",
            f"将从以下文件导入元件数据：\n{file_path}\n\n是否继续？",
        )
        if not result:
            return
        try:
            imported, errors = db_manager.import_from_db(file_path)
            msg = f"成功导入 {imported} 个元件"
            if errors:
                msg += f"，{errors} 个跳过（可能已存在相同型号）"
            messagebox.showinfo("导入完成", msg)
            self.load_components()
        except Exception as e:
            messagebox.showerror("导入失败", f"导入出错：\n{e}")

    def import_from_csv_file(self):
        file_path = filedialog.askopenfilename(
            title="选择要导入的 CSV 文件",
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")],
        )
        if not file_path:
            return
        try:
            imported, skipped = importer.import_from_csv(file_path)
            msg = f"成功导入 {imported} 个元件"
            if skipped:
                msg += f"，{skipped} 个跳过（型号已存在或数据无效）"
            messagebox.showinfo("导入完成", msg)
            self.load_components()
        except Exception as e:
            messagebox.showerror("导入失败", f"导入出错：\n{e}")

    def open_category_manager(self):
        manager = CategoryManager(self.root, on_update_callback=self.load_components)
        self.root.wait_window(manager.window)

    def _on_close(self):
        self._save_column_widths()
        self._backup_database()
        self.root.destroy()

    def _load_column_widths(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f).get("column_widths", {})
                    for k, v in saved.items():
                        self.column_widths[k] = v
            except Exception:
                pass

    def _save_column_widths(self):
        current = {}
        for col in self.tree["columns"]:
            current[col] = self.tree.column(col, "width")
        config = {"column_widths": current}
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _backup_database(self):
        db_path = db_manager.DB_PATH
        backup_path = db_path + ".backup"
        try:
            shutil.copy2(db_path, backup_path)
        except Exception:
            pass

    def build_stats_panel(self):
        self.stats_frame = tk.Frame(self.root, bg=COLOR_BG, height=34)
        self.stats_frame.pack(fill=tk.X, padx=16, pady=(0, 2))
        self.stats_frame.pack_propagate(False)
        self.stats_label = tk.Label(self.stats_frame, text="", bg=COLOR_BG, fg=COLOR_TEXT_SECONDARY,
                                     font=("Microsoft YaHei UI", 9))
        self.stats_label.pack(side=tk.LEFT)

    def _update_stats(self, components):
        total = len(components)
        low = sum(1 for c in components if c["quantity"] <= LOW_STOCK_THRESHOLD)
        cat_count = {}
        for c in components:
            root_cat = c["category"].split("/", 1)[0] if c["category"] else "未分类"
            cat_count[root_cat] = cat_count.get(root_cat, 0) + 1
        cat_text = " | ".join(f"{k}:{v}" for k, v in sorted(cat_count.items()))
        self.stats_label.config(text=f"共 {total} 个元件  |  低库存: {low}  |  {cat_text}")

    def _on_search_keyrelease(self, event):
        if self._search_debounce_id:
            self.root.after_cancel(self._search_debounce_id)
        self._search_debounce_id = self.root.after(300, self._do_debounced_search)

    def _do_debounced_search(self):
        self._search_debounce_id = None
        self.on_search()
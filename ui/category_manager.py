from database import db_manager
from ui.theme import COLOR_BG, COLOR_CARD, COLOR_PRIMARY, COLOR_DANGER, COLOR_ACCENT, COLOR_TEXT, COLOR_TEXT_SECONDARY
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class CategoryManager:
    def __init__(self, parent, on_update_callback=None):
        self.parent = parent
        self.on_update_callback = on_update_callback

        self._item_children = {}
        self._category_ids = {}

        self.window = tk.Toplevel(parent)
        self.window.title("分类管理")
        self.window.geometry("500x600")
        self.window.resizable(True, True)
        self.window.configure(bg=COLOR_BG)
        self.window.transient(parent)

        self.center_window()
        self.build_ui()
        self.load_tree()
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

    def center_window(self):
        self.window.update_idletasks()
        w = 500
        h = 600
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.window.geometry(f"{w}x{h}+{x}+{y}")

    def build_ui(self):
        main_frame = tk.Frame(self.window, bg=COLOR_BG)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        top_frame = tk.Frame(main_frame, bg=COLOR_BG)
        top_frame.pack(fill=tk.X, pady=(0, 8))
        tk.Label(top_frame, text="分类结构（双击展开/收起子分类）", bg=COLOR_BG, fg=COLOR_TEXT,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side=tk.LEFT)

        self.tree = ttk.Treeview(main_frame, show="tree", height=14)
        self.tree.column("#0", width=300)
        self.tree.pack(fill=tk.X, expand=False)
        self.tree.bind("<Double-1>", self.on_double_click)

        btn_frame = tk.Frame(main_frame, bg=COLOR_BG)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        left_btns = tk.Frame(btn_frame, bg=COLOR_BG)
        left_btns.pack(side=tk.LEFT)

        ttk.Button(left_btns, text="+ 添加大分类", style="Accent.TButton", command=self.add_root_category).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(left_btns, text="+ 添加子分类", command=self.add_sub_category).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(left_btns, text="[重命名]", command=self.rename_selected).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(left_btns, text="[删除选中]", style="Danger.TButton", command=self.delete_selected).pack(side=tk.LEFT)

        right_btns = tk.Frame(btn_frame, bg=COLOR_BG)
        right_btns.pack(side=tk.RIGHT)

        ttk.Button(right_btns, text="关闭", command=self.on_close).pack(side=tk.RIGHT)

    def on_close(self):
        if self.on_update_callback:
            self.on_update_callback()
        self.window.destroy()

    def on_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if item_id and item_id in self._item_children:
            children = self._item_children[item_id]
            visible = [c for c in children if self.tree.exists(c) and self.tree.parent(c) == item_id]
            if visible:
                for child in children:
                    self.tree.detach(child)
            else:
                for child in children:
                    self.tree.move(child, item_id, tk.END)
            self.tree.update_idletasks()
        return "break"

    def load_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._item_children.clear()
        self._category_ids.clear()

        tree_data = db_manager.get_category_tree()
        for root_cat in tree_data:
            node_id = self.tree.insert("", tk.END, text=root_cat["name"])
            self._category_ids[node_id] = root_cat["id"]
            child_ids = []
            for child in root_cat.get("children", []):
                child_id = self.tree.insert(node_id, tk.END, text=f"  {child['name']}")
                self._category_ids[child_id] = child["id"]
                child_ids.append(child_id)
            self._item_children[node_id] = child_ids
            # 显式设置展开状态，确保子分类始终可见
            self.tree.item(node_id, open=True)

    def add_root_category(self):
        name = simpledialog.askstring("添加大分类", "请输入大分类名称：", parent=self.window)
        if name and name.strip():
            db_manager.add_category(name.strip(), None)
            self.load_tree()

    def add_sub_category(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("提示", "请先选择一个父分类", parent=self.window)
            return
        parent_item = selected[0]
        parent_id = self._category_ids.get(parent_item)
        if parent_id is None:
            messagebox.showinfo("提示", "请在根分类上添加子分类", parent=self.window)
            return
        parent_name = self.tree.item(parent_item, "text").strip()
        name = simpledialog.askstring("添加子分类", f"在「{parent_name}」下添加子分类名称：", parent=self.window)
        if name and name.strip():
            db_manager.add_category(name.strip(), parent_id)
            self.load_tree()

    def rename_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("提示", "请先选择要修改的分类", parent=self.window)
            return
        item = selected[0]
        cat_id = self._category_ids.get(item)
        if cat_id is None:
            cat_name = self.tree.item(item, "text").strip()
            messagebox.showerror("错误", f"找不到分类「{cat_name}」的数据库记录", parent=self.window)
            return
        cat_name = self.tree.item(item, "text").strip()
        new_name = simpledialog.askstring("重命名分类", f"请输入「{cat_name}」的新名称：",
                                           parent=self.window, initialvalue=cat_name)
        if new_name and new_name.strip() and new_name.strip() != cat_name:
            db_manager.rename_category(cat_id, new_name.strip())
            self.load_tree()

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("提示", "请先选择要删除的分类", parent=self.window)
            return
        item = selected[0]
        cat_id = self._category_ids.get(item)
        if cat_id is None:
            return
        cat_name = self.tree.item(item, "text").strip()
        if messagebox.askyesno("确认删除", f"确定要删除分类「{cat_name}」及其所有子分类吗？", parent=self.window):
            db_manager.delete_category(cat_id)
            self.load_tree()
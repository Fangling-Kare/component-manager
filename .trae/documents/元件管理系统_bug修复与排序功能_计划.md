# 元件管理系统 Bug 修复与排序功能 - 实施计划

## 摘要

1. 修复分类管理中重新打开窗口后子分类不显示的问题
2. 为型号、封装、规格参数三列增加点击表头排序功能

***

## 当前状态分析

### 项目架构

* Python + tkinter 桌面应用，SQLite 数据库

* `main.py` 入口 → `MainWindow`（主窗口）→ 表格展示元件列表

* `CategoryManager`（分类管理对话框）→ 树形结构管理分类

* `database/db_manager.py` → 数据库操作层

* `ui/theme.py` → 主题配置，使用 `clam` 主题

### Bug 1 根因分析：分类管理子分类消失

问题文件：`ui/category_manager.py`，`load_tree()` 方法（第 86-101 行）

现行代码：

```python
node_id = self.tree.insert("", tk.END, text=root_cat["name"], open=True)
```

`ttk.Treeview` 在 `clam` 主题下，`open=True` 参数在 `insert()` 中可能不可靠。当重新打开分类管理窗口时，虽然 root 节点以 `open=True` 插入，但由于 Treeview 尚未完成布局渲染，子节点未能正确展开显示。这是一个已知的 tkinter 时序问题。

此外，每次通过 `add_root_category`/`add_sub_category`/`rename_selected`/`delete_selected` 操作后调用 `load_tree()` 刷新树时，同样可能出现此问题。

### Bug 2 需求分析：缺少排序功能

问题文件：`ui/main_window.py`

当前 `load_components()` 方法中，数据按 SQL 的 `ORDER BY updated_at DESC` 排序后插入 Treeview。表头没有点击排序能力。用户需要在型号、封装、规格参数三列上点击表头进行正序/倒序切换。

***

## 修改计划

### 文件 1：`ui/category_manager.py` — 修复子分类消失

**修改内容：**

在 `load_tree()` 方法中：

* 将 `insert()` 中的 `open=True` 移除

* 在插入完每个 root 节点及其所有子节点后，**显式调用** `self.tree.item(node_id, open=True)` 来展开节点

* 在方法末尾添加 `self.tree.update_idletasks()` 确保树刷新

**具体改动（第 86-101 行）：**

```python
def load_tree(self):
    for item in self.tree.get_children():
        self.tree.delete(item)
    self._item_children.clear()
    self._category_ids.clear()

    tree_data = db_manager.get_category_tree()
    for root_cat in tree_data:
        node_id = self.tree.insert("", tk.END, text=root_cat["name"])  # 移除 open=True
        self._category_ids[node_id] = root_cat["id"]
        child_ids = []
        for child in root_cat.get("children", []):
            child_id = self.tree.insert(node_id, tk.END, text=f"  {child['name']}")
            self._category_ids[child_id] = child["id"]
            child_ids.append(child_id)
        self._item_children[node_id] = child_ids
        # 显式设置展开状态，确保子分类始终可见
        self.tree.item(node_id, open=True)
```

***

### 文件 2：`ui/main_window.py` — 增加表头排序功能

**修改内容 A：添加排序状态变量（在** **`__init__`** **中）**

在第 20-22 行附近，添加：

```python
self._sort_column = None       # 当前排序的列名
self._sort_ascending = True    # True=升序, False=降序
```

**修改内容 B：修改** **`build_component_list()`** **方法，为表头绑定排序回调**

在第 112-115 行（`self.tree.heading(...)` 处），为 `model`、`package`、`spec_summary` 三列添加 `command` 回调：

```python
self.tree.heading("model", text="型号", command=lambda: self.sort_by_column("model"))
self.tree.heading("package", text="封装", command=lambda: self.sort_by_column("package"))
self.tree.heading("spec_summary", text="规格参数", command=lambda: self.sort_by_column("spec_summary"))
```

**修改内容 C：更新表头文字显示排序指示器的方法**

新增辅助方法 `_update_column_headers()`，根据当前排序状态给表头加 ▲/▼ 指示：

```python
def _update_column_headers(self):
    sort_columns = ("model", "package", "spec_summary")
    base_texts = {"model": "型号", "package": "封装", "spec_summary": "规格参数"}
    for col in sort_columns:
        text = base_texts[col]
        if col == self._sort_column:
            text += " ▲" if self._sort_ascending else " ▼"
        self.tree.heading(col, text=text)
```

**修改内容 D：新增** **`sort_by_column()`** **方法**

```python
def sort_by_column(self, col: str):
    if self._sort_column == col:
        self._sort_ascending = not self._sort_ascending
    else:
        self._sort_column = col
        self._sort_ascending = True
    self._update_column_headers()
    self.load_components()
```

**修改内容 E：修改** **`load_components()`** **方法，在数据入库后排序**

在 `load_components()` 中，在 `components` 列表构建完成后、插入 Treeview 之前，添加客户端排序逻辑：

```python
# 在获得 components 列表后，插入 tree 之前
if self._sort_column:
    reverse = not self._sort_ascending
    # 规格参数在列表中以 spec_summary 字段存储
    components.sort(key=lambda c: (c.get(self._sort_column) or "").lower(), reverse=reverse)
```

这段代码放在第 194 行（筛选逻辑之后）和第 196 行（for 循环插入 tree 之前）之间。

***

### 涉及文件汇总

| 文件                       | 操作 | 说明                                          |
| ------------------------ | -- | ------------------------------------------- |
| `ui/category_manager.py` | 编辑 | 修复 `load_tree()` 中子分类不展开的 bug               |
| `ui/main_window.py`      | 编辑 | 添加排序功能：sort 变量、header command 绑定、排序方法、表头指示器 |

***

## 假设与决策

1. 排序是**客户端排序**（在前端对已加载数据排序），不改动 SQL 查询的 ORDER BY 逻辑
2. 排序不区分大小写（使用 `.lower()` 比较）
3. 排序指示符使用 ▲（升序）和 ▼（降序）Unicode 字符
4. 切换排序列时默认使用升序，再次点击同一列切换升降序
5. Bug 1 的修复方案基于 tkinter `ttk.Treeview` 在 `clam` 主题下 `open=True` 的已知时序问题

***

## 验证步骤

1. **Bug 1 验证**：

   * 打开分类管理 → 确认根分类展开且子分类可见

   * 关闭分类管理 → 重新打开 → 确认子分类仍然可见

   * 添加子分类 → 关闭 → 重新打开 → 确认新增子分类可见且展开

   * 删除子分类 → 关闭 → 重新打开 → 确认已删除的子分类不再出现

   * 添加根分类 → 为其添加子分类 → 关闭 → 重新打开 → 确认子分类可见

2. **Bug 2 验证**：

   * 点击「型号」表头 → 确认按型号升序排列，表头显示"型号 ▲"

   * 再次点击「型号」表头 → 确认按型号降序排列，表头显示"型号 ▼"

   * 点击「封装」表头 → 确认切换排序列为封装（升序），表头指示器更新

   * 点击「规格参数」表头 → 确认按规格参数排序

   * 在有搜索关键词或分类筛选的条件下排序 → 确认排序仅作用于筛选结果


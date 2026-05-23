# 修复计划：分类筛选 StringVar 绑定失效

## 根因

与搜索框问题的**根因完全相同**。

第 63-64 行：

```python
self.category_var = tk.StringVar(value="全部")
self.category_combo = ttk.Combobox(..., textvariable=self.category_var, ..., style="Category.TCombobox")
```

`textvariable=self.category_var` 搭配 `style="Category.TCombobox"` 自定义样式，在 Windows 下 **StringVar 没有正确跟踪 Combobox 的选择项**。

用户在分类下拉框中选择"MOS管"→ `on_category_filter()` 被触发 → `self.category_var.get()` 返回空字符串 → `self.current_category_filter = ""` → 不执行任何过滤 → 用户感觉"分类筛选没反应"。

## 修复方案

彻底绕过 StringVar，改用 Combobox 自身的 `get()` 和 `set()` 方法。

### 改动 A：`on_category_filter()` — 用 `category_combo.get()`

```python
# 改前
selected = self.category_var.get()

# 改后
selected = self.category_combo.get()
```

### 改动 B：`on_reset()` — 用 `category_combo.set("全部")`

```python
# 改前
self.category_var.set("全部")

# 改后
self.category_combo.set("全部")
```

### 改动 C：`load_components()` — 改用 `category_combo.get()/set()`

第 202-206 行，两处改动：

```python
# 改前
current_val = self.category_var.get()
...
    self.category_var.set("全部")

# 改后
current_val = self.category_combo.get()
...
    self.category_combo.set("全部")
```

## 涉及改动

仅一个文件 `ui/main_window.py`，3 处共 5 行代码：

| 位置 | 方法 | 改前 | 改后 |
|------|------|------|------|
| 第 87 行 | `on_category_filter()` | `self.category_var.get()` | `self.category_combo.get()` |
| 第 83 行 | `on_reset()` | `self.category_var.set("全部")` | `self.category_combo.set("全部")` |
| 第 202 行 | `load_components()` | `self.category_var.get()` | `self.category_combo.get()` |
| 第 205 行 | `load_components()` | `self.category_var.set("全部")` | `self.category_combo.set("全部")` |

## 验证方式

修复后用户操作：

1. 运行 `python main.py`
2. 分类下拉选 **"MOS管"** → 列表只显示 AO3400（状态栏：共 1 个元件）
3. 分类下拉选 **"电容"** → 列表只显示电容元件（子分类前缀匹配）
4. 分类下拉选 **"全部"** → 恢复全部 3 个元件
5. 叠加测试：选"MOS管" + 搜索"30V" → 只显示 AO3400
6. 点"重置" → 分类恢复"全部" + 搜索框清空 → 显示全部
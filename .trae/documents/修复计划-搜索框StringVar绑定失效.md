# 修复计划：搜索框 StringVar 绑定失效

## 诊断结果

通过诊断弹窗确认：

| 操作 | 弹窗显示 | 结论 |
|------|---------|------|
| 点"搜索"（不输入） | 搜索关键词: '' | `on_search()` 被触发 ✓ |
| 输入"30V"再点搜索 | 搜索关键词: '' | **`self.search_var.get()` 返回空字符串！** |
| 点"重置" | 有弹窗 | `on_reset()` 被触发 ✓ |

## 根因

第 48-49 行：

```python
self.search_var = tk.StringVar()                         # 创建 StringVar
search_entry = ttk.Entry(..., textvariable=self.search_var, style="Search.TEntry")  # 绑定 Entry
```

`textvariable=self.search_var` 在 Windows 下 + 使用 `style="Search.TEntry"` 自定义样式时，**StringVar 没有正确跟踪 Entry 输入框的文本内容**。用户在界面上能看到打的字，但 `self.search_var.get()` 永远返回空字符串。

这是 ttk 自定义样式与 StringVar 绑定之间的已知兼容性问题。

## 修复方案

**彻底绕过 StringVar 绑定**。条目输入框直接存为 `self.search_entry`，读取和清空都直接操作 Entry 本身，不再依赖 StringVar 的 `textvariable` 机制。

### 改动 A：`build_search_bar()` — `search_entry` → `self.search_entry`

```python
# 改前（第49行）
search_entry = ttk.Entry(..., textvariable=self.search_var, ...)

# 改后
self.search_entry = ttk.Entry(search_frame, width=40, style="Search.TEntry")
```

同时去掉 `textvariable=self.search_var` 参数，不再绑定 StringVar。

### 改动 B：`on_search()` — 从 `self.search_entry` 读取

```python
# 改前
keyword = self.search_var.get().strip()

# 改后
keyword = self.search_entry.get().strip()
```

### 改动 C：`on_reset()` — 直接清空 Entry

```python
# 改前
self.search_var.set("")

# 改后
self.search_entry.delete(0, tk.END)
```

### 改动 D：移除诊断代码

修复确认后，移除 `on_search()` 和 `on_reset()` 中的 `messagebox.showinfo("诊断", ...)` 弹窗，以及 `load_components()` 中的状态栏闪烁和异常弹窗。

## 涉及改动

仅一个文件 `ui/main_window.py`，4 处修改：

| 位置 | 改前 | 改后 |
|------|------|------|
| 第 48-49 行 | `self.search_var = tk.StringVar()` + `search_entry = ttk.Entry(textvariable=self.search_var, ...)` | 去掉 `self.search_var`，改为 `self.search_entry = ttk.Entry(...)` 不带 textvariable |
| 第 76 行 | `keyword = self.search_var.get().strip()` | `keyword = self.search_entry.get().strip()` |
| 第 85 行 | `self.search_var.set("")` | `self.search_entry.delete(0, tk.END)` |
| 诊断代码 | `messagebox.showinfo("诊断", ...)` 和状态栏闪烁 | 全部移除，恢复干净的代码 |

## 验证方式

修复后用户操作：

1. 运行 `python main.py`
2. 输入 `30V` 点搜索 → **列表过滤只显示 AO3400**，状态栏显示 `搜索 "30V" 找到 1 个元件`
3. 点"重置" → **列表恢复全部 3 个元件**，状态栏 `共 3 个元件`
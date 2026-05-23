# 修复：center_window 硬编码覆盖窗口高度

## 根因

`center_window()` 第 29 行用 `h = 520` 硬编码覆盖了第 17 行 `geometry("600x800")` 的设置。

## 修复

将 `center_window()` 改为读取窗口当前尺寸，不再硬编码：

```python
# 改前
def center_window(self):
    self.window.update_idletasks()
    w = 600
    h = 520
    sw = self.window.winfo_screenwidth()
    sh = self.window.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    self.window.geometry(f"{w}x{h}+{x}+{y}")

# 改后
def center_window(self):
    self.window.update_idletasks()
    w = self.window.winfo_width()
    h = self.window.winfo_height()
    sw = self.window.winfo_screenwidth()
    sh = self.window.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    if x >= 0 and y >= 0:
        self.window.geometry(f"+{x}+{y}")
```

这样改的好处：
- 窗口尺寸由 `geometry("600x800")` 处统一控制
- `center_window()` 只负责居中，不擅自改尺寸
- 以后改高度只改第 17 行，一处生效

## 涉及改动

仅 `ui/component_detail.py` 的 `center_window` 方法（约 5 行）
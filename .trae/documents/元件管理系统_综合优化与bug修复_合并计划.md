# 综合优化与 Bug 修复 - 合并实施计划

## 概述

合并以下两项需求为一次实施：
1. 搜索框/分类筛选尺寸缩小 + 统计面板 + 自动备份 + 搜索实时过滤 + 重复型号友好提示
2. 允许重复型号（移除 model 字段 UNIQUE 约束 + 数据库迁移）

---

## 需求 1：搜索框缩小

| 控件 | 文件位置 | 当前 | 改为 |
|------|----------|------|------|
| `search_entry` | [main_window.py#L76](file:///d:/File/Buffer/项目/元件管理系统/ui/main_window.py#L76) | `width=40` | `width=28` |
| `category_combo` | [main_window.py#L92](file:///d:/File/Buffer/项目/元件管理系统/ui/main_window.py#L92) | `width=18` | `width=14` |

---

## 需求 2：允许重复型号

### 2a. 数据库 Schema 变更

[db_manager.py#L24](file:///d:/File/Buffer/项目/元件管理系统/database/db_manager.py#L24)：
```sql
-- 改前
model TEXT NOT NULL UNIQUE,
-- 改后
model TEXT NOT NULL,
```

### 2b. 已有数据库迁移

新增 `_migrate_remove_model_unique()` 函数，在 `init_db()` 末尾调用：
- 读取 `sqlite_master` 中 `components` 表的建表 SQL
- 若包含 `UNIQUE` 关键词 → 创建新表（无 UNIQUE）→ 复制数据 → 替换旧表 → 重建索引
- 数据无损

### 2c. 表单错误提示简化

[component_form.py#L291-L296](file:///d:/File/Buffer/项目/元件管理系统/ui/component_form.py#L291-L296)：移除 UNIQUE 专属提示，改为通用错误。

---

## 需求 3：统计面板

在状态栏上方新增统计区域，`build_ui()` 中调用 `build_stats_panel()`：

```python
def build_stats_panel(self):
    self.stats_frame = tk.Frame(self.root, bg=COLOR_BG, height=36)
    self.stats_frame.pack(fill=tk.X, padx=16, pady=(0, 2))
    self.stats_frame.pack_propagate(False)
    self.stats_label = tk.Label(self.stats_frame, text="", bg=COLOR_BG, fg=COLOR_TEXT_SECONDARY,
                                 font=("Microsoft YaHei UI", 9))
    self.stats_label.pack(side=tk.LEFT)
```

`load_components()` 末尾调用 `_update_stats()`：
```python
def _update_stats(self, components):
    total = len(components)
    low = sum(1 for c in components if c["quantity"] <= LOW_STOCK_THRESHOLD)
    # 按大分类统计
    cat_count = {}
    for c in components:
        root = c["category"].split("/", 1)[0]
        cat_count[root] = cat_count.get(root, 0) + 1
    cat_text = " | ".join(f"{k}:{v}" for k, v in sorted(cat_count.items()))
    self.stats_label.config(text=f"共 {total} 个元件  |  低库存: {low}  |  {cat_text}")
```

---

## 需求 4：自动备份

`_on_close()` 中增加 `shutil.copy2` 备份：

```python
def _on_close(self):
    self._save_column_widths()
    self._backup_database()
    self.root.destroy()

def _backup_database(self):
    db_path = db_manager.DB_PATH
    backup_path = db_path + ".backup"
    try:
        shutil.copy2(db_path, backup_path)
    except Exception:
        pass
```

---

## 需求 5：搜索实时过滤 (debounce)

绑定 `<KeyRelease>` 事件，300ms 后自动触发搜索：

```python
# __init__ 中
self._search_debounce_id = None

# build_search_bar 中
self.search_entry.bind("<KeyRelease>", self._on_search_keyrelease)

def _on_search_keyrelease(self, event):
    if self._search_debounce_id:
        self.root.after_cancel(self._search_debounce_id)
    self._search_debounce_id = self.root.after(300, self._do_debounced_search)

def _do_debounced_search(self):
    self._search_debounce_id = None
    self.on_search()
```

---

## 需求 6：重复型号友好提示

移除 UNIQUE 约束后，`component_form.py` 中 UNIQUE 专属错误处理已无意义。改为通用错误提示即可，已在 2c 中涵盖。

---

## 涉及文件汇总

| 文件 | 操作 | 需求 |
|------|------|------|
| `ui/main_window.py` | 编辑 | #1 搜索框缩小、#3 统计面板、#4 自动备份、#5 搜索实时过滤 |
| `database/db_manager.py` | 编辑 | #2a Schema 变更、#2b 迁移函数 |
| `ui/component_form.py` | 编辑 | #2c 错误提示简化 |

---

## 实施顺序

1. #2（数据库变更 + 迁移）— 基础变更，先做
2. #1 + #3 + #4 + #5 + #6（main_window 多项修改 + component_form 简化）— 一次性完成

---

## 验证

- **搜索框**：启动程序，搜索框和分类下拉变短
- **重复型号**：添加已存在型号的元件，保存成功，列表出现两个同名行
- **已有数据完整**：迁移后原有数据无丢失
- **统计面板**：状态栏上方实时显示总数、低库存、分类分布
- **自动备份**：关闭程序后生成 `components.db.backup`
- **实时搜索**：输入文字不按 Enter，列表自动过滤
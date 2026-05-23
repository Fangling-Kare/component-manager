# 修复 PyInstaller 打包后 schema.sql 找不到

## 根因

PyInstaller 打包时只自动包含 `.py` 文件，`schema.sql` 是 `.sql` 文件，没有被包含进 exe。

运行时 exe 解压到临时目录 `_MEI160842`，但没有 `database/schema.sql`，所以报错：

```
FileNotFoundError: ...\_MEI160842\database\schema.sql
```

## 修复方案（二选一）

### 方案 A：修改 .spec 文件（推荐，无需重装）

在 `电子元件管理.spec` 中第8行 `datas=[]` 改为：

```python
datas=[('database/schema.sql', 'database')],
```

然后重新执行：

```bash
cd d:\File\Buffer\yjgl
pyinstaller 电子元件管理.spec
```

### 方案 B：将 SQL 内联到 Python 代码

把 `schema.sql` 内容嵌入 `db_manager.py`，彻底不要外部文件。但改动较大。

**选择方案 A**，只改 1 行，最快。

## 验证

1. 重新打包后，双击 `dist\电子元件管理.exe`
2. 应用正常启动，不报错
# 封装为 EXE - 实施计划

## 当前状态

- `main.py` 已处理 `sys.frozen` 模式（`DB_PATH` 根据是否 EXE 自动切换路径）
- `requirements.txt` 仅含 `pyinstaller>=6.0.0`
- `电子元件管理.spec` 存在但缺少关键配置

## 需要修改的内容

### 1. `电子元件管理.spec` 优化

**问题**：
- `hiddenimports` 为空，PyInstaller 可能漏掉 tkinter 子模块（`tkinter.ttk`、`tkinter.messagebox`、`tkinter.filedialog`）和 `sqlite3`
- 默认生成的是 `onedir`（目录模式），改成 `onefile`（单文件）更便于分发
- 缺少图标

**修改**：

```python
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'tkinter.filedialog',
        'tkinter.simpledialog',
        'sqlite3',
        'csv',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='电子元件管理系统',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

对比变更：
| 项目 | 当前 | 改为 |
|------|------|------|
| hiddenimports | `[]` | 包含 tkinter 子模块 + sqlite3 + csv |
| name | `电子元件管理` | `电子元件管理系统` |

### 2. 执行打包

```bash
pyinstaller --clean 电子元件管理.spec
```

输出文件位于 `dist/电子元件管理系统.exe`。

---

## 涉及文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `电子元件管理.spec` | 编辑 | 补充 hiddenimports，优化应用名称 |

---

## 验证

1. 执行 `pyinstaller --clean 电子元件管理.spec` 成功无报错
2. 运行 `dist/电子元件管理系统.exe`，窗口正常启动
3. 新增/编辑/删除/搜索/导入/导出功能正常
4. 关闭 EXE 后，`components.db` 在同一目录正常生成
5. 再次启动 EXE，数据持久化正常
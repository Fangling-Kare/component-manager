# EXE 打包 + 项目清理 - 计划

## 1. EXE 打包

使用已有的 `电子元件管理.spec` 文件运行 PyInstaller：

```bash
pyinstaller 电子元件管理.spec --noconfirm
```

输出：`dist/电子元件管理系统.exe`

## 2. 项目优化（代码清理）

当前有 5 个调试/测试脚本残留，交付物不需要：

| 文件 | 说明 |
|------|------|
| `test_fixes.py` | 修复测试 |
| `test_search.py` | 搜索测试 |
| `test_search_comprehensive.py` | 搜索综合测试 |
| `test_diagnose.py` | 诊断测试 |
| `test_diagnose_category.py` | 分类诊断测试 |

这些文件在 EXE 打包时不会被包含，但保持项目整洁应删除。

## 执行步骤

1. 删除 5 个 test_*.py 文件
2. 运行 `pyinstaller 电子元件管理.spec --noconfirm`
3. 验证 EXE 生成成功

## 涉及文件

| 文件 | 操作 |
|------|------|
| `test_*.py` ×5 | 删除 |
| `dist/电子元件管理系统.exe` | 重新生成 |
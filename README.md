# 电子元件管理系统

一款基于 Python + Tkinter 的本地桌面端电子元件库存管理工具，适合电子工程师和爱好者用于管理和追踪个人电子元件的库存信息。

## 功能特性

### 元件管理
- **增删改查**：支持新增、编辑、删除、查看元件详细信息
- **多条件搜索**：按型号、封装、分类、规格参数名称/值进行模糊搜索，支持输入防抖（300ms 延迟自动搜索）
- **分类筛选**：下拉框按分类过滤元件，支持二级分类（大分类/子分类）
- **列排序**：点击表头按型号、封装等列排序，型号列支持智能数值解析（如 `10kΩ` → `10000`）
- **批量操作**：支持多选（Ctrl/Shift + 点击），批量删除、批量导出

### 库存管理
- 主界面底部及详情页均支持 `+/-` 按钮快速调节库存
- 低库存预警：库存 ≤ 5 的元件以**红色字体**标记
- 统计面板实时显示总数量及低库存数量

### 规格参数
- 每个元件可附加任意键值对形式的规格参数（如精度、耐压、功率、温度范围等）
- 参数数量不限，用户自由添加
- 规格参数参与搜索

### Datasheet 管理
- **在线链接**：支持 Datasheet 在线 URL，点击在浏览器中打开
- **本地文件**：支持关联本地 PDF 文件，点击调用系统默认程序打开

### 数据导入导出
- **导出 CSV**：导出全部或选中元件为 CSV 文件（UTF-8 BOM 编码，Excel 友好）
- **导出数据库**：导出原始 SQLite 数据库文件用于备份或迁移
- **导入 CSV**：从 CSV 文件批量导入元件数据
- **导入数据库**：从外部 `.db` 数据库文件导入

### 分类管理
- 树形二级分类体系（大分类 + 子分类）
- 支持添加、删除、重命名分类
- 双击展开/收起子分类
- 删除分类时支持级联删除或重新归类子分类

### 其他特性
- **键盘快捷键**：`Ctrl+N` 新增、`Ctrl+F` 聚焦搜索框、`Delete` 删除
- **右键菜单**：复制型号、导出选中元件
- **自动备份**：关闭程序时自动生成数据库备份文件
- **列宽记忆**：列宽保存到配置文件，重启后自动恢复
- **窗口居中**：所有弹窗自动居中于父窗口

## 技术栈

| 层级 | 技术 |
|------|------|
| 语言 | Python 3.x |
| GUI 框架 | Tkinter + ttk |
| 数据库 | SQLite 3 |
| 打包工具 | PyInstaller |

> 运行时无需安装第三方依赖，仅需 Python 标准库。`requirements.txt` 仅含 PyInstaller 打包依赖。

## 项目结构

```
元件管理系统/
├── main.py                  # 入口：初始化数据库、主题、启动主窗口
├── requirements.txt         # 打包依赖
├── config.json              # 用户配置（列宽等）
├── database/
│   ├── __init__.py
│   ├── schema.sql           # 建表脚本（含初始分类数据）
│   └── db_manager.py        # 数据库全部操作
├── models/
│   ├── __init__.py
│   └── component.py         # Component 数据类
├── ui/
│   ├── __init__.py
│   ├── theme.py             # 主题色彩 + 样式配置
│   ├── main_window.py       # 主窗口
│   ├── component_form.py    # 新增/编辑元件表单
│   ├── component_detail.py  # 元件详情窗口
│   └── category_manager.py  # 分类管理窗口
└── utils/
    ├── __init__.py
    ├── exporter.py          # 导出为 CSV / 数据库
    ├── importer.py          # 从 CSV 文件导入
    ├── validators.py        # 表单字段校验
    └── link_opener.py       # 打开浏览器链接 / 本地文件
```

## 数据库设计

### components（元件主表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| model | TEXT | 型号/料号 |
| package | TEXT | 封装形式 |
| category | TEXT | 分类（如"电容/贴片电容"） |
| quantity | INTEGER | 库存数量 |
| datasheet_path | TEXT | 本地 Datasheet 路径 |
| datasheet_link | TEXT | 在线 Datasheet URL |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 最后修改时间 |

### specifications（规格参数表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| component_id | INTEGER | 所属元件 ID，级联删除 |
| param_name | TEXT | 参数名（如"精度"） |
| param_value | TEXT | 参数值（如"±5%"） |

### categories（分类表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| name | TEXT | 分类名称 |
| parent_id | INTEGER | 父分类 ID（NULL = 根分类） |

### 默认分类

初始化时自动创建 10 个根分类：电容、电阻、电感、二极管、三极管、DCDC芯片、MOS管、MCU、传感器、连接器。

## 运行方式

### 直接运行

```bash
# 克隆仓库
git clone https://github.com/Fangling-Kare/component-manager.git
cd component-manager

# 运行（需要 Python 3）
python main.py
```

首次运行会自动创建 `components.db` 数据库文件并初始化表结构和默认分类。

### 打包为 EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed main.py --name "电子元件管理系统"
```

打包后的 EXE 文件位于 `dist/` 目录。

## 截图

> （请在此处添加应用截图）

## 许可

MIT License
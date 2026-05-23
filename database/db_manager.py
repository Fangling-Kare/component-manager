import sqlite3
import os
import sys
from typing import Optional


if getattr(sys, 'frozen', False):
    DB_DIR = os.path.dirname(sys.executable)
else:
    DB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(DB_DIR, "components.db")


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA_SQL = """\
CREATE TABLE IF NOT EXISTS components (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT NOT NULL,
    package TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0,
    datasheet_path TEXT,
    datasheet_link TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS specifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    component_id INTEGER NOT NULL,
    param_name TEXT NOT NULL,
    param_value TEXT NOT NULL,
    FOREIGN KEY (component_id) REFERENCES components(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    parent_id INTEGER,
    FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_components_category ON components(category);
CREATE INDEX IF NOT EXISTS idx_components_model ON components(model);
CREATE INDEX IF NOT EXISTS idx_specifications_component_id ON specifications(component_id);
CREATE INDEX IF NOT EXISTS idx_specifications_param_name ON specifications(param_name);
CREATE INDEX IF NOT EXISTS idx_specifications_param_value ON specifications(param_value);
CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id);

INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (1, '电容', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (2, '电阻', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (3, '电感', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (4, '二极管', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (5, '三极管', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (6, 'DCDC芯片', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (7, 'MOS管', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (8, 'MCU', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (9, '传感器', NULL);
INSERT OR IGNORE INTO categories (id, name, parent_id) VALUES (10, '连接器', NULL);
"""


def init_db():
    conn = _get_connection()
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    conn.close()
    _migrate_remove_model_unique()


def _migrate_remove_model_unique():
    """移除 model 字段的 UNIQUE 约束（允许重复型号）"""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='components'"
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return
        if 'UNIQUE' in (row[0] or ''):
            cursor.executescript("""
                CREATE TABLE components_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model TEXT NOT NULL,
                    package TEXT NOT NULL,
                    category TEXT NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 0,
                    datasheet_path TEXT,
                    datasheet_link TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                INSERT INTO components_new SELECT * FROM components;
                DROP TABLE components;
                ALTER TABLE components_new RENAME TO components;
                CREATE INDEX IF NOT EXISTS idx_components_category ON components(category);
                CREATE INDEX IF NOT EXISTS idx_components_model ON components(model);
            """)
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_component(component_data: dict, specs_list: list) -> int:
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO components (model, package, category, quantity, datasheet_path, datasheet_link)
               VALUES (:model, :package, :category, :quantity, :datasheet_path, :datasheet_link)""",
            component_data,
        )
        component_id = cursor.lastrowid
        for param_name, param_value in specs_list:
            cursor.execute(
                "INSERT INTO specifications (component_id, param_name, param_value) VALUES (?, ?, ?)",
                (component_id, param_name, param_value),
            )
        conn.commit()
        return component_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_component(component_id: int, component_data: dict, specs_list: list):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE components
               SET model = :model, package = :package, category = :category,
                   quantity = :quantity, datasheet_path = :datasheet_path,
                   datasheet_link = :datasheet_link, updated_at = CURRENT_TIMESTAMP
               WHERE id = :id""",
            {**component_data, "id": component_id},
        )
        cursor.execute("DELETE FROM specifications WHERE component_id = ?", (component_id,))
        for param_name, param_value in specs_list:
            cursor.execute(
                "INSERT INTO specifications (component_id, param_name, param_value) VALUES (?, ?, ?)",
                (component_id, param_name, param_value),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_component(component_id: int):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM components WHERE id = ?", (component_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_component_by_id(component_id: int) -> Optional[dict]:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM components WHERE id = ?", (component_id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return None
    component = dict(row)
    cursor.execute(
        "SELECT param_name, param_value FROM specifications WHERE component_id = ?", (component_id,)
    )
    component["specifications"] = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return component


def get_all_components() -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, model, package, category, quantity, datasheet_path, datasheet_link, created_at, updated_at FROM components ORDER BY updated_at DESC"
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def search_components(keyword: str) -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    like_pattern = f"%{keyword}%"
    cursor.execute(
        """SELECT DISTINCT c.id, c.model, c.package, c.category, c.quantity,
                  c.datasheet_path, c.datasheet_link, c.created_at, c.updated_at
           FROM components c
           LEFT JOIN specifications s ON s.component_id = c.id
           WHERE c.model LIKE ? OR c.package LIKE ? OR c.category LIKE ?
              OR s.param_name LIKE ? OR s.param_value LIKE ?
           ORDER BY c.updated_at DESC""",
        (like_pattern, like_pattern, like_pattern, like_pattern, like_pattern),
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def get_components_with_specs(search_keyword: str = None) -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    if search_keyword:
        like_pattern = f"%{search_keyword}%"
        cursor.execute(
            """SELECT c.id, c.model, c.package, c.category, c.quantity,
                      c.datasheet_path, c.datasheet_link, c.created_at, c.updated_at,
                      GROUP_CONCAT(s.param_name || '=' || s.param_value, ', ') as spec_summary
               FROM components c
               LEFT JOIN specifications s ON s.component_id = c.id
               WHERE c.model LIKE ? OR c.package LIKE ? OR c.category LIKE ?
                  OR s.param_name LIKE ? OR s.param_value LIKE ?
               GROUP BY c.id
               ORDER BY c.updated_at DESC""",
            (like_pattern, like_pattern, like_pattern, like_pattern, like_pattern),
        )
    else:
        cursor.execute(
            """SELECT c.id, c.model, c.package, c.category, c.quantity,
                      c.datasheet_path, c.datasheet_link, c.created_at, c.updated_at,
                      GROUP_CONCAT(s.param_name || '=' || s.param_value, ', ') as spec_summary
               FROM components c
               LEFT JOIN specifications s ON s.component_id = c.id
               GROUP BY c.id
               ORDER BY c.updated_at DESC"""
        )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def get_all_categories() -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM components ORDER BY category")
    rows = [r["category"] for r in cursor.fetchall()]
    conn.close()
    return rows


def update_quantity(component_id: int, new_quantity: int):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE components SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_quantity, component_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_root_categories() -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM categories WHERE parent_id IS NULL ORDER BY id")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def get_subcategories(parent_id: int) -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM categories WHERE parent_id = ? ORDER BY id", (parent_id,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def add_category(name: str, parent_id: Optional[int] = None) -> int:
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO categories (name, parent_id) VALUES (?, ?)",
            (name, parent_id),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_category(category_id: int):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def rename_category(category_id: int, new_name: str):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE categories SET name = ? WHERE id = ?",
            (new_name, category_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_category_tree() -> list:
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, parent_id FROM categories ORDER BY parent_id IS NOT NULL, parent_id, id")
    all_rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    roots = [r for r in all_rows if r["parent_id"] is None]
    for root in roots:
        root["children"] = [r for r in all_rows if r["parent_id"] == root["id"]]
    return roots


def import_from_db(source_db_path: str):
    """从外部 SQLite 数据库导入元件数据（含规格参数）"""
    source_conn = sqlite3.connect(source_db_path)
    source_conn.row_factory = sqlite3.Row
    source_cursor = source_conn.cursor()

    source_cursor.execute("SELECT * FROM components")
    components = [dict(r) for r in source_cursor.fetchall()]

    target_conn = _get_connection()
    target_cursor = target_conn.cursor()
    imported = 0
    errors = 0
    for comp in components:
        try:
            target_cursor.execute(
                """INSERT INTO components (model, package, category, quantity, datasheet_path, datasheet_link)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (comp["model"], comp["package"], comp["category"], comp["quantity"],
                 comp.get("datasheet_path"), comp.get("datasheet_link")),
            )
            new_id = target_cursor.lastrowid
            source_cursor.execute(
                "SELECT param_name, param_value FROM specifications WHERE component_id = ?",
                (comp["id"],),
            )
            for row in source_cursor.fetchall():
                target_cursor.execute(
                    "INSERT INTO specifications (component_id, param_name, param_value) VALUES (?, ?, ?)",
                    (new_id, row["param_name"], row["param_value"]),
                )
            imported += 1
        except Exception:
            errors += 1
    target_conn.commit()
    source_conn.close()
    target_conn.close()
    return imported, errors
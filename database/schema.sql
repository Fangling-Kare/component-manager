CREATE TABLE IF NOT EXISTS components (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT NOT NULL UNIQUE,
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

-- 初始分类数据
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
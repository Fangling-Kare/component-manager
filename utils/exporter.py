import csv
import os
import shutil
from tkinter import messagebox
from database import db_manager


def export_to_csv(file_path: str):
    components = db_manager.get_components_with_specs()
    if not components:
        messagebox.showinfo("提示", "数据库为空，无数据可导出")
        return False

    with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "型号", "封装", "分类", "数量",
            "规格参数", "Datasheet链接", "Datasheet路径",
            "添加时间", "修改时间",
        ])
        for comp in components:
            writer.writerow([
                comp.get("model", ""),
                comp.get("package", ""),
                comp.get("category", ""),
                comp.get("quantity", 0),
                comp.get("spec_summary", ""),
                comp.get("datasheet_link", ""),
                comp.get("datasheet_path", ""),
                comp.get("created_at", ""),
                comp.get("updated_at", ""),
            ])
    return True


def export_raw_db(file_path: str):
    db_path = db_manager.DB_PATH
    if not os.path.exists(db_path):
        messagebox.showerror("错误", "数据库文件不存在")
        return False
    shutil.copy2(db_path, file_path)
    return True


def export_selected_to_csv(file_path: str, component_ids: list):
    components = []
    for cid in component_ids:
        comp = db_manager.get_component_by_id(cid)
        if comp:
            specs = comp.get("specifications", [])
            spec_summary = ", ".join(
                f"{s['param_name']}={s['param_value']}" for s in specs
            )
            comp["spec_summary"] = spec_summary
            components.append(comp)
    if not components:
        return False

    with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "型号", "封装", "分类", "数量",
            "规格参数", "Datasheet链接", "Datasheet路径",
            "添加时间", "修改时间",
        ])
        for comp in components:
            writer.writerow([
                comp.get("model", ""),
                comp.get("package", ""),
                comp.get("category", ""),
                comp.get("quantity", 0),
                comp.get("spec_summary", ""),
                comp.get("datasheet_link", ""),
                comp.get("datasheet_path", ""),
                comp.get("created_at", ""),
                comp.get("updated_at", ""),
            ])
    return True
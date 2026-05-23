import csv
from database import db_manager


def import_from_csv(file_path: str) -> tuple:
    imported = 0
    skipped = 0

    with open(file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            model = (row.get("型号") or "").strip()
            package = (row.get("封装") or "").strip()
            category = (row.get("分类") or "").strip()
            quantity_str = (row.get("数量") or "0").strip()
            spec_str = (row.get("规格参数") or "").strip()
            datasheet_link = (row.get("Datasheet链接") or "").strip() or None
            datasheet_path = (row.get("Datasheet路径") or "").strip() or None

            if not model:
                skipped += 1
                continue

            try:
                quantity = int(quantity_str) if quantity_str else 0
            except ValueError:
                quantity = 0

            # 解析规格参数: "精度=5%, 标识=512, 型号=0805W8J0512T5E"
            specs_list = []
            if spec_str:
                for part in spec_str.split(","):
                    part = part.strip()
                    if "=" in part:
                        key, val = part.split("=", 1)
                        specs_list.append((key.strip(), val.strip()))

            component_data = {
                "model": model,
                "package": package,
                "category": category,
                "quantity": quantity,
                "datasheet_path": datasheet_path,
                "datasheet_link": datasheet_link,
            }

            try:
                db_manager.add_component(component_data, specs_list)
                imported += 1
            except Exception:
                skipped += 1

    return imported, skipped
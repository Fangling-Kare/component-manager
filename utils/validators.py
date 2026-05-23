from typing import Tuple


def validate_required_fields(data: dict) -> Tuple[bool, dict]:
    errors = {}
    required = ["model", "package", "category"]
    for field in required:
        value = data.get(field, "")
        if not value or not str(value).strip():
            errors[field] = f"{field} 为必填项"
    return (len(errors) == 0, errors)


def validate_quantity(value) -> Tuple[bool, str]:
    try:
        qty = int(value)
        if qty < 0:
            return (False, "库存数量不能为负数")
        return (True, "")
    except (ValueError, TypeError):
        return (False, "库存数量必须为整数")
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Component:
    model: str
    package: str
    category: str
    quantity: int = 0
    datasheet_path: Optional[str] = None
    datasheet_link: Optional[str] = None
    id: Optional[int] = None
    specifications: list = field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any


@dataclass
class BemDireito:
    grupo: str
    codigo: str
    categoria_grupo: str
    categoria_codigo: str
    descricao: str
    valor_anterior: Decimal
    valor_atual: Decimal
    pagina: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DividaOnus:
    codigo: str
    categoria: str
    descricao: str
    valor_anterior: Decimal
    valor_atual: Decimal
    valor_pago: Decimal
    pagina: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

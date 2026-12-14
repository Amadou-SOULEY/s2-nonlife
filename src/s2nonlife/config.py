"""Chargement et validation de la configuration YAML (Pydantic).

Aucun paramètre réglementaire n'est écrit en dur dans le code : tout passe par
``config/``. Le hash de la configuration fusionnée est attaché à chaque sortie.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Entity(_Strict):
    name: str
    lei: str = ""
    currency: str = "EUR"
    tax_rate: float = 0.25
    calibration_source: str = ""


class LineOfBusiness(_Strict):
    code: int
    name: str
    label: str
    module: Literal["nonlife", "health_nslt"]


class Paths(_Strict):
    raw: Path
    interim: Path
    processed: Path
    outputs: Path
    logs: Path


class LoggingConfig(_Strict):
    level: str = "INFO"
    json_format: bool = Field(default=False, alias="json")


class ReservingConfig(_Strict):
    tail_factor: float = 1.0
    mack_extrapolate_last_sigma: bool = True


class TriangleSource(_Strict):
    name: str
    file: Path
    kind: Literal["paid", "incurred"]
    cumulative: bool = True


class RfrCurve(_Strict):
    source: str
    reference_date: date
    file: Path
    with_volatility_adjustment: bool = True


class RiskMarginParams(_Strict):
    cost_of_capital: float
    lambda_decay: float | None = None
    lambda_floor: float | None = None


class PremiumReserveSigma(_Strict):
    premium: float
    reserve: float
    segment: int | None = None


class NonLifeModuleCorrelation(_Strict):
    premium_reserve_lapse: float = 0.0
    premium_reserve_cat: float = 0.25
    lapse_cat: float = 0.0


class BscrCorrelation(_Strict):
    modules: list[str]
    matrix: list[list[float]]


class OperationalParams(_Strict):
    cap_bscr: float = 0.30
    premium_factor_nonlife: float = 0.03
    provision_factor_nonlife: float = 0.03
    provision_factor_life: float = 0.0045


class TieringParams(_Strict):
    tier2_plus_tier3_max: float = 0.50
    tier3_max: float = 0.15


class Regulation(_Strict):
    name: str
    risk_margin: RiskMarginParams
    nonlife_premium_reserve: dict[str, PremiumReserveSigma]
    health_nslt_premium_reserve: dict[str, PremiumReserveSigma]
    nonlife_segment_correlation: list[list[float]] | None = None
    health_nslt_segment_correlation: list[list[float]] | None = None
    premium_reserve_correlation: float = 0.5
    scr_multiplier: float = 3.0
    nonlife_module_correlation: NonLifeModuleCorrelation = NonLifeModuleCorrelation()
    bscr_correlation: BscrCorrelation | None = None
    operational: OperationalParams = OperationalParams()
    tiering: TieringParams = TieringParams()


class PublicData(_Strict):
    entity: str
    directory: Path
    source: str
    url: str = ""
    rfr_file: str = "rfr_illustrative.csv"


class ClosingAssumptions(_Strict):
    ulae_rate: float = 0.03
    tail_from_published_be: bool = True
    cat_lapse_hypothesis: float = 0.0


class Closing(_Strict):
    closing_date: date
    rfr_curve: RfrCurve
    triangles: list[TriangleSource]
    public_data: PublicData | None = None
    assumptions: ClosingAssumptions = ClosingAssumptions()


class Settings(_Strict):
    entity: Entity
    lines_of_business: list[LineOfBusiness]
    paths: Paths
    logging: LoggingConfig
    reserving: ReservingConfig
    regulation: Regulation
    closing: Closing
    config_hash: str


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} doit contenir un dictionnaire YAML")
    return data


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def load_regulation(path: Path) -> dict[str, Any]:
    """Charge un fichier réglementaire, en résolvant la clé ``inherits``."""
    data = _read_yaml(path)
    parent = data.pop("inherits", None)
    for meta in ("applies_until", "applies_from"):
        data.pop(meta, None)
    if parent:
        data = _deep_merge(load_regulation(path.parent / parent), data)
    return data


def load_settings(closing: str, config_dir: Path | str = "config") -> Settings:
    """Fusionne ``base.yaml``, le fichier réglementaire et l'arrêté ``closings/<closing>.yaml``."""
    config_dir = Path(config_dir)
    base = _read_yaml(config_dir / "base.yaml")
    closing_raw = _read_yaml(config_dir / "closings" / f"{closing}.yaml")
    regulation_file = closing_raw.pop("regulation", base.pop("regulation"))
    base.pop("regulation", None)
    regulation = load_regulation(config_dir / regulation_file)
    merged = {**base, "regulation": regulation, "closing": closing_raw}
    digest = hashlib.sha256(json.dumps(merged, sort_keys=True, default=str).encode()).hexdigest()
    return Settings.model_validate({**merged, "config_hash": digest[:12]})

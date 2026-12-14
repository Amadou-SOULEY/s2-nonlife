"""Éligibilité des fonds propres à la couverture du SCR (article 82 du règlement 2015/35)."""

from __future__ import annotations

from dataclasses import dataclass

from s2nonlife.config import TieringParams


@dataclass(frozen=True)
class EligibleOwnFunds:
    tier1: float
    tier2: float
    tier3: float
    scr: float

    @property
    def total(self) -> float:
        return self.tier1 + self.tier2 + self.tier3

    @property
    def ratio(self) -> float:
        return self.total / self.scr


def eligible_own_funds(
    tier1: float, tier2: float, tier3: float, scr: float, params: TieringParams
) -> EligibleOwnFunds:
    """Niveau 2 plafonné à 50 % du SCR, niveau 3 à 15 % et niveaux 2 + 3 à 50 %."""
    t2 = min(tier2, params.tier2_plus_tier3_max * scr)
    t3 = max(0.0, min(tier3, params.tier3_max * scr, params.tier2_plus_tier3_max * scr - t2))
    return EligibleOwnFunds(tier1=tier1, tier2=t2, tier3=t3, scr=scr)

"""Facteur de queue calibré sur une provision publiée."""

from __future__ import annotations


def tail_from_published_be(cumulative_paid_oldest: float, be_oldest: float) -> float:
    """Queue = 1 + BE publié de la plus ancienne survenance / cumul payé de cette survenance.

    Ce que l'entité provisionne encore sur sa plus vieille année du triangle mesure le
    développement restant au-delà du dernier développement observé. Approximation : le BE
    publié est actualisé et inclut les frais, il sert ici de charge restante non actualisée.
    """
    if cumulative_paid_oldest <= 0:
        raise ValueError("le cumul payé de la plus ancienne survenance doit être positif")
    if be_oldest < 0:
        raise ValueError("le BE publié de la plus ancienne survenance doit être positif ou nul")
    return 1.0 + be_oldest / cumulative_paid_oldest

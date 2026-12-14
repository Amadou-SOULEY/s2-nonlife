"""Base de provisionnement de la CAS (Schedule P NAIC, survenances 1998-2007).

Page source : https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p
Publication : citer la CAS comme source des données.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests
from loguru import logger

from s2nonlife.reserving.triangle import Triangle

# URL des fichiers CSV à confirmer sur la page source (phase 1).
CAS_BASE_URL = "https://www.casact.org/sites/default/files/2021-04/{line}_pos.csv"
CAS_LINES = {
    "ppauto": "B",  # auto particuliers RC
    "comauto": "C",  # auto commerciale RC
    "wkcomp": "D",  # accidents du travail
    "medmal": "F2",  # RC médicale
    "othliab": "h1",  # RC générale
    "prodliab": "R1",  # RC produits
}


def download(line: str, dest_dir: Path) -> Path:
    if line not in CAS_LINES:
        raise KeyError(f"ligne inconnue {line!r}, choix : {sorted(CAS_LINES)}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"cas_{line}.csv"
    if dest.exists():
        logger.info("CAS {} déjà présent : {}", line, dest)
        return dest
    url = CAS_BASE_URL.format(line=line)
    logger.info("Téléchargement {}", url)
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return dest


def company_triangle(csv: Path, line: str, grcode: int, measure: str = "CumPaidLoss") -> Triangle:
    """Triangle supérieur (connu au 31/12/2007) d'une compagnie."""
    suffix = CAS_LINES[line]
    df = pd.read_csv(csv)
    df = df[df["GRCODE"] == grcode]
    if df.empty:
        raise ValueError(f"GRCODE {grcode} absent de {csv}")
    long = df.rename(
        columns={"AccidentYear": "origin", "DevelopmentLag": "dev", f"{measure}_{suffix}": "value"}
    )[["origin", "dev", "value"]]
    return Triangle.from_long(long)

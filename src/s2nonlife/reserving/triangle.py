"""Triangle de développement cumulé (origines x développements)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pandas as pd

FloatArray = npt.NDArray[np.float64]


@dataclass(frozen=True)
class Triangle:
    """Triangle cumulé carré ; la partie inférieure (futur) vaut NaN."""

    values: FloatArray
    origins: tuple[int, ...]

    def __post_init__(self) -> None:
        n_orig, n_dev = self.values.shape
        if n_orig != n_dev:
            raise ValueError(f"triangle non carré : {n_orig} origines, {n_dev} développements")
        if len(self.origins) != n_orig:
            raise ValueError("le nombre d'origines ne correspond pas aux lignes")
        upper = ~self.future_mask
        if np.isnan(self.values[upper]).any():
            raise ValueError("valeurs manquantes dans la partie connue du triangle")

    @property
    def size(self) -> int:
        return int(self.values.shape[0])

    @property
    def future_mask(self) -> npt.NDArray[np.bool_]:
        """True pour les cellules futures (i + j >= n)."""
        n = self.size
        i, j = np.indices((n, n))
        return np.asarray(i + j >= n)

    @property
    def latest(self) -> FloatArray:
        """Dernière diagonale connue, par origine."""
        n = self.size
        return np.array([self.values[i, n - 1 - i] for i in range(n)], dtype=np.float64)

    def incremental(self) -> FloatArray:
        inc = np.diff(self.values, axis=1, prepend=0.0)
        inc[self.future_mask] = np.nan
        return inc

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            self.values,
            index=pd.Index(self.origins, name="origin"),
            columns=pd.Index(range(1, self.size + 1), name="dev"),
        )

    @classmethod
    def from_long(
        cls,
        df: pd.DataFrame,
        origin: str = "origin",
        dev: str = "dev",
        value: str = "value",
        cumulative: bool = True,
    ) -> Triangle:
        """Construit un triangle depuis un format long (une ligne par origine x développement)."""
        wide = df.pivot_table(index=origin, columns=dev, values=value, aggfunc="sum").sort_index()
        wide = wide.reindex(columns=sorted(wide.columns))
        arr = wide.to_numpy(dtype=np.float64, copy=True)
        n = arr.shape[0]
        arr = np.array(arr[:, :n], dtype=np.float64)
        if not cumulative:
            arr = np.nancumsum(arr, axis=1)
        i, j = np.indices(arr.shape)
        arr[i + j >= n] = np.nan
        return cls(values=arr, origins=tuple(int(o) for o in wide.index))

    @classmethod
    def from_csv(cls, path: Path | str, **kwargs: object) -> Triangle:
        return cls.from_long(pd.read_csv(path), **kwargs)  # type: ignore[arg-type]

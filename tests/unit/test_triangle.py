import numpy as np
import pandas as pd
import pytest

from s2nonlife.reserving import Triangle


def test_shape_and_latest(raa: Triangle) -> None:
    assert raa.size == 10
    assert raa.origins[0] == 1981
    assert raa.latest[0] == 18834
    assert raa.latest[-1] == 2063


def test_future_is_nan(raa: Triangle) -> None:
    assert np.isnan(raa.values[raa.future_mask]).all()


def test_incremental_sums_back(raa: Triangle) -> None:
    inc = raa.incremental()
    np.testing.assert_allclose(np.nansum(inc, axis=1), raa.latest)


def test_from_incremental() -> None:
    df = pd.DataFrame({"origin": [1, 1, 2], "dev": [1, 2, 1], "value": [10.0, 5.0, 12.0]})
    tri = Triangle.from_long(df, cumulative=False)
    assert tri.values[0, 1] == 15.0


def test_missing_known_cell_rejected() -> None:
    values = np.array([[1.0, np.nan], [2.0, np.nan]])
    with pytest.raises(ValueError, match="manquantes"):
        Triangle(values=values, origins=(1, 2))

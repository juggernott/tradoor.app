"""Four synthetic days. Each winner reverses, so a lagged momentum rule loses."""

import numpy as np
import pandas as pd

from alphaloop.backtest.vectorbt_engine import VectorbtEngine
from alphaloop.core.spec import StrategySpec


def main() -> None:
    spec = StrategySpec.from_yaml("""
name: synthetic-reversal
hypothesis: Yesterday's winner will outperform tomorrow.
kind: crosssectional
universe: {symbols: [BTC/USDT, ETH/USDT]}
features: ["price.ohlcv:1d"]
signals: {score: "close.pct_change(1)", rebalance: D, top_n: 1, bottom_n: 1}
sizer: {name: rank_weights}
risk: {max_position_pct: 0.5}
costs: {fee_bps: 7, slippage_bps: 3, funding: false}
data_window: {start: "2024-01-01", end: "2024-01-04", freq: 1d}
venue: synthetic
""")
    prices = pd.DataFrame(
        {"BTC/USDT": [100, 110, 99, 108.9], "ETH/USDT": [100.0] * 4},
        index=pd.date_range("2024-01-01", periods=4, name="ts"),
    )
    data = prices.rename_axis(columns="symbol").stack().to_frame("price.ohlcv.close")
    result = VectorbtEngine().run(spec, data)
    # First rank opens 100% gross. Each reversal trades 200% of equity.
    # The position held into each reversal loses 5% before costs.
    np.testing.assert_allclose(result.returns, [0, -0.001, -0.052, -0.052], atol=1e-12)
    print("Synthetic BTC/ETH | daily returns after fees and slippage")
    for day, value in result.returns.items():
        print(f"{day.date()}  {value:+.2%}")


if __name__ == "__main__":
    main()

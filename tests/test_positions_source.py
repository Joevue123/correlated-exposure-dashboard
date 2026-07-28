import positions_source


class _FakePosition:
    def __init__(self, symbol, market_value):
        self.symbol = symbol
        self.market_value = market_value


class _FakeClient:
    def __init__(self, positions):
        self._positions = positions

    def get_all_positions(self):
        return self._positions


def test_fetch_positions_maps_symbol_and_market_value():
    client = _FakeClient([_FakePosition("SPY", "1234.56"), _FakePosition("QQQ", "-500.0")])

    positions = positions_source.fetch_positions(client)

    assert positions == [
        {"symbol": "SPY", "market_value": 1234.56},
        {"symbol": "QQQ", "market_value": -500.0},
    ]
    assert isinstance(positions[0]["market_value"], float)


def test_fetch_positions_empty_account():
    client = _FakeClient([])
    assert positions_source.fetch_positions(client) == []

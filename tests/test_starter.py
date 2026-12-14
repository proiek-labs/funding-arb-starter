"""Unit tests for proiek-labs/funding-arb-starter read-only client & scanner."""

from pathlib import Path

import httpx
import pytest
import respx

from funding_arb_starter.client import ProiekApiError, ProiekQuantClient
from funding_arb_starter.scanner import filter_opportunities, format_table


def test_client_sends_api_key_and_reads_rate_limit_headers() -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get("https://quant.i4bc.com/v1/spreads").mock(
            return_value=httpx.Response(
                200,
                headers={
                    "X-RateLimit-Limit": "60",
                    "X-RateLimit-Remaining": "59",
                    "X-Proiek-Plan": "quant_30d",
                    "X-Proiek-Data-Delay-Minutes": "0",
                },
                json={
                    "meta": {"plan": "quant_30d", "delay_minutes": 0, "count": 1},
                    "data": [
                        {
                            "symbol": "SOL",
                            "long_venue": "hyperliquid",
                            "short_venue": "mexc",
                            "gross_spread_apr": "45.0",
                            "net_spread_apr": "39.2",
                            "breakeven_hours": "19.5",
                            "executable_10k": True,
                            "executable_50k": True,
                            "slug": "sol-hyperliquid-mexc",
                        }
                    ],
                },
            )
        )

        with ProiekQuantClient(api_key="pk_live_test123") as client:
            res = client.get_spreads(executable_10k=True, min_net_apr=20.0)

    assert route.call_count == 1
    assert route.calls.last.request.headers["x-api-key"] == "pk_live_test123"
    assert res["data"][0]["slug"] == "sol-hyperliquid-mexc"
    assert client.last_rate_limit_headers["x-proiek-plan"] == "quant_30d"


def test_client_raises_on_401() -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get("https://quant.i4bc.com/v1/live").mock(
            return_value=httpx.Response(401, json={"error": "invalid_api_key"})
        )
        with ProiekQuantClient(api_key="pk_live_bad") as client:
            with pytest.raises(ProiekApiError) as exc:
                client.get_live()
    assert exc.value.status_code == 401


def test_scanner_filter_and_table_format() -> None:
    rows = [
        {
            "symbol": "SOL",
            "long_venue": "hyperliquid",
            "short_venue": "mexc",
            "gross_spread_apr": "45.0",
            "net_spread_apr": "39.2",
            "breakeven_hours": "19.5",
            "executable_10k": True,
            "executable_50k": True,
        },
        {
            "symbol": "ARB",
            "long_venue": "dydx",
            "short_venue": "mexc",
            "gross_spread_apr": "22.0",
            "net_spread_apr": "16.0",
            "breakeven_hours": "95.0",  # Too slow breakeven -> filtered out
            "executable_10k": True,
            "executable_50k": False,
        },
    ]
    filtered = filter_opportunities(rows, min_net_apr=15.0, max_breakeven_hours=48.0)
    assert len(filtered) == 1
    table = format_table(filtered)
    assert "SOL" in table
    assert "+39.20%" in table
    assert "$50k+" in table


def test_starter_repo_is_strictly_read_only() -> None:
    src_dir = Path(__file__).resolve().parents[1] / "src"
    forbidden = ("private_key", "mnemonic", "sign_transaction", "place_order", "eth_account", "solders")
    for py in src_dir.rglob("*.py"):
        text = py.read_text(encoding="utf-8").lower()
        for word in forbidden:
            assert word not in text, f"Forbidden token {word} found in {py}"

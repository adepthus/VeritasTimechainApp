# -*- coding: utf-8 -*-
from pyblock_quote import sats_per_xbt, usd_from_sats


def test_sats_per_xbt_is_median_of_consistent_catalog():
    packages = [
        {"th": 1.8, "price_sats": 14495, "approx_xbt": 0.0399},
        {"th": 3.4, "price_sats": 26458, "approx_xbt": 0.0728},
        {"th": 38, "price_sats": 445080, "approx_xbt": 1.2245},
    ]
    got = sats_per_xbt(packages)
    assert got is not None
    assert 363000 <= got <= 364000


def test_sats_per_xbt_rejects_empty_and_zero():
    assert sats_per_xbt([]) is None
    assert sats_per_xbt([{"price_sats": 0, "approx_xbt": 1}]) is None
    assert sats_per_xbt([{"price_sats": 10, "approx_xbt": 0}]) is None


def test_usd_from_sats_scales_with_btc():
    # 363450 sats = 0.0036345 BTC; przy 100_000 USD/BTC → ~363.45 USD
    usd = usd_from_sats(100_000.0, 363450)
    assert 360 < usd < 370
    assert usd_from_sats(0, 363450) == 0.0


def test_nonkyc_last_price_accepts_btcb2_usdt():
    from pyblock_quote import nonkyc_last_price
    body = {
        "ticker_id": "BTCB2_USDT",
        "base_currency": "BTCB2",
        "target_currency": "USDT",
        "last_price": "608.62",
    }
    assert nonkyc_last_price(body) == 608.62


def test_nonkyc_last_price_fail_closed():
    from pyblock_quote import nonkyc_last_price
    assert nonkyc_last_price(None) is None
    assert nonkyc_last_price({}) is None
    assert nonkyc_last_price({"last_price": "100"}) is None
    assert nonkyc_last_price({"ticker_id": "BTC_USDT", "last_price": "100"}) is None
    assert nonkyc_last_price({
        "ticker_id": "BTCB2_USDT",
        "base_currency": "BTC",
        "target_currency": "USDT",
        "last_price": "100",
    }) is None
    assert nonkyc_last_price({"ticker_id": "BTCB2_USDT", "last_price": "0"}) is None
    assert nonkyc_last_price({"ticker_id": "BTCB2_USDT", "last_price": "nope"}) is None


def test_format_xtb_quote_fail_closed():
    from pyblock_quote import format_xtb_quote
    assert format_xtb_quote(0, None, False) == "—"
    assert format_xtb_quote(100, 0, True) == "—"
    assert format_xtb_quote(0, 363450, True) == "363,450 sats/XBT"
    # USD z ilorazu katalogu nie jest lastem rynku — nawet gdy caller poda dolary.
    quoted = format_xtb_quote(363.4, 363450, True)
    assert quoted == "363,450 sats/XBT"
    assert "$" not in quoted


def test_catalog_usd_is_not_painted_as_xtb_or_btcb2():
    """$593 przy BTC $81 542 i 726 923 sats/XBT to katalog, nie last 707.89."""
    from pyblock_quote import (
        bitcoin_halving_remaining,
        canonical_rail_label,
        format_block_hash_display,
        format_btcb2_market_line,
        format_catalog_sats_line,
        format_seal_display,
        truthful_prompt_template,
        usd_from_sats,
    )
    implied = usd_from_sats(81542, 726923)
    assert 592 < implied < 594
    catalog = format_catalog_sats_line(726923, True)
    assert catalog == "katalog PyBLØCK: 726,923 sats/XBT"
    assert "$" not in catalog
    assert "593" not in catalog
    assert "XTB" not in catalog
    market = format_btcb2_market_line(707.89)
    assert market == "BTCB2: $707.89"
    assert "XTB" not in market
    assert format_btcb2_market_line(0) == "BTCB2: — (pobieranie wyłączone)"
    assert canonical_rail_label("a", "BITCOIN") == "XBT"
    assert canonical_rail_label("a", "XTB (Blake2b)") == "XBT"
    assert canonical_rail_label("b", "CORE") == "BTC"
    assert canonical_rail_label("a", "XBT (Blake2b)") == "XBT (Blake2b)"
    assert canonical_rail_label("b", "BTC (SHA-256d)") == "BTC (SHA-256d)"
    assert format_block_hash_display("0" * 64, full=True) == "brak nagłówka"
    assert format_block_hash_display("", full=False) == "brak nagłówka"
    real = "ab" * 32
    assert format_block_hash_display(real, full=True) == real
    assert "00000000...00000000" not in format_block_hash_display("0" * 64, full=False)
    assert format_seal_display("0xdie896ef88abb5b8") == "—"
    assert format_seal_display("0x" + "ab" * 8) == "0x" + "ab" * 8
    tpl = truthful_prompt_template("'L1-A:' %blockheight% | 'HashA:' %hash% | 'Block:' %blockheight%")
    assert "L1-A" not in tpl
    assert "XBT:" in tpl
    assert "Hash XBT:" in tpl
    assert "'Block:'" not in tpl
    # 977260 (tip XBT) dawało 72 740 blk; halving Bitcoina liczy się z wysokości BTC.
    assert bitcoin_halving_remaining(977260)[0] == 72740
    assert bitcoin_halving_remaining(971472)[0] == 78528
    assert bitcoin_halving_remaining(0) is None
    assert bitcoin_halving_remaining(None) is None


def test_date_codes_do_not_rewrite_hex():
    from timechain_app_qt import _DATE_CODE_RE
    assert _DATE_CODE_RE.search("0x1d2e896ef88abb5b8") is None
    assert _DATE_CODE_RE.search("0xdie896ef88abb5b8") is None
    assert _DATE_CODE_RE.search("d MMMM yyyy HH:mm:ss")

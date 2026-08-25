"""Normalisasi & pembulatan harga setup agar mudah dieksekusi dan tidak ada level kembar."""
from decimal import Decimal, ROUND_HALF_UP


def _to_float(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    s = "".join(ch for ch in s if ch.isdigit() or ch in ".,-")
    if s.count(",") and s.count("."):
        s = s.replace(",", "")
    elif s.count(","):
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def round_half_up(value, decimals=0):
    """.49 ke bawah, .50 ke atas (bukan banker's rounding)."""
    q = Decimal(1).scaleb(-decimals)
    d = Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP)
    return float(d)


def decimals_for(price):
    """Presisi eksekusi: harga besar dibulatkan ke bilangan bulat (XAU, BTC, ETH)."""
    p = abs(price or 0)
    if p >= 1000:
        return 0
    if p >= 100:
        return 1
    if p >= 10:
        return 2
    if p >= 1:
        return 4
    return 5


def tick_for(decimals):
    return float(Decimal(1).scaleb(-decimals))


def pip_size(pair, market):
    p = (pair or "").upper()
    if market == "FUTURES":
        return 1.0
    if "XAU" in p or "XAG" in p:
        return 0.1
    if "JPY" in p:
        return 0.01
    return 0.0001


def _fmt(value, decimals):
    return f"{value:.{decimals}f}"


def normalize_setup_prices(setup, pair, market):
    """Bulatkan Entry/SL/TP, pastikan tidak ada harga yang sama, dan hitung ulang pips."""
    entry = _to_float(setup.get("entry"))
    sl = _to_float(setup.get("stop_loss"))
    tps = setup.get("take_profits") if isinstance(setup.get("take_profits"), list) else []
    tp_vals = [_to_float(t.get("price")) for t in tps]

    ref = next((v for v in [entry, sl] + tp_vals if v), None)
    if ref is None:
        return setup

    dec = decimals_for(ref)
    tick = tick_for(dec)
    bias = (setup.get("bias") or "").upper()

    entry = round_half_up(entry, dec) if entry is not None else None
    sl = round_half_up(sl, dec) if sl is not None else None
    tp_vals = [round_half_up(v, dec) if v is not None else None for v in tp_vals]

    if entry is not None:
        # SL harus di sisi yang benar dan tidak sama dengan entry
        if sl is not None:
            if bias == "SELL":
                if sl <= entry:
                    sl = entry + tick
            else:
                if sl >= entry:
                    sl = entry - tick

        # TP berurutan menjauh dari entry, tanpa duplikat
        prev = entry
        for i, v in enumerate(tp_vals):
            if v is None:
                continue
            if bias == "SELL":
                if v >= prev:
                    v = prev - tick
            else:
                if v <= prev:
                    v = prev + tick
            tp_vals[i] = v
            prev = v

    psize = pip_size(pair, market)

    if entry is not None:
        setup["entry"] = _fmt(entry, dec)
    if sl is not None:
        setup["stop_loss"] = _fmt(sl, dec)
        if entry is not None:
            setup["sl_pips"] = str(int(round(abs(entry - sl) / psize)))

    zone = setup.get("entry_zone")
    if isinstance(zone, dict):
        lo = _to_float(zone.get("low"))
        hi = _to_float(zone.get("high"))
        if lo is not None and hi is not None:
            lo, hi = round_half_up(min(lo, hi), dec), round_half_up(max(lo, hi), dec)
            if lo == hi:
                hi = lo + tick
            setup["entry_zone"] = {"low": _fmt(lo, dec), "high": _fmt(hi, dec)}

    for t, v in zip(tps, tp_vals):
        if v is None:
            continue
        t["price"] = _fmt(v, dec)
        if entry is not None:
            t["pips"] = str(int(round(abs(v - entry) / psize)))
    if tps:
        setup["take_profits"] = tps

    setup["price_precision"] = dec
    return setup

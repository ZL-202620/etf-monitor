# -*- coding: utf-8 -*-
"""
静态实时版 (v2.1 全市场自动归类版) 数据导出与 GitHub Actions 增量同步脚本
"""

import argparse
import json
import os

from data_engine import DataEngine, bj_now
from etf_catalog import CATEGORIES, BENCHMARK_VALUATIONS, LINKED_FUND_MAP, ASSET_BUCKETS, VALUATION_AS_OF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DATA_DIR = os.path.join(BASE_DIR, "docs", "data")
RECENT_JSON = os.path.join(DOCS_DATA_DIR, "recent.json")
HISTORY_JSON = os.path.join(DOCS_DATA_DIR, "history_10y.json")


def hydrate_db_from_static_json(engine: DataEngine) -> dict:
    restored_u = 0
    restored_k = 0
    restored_s = 0

    if os.path.exists(RECENT_JSON):
        try:
            with open(RECENT_JSON, "r", encoding="utf-8") as f:
                r_data = json.load(f)

            disc_map = {}
            for g in r_data.get("groups", []):
                for item in g.get("etfs", []):
                    if isinstance(item, list) and len(item) >= 2:
                        disc_map[str(item[0]).zfill(6)] = str(item[1])
            if disc_map:
                engine.save_discovered_etfs(disc_map)
                restored_u = len(disc_map)

            s_dates = r_data.get("share_dates", [])
            shares = r_data.get("shares", {})
            s_rows = []
            for code, pack in shares.items():
                if not isinstance(pack, list) or len(pack) < 4:
                    continue
                d_idxs, shs, scs, fls = pack[0], pack[1], pack[2], pack[3]
                for i in range(len(d_idxs)):
                    di = d_idxs[i]
                    if 0 <= di < len(s_dates):
                        s_rows.append((code, s_dates[di], float(shs[i]), float(scs[i]), float(fls[i])))
            if s_rows:
                with engine.lock, engine._conn() as conn:
                    conn.executemany("""
                        INSERT OR REPLACE INTO daily_share (code, trade_date, shares_yi, scale_yi, net_flow_yi)
                        VALUES (?, ?, ?, ?, ?)
                    """, s_rows)
                    conn.commit()
                restored_s = len(s_rows)
        except Exception as e:
            print(f"[Hydrate Recent Warn] {e}")

    if os.path.exists(HISTORY_JSON):
        try:
            with open(HISTORY_JSON, "r", encoding="utf-8") as f:
                h_data = json.load(f)
            dates = h_data.get("dates", [])
            klines = h_data.get("klines", {})
            rows = []
            for tx_code, pack in klines.items():
                if not isinstance(pack, list) or len(pack) < 3:
                    continue
                d_idxs, closes, amts = pack[0], pack[1], pack[2]
                for i in range(len(d_idxs)):
                    di = d_idxs[i]
                    if 0 <= di < len(dates):
                        rows.append((tx_code, dates[di], float(closes[i]), float(closes[i]), float(closes[i]), float(closes[i]), 0.0, float(amts[i])))
            if rows:
                engine._save_kline_rows(rows)
                restored_k = len(rows)
        except Exception as e:
            print(f"[Hydrate KLine Warn] {e}")

    print(f"[Hydrate] 恢复全市场名录 {restored_u} 只, 日K {restored_k} 条, 份额 {restored_s} 条")
    return {"universe": restored_u, "klines": restored_k, "shares": restored_s}


def _fetch_fallback_nav_sync(engine: DataEngine) -> dict:
    try:
        engine._refresh_iopv_bg()
        raw = dict(engine._iopv_cache.get("data", {}))
        _, etf_meta, _ = engine.get_universe()
        etf_codes = set(etf_meta.keys())
        compact = {}
        for c, info in raw.items():
            if c in etf_codes:
                compact[c] = [
                    round(float(info.get("iopv") or 0.0), 4),
                    info.get("premium_fallback"),
                    info.get("source") or "参考净值",
                ]
        return compact
    except Exception:
        return {}


def export_static_data(engine: DataEngine, fetch_nav: bool = False) -> dict:
    os.makedirs(DOCS_DATA_DIR, exist_ok=True)
    groups, etf_meta, idx_codes = engine.get_universe()
    tracked_tx = set(m["tx_code"] for m in etf_meta.values()) | set(idx_codes)
    tracked_etf_codes = set(etf_meta.keys())

    prev_nav = {}
    if os.path.exists(RECENT_JSON):
        try:
            with open(RECENT_JSON, "r", encoding="utf-8") as f:
                prev_nav = json.load(f).get("fallback_nav", {})
        except Exception:
            pass

    fallback_nav = _fetch_fallback_nav_sync(engine) if fetch_nav else prev_nav
    if not fallback_nav and prev_nav:
        fallback_nav = prev_nav

    with engine._conn() as conn:
        k_rows = conn.execute("SELECT code, trade_date, close, amount_yi FROM daily_kline ORDER BY trade_date ASC").fetchall()
        s_rows = conn.execute("SELECT code, trade_date, shares_yi, scale_yi, net_flow_yi FROM daily_share ORDER BY trade_date ASC").fetchall()

    all_k_dates_set = set()
    k_by_code = {}
    for r in k_rows:
        c = r["code"]
        if c not in tracked_tx:
            continue
        d = r["trade_date"]
        all_k_dates_set.add(d)
        k_by_code.setdefault(c, []).append((d, round(float(r["close"] or 0.0), 4), round(float(r["amount_yi"] or 0.0), 2)))

    all_k_dates = sorted(all_k_dates_set)
    k_date_idx = {d: i for i, d in enumerate(all_k_dates)}
    history_klines = {
        tx_code: [[k_date_idx[x[0]] for x in items], [x[1] for x in items], [x[2] for x in items]]
        for tx_code, items in k_by_code.items()
    }

    recent_k_dates = all_k_dates[-75:] if len(all_k_dates) > 75 else list(all_k_dates)
    rk_idx = {d: i for i, d in enumerate(recent_k_dates)}
    rk_min = recent_k_dates[0] if recent_k_dates else ""
    recent_klines = {}
    for tx_code, items in k_by_code.items():
        sub = [x for x in items if x[0] >= rk_min] if rk_min else items
        recent_klines[tx_code] = [[rk_idx[x[0]] for x in sub], [x[1] for x in sub], [x[2] for x in sub]]

    all_s_dates_set = set()
    s_by_code = {}
    for r in s_rows:
        c = r["code"]
        if c not in tracked_etf_codes:
            continue
        d = r["trade_date"]
        all_s_dates_set.add(d)
        s_by_code.setdefault(c, []).append((
            d,
            round(float(r["shares_yi"] or 0.0), 4),
            round(float(r["scale_yi"] or 0.0), 2),
            round(float(r["net_flow_yi"] or 0.0), 2),
        ))

    share_dates = sorted(all_s_dates_set)
    s_date_idx = {d: i for i, d in enumerate(share_dates)}
    compact_shares = {
        code: [
            [s_date_idx[x[0]] for x in items],
            [x[1] for x in items],
            [x[2] for x in items],
            [x[3] for x in items],
        ]
        for code, items in s_by_code.items()
    }

    hs300_days = len(k_by_code.get("sh000300", []))
    k_min = all_k_dates[0] if all_k_dates else ""
    k_max = all_k_dates[-1] if all_k_dates else bj_now().strftime("%Y-%m-%d")
    s_min = share_dates[0] if share_dates else ""
    s_max = share_dates[-1] if share_dates else "--"

    recent_payload = {
        "version": "2.1",
        "generated_at": bj_now().strftime("%Y-%m-%d %H:%M:%S"),
        "universe_count": len(etf_meta),
        "kline_days_count": hs300_days,
        "share_days_count": len(share_dates),
        "share_date": s_max,
        "date_bounds": {
            "kline_min": k_min,
            "kline_max": k_max,
            "share_min": s_min,
            "share_max": s_max if s_max != "--" else "",
        },
        "categories": CATEGORIES,
        "groups": groups,
        "valuations": BENCHMARK_VALUATIONS,
        "valuation_as_of": VALUATION_AS_OF,
        "linked_funds": LINKED_FUND_MAP,
        "asset_buckets": ASSET_BUCKETS,
        "fallback_nav": fallback_nav,
        "kline_dates": recent_k_dates,
        "klines": recent_klines,
        "share_dates": share_dates,
        "shares": compact_shares,
    }

    history_payload = {
        "version": "2.1",
        "generated_at": recent_payload["generated_at"],
        "dates": all_k_dates,
        "klines": history_klines,
    }

    with open(RECENT_JSON, "w", encoding="utf-8") as f:
        json.dump(recent_payload, f, ensure_ascii=False, separators=(",", ":"))
    with open(HISTORY_JSON, "w", encoding="utf-8") as f:
        json.dump(history_payload, f, ensure_ascii=False, separators=(",", ":"))

    r_kb = round(os.path.getsize(RECENT_JSON) / 1024, 1)
    h_kb = round(os.path.getsize(HISTORY_JSON) / 1024, 1)
    print(f"✅ v2.1 全市场静态数据导出成功：")
    print(f"   - 全市场已归类 ETF: {len(etf_meta)} 只")
    print(f"   - docs/data/recent.json      ({r_kb} KB) | 份额 {len(share_dates)} 日, 截止 {s_max}")
    print(f"   - docs/data/history_10y.json ({h_kb} KB) | 日K {hs300_days} 日 ({k_min} ~ {k_max})")
    return {"universe_count": len(etf_meta), "recent_kb": r_kb, "history_kb": h_kb, "kline_days": hs300_days, "share_days": len(share_dates)}


def main():
    parser = argparse.ArgumentParser(description="导出 ETF 监测台 v2.1 全市场静态数据")
    parser.add_argument("--sync-local", action="store_true")
    parser.add_argument("--sync-actions", action="store_true")
    parser.add_argument("--fetch-nav", action="store_true")
    parser.add_argument("--kline-days", type=int, default=15)
    parser.add_argument("--share-days", type=int, default=5)
    args = parser.parse_args()

    engine = DataEngine()

    if args.sync_actions:
        hydrate_db_from_static_json(engine)
        try:
            engine.sync_trade_calendar()
        except Exception:
            pass
        k_days = engine.get_kline_day_count()
        s_days = engine.get_share_day_count()
        try:
            engine.sync_shares(lookback_days=20 if s_days < 5 else args.share_days)
        except Exception:
            pass
        try:
            engine.sync_klines(days=2500 if k_days < 200 else args.kline_days, max_etfs=260)
        except Exception:
            pass
        export_static_data(engine, fetch_nav=True)
        return

    if args.sync_local:
        try:
            engine.sync_shares(lookback_days=max(args.share_days, 10))
        except Exception:
            pass
        try:
            engine.sync_klines(days=args.kline_days, max_etfs=260)
        except Exception:
            pass
        export_static_data(engine, fetch_nav=True)
        return

    if engine.get_kline_day_count() == 0 and engine.get_share_day_count() == 0:
        hydrate_db_from_static_json(engine)
        if engine.get_kline_day_count() == 0:
            engine.sync_klines(days=2500, max_etfs=260)
        if engine.get_share_day_count() == 0:
            engine.sync_shares(lookback_days=25)

    export_static_data(engine, fetch_nav=args.fetch_nav)


if __name__ == "__main__":
    main()

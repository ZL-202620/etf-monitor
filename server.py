# -*- coding: utf-8 -*-
import os
import threading
import time
import webbrowser
from contextlib import asynccontextmanager

import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

from data_engine import BJ_TZ, DataEngine, load_config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
cfg = load_config()
engine = DataEngine()
scheduler = BackgroundScheduler(timezone=BJ_TZ)


def job_morning_shares():
    if not engine.is_trading_day():
        return
    print("[Scheduler 08:45] 执行早间沪深交易所全市场官方份额同步...")
    engine.sync_trade_calendar()
    engine.sync_shares(lookback_days=5)


def job_morning_shares_retry():
    if not engine.is_trading_day():
        return
    prev_td = engine.recent_trading_dates(1, include_today=False)
    if prev_td:
        expected = prev_td[0].strftime("%Y-%m-%d")
        latest = engine.get_latest_share_date()
        if not latest or latest < expected:
            print(f"[Scheduler 09:10] 检测到份额尚未更新至 {expected}，执行二次补拉...")
            engine.sync_shares(lookback_days=5)


def job_midday_review():
    if not engine.is_trading_day():
        return
    print("[Scheduler 11:32] 午间休市，生成上午半日复盘快照...")
    engine.capture_session_snapshot("am")


def job_post_close_review():
    if not engine.is_trading_day():
        return
    print("[Scheduler 15:05] 下午休市，生成全天收盘复盘快照...")
    engine.capture_session_snapshot("pm")


def job_eod_klines():
    if not engine.is_trading_day():
        return
    print("[Scheduler 15:15] 执行盘后日 K 线固化同步...")
    engine.sync_klines(days=15)
    engine.capture_session_snapshot("pm")


def job_intraday_prefetch():
    if not engine.get_market_status()["is_trading"]:
        return
    _, etf_meta, idx_codes = engine.get_universe()
    all_tx = [m["tx_code"] for m in etf_meta.values()] + idx_codes
    engine.fetch_tencent_quotes(all_tx, force=True)
    engine.get_iopv_map(force=False)


def get_next_jobs_summary():
    items = []
    for job in scheduler.get_jobs():
        if job.id == "intraday_prefetch":
            continue
        nxt = job.next_run_time.strftime("%m-%d %H:%M") if job.next_run_time else "--"
        items.append({"name": job.name, "next_run": nxt})
    return items


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        job_morning_shares,
        CronTrigger(day_of_week="mon-fri", hour=8, minute=45, timezone=BJ_TZ),
        id="morning_shares", name="早间官方份额更新(08:45)", replace_existing=True,
    )
    scheduler.add_job(
        job_morning_shares_retry,
        CronTrigger(day_of_week="mon-fri", hour=9, minute=10, timezone=BJ_TZ),
        id="morning_shares_retry", name="份额延迟兜底补拉(09:10)", replace_existing=True,
    )
    scheduler.add_job(
        job_midday_review,
        CronTrigger(day_of_week="mon-fri", hour=11, minute=32, timezone=BJ_TZ),
        id="midday_review", name="午间上午复盘(11:32)", replace_existing=True,
    )
    scheduler.add_job(
        job_post_close_review,
        CronTrigger(day_of_week="mon-fri", hour=15, minute=5, timezone=BJ_TZ),
        id="post_close_review", name="下午全天复盘(15:05)", replace_existing=True,
    )
    scheduler.add_job(
        job_eod_klines,
        CronTrigger(day_of_week="mon-fri", hour=15, minute=15, timezone=BJ_TZ),
        id="eod_klines", name="盘后日K线固化(15:15)", replace_existing=True,
    )
    scheduler.add_job(
        job_intraday_prefetch,
        "interval", seconds=15,
        id="intraday_prefetch", name="盘中实时预热", replace_existing=True,
    )
    scheduler.start()

    threading.Thread(target=engine.startup_check_and_backfill, daemon=True).start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="A股全维度ETF实时监测台 v2.7", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(BASE_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/snapshot")
def api_snapshot(
    force: int = Query(0),
    range_mode: str = Query("preset"),
    n_days: int = Query(10, ge=1, le=2500),
    start_date: str = Query(""),
    end_date: str = Query(""),
):
    return engine.get_dashboard_snapshot(
        force=bool(force),
        next_jobs=get_next_jobs_summary(),
        range_mode=range_mode,
        n_days=n_days,
        start_date=start_date,
        end_date=end_date,
    )



@app.get("/api/holdings")
def api_get_holdings():
    snap = engine.get_dashboard_snapshot(force=False)
    return snap.get("holdings_summary", {})


@app.post("/api/holdings")
def api_save_holding(
    code: str = Query(...),
    cost_price: float = Query(..., gt=0),
    shares: float = Query(..., gt=0),
    buy_date: str = Query(""),
    notes: str = Query(""),
):
    res = engine.save_user_holding(code, cost_price, shares, buy_date, notes)
    return res


@app.delete("/api/holdings")
def api_delete_holding(code: str = Query(...)):
    return engine.delete_user_holding(code)



@app.get("/api/trade_logs")
def api_get_trade_logs(limit: int = Query(30, ge=1, le=200)):
    return {"items": engine.get_trade_logs(limit=limit)}


@app.post("/api/trade_logs")
def api_add_trade_log(
    code: str = Query(...),
    op_type: str = Query("加仓"),
    price: float = Query(0.0, ge=0),
    amount_yuan: float = Query(0.0, ge=0),
    reason: str = Query(""),
):
    return engine.add_trade_log(code=code, op_type=op_type, price=price, amount_yuan=amount_yuan, reason=reason)


@app.delete("/api/trade_logs")
def api_delete_trade_log(log_id: int = Query(...)):
    return engine.delete_trade_log(log_id=log_id)

@app.get("/api/review")
def api_review(
    phase: str = Query("auto"),
    session_date: str = Query(""),
):
    return engine.get_session_review(phase=phase, session_date=session_date)


@app.post("/api/review/capture")
def api_review_capture(phase: str = Query("pm")):
    cnt = engine.capture_session_snapshot(phase if phase in ("am", "pm") else "pm")
    return {"ok": True, "saved": cnt, "phase": phase}


@app.get("/api/detail")
def api_detail(
    kind: str = Query("group"),
    key: str = Query(...),
    days: int = Query(250, ge=0, le=4000),
):
    return engine.get_detail(kind, key, days)


@app.post("/api/sync/kline_one")
def api_sync_kline_one(
    kind: str = Query("etf"),
    key: str = Query(...),
    days: int = Query(2500, ge=30, le=3500),
):
    return engine.sync_single_target_kline(kind, key, days)


@app.post("/api/sync/klines")
def api_sync_klines(days: int = Query(2500, ge=10, le=3500)):
    threading.Thread(target=engine.sync_klines, args=(days,), daemon=True).start()
    return {"ok": True, "message": f"已触发后台近 {days} 交易日 K 线双源回补"}


@app.post("/api/sync/shares")
def api_sync_shares(days: int = Query(250, ge=5, le=1250)):
    threading.Thread(target=engine.sync_shares, args=(days,), daemon=True).start()
    return {"ok": True, "message": f"已触发后台近 {days} 个交易日全市场官方份额回补"}


def _open_browser_later(url: str):
    time.sleep(2.0)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def _is_port_in_use(host: str, port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


if __name__ == "__main__":
    host = cfg.get("host", "127.0.0.1")
    port = int(cfg.get("port", 8000))
    url = f"http://{host}:{port}"
    if _is_port_in_use(host, port):
        print("=" * 68)
        print(f"[提示] 检测到 {url} 已经在运行中，无需重复启动第二个窗口！")
        print("[提示] 正在为你直接打开浏览器页面...")
        print("=" * 68)
        try:
            webbrowser.open(url)
        except Exception:
            pass
        raise SystemExit(0)

    print("=" * 68)
    print("[启动] A股全维度 ETF 实时监测台 v2.7 (午盘/尾盘复盘版) 正在启动...")
    print(f"[地址] 访问地址: {url}")
    print("[特性] 我的持仓管理 + 智能加减仓评判 + 宽基/行业PE/PB分位估值 + 午盘/全天复盘")
    print(f"[网络] 直连绕过代理: {'已开启' if cfg.get('bypass_system_proxy') else '未开启'}")
    print("[提示] 保持本窗口打开即可持续服务，关闭窗口即停止")
    print("=" * 68)
    if cfg.get("auto_open_browser", True):
        threading.Thread(target=_open_browser_later, args=(url,), daemon=True).start()
    uvicorn.run(app, host=host, port=port, log_level="warning")

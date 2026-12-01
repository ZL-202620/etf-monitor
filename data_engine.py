# -*- coding: utf-8 -*-
import datetime
import inspect
import json
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import requests
from etf_catalog import CATEGORIES, build_universe_from_discovered, BENCHMARK_VALUATIONS, LINKED_FUND_MAP, ASSET_BUCKETS, VALUATION_AS_OF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "etf_monitor.db")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
BJ_TZ = ZoneInfo("Asia/Shanghai")


def load_config() -> dict:
    default_cfg = {
        "host": "127.0.0.1",
        "port": 8000,
        "bypass_system_proxy": False,
        "auto_discover_all_etfs": True,
        "startup_kline_days": 2500,
        "startup_kline_top_n": 260,
        "startup_share_days": 250,
        "auto_open_browser": True,
        "enable_em_push2_iopv": False,
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default_cfg.update(json.load(f))
        except Exception:
            pass
    env_bypass = os.environ.get("ETF_BYPASS_PROXY")
    if env_bypass == "1":
        default_cfg["bypass_system_proxy"] = True
    elif env_bypass == "0":
        default_cfg["bypass_system_proxy"] = False
    return default_cfg


def bj_now() -> datetime.datetime:
    return datetime.datetime.now(BJ_TZ)


# =========================================================
# 腾讯日K多端点容错表
# 实测(2026-12-01)：web.ifzq.gtimg.cn 的 fqkline 老接口已被腾讯 WAF 拦截(HTTP 501)，
# 而 newfqkline 新接口 / ifzq.gtimg.cn / proxy.finance.qq.com 仍可正常返回，
# 返回体均为前复权 qfqday，字段口径一致，可安全互为备份。
# =========================================================
TX_KLINE_ENDPOINTS = [
    "https://web.ifzq.gtimg.cn/appstock/app/newfqkline/get",
    "https://ifzq.gtimg.cn/appstock/app/newfqkline/get",
    "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get",
    "https://ifzq.gtimg.cn/appstock/app/fqkline/get",
    "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get",
]

# 单端点连续失败几次后熔断，熔断时长(秒)
EP_FAIL_THRESHOLD = 3
EP_COOLDOWN_SEC = 180.0
# 腾讯接口全局最小请求间隔(秒)，避免并发抓取被限流
TX_MIN_INTERVAL = 0.04


class DataEngine:
    def __init__(self, db_path: str = DB_PATH):
        self.cfg = load_config()
        self.db_path = db_path
        self.lock = threading.Lock()
        self._iopv_lock = threading.Lock()
        self._quote_lock = threading.Lock()

        self._quote_cache = {"ts": 0.0, "data": {}}
        self._kline_ep_state = {u: {"fail": 0, "down_until": 0.0} for u in TX_KLINE_ENDPOINTS}
        self._kline_ep_lock = threading.Lock()
        self._kline_next_ts = 0.0
        self._iopv_cache = {
            "ts": 0.0,
            "cooldown_until": 0.0,
            "data": {},
            "updating": False,
            "source": "未拉取",
        }
        self._trade_dates: set = set()
        self._discovered_etfs: Dict[str, str] = {}

        self.sync_status = {
            "klines_running": False,
            "shares_running": False,
            "kline_progress": "",
            "share_progress": "",
            "last_kline_sync": None,
            "last_share_sync": None,
            "last_quote_sync": None,
            "last_message": "系统已启动，正在自检全市场 ETF 名录与历史数据...",
            "bypass_proxy": self.cfg["bypass_system_proxy"],
        }
        self._init_db()
        self._load_trade_calendar_from_db()
        self._load_discovered_etfs_from_db()

    def _make_session(self) -> requests.Session:
        s = requests.Session()
        if self.cfg.get("bypass_system_proxy"):
            s.trust_env = False
        s.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        })
        return s

    def _conn(self):
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trade_calendar (
                    trade_date TEXT PRIMARY KEY
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS etf_universe (
                    code TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    updated_at TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_kline (
                    code TEXT NOT NULL,
                    trade_date TEXT NOT NULL,
                    open REAL,
                    close REAL,
                    high REAL,
                    low REAL,
                    volume REAL,
                    amount_yi REAL,
                    PRIMARY KEY (code, trade_date)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_share (
                    code TEXT NOT NULL,
                    trade_date TEXT NOT NULL,
                    shares_yi REAL,
                    scale_yi REAL,
                    net_flow_yi REAL,
                    PRIMARY KEY (code, trade_date)
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_kline_code_date ON daily_kline(code, trade_date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_share_code_date ON daily_share(code, trade_date)")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_holdings (
                    code TEXT PRIMARY KEY,
                    cost_price REAL NOT NULL,
                    shares REAL NOT NULL,
                    buy_date TEXT,
                    notes TEXT,
                    updated_at TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS intraday_snapshots (
                    session_date TEXT NOT NULL,
                    session_phase TEXT NOT NULL,
                    target_type TEXT NOT NULL,
                    target_key TEXT NOT NULL,
                    price REAL,
                    pct_chg REAL,
                    amount_yi REAL,
                    vol_ratio REAL,
                    premium_pct REAL,
                    captured_at TEXT,
                    PRIMARY KEY (session_date, session_phase, target_type, target_key)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trade_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL,
                    name TEXT,
                    op_type TEXT NOT NULL,
                    price REAL,
                    amount_yuan REAL,
                    reason TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def _load_discovered_etfs_from_db(self):
        if not self.cfg.get("auto_discover_all_etfs", True):
            self._discovered_etfs = {}
            return
        with self._conn() as conn:
            self._discovered_etfs = {
                r["code"]: r["name"]
                for r in conn.execute("SELECT code, name FROM etf_universe")
            }

    def save_discovered_etfs(self, pairs: Dict[str, str]):
        if not pairs:
            return
        now_s = bj_now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [(str(c).strip().zfill(6), str(nm).strip(), now_s) for c, nm in pairs.items() if str(c).strip().isdigit()]
        if not rows:
            return
        with self.lock, self._conn() as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO etf_universe (code, name, updated_at) VALUES (?, ?, ?)",
                rows,
            )
            conn.commit()
        self._load_discovered_etfs_from_db()

    def get_universe(self):
        disc = self._discovered_etfs if self.cfg.get("auto_discover_all_etfs", True) else {}
        return build_universe_from_discovered(disc)

    # =========================================================
    # 0. A股交易日历与盘中时段判断
    # =========================================================
    def _load_trade_calendar_from_db(self):
        with self._conn() as conn:
            self._trade_dates = {r["trade_date"] for r in conn.execute("SELECT trade_date FROM trade_calendar")}

    def sync_trade_calendar(self):
        try:
            import akshare as ak
            fn = getattr(ak, "calendar_trade_date_hist_sina", None) or getattr(ak, "tool_trade_date_hist_sina", None)
            if fn is None:
                return
            df = fn()
            if df is not None and not df.empty:
                col = df.columns[0]
                dates = [(str(v)[:10],) for v in df[col].tolist()]
                with self.lock, self._conn() as conn:
                    conn.executemany("INSERT OR IGNORE INTO trade_calendar (trade_date) VALUES (?)", dates)
                    conn.commit()
                self._load_trade_calendar_from_db()
        except Exception as e:
            print(f"[Trade Calendar Warn] {e}")

    def is_trading_day(self, d: Optional[datetime.date] = None) -> bool:
        d = d or bj_now().date()
        d_str = d.strftime("%Y-%m-%d")
        if self._trade_dates:
            max_cal = max(self._trade_dates)
            if d_str <= max_cal:
                return d_str in self._trade_dates
        return d.weekday() < 5

    def get_market_status(self) -> dict:
        now = bj_now()
        d = now.date()
        t = now.time()
        is_td = self.is_trading_day(d)
        if not is_td:
            return {"code": "closed", "label": "非交易日 · 休市", "is_trading": False}
        if datetime.time(9, 15) <= t < datetime.time(9, 30):
            return {"code": "pre", "label": "集合竞价", "is_trading": True}
        if datetime.time(9, 30) <= t <= datetime.time(11, 31):
            return {"code": "open", "label": "盘中交易中 (早盘)", "is_trading": True}
        if datetime.time(11, 31) < t < datetime.time(12, 59):
            return {"code": "lunch", "label": "午间休市", "is_trading": False}
        if datetime.time(12, 59) <= t <= datetime.time(15, 2):
            return {"code": "open", "label": "盘中交易中 (午盘)", "is_trading": True}
        if t < datetime.time(9, 15):
            return {"code": "before", "label": "盘前等待开盘", "is_trading": False}
        return {"code": "closed", "label": "已收盘 · 盘后复盘", "is_trading": False}

    def recent_trading_dates(self, count: int, include_today: bool = False) -> List[datetime.date]:
        today = bj_now().date()
        res = []
        offset = 0 if include_today else 1
        while len(res) < count and offset < count * 3 + 45:
            d = today - datetime.timedelta(days=offset)
            if self.is_trading_day(d):
                res.append(d)
            offset += 1
        return res

    # =========================================================
    # 1. 腾讯财经实时五档快照（支持全市场 1000+ 只并发极速拉取 + 实时 IOPV）
    # =========================================================
    def _extract_tencent_iopv(self, parts: List[str], price: float) -> float:
        if price <= 0:
            return 0.0
        for idx in (78, 77):
            if len(parts) > idx:
                raw = parts[idx].strip()
                if not raw or "." not in raw:
                    continue
                val = self._f(raw)
                if val > 0 and (price * 0.55 <= val <= price * 1.85):
                    return round(val, 4)
        return 0.0

    def _fetch_tx_chunk(self, chunk: List[str], idx_set: set, fallback_date: str) -> Dict[str, dict]:
        sess = self._make_session()
        out = {}
        url = f"https://qt.gtimg.cn/q={','.join(chunk)}"
        try:
            resp = sess.get(url, timeout=8)
            resp.encoding = "gbk"
            for line in resp.text.strip().splitlines():
                if '="' not in line:
                    continue
                key_part, val_part = line.split('="', 1)
                tx_code = key_part.replace("v_", "").strip()
                parts = val_part.rstrip('";').split("~")
                if len(parts) < 38 or not parts[3]:
                    continue
                price = self._f(parts[3])
                if price <= 0:
                    continue
                prev_close = self._f(parts[4])
                bid1 = self._f(parts[9]) or price
                ask1 = self._f(parts[19]) or price
                pct = self._f(parts[32])
                amount_yi = round(self._f(parts[37]) / 10000.0, 4)
                turnover_rate = self._f(parts[38]) if len(parts) > 38 else 0.0
                raw_time = parts[30] if len(parts) > 30 else ""
                trade_date = (
                    f"{raw_time[:4]}-{raw_time[4:6]}-{raw_time[6:8]}"
                    if len(raw_time) >= 8 and raw_time[:8].isdigit()
                    else fallback_date
                )
                rt_iopv = 0.0 if tx_code in idx_set else self._extract_tencent_iopv(parts, price)
                out[tx_code] = {
                    "tx_code": tx_code,
                    "code": parts[2],
                    "name": parts[1],
                    "price": price,
                    "prev_close": prev_close,
                    "bid1": bid1,
                    "ask1": ask1,
                    "pct": pct,
                    "amount_yi": amount_yi,
                    "turnover_rate": turnover_rate,
                    "rt_iopv": rt_iopv,
                    "trade_date": trade_date,
                    "quote_time": raw_time,
                }
        except Exception as e:
            print(f"[Tencent Quote Warn] {e}")
        return out

    def fetch_tencent_quotes(self, tx_codes: List[str], force: bool = False) -> Dict[str, dict]:
        now_ts = time.time()
        market = self.get_market_status()
        ttl = 8.0 if market["is_trading"] else 60.0

        with self._quote_lock:
            if not force and self._quote_cache["data"] and (now_ts - self._quote_cache["ts"] < ttl):
                return self._quote_cache["data"]

        _, _, idx_list = self.get_universe()
        idx_set = set(idx_list)
        fb_date = bj_now().strftime("%Y-%m-%d")

        chunks = [tx_codes[i:i + 60] for i in range(0, len(tx_codes), 60)]
        result = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(self._fetch_tx_chunk, ch, idx_set, fb_date) for ch in chunks]
            for fut in as_completed(futs):
                result.update(fut.result())

        if result:
            with self._quote_lock:
                self._quote_cache = {"ts": time.time(), "data": result}
            self.sync_status["last_quote_sync"] = bj_now().strftime("%H:%M:%S")
        return self._quote_cache["data"]

    # =========================================================
    # 2. 备选净值 / 折溢价补全源（同花顺 + 天天基金）
    # =========================================================
    def _parse_iopv_df(self, df, source_name: str) -> Dict[str, dict]:
        if df is None or df.empty:
            return {}
        cols = list(df.columns)
        code_col = next((c for c in cols if "代码" in c), None)
        if not code_col:
            return {}
        val_col = (
            next((c for c in cols if "IOPV" in c or "实时估值" in c or "估算" in c), None)
            or next((c for c in cols if "单位净值" in c and "前" not in c), None)
            or next((c for c in cols if "单位净值" in c), None)
        )
        disc_col = next((c for c in cols if "折价率" in c or "溢价率" in c), None)
        if not val_col and not disc_col:
            return {}

        is_discount_sign = bool(disc_col and "折价" in disc_col and "溢价" not in disc_col)
        data = {}
        for _, row in df.iterrows():
            c = str(row.get(code_col, "")).strip().zfill(6)
            if not c.isdigit():
                continue
            iopv = self._f(row.get(val_col)) if val_col else 0.0
            raw_disc_str = str(row.get(disc_col, "")).replace("%", "").strip() if disc_col else ""
            raw_disc = None
            if raw_disc_str and raw_disc_str not in ("--", "-", "nan", "None"):
                v = self._f(raw_disc_str)
                raw_disc = round(-v if is_discount_sign else v, 2)
            if iopv > 0 or raw_disc is not None:
                data[c] = {"iopv": round(iopv, 4), "premium_fallback": raw_disc, "source": source_name}
        return data

    def _refresh_iopv_bg(self):
        data = {}
        source_used = ""
        err_msgs = []
        hit_rate_limit = False

        try:
            import akshare as ak
            if not data and hasattr(ak, "fund_etf_spot_ths"):
                try:
                    df = ak.fund_etf_spot_ths()
                    data = self._parse_iopv_df(df, "同花顺净值")
                    if data:
                        source_used = "同花顺净值"
                except Exception as e:
                    err_msgs.append(f"同花顺: {e}")

            if not data and hasattr(ak, "fund_etf_fund_daily_em"):
                try:
                    df = ak.fund_etf_fund_daily_em()
                    data = self._parse_iopv_df(df, "天天基金净值")
                    if data:
                        source_used = "天天基金净值"
                except Exception as e:
                    err_msgs.append(f"天天基金: {e}")

            if not data and self.cfg.get("enable_em_push2_iopv") and hasattr(ak, "fund_etf_spot_em"):
                try:
                    df = ak.fund_etf_spot_em()
                    data = self._parse_iopv_df(df, "东财push2")
                    if data:
                        source_used = "东财push2"
                except Exception as e:
                    msg = str(e)
                    if "限流" in msg or "push2" in msg or "RateLimit" in type(e).__name__:
                        hit_rate_limit = True
                    err_msgs.append(f"东财push2: {msg}")
        except Exception as e:
            err_msgs.append(str(e))
        finally:
            now_ts = time.time()
            with self._iopv_lock:
                self._iopv_cache["updating"] = False
                if data:
                    self._iopv_cache["ts"] = now_ts
                    self._iopv_cache["cooldown_until"] = 0.0
                    self._iopv_cache["data"] = data
                    self._iopv_cache["source"] = source_used
                else:
                    cooldown = 1800.0 if hit_rate_limit else 300.0
                    self._iopv_cache["cooldown_until"] = now_ts + cooldown

    def get_iopv_map(self, force: bool = False) -> Dict[str, dict]:
        now_ts = time.time()
        ttl = 180.0 if self.get_market_status()["is_trading"] else 600.0
        with self._iopv_lock:
            if not force and now_ts < self._iopv_cache["cooldown_until"]:
                return dict(self._iopv_cache["data"])
            need_update = (force and now_ts >= self._iopv_cache["cooldown_until"]) or (
                now_ts - self._iopv_cache["ts"] > ttl
            )
            if need_update and not self._iopv_cache["updating"]:
                self._iopv_cache["updating"] = True
                threading.Thread(target=self._refresh_iopv_bg, daemon=True).start()
            return dict(self._iopv_cache["data"])

    # =========================================================
    # 3. 历史日K线双源容错同步（腾讯分片 + 新浪全量自动兜底）
    # =========================================================
    def _build_kline_date_chunks(self, trading_days: int) -> List[Tuple[str, str]]:
        cal_days = max(int(trading_days * 1.48) + 30, 60)
        end_d = bj_now().date()
        limit_start = end_d - datetime.timedelta(days=cal_days)
        chunks = []
        cur_end = end_d
        while cur_end >= limit_start:
            cur_start = max(limit_start, cur_end - datetime.timedelta(days=720))
            chunks.append((cur_start.strftime("%Y-%m-%d"), cur_end.strftime("%Y-%m-%d")))
            cur_end = cur_start - datetime.timedelta(days=1)
        return chunks

    def _ep_available(self, url: str) -> bool:
        st = self._kline_ep_state.get(url)
        if not st:
            return True
        return st["down_until"] <= time.time()

    def _ep_mark(self, url: str, ok: bool):
        st = self._kline_ep_state.get(url)
        if not st:
            return
        with self._kline_ep_lock:
            if ok:
                st["fail"] = 0
                st["down_until"] = 0.0
            else:
                st["fail"] += 1
                if st["fail"] >= EP_FAIL_THRESHOLD:
                    st["down_until"] = time.time() + EP_COOLDOWN_SEC
                    st["fail"] = 0

    def _tx_throttle(self):
        with self._kline_ep_lock:
            now = time.time()
            wait = self._kline_next_ts - now
            if wait > 0:
                time.sleep(min(wait, 0.5))
                now = time.time()
            self._kline_next_ts = now + TX_MIN_INTERVAL

    def _fetch_kline_window_tx(
        self, sess: requests.Session, tx_code: str, start_str: str, end_str: str, limit_n: int, is_index: bool
    ) -> List[tuple]:
        """腾讯日K：多端点轮换 + 失败熔断，保持前复权口径一致。"""
        adjs = [""] if is_index else ["qfq", ""]
        for adj in adjs:
            for base in TX_KLINE_ENDPOINTS:
                if not self._ep_available(base):
                    continue
                url = f"{base}?param={tx_code},day,{start_str},{end_str},{limit_n},{adj}"
                try:
                    self._tx_throttle()
                    resp = sess.get(url, timeout=12)
                    if resp.status_code != 200:
                        self._ep_mark(base, False)
                        continue
                    js = resp.json()
                    node = js.get("data", {}).get(tx_code, {})
                    if not isinstance(node, dict):
                        self._ep_mark(base, False)
                        continue
                    self._ep_mark(base, True)
                    rows = node.get("qfqday") or node.get("day") or []
                    if not rows:
                        break  # 该复权口径无数据，换下一个口径
                    parsed = []
                    for r in rows:
                        if len(r) < 6:
                            continue
                        d_str = str(r[0])[:10]
                        o, c, h, l, v = self._f(r[1]), self._f(r[2]), self._f(r[3]), self._f(r[4]), self._f(r[5])
                        amt_yi = round((c * v * 100.0) / 1e8, 4) if (not is_index and c > 0 and v > 0) else 0.0
                        parsed.append((tx_code, d_str, o, c, h, l, v, amt_yi))
                    if parsed:
                        return parsed
                except Exception:
                    self._ep_mark(base, False)
                    continue
        return []

    def _fetch_single_kline_sina(self, tx_code: str, days: int = 2500, is_index: bool = False) -> List[tuple]:
        try:
            import akshare as ak
            df = None
            if is_index:
                fn = getattr(ak, "index_zh_daily_sina", None) or getattr(ak, "stock_zh_index_daily", None)
                if fn is not None:
                    df = fn(symbol=tx_code)
            else:
                if hasattr(ak, "fund_etf_hist_sina"):
                    df = ak.fund_etf_hist_sina(symbol=tx_code)

            if df is None or df.empty:
                return []

            cols = list(df.columns)
            d_col = next((c for c in cols if c.lower() in ("date", "day") or "日期" in c), cols[0])
            o_col = next((c for c in cols if c.lower() == "open" or "开盘" in c), None)
            c_col = next((c for c in cols if c.lower() == "close" or "收盘" in c), None)
            h_col = next((c for c in cols if c.lower() == "high" or "最高" in c), None)
            l_col = next((c for c in cols if c.lower() == "low" or "最低" in c), None)
            v_col = next((c for c in cols if c.lower() == "volume" or "成交量" in c), None)
            a_col = next((c for c in cols if c.lower() == "amount" or "成交额" in c), None)
            if not c_col:
                return []

            sub = df.tail(days) if days > 0 else df
            parsed = []
            for _, r in sub.iterrows():
                d_str = str(r[d_col])[:10]
                if len(d_str) == 8 and d_str.isdigit():
                    d_str = f"{d_str[:4]}-{d_str[4:6]}-{d_str[6:8]}"
                o = self._f(r[o_col]) if o_col else 0.0
                c = self._f(r[c_col])
                h = self._f(r[h_col]) if h_col else c
                l = self._f(r[l_col]) if l_col else c
                v_raw = self._f(r[v_col]) if v_col else 0.0
                if a_col and self._f(r[a_col]) > 0:
                    amt_yi = round(self._f(r[a_col]) / 1e8, 4)
                else:
                    amt_yi = round((c * v_raw) / 1e8, 4) if (not is_index and c > 0 and v_raw > 0) else 0.0
                if c > 0:
                    parsed.append((tx_code, d_str, o, c, h, l, v_raw, amt_yi))
            return parsed
        except Exception:
            return []

    def _fetch_single_kline(self, tx_code: str, days: int = 2500, is_index: bool = False) -> Tuple[List[tuple], str]:
        sess = self._make_session()
        tx_rows = []
        if days <= 500:
            tx_rows = self._fetch_kline_window_tx(sess, tx_code, "", "", days, is_index)
        else:
            dedup = {}
            chunks = self._build_kline_date_chunks(days)
            for idx, (s_str, e_str) in enumerate(chunks):
                rows = self._fetch_kline_window_tx(sess, tx_code, s_str, e_str, 640, is_index)
                if not rows and idx > 0:
                    break
                for row in rows:
                    dedup[row[1]] = row
            tx_rows = sorted(dedup.values(), key=lambda x: x[1])

        if tx_rows:
            return tx_rows, "腾讯"

        sina_rows = self._fetch_single_kline_sina(tx_code, days=days, is_index=is_index)
        if sina_rows:
            return sina_rows, "新浪"
        return [], "失败"

    def _save_kline_rows(self, rows: List[tuple]):
        if not rows:
            return
        with self.lock, self._conn() as conn:
            conn.executemany("""
                INSERT OR REPLACE INTO daily_kline
                (code, trade_date, open, close, high, low, volume, amount_yi)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, rows)
            conn.commit()

    def sync_single_target_kline(self, kind: str, key: str, days: int = 2500) -> dict:
        groups, etf_meta, _ = self.get_universe()
        tasks = []
        if kind == "etf":
            m = etf_meta.get(key)
            if not m:
                return {"ok": False, "message": "未找到该 ETF"}
            tasks.append((m["tx_code"], False))
        else:
            g = next((x for x in groups if x["id"] == key), None)
            if not g:
                return {"ok": False, "message": "未找到该板块"}
            for ic in (g.get("index_codes") or []):
                if ic:
                    tasks.append((ic, True))
            for c, _ in g["etfs"][:20]:
                if c in etf_meta:
                    tasks.append((etf_meta[c]["tx_code"], False))

        total_rows = 0
        sources = set()
        for tx_code, is_idx in tasks:
            rows, src = self._fetch_single_kline(tx_code, days=days, is_index=is_idx)
            if rows:
                self._save_kline_rows(rows)
                total_rows += len(rows)
                sources.add(src)
        if total_rows > 0:
            self._recompute_net_flows()
            msg = f"已即时补齐 {key} 日K（共 {total_rows} 条，来源: {'/'.join(sources)}）"
            self.sync_status["last_message"] = msg
            return {"ok": True, "rows": total_rows, "message": msg}
        return {"ok": False, "rows": 0, "message": f"{key} 腾讯与新浪日K均未返回数据"}

    def _prioritize_kline_tasks(self, groups, etf_meta, idx_codes, max_etfs: Optional[int] = None) -> List[Tuple[str, bool]]:
        ordered_tx = []
        seen = set()

        def _add(tx_c: str, is_i: bool):
            if tx_c and tx_c not in seen:
                seen.add(tx_c)
                ordered_tx.append((tx_c, is_i))

        for ic in idx_codes:
            _add(ic, True)

        seed_codes = []
        for g in groups:
            for c, _ in g["etfs"][:5]:
                if c not in seed_codes:
                    seed_codes.append(c)

        amt_rank = {}
        try:
            with self._conn() as conn:
                for r in conn.execute("SELECT code, AVG(amount_yi) AS a FROM daily_kline GROUP BY code"):
                    amt_rank[r["code"]] = r["a"] or 0.0
        except Exception:
            pass

        other_codes = [c for c in etf_meta.keys() if c not in set(seed_codes)]
        other_codes.sort(key=lambda c: amt_rank.get(etf_meta[c]["tx_code"], 0.0), reverse=True)
        merged_etf_codes = seed_codes + other_codes
        if max_etfs is not None and max_etfs > 0:
            merged_etf_codes = merged_etf_codes[:max_etfs]

        for c in merged_etf_codes:
            if c in etf_meta:
                _add(etf_meta[c]["tx_code"], False)

        return ordered_tx

    def sync_klines(self, days: int = 2500, max_etfs: Optional[int] = None):
        if self.sync_status["klines_running"]:
            return
        self.sync_status["klines_running"] = True
        label_yr = "10年" if days >= 2400 else (f"{round(days / 250)}年" if days >= 500 else f"{days}日")
        self.sync_status["kline_progress"] = "准备中..."
        self.sync_status["last_message"] = f"正在同步近 {label_yr}（约 {days} 交易日）日 K 线..."
        try:
            groups, etf_meta, idx_codes = self.get_universe()
            tasks = self._prioritize_kline_tasks(groups, etf_meta, idx_codes, max_etfs=max_etfs)
            total_tasks = len(tasks)
            done = 0
            total_saved = 0
            ok_tx = ok_sina = fail_cnt = 0
            batch_buffer = []

            with ThreadPoolExecutor(max_workers=5) as pool:
                futs = {pool.submit(self._fetch_single_kline, code, days, is_idx): code for code, is_idx in tasks}
                for fut in as_completed(futs):
                    rows, src = fut.result()
                    done += 1
                    if rows:
                        batch_buffer.extend(rows)
                        if src == "腾讯":
                            ok_tx += 1
                        else:
                            ok_sina += 1
                    else:
                        fail_cnt += 1

                    if len(batch_buffer) >= 5000 or done % 15 == 0 or done == total_tasks:
                        if batch_buffer:
                            self._save_kline_rows(batch_buffer)
                            total_saved += len(batch_buffer)
                            batch_buffer = []
                        pct = round(done / total_tasks * 100) if total_tasks else 100
                        self.sync_status["kline_progress"] = f"{done}/{total_tasks} ({pct}%)"
                        self.sync_status["last_message"] = (
                            f"正在同步近 {label_yr} 日K线: {done}/{total_tasks} ({pct}%) · 腾讯{ok_tx}/新浪{ok_sina}..."
                        )

            if total_saved > 0:
                self._recompute_net_flows()

            self.sync_status["last_kline_sync"] = bj_now().strftime("%H:%M:%S")
            self.sync_status["kline_progress"] = ""
            k_days_db = self.get_kline_day_count()
            self.sync_status["last_message"] = (
                f"日K线同步完成（基准 {k_days_db} 日，入库 {total_saved} 条 · 腾讯{ok_tx}/新浪{ok_sina}）"
            )
            print(f"[KLine] {self.sync_status['last_message']}")
        except Exception as e:
            self.sync_status["kline_progress"] = ""
            self.sync_status["last_message"] = f"K线同步异常: {e}"
            print(f"[KLine Warn] {e}")
        finally:
            self.sync_status["klines_running"] = False

    # =========================================================
    # 4. 沪深交易所官方 ETF 全市场份额同步 + 自动名录发现
    # =========================================================
    def _normalize_shares_to_yi(self, raw_val: float, col_name: str) -> float:
        if raw_val <= 0:
            return 0.0
        if "亿" in col_name:
            return raw_val
        if "万" in col_name:
            return raw_val / 10000.0
        if raw_val > 5e7:
            return raw_val / 1e8
        if raw_val > 5e3:
            return raw_val / 1e4
        return raw_val

    def _fetch_sse_day_all(self, d: datetime.date, discover_out: Dict[str, str]) -> List[tuple]:
        import akshare as ak
        d_ymd = d.strftime("%Y%m%d")
        d_iso = d.strftime("%Y-%m-%d")
        recs = []
        for attempt in range(2):
            try:
                df = ak.fund_etf_scale_sse(date=d_ymd)
                if df is not None and not df.empty:
                    code_col = next((c for c in df.columns if "代码" in c), None)
                    name_col = next((c for c in df.columns if "名称" in c or "简称" in c), None)
                    share_col = next((c for c in df.columns if "份额" in c or "规模" in c), None)
                    if code_col and share_col:
                        for _, row in df.iterrows():
                            c = str(row[code_col]).strip().zfill(6)
                            if not c.isdigit() or len(c) != 6:
                                continue
                            nm = str(row[name_col]).strip() if (name_col and row.get(name_col) is not None) else ""
                            if nm and c not in discover_out:
                                discover_out[c] = nm
                            sh_yi = self._normalize_shares_to_yi(self._f(row[share_col]), share_col)
                            if sh_yi > 0:
                                recs.append((c, d_iso, round(sh_yi, 6)))
                return recs
            except Exception:
                time.sleep(0.35 * (attempt + 1))
        return recs

    def _fetch_szse_range_or_days_all(self, missing_sz_dates: List[datetime.date], discover_out: Dict[str, str]) -> List[tuple]:
        import akshare as ak
        sz_fn = getattr(ak, "fund_scale_daily_szse", None) or getattr(ak, "fund_etf_scale_szse", None)
        if sz_fn is None or not missing_sz_dates:
            return []

        sig = inspect.signature(sz_fn)
        params = set(sig.parameters.keys())
        recs = []

        def _parse_sz_df(df, fallback_iso: str):
            out = []
            if df is None or df.empty:
                return out
            code_col = next((c for c in df.columns if "代码" in c), None)
            name_col = next((c for c in df.columns if "名称" in c or "简称" in c), None)
            share_col = next((c for c in df.columns if "份额" in c), None)
            date_col = next((c for c in df.columns if "日期" in c), None)
            if not (code_col and share_col):
                return out
            for _, row in df.iterrows():
                c = str(row[code_col]).strip().zfill(6)
                if not c.isdigit() or len(c) != 6:
                    continue
                nm = str(row[name_col]).strip() if (name_col and row.get(name_col) is not None) else ""
                if nm and c not in discover_out:
                    discover_out[c] = nm
                raw_d = str(row[date_col]).strip()[:10] if date_col else fallback_iso
                d_iso = f"{raw_d[:4]}-{raw_d[4:6]}-{raw_d[6:8]}" if len(raw_d) == 8 else raw_d
                sh_yi = self._normalize_shares_to_yi(self._f(row[share_col]), share_col)
                if sh_yi > 0:
                    out.append((c, d_iso, round(sh_yi, 6)))
            return out

        try:
            if "date" in params:
                def _one_sz(d_obj):
                    try:
                        df = sz_fn(date=d_obj.strftime("%Y%m%d"))
                        return _parse_sz_df(df, d_obj.strftime("%Y-%m-%d"))
                    except Exception:
                        return []

                with ThreadPoolExecutor(max_workers=4) as pool:
                    for fut in as_completed([pool.submit(_one_sz, d) for d in missing_sz_dates]):
                        recs.extend(fut.result())
            elif "start_date" in params and "end_date" in params:
                sorted_d = sorted(missing_sz_dates)
                cur_start = sorted_d[0]
                end_limit = sorted_d[-1]
                while cur_start <= end_limit:
                    cur_end = min(cur_start + datetime.timedelta(days=35), end_limit)
                    try:
                        df = sz_fn(start_date=cur_start.strftime("%Y%m%d"), end_date=cur_end.strftime("%Y%m%d"))
                        recs.extend(_parse_sz_df(df, cur_end.strftime("%Y-%m-%d")))
                    except Exception:
                        pass
                    cur_start = cur_end + datetime.timedelta(days=1)
            else:
                df = sz_fn()
                recs.extend(_parse_sz_df(df, bj_now().strftime("%Y-%m-%d")))
        except Exception as e:
            print(f"[SZSE Share Warn] {e}")
        return recs

    def _save_share_batch(self, records: List[tuple]):
        if not records:
            return
        with self.lock, self._conn() as conn:
            conn.executemany("""
                INSERT OR REPLACE INTO daily_share (code, trade_date, shares_yi, scale_yi, net_flow_yi)
                VALUES (?, ?, ?, NULL, NULL)
            """, records)
            conn.commit()
        self._recompute_net_flows()

    def sync_shares(self, lookback_days: int = 250):
        if self.sync_status["shares_running"]:
            return
        self.sync_status["shares_running"] = True
        self.sync_status["share_progress"] = "准备中..."
        self.sync_status["last_message"] = f"正在回补近 {lookback_days} 个交易日全市场官方份额..."
        try:
            with self._conn() as conn:
                existing_sse_dates = {
                    r["trade_date"]
                    for r in conn.execute("SELECT DISTINCT trade_date FROM daily_share WHERE code='510300'")
                }
                existing_szse_dates = {
                    r["trade_date"]
                    for r in conn.execute("SELECT DISTINCT trade_date FROM daily_share WHERE code='159915'")
                }

            target_dates = self.recent_trading_dates(lookback_days, include_today=True)
            missing_sse = [d for d in target_dates if d.strftime("%Y-%m-%d") not in existing_sse_dates]
            missing_szse = [d for d in target_dates if d.strftime("%Y-%m-%d") not in existing_szse_dates]

            discovered_names: Dict[str, str] = {}
            total_added = 0
            batch_size = 15
            total_tasks = len(missing_sse)
            done_tasks = 0

            for i in range(0, len(missing_sse), batch_size):
                chunk = missing_sse[i:i + batch_size]
                batch_recs = []
                with ThreadPoolExecutor(max_workers=4) as pool:
                    futs = [pool.submit(self._fetch_sse_day_all, d, discovered_names) for d in chunk]
                    for fut in as_completed(futs):
                        batch_recs.extend(fut.result())
                        done_tasks += 1
                if discovered_names and self.cfg.get("auto_discover_all_etfs", True):
                    self.save_discovered_etfs(discovered_names)
                if batch_recs:
                    self._save_share_batch(batch_recs)
                    total_added += len(batch_recs)
                pct = round(done_tasks / total_tasks * 100) if total_tasks else 100
                self.sync_status["share_progress"] = f"{done_tasks}/{total_tasks}日 ({pct}%)"
                self.sync_status["last_message"] = f"正在回补全市场官方份额: {done_tasks}/{total_tasks} 个交易日 ({pct}%)..."

            if missing_szse:
                self.sync_status["last_message"] = f"正在补全深交所全市场 ETF 历史份额 ({len(missing_szse)} 天)..."
                sz_recs = self._fetch_szse_range_or_days_all(missing_szse, discovered_names)
                if discovered_names and self.cfg.get("auto_discover_all_etfs", True):
                    self.save_discovered_etfs(discovered_names)
                if sz_recs:
                    self._save_share_batch(sz_recs)
                    total_added += len(sz_recs)

            self.sync_status["last_share_sync"] = bj_now().strftime("%H:%M:%S")
            self.sync_status["share_progress"] = ""
            days_in_db = self.get_share_day_count()
            _, meta_now, _ = self.get_universe()
            self.sync_status["last_message"] = (
                f"全市场份额同步完成（已归类 {len(meta_now)} 只 ETF · {days_in_db} 个交易日，本次入库 {total_added} 条）"
            )
            print(f"[Share] {self.sync_status['last_message']}")
        except Exception as e:
            self.sync_status["share_progress"] = ""
            self.sync_status["last_message"] = f"份额同步异常: {e}"
            print(f"[Share Warn] {e}")
        finally:
            self.sync_status["shares_running"] = False

    def _recompute_net_flows(self):
        _, etf_meta, _ = self.get_universe()
        with self._quote_lock:
            live_quotes = dict(self._quote_cache["data"])

        with self.lock, self._conn() as conn:
            price_map = {}
            latest_k_price = {}
            for r in conn.execute("SELECT code, trade_date, close FROM daily_kline ORDER BY trade_date ASC"):
                if r["close"] and r["close"] > 0:
                    price_map[(r["code"], r["trade_date"])] = r["close"]
                    latest_k_price[r["code"]] = r["close"]

            updates = []
            for code, m in etf_meta.items():
                tx = m["tx_code"]
                rows = conn.execute(
                    "SELECT trade_date, shares_yi FROM daily_share WHERE code=? ORDER BY trade_date ASC",
                    (code,),
                ).fetchall()
                fallback_p = latest_k_price.get(tx) or (live_quotes.get(tx, {}).get("price") or 1.0)
                prev_sh = None
                last_p = fallback_p
                for r in rows:
                    d = r["trade_date"]
                    sh = r["shares_yi"]
                    p = price_map.get((tx, d), 0.0)
                    if p > 0:
                        last_p = p
                    scale_yi = round(sh * last_p, 4)
                    flow_yi = round((sh - prev_sh) * last_p, 4) if prev_sh is not None else 0.0
                    updates.append((scale_yi, flow_yi, code, d))
                    prev_sh = sh

            if updates:
                conn.executemany(
                    "UPDATE daily_share SET scale_yi=?, net_flow_yi=? WHERE code=? AND trade_date=?",
                    updates,
                )
                conn.commit()

    def get_kline_day_count(self) -> int:
        with self._conn() as conn:
            r = conn.execute("SELECT COUNT(DISTINCT trade_date) AS c FROM daily_kline WHERE code='sh000300'").fetchone()
            return int(r["c"]) if r else 0

    def get_share_day_count(self) -> int:
        with self._conn() as conn:
            r = conn.execute("SELECT COUNT(DISTINCT trade_date) AS c FROM daily_share WHERE code='510300'").fetchone()
            return int(r["c"]) if r else 0

    def get_latest_share_date(self) -> Optional[str]:
        with self._conn() as conn:
            r = conn.execute("SELECT MAX(trade_date) AS m FROM daily_share").fetchone()
            return r["m"] if r else None

    # =========================================================
    # 5. 开机渐进式查漏补数（先补全市场份额+名录归类，再补10年日K）
    # =========================================================
    def startup_check_and_backfill(self):
        self.sync_status["last_message"] = "正在校验交易日历并发现全市场 ETF 名录..."
        if not self._trade_dates:
            self.sync_trade_calendar()

        target_k_days = int(self.cfg.get("startup_kline_days", 2500))
        target_s_days = int(self.cfg.get("startup_share_days", 250))
        top_n = int(self.cfg.get("startup_kline_top_n", 260))

        s_days = self.get_share_day_count()
        s_max = self.get_latest_share_date()
        k_days = self.get_kline_day_count()

        need_recent = True
        if s_max:
            gap = (bj_now().date() - datetime.date.fromisoformat(s_max)).days
            need_recent = gap >= 1

        if need_recent or not self._discovered_etfs:
            self.sync_shares(lookback_days=20)

        if k_days < 60:
            self.sync_klines(days=60, max_etfs=top_n)
        if k_days < min(target_k_days - 300, 2000):
            self.sync_klines(days=target_k_days, max_etfs=top_n)
        else:
            self.sync_klines(days=30, max_etfs=top_n)

        self.get_iopv_map(force=False)

        if s_days < target_s_days - 10:
            self.sync_shares(lookback_days=target_s_days)
        else:
            _, meta_now, _ = self.get_universe()
            k_now = self.get_kline_day_count()
            self.sync_status["last_message"] = (
                f"全市场 {len(meta_now)} 只 ETF 已就绪（日K {k_now} 日 · 份额 {s_days} 日，截止 {s_max}）"
            )

    # =========================================================
    # 6. 多周期指标计算与看板汇总（含 93xxxx 指数智能回退 + 成分加权）
    # =========================================================
    def _merge_live_series(self, klines: List[dict], live_q: Optional[dict]) -> List[dict]:
        series = list(klines)
        if live_q and live_q["price"] > 0:
            ld = live_q["trade_date"]
            if series and series[-1]["trade_date"] == ld:
                series[-1] = {
                    "trade_date": ld,
                    "close": live_q["price"],
                    "amount_yi": live_q["amount_yi"] or series[-1]["amount_yi"],
                }
            elif not series or ld > series[-1]["trade_date"]:
                series.append({
                    "trade_date": ld,
                    "close": live_q["price"],
                    "amount_yi": live_q["amount_yi"],
                })
        return series

    def _calc_multi_period(self, klines: List[dict], live_q: Optional[dict]):
        series = self._merge_live_series(klines, live_q)

        if not series:
            return {
                "pct_1d": live_q["pct"] if live_q else 0.0,
                "pct_3d": 0.0, "pct_5d": 0.0, "pct_wtd": 0.0, "pct_mtd": 0.0,
                "amt_1d": live_q["amount_yi"] if live_q else 0.0,
                "amt_3d": 0.0, "amt_5d": 0.0, "amt_wtd": 0.0, "amt_mtd": 0.0,
                "vol_ratio": 1.0,
            }

        latest = series[-1]
        latest_c = latest["close"]
        latest_dt = datetime.date.fromisoformat(latest["trade_date"])

        pct_1d = live_q["pct"] if live_q else (
            round((latest_c / series[-2]["close"] - 1) * 100, 2) if len(series) >= 2 and series[-2]["close"] > 0 else 0.0
        )

        base_3d = series[-4]["close"] if len(series) >= 4 else series[0]["close"]
        pct_3d = round((latest_c / base_3d - 1) * 100, 2) if base_3d > 0 else 0.0
        amt_3d = round(sum(x["amount_yi"] for x in series[-3:]), 2)

        base_5d = series[-6]["close"] if len(series) >= 6 else series[0]["close"]
        pct_5d = round((latest_c / base_5d - 1) * 100, 2) if base_5d > 0 else 0.0
        amt_5d = round(sum(x["amount_yi"] for x in series[-5:]), 2)

        monday_str = (latest_dt - datetime.timedelta(days=latest_dt.weekday())).strftime("%Y-%m-%d")
        pre_week = [x for x in series if x["trade_date"] < monday_str]
        in_week = [x for x in series if x["trade_date"] >= monday_str]
        base_w = pre_week[-1]["close"] if pre_week else in_week[0]["close"]
        pct_wtd = round((latest_c / base_w - 1) * 100, 2) if base_w > 0 else 0.0
        amt_wtd = round(sum(x["amount_yi"] for x in in_week), 2)

        month_str = latest_dt.replace(day=1).strftime("%Y-%m-%d")
        pre_month = [x for x in series if x["trade_date"] < month_str]
        in_month = [x for x in series if x["trade_date"] >= month_str]
        base_m = pre_month[-1]["close"] if pre_month else in_month[0]["close"]
        pct_mtd = round((latest_c / base_m - 1) * 100, 2) if base_m > 0 else 0.0
        amt_mtd = round(sum(x["amount_yi"] for x in in_month), 2)

        prev_20 = series[-21:-1] if len(series) > 1 else []
        avg_20 = sum(x["amount_yi"] for x in prev_20) / len(prev_20) if prev_20 else 0.0
        amt_1d = round(latest["amount_yi"], 2)
        vol_ratio = round(amt_1d / avg_20, 2) if avg_20 > 0 else 1.0

        return {
            "pct_1d": round(pct_1d, 2),
            "pct_3d": pct_3d,
            "pct_5d": pct_5d,
            "pct_wtd": pct_wtd,
            "pct_mtd": pct_mtd,
            "amt_1d": amt_1d,
            "amt_3d": amt_3d,
            "amt_5d": amt_5d,
            "amt_wtd": amt_wtd,
            "amt_mtd": amt_mtd,
            "vol_ratio": vol_ratio,
        }

    def _calc_custom_kline_period(
        self,
        klines: List[dict],
        live_q: Optional[dict],
        range_mode: str,
        n_days: int,
        start_date: str,
        end_date: str,
    ) -> dict:
        series = self._merge_live_series(klines, live_q)
        empty = {"pct": None, "amt": 0.0, "close": None, "actual_start": "", "actual_end": "", "days": 0}
        if not series:
            return empty

        if range_mode == "ndays":
            n = max(1, min(int(n_days or 1), 2500))
            if n == 1:
                latest = series[-1]
                pct = live_q["pct"] if (live_q and live_q.get("trade_date") == latest["trade_date"]) else (
                    round((latest["close"] / series[-2]["close"] - 1) * 100, 2)
                    if len(series) >= 2 and series[-2]["close"] > 0 else 0.0
                )
                return {
                    "pct": round(pct, 2),
                    "amt": round(latest["amount_yi"], 2),
                    "close": latest["close"],
                    "actual_start": latest["trade_date"],
                    "actual_end": latest["trade_date"],
                    "days": 1,
                }
            win = series[-n:]
            base_c = series[-(n + 1)]["close"] if len(series) >= n + 1 else win[0]["close"]
            pct = round((win[-1]["close"] / base_c - 1) * 100, 2) if base_c > 0 else 0.0
            return {
                "pct": pct,
                "amt": round(sum(x["amount_yi"] for x in win), 2),
                "close": win[-1]["close"],
                "actual_start": win[0]["trade_date"],
                "actual_end": win[-1]["trade_date"],
                "days": len(win),
            }

        if range_mode == "date" and start_date:
            match_idx = -1
            for i, x in enumerate(series):
                if x["trade_date"] <= start_date:
                    match_idx = i
                else:
                    break
            if match_idx < 0:
                return empty
            cur = series[match_idx]
            if live_q and cur["trade_date"] == live_q.get("trade_date") and match_idx == len(series) - 1:
                pct = round(live_q["pct"], 2)
            elif match_idx >= 1 and series[match_idx - 1]["close"] > 0:
                pct = round((cur["close"] / series[match_idx - 1]["close"] - 1) * 100, 2)
            else:
                pct = 0.0
            return {
                "pct": pct,
                "amt": round(cur["amount_yi"], 2),
                "close": cur["close"],
                "actual_start": cur["trade_date"],
                "actual_end": cur["trade_date"],
                "days": 1,
            }

        if range_mode == "range" and start_date:
            s_d = start_date
            e_d = end_date or bj_now().strftime("%Y-%m-%d")
            if s_d > e_d:
                s_d, e_d = e_d, s_d
            in_range = [x for x in series if s_d <= x["trade_date"] <= e_d]
            if not in_range:
                return empty
            pre_range = [x for x in series if x["trade_date"] < in_range[0]["trade_date"]]
            base_c = pre_range[-1]["close"] if pre_range else in_range[0]["close"]
            pct = round((in_range[-1]["close"] / base_c - 1) * 100, 2) if base_c > 0 else 0.0
            return {
                "pct": pct,
                "amt": round(sum(x["amount_yi"] for x in in_range), 2),
                "close": in_range[-1]["close"],
                "actual_start": in_range[0]["trade_date"],
                "actual_end": in_range[-1]["trade_date"],
                "days": len(in_range),
            }

        return empty

    def _calc_custom_share_period(
        self,
        sh_list: List[dict],
        range_mode: str,
        n_days: int,
        start_date: str,
        end_date: str,
        ref_start: str = "",
        ref_end: str = "",
    ) -> Tuple[float, bool]:
        if len(sh_list) < 2:
            return 0.0, False
        valid_sh = sh_list[1:]

        if range_mode == "ndays":
            n = max(1, min(int(n_days or 1), 2500))
            sub = valid_sh[-n:]
            return round(sum(x["net_flow_yi"] for x in sub), 2), bool(sub)

        if range_mode == "date" and start_date:
            target = ref_start or start_date
            for x in reversed(valid_sh):
                if x["trade_date"] == target:
                    return round(x["net_flow_yi"], 2), True
            return 0.0, False

        if range_mode == "range" and start_date:
            s_d = ref_start or start_date
            e_d = ref_end or end_date or bj_now().strftime("%Y-%m-%d")
            if s_d > e_d:
                s_d, e_d = e_d, s_d
            sub = [x for x in valid_sh if s_d <= x["trade_date"] <= e_d]
            if not sub:
                return 0.0, False
            return round(sum(x["net_flow_yi"] for x in sub), 2), True

        return 0.0, False

    def _resolve_iopv_and_premium(self, price: float, live_q: Optional[dict], fallback_info: dict):
        rt_iopv = live_q.get("rt_iopv", 0.0) if live_q else 0.0
        if rt_iopv > 0 and price > 0:
            prem = round((price - rt_iopv) / rt_iopv * 100.0, 2)
            return rt_iopv, prem, "实时IOPV"

        fb_iopv = fallback_info.get("iopv", 0.0)
        if fb_iopv > 0 and price > 0:
            prem = round((price - fb_iopv) / fb_iopv * 100.0, 2)
            return fb_iopv, prem, fallback_info.get("source", "参考净值")

        fb_prem = fallback_info.get("premium_fallback")
        if fb_prem is not None:
            return None, round(float(fb_prem), 2), fallback_info.get("source", "参考净值")

        return None, None, ""

    def _weighted_pct(self, members: List[dict], key: str, fallback: float) -> float:
        valid = [x for x in members if x.get(key) is not None]
        if not valid:
            return fallback
        w_sum = sum(max(x.get("amt_1d") or 0.0, 0.0) for x in valid)
        if w_sum > 0:
            return round(sum((x.get(key) or 0.0) * max(x.get("amt_1d") or 0.0, 0.0) for x in valid) / w_sum, 2)
        return round(sum(x.get(key) or 0.0 for x in valid) / len(valid), 2)

    def get_dashboard_snapshot(
        self,
        force: bool = False,
        next_jobs: Optional[list] = None,
        range_mode: str = "preset",
        n_days: int = 10,
        start_date: str = "",
        end_date: str = "",
    ) -> dict:
        groups, etf_meta, idx_codes = self.get_universe()
        all_tx = [m["tx_code"] for m in etf_meta.values()] + idx_codes

        quotes = self.fetch_tencent_quotes(all_tx, force=force)
        iopv_map = self.get_iopv_map(force=force)
        market_status = self.get_market_status()

        range_mode = range_mode if range_mode in ("preset", "ndays", "date", "range") else "preset"
        n_days = max(1, min(int(n_days or 10), 2500))
        start_date = (start_date or "").strip()[:10]
        end_date = (end_date or "").strip()[:10]
        if range_mode == "range" and start_date and end_date and start_date > end_date:
            start_date, end_date = end_date, start_date

        today_d = bj_now().date()
        cutoff_dt = today_d - datetime.timedelta(days=120)
        if range_mode == "ndays":
            need_cal = max(120, int(n_days * 1.65) + 30)
            cutoff_dt = min(cutoff_dt, today_d - datetime.timedelta(days=need_cal))
        elif range_mode in ("date", "range") and start_date:
            try:
                sd_obj = datetime.date.fromisoformat(start_date)
                cutoff_dt = min(cutoff_dt, sd_obj - datetime.timedelta(days=25))
            except Exception:
                range_mode = "preset"
        cutoff_date = cutoff_dt.strftime("%Y-%m-%d")

        with self._conn() as conn:
            kline_map: Dict[str, List[dict]] = {}
            for r in conn.execute(
                "SELECT code, trade_date, close, amount_yi FROM daily_kline WHERE trade_date >= ? ORDER BY trade_date ASC",
                (cutoff_date,),
            ):
                kline_map.setdefault(r["code"], []).append({
                    "trade_date": r["trade_date"],
                    "close": r["close"],
                    "amount_yi": r["amount_yi"] or 0.0,
                })

            k_bounds = conn.execute(
                "SELECT COUNT(DISTINCT trade_date) AS c, MIN(trade_date) AS mn, MAX(trade_date) AS mx FROM daily_kline WHERE code='sh000300'"
            ).fetchone()
            s_bounds = conn.execute(
                "SELECT MIN(trade_date) AS mn, MAX(trade_date) AS mx FROM daily_share WHERE code='510300'"
            ).fetchone()
            kline_days_count = int(k_bounds["c"]) if k_bounds and k_bounds["c"] else 0

            share_map: Dict[str, List[dict]] = {}
            for r in conn.execute("SELECT code, trade_date, shares_yi, scale_yi, net_flow_yi FROM daily_share ORDER BY trade_date ASC"):
                share_map.setdefault(r["code"], []).append({
                    "trade_date": r["trade_date"],
                    "shares_yi": r["shares_yi"],
                    "scale_yi": r["scale_yi"] or 0.0,
                    "net_flow_yi": r["net_flow_yi"] or 0.0,
                })

        ref_custom = self._calc_custom_kline_period(
            kline_map.get("sh000300", []), quotes.get("sh000300"), range_mode, n_days, start_date, end_date
        ) if range_mode != "preset" else {"actual_start": "", "actual_end": "", "days": 0}

        dyn_valuations = self.get_dynamic_valuations(kline_map, quotes)
        etf_rows = {}
        latest_share_date = "--"
        all_share_dates = set()
        rt_iopv_count = 0

        for code, m in etf_meta.items():
            tx = m["tx_code"]
            q = quotes.get(tx)
            k_list = kline_map.get(tx, [])
            mp = self._calc_multi_period(k_list, q)
            price = q["price"] if q else (k_list[-1]["close"] if k_list else 0.0)
            ask1 = q["ask1"] if q else price
            bid1 = q["bid1"] if q else price

            iopv, premium_pct, iopv_source = self._resolve_iopv_and_premium(price, q, iopv_map.get(code, {}))
            if iopv_source == "实时IOPV":
                rt_iopv_count += 1

            sh_list = share_map.get(code, [])
            flow_1d = flow_3d = flow_5d = flow_wtd = flow_mtd = scale_yi = 0.0
            streak = 0
            has_share = len(sh_list) >= 2
            if has_share:
                for x in sh_list[1:]:
                    all_share_dates.add(x["trade_date"])
                last_sh = sh_list[-1]
                if last_sh["trade_date"] > latest_share_date or latest_share_date == "--":
                    latest_share_date = last_sh["trade_date"]
                scale_yi = round(last_sh["scale_yi"], 2)
                flow_1d = round(last_sh["net_flow_yi"], 2)
                flow_3d = round(sum(x["net_flow_yi"] for x in sh_list[1:][-3:]), 2)
                flow_5d = round(sum(x["net_flow_yi"] for x in sh_list[1:][-5:]), 2)
                ldt = datetime.date.fromisoformat(last_sh["trade_date"])
                mon_s = (ldt - datetime.timedelta(days=ldt.weekday())).strftime("%Y-%m-%d")
                m1_s = ldt.replace(day=1).strftime("%Y-%m-%d")
                flow_wtd = round(sum(x["net_flow_yi"] for x in sh_list[1:] if x["trade_date"] >= mon_s), 2)
                flow_mtd = round(sum(x["net_flow_yi"] for x in sh_list[1:] if x["trade_date"] >= m1_s), 2)

                for x in reversed(sh_list[1:]):
                    if x["net_flow_yi"] > 0.005:
                        streak += 1
                    else:
                        break

            if range_mode != "preset":
                cm = self._calc_custom_kline_period(k_list, q, range_mode, n_days, start_date, end_date)
                cf, chs = self._calc_custom_share_period(
                    sh_list, range_mode, n_days, start_date, end_date,
                    ref_start=ref_custom["actual_start"], ref_end=ref_custom["actual_end"],
                )
                pct_custom = cm["pct"]
                amt_custom = cm["amt"]
                close_custom = cm["close"]
                flow_custom = cf
                has_share_custom = chs
            else:
                pct_custom = mp["pct_1d"]
                amt_custom = mp["amt_1d"]
                close_custom = price
                flow_custom = flow_1d
                has_share_custom = has_share

            tags = []
            if mp["vol_ratio"] >= 1.6:
                tags.append(f"放量{mp['vol_ratio']}x")
            if has_share and flow_1d > 0.2 and mp["pct_1d"] < -0.2:
                tags.append("逆势")
            if streak >= 3:
                tags.append(f"连增{streak}天")
            if premium_pct is not None and premium_pct >= 1.5:
                tags.append(f"高溢价+{premium_pct:.2f}%")
            elif premium_pct is not None and premium_pct <= -0.8:
                tags.append(f"折价{premium_pct:.2f}%")

            etf_rows[code] = {
                "code": code,
                "name": q["name"] if (q and q["name"]) else m["name"],
                "group_id": m["group_id"],
                "group_name": m["group_name"],
                "category": m["category"],
                "price": price,
                "ask1": ask1,
                "bid1": bid1,
                "iopv": iopv,
                "iopv_source": iopv_source,
                "premium_pct": premium_pct,
                "turnover_rate": q["turnover_rate"] if q else 0.0,
                **mp,
                "has_share": has_share,
                "scale_yi": scale_yi,
                "flow_1d": flow_1d,
                "flow_3d": flow_3d,
                "flow_5d": flow_5d,
                "flow_wtd": flow_wtd,
                "flow_mtd": flow_mtd,
                "pct_custom": pct_custom,
                "amt_custom": amt_custom,
                "close_custom": close_custom,
                "flow_custom": flow_custom,
                "has_share_custom": has_share_custom,
                "pe": dyn_valuations.get(m["group_id"], {}).get("pe"),
                "pe_pct": dyn_valuations.get(m["group_id"], {}).get("pe_pct"),
                "pb": dyn_valuations.get(m["group_id"], {}).get("pb"),
                "pb_pct": dyn_valuations.get(m["group_id"], {}).get("pb_pct"),
                "div_yield": dyn_valuations.get(m["group_id"], {}).get("div_yield"),
                "val_status": dyn_valuations.get(m["group_id"], {}).get("status", "合理"),
                "val_advice": dyn_valuations.get(m["group_id"], {}).get("advice", ""),
                "streak": streak,
                "linked_fund": LINKED_FUND_MAP.get(code),
                "bucket_info": ASSET_BUCKETS.get(m["group_id"], {"bucket": "satellite", "label": "卫星配置"}),
                "tags": tags,
            }

        recent_5_dates = sorted(all_share_dates)[-5:]
        heatmap_rows = []
        group_cards = []

        for g in groups:
            members = [etf_rows[c] for c, _ in g["etfs"] if c in etf_rows]
            idx_data = None
            idx_custom_pct = None
            has_valid_idx_quote = False

            for ic in (g.get("index_codes") or ([g["index_code"]] if g.get("index_code") else [])):
                iq = quotes.get(ic)
                ik = kline_map.get(ic, [])
                if (iq and iq.get("price", 0) > 0) or ik:
                    imp = self._calc_multi_period(ik, iq)
                    if range_mode != "preset":
                        icm = self._calc_custom_kline_period(ik, iq, range_mode, n_days, start_date, end_date)
                        idx_custom_pct = icm["pct"]
                        idx_point = round(icm["close"], 2) if (range_mode == "date" and icm["close"]) else (
                            round(iq["price"], 2) if iq else (round(ik[-1]["close"], 2) if ik else 0.0)
                        )
                    else:
                        idx_point = round(iq["price"], 2) if iq else (round(ik[-1]["close"], 2) if ik else 0.0)
                    if idx_point > 0:
                        has_valid_idx_quote = True
                        idx_data = {
                            "code": g["index_display"],
                            "tx_code": ic,
                            "point": idx_point,
                            "pct_1d": imp["pct_1d"],
                            "pct_3d": imp["pct_3d"],
                            "pct_5d": imp["pct_5d"],
                            "pct_wtd": imp["pct_wtd"],
                            "pct_mtd": imp["pct_mtd"],
                            "pct_custom": idx_custom_pct,
                        }
                        break

            cnt = len(members)
            w_1d = self._weighted_pct(members, "pct_1d", idx_data["pct_1d"] if idx_data else 0.0)
            w_3d = self._weighted_pct(members, "pct_3d", idx_data["pct_3d"] if idx_data else 0.0)
            w_5d = self._weighted_pct(members, "pct_5d", idx_data["pct_5d"] if idx_data else 0.0)
            w_wtd = self._weighted_pct(members, "pct_wtd", idx_data["pct_wtd"] if idx_data else 0.0)
            w_mtd = self._weighted_pct(members, "pct_mtd", idx_data["pct_mtd"] if idx_data else 0.0)

            valid_c_pcts = [x for x in members if x["pct_custom"] is not None]
            w_custom = self._weighted_pct(valid_c_pcts, "pct_custom", idx_custom_pct if idx_custom_pct is not None else 0.0) if valid_c_pcts else idx_custom_pct

            prems = [x["premium_pct"] for x in members if x["premium_pct"] is not None]
            avg_prem = round(sum(prems) / len(prems), 2) if prems else None

            amt_1d = round(sum(x["amt_1d"] for x in members), 2)
            amt_3d = round(sum(x["amt_3d"] for x in members), 2)
            amt_5d = round(sum(x["amt_5d"] for x in members), 2)
            amt_wtd = round(sum(x["amt_wtd"] for x in members), 2)
            amt_mtd = round(sum(x["amt_mtd"] for x in members), 2)
            amt_custom = round(sum(x["amt_custom"] for x in members), 2)

            scale_sum = round(sum(x["scale_yi"] for x in members), 2)
            f_1d = round(sum(x["flow_1d"] for x in members), 2)
            f_3d = round(sum(x["flow_3d"] for x in members), 2)
            f_5d = round(sum(x["flow_5d"] for x in members), 2)
            f_wtd = round(sum(x["flow_wtd"] for x in members), 2)
            f_mtd = round(sum(x["flow_mtd"] for x in members), 2)
            f_custom = round(sum(x["flow_custom"] for x in members if x["has_share_custom"]), 2)
            has_sh_custom = any(x["has_share_custom"] for x in members)

            max_vr = max((x["vol_ratio"] for x in members), default=1.0)
            has_sh = any(x["has_share"] for x in members)

            if g["category"] in ("industry", "theme") and recent_5_dates and has_sh:
                day_flows = []
                for d in recent_5_dates:
                    s_val = 0.0
                    for c, _ in g["etfs"]:
                        for item in share_map.get(c, []):
                            if item["trade_date"] == d:
                                s_val += item["net_flow_yi"]
                    day_flows.append(round(s_val, 2))
                heatmap_rows.append({"id": g["id"], "name": g["name"], "values": day_flows, "sum5": round(sum(day_flows), 2)})

            g_tags = []
            if max_vr >= 1.7:
                g_tags.append(f"放量{max_vr}x")
            if has_sh:
                ref_p1 = idx_data["pct_1d"] if (idx_data and has_valid_idx_quote) else w_1d
                if f_1d > 1.0 and ref_p1 < -0.2:
                    g_tags.append("逆势吸筹")
                elif f_1d >= 5.0:
                    g_tags.append("明显申购")
                elif f_1d <= -3.0:
                    g_tags.append("资金流出")
            if avg_prem is not None and avg_prem >= 1.8:
                g_tags.append(f"高溢价+{avg_prem:.1f}%")

            card_pct_1d = idx_data["pct_1d"] if (idx_data and has_valid_idx_quote) else w_1d
            card_pct_3d = idx_data["pct_3d"] if (idx_data and has_valid_idx_quote) else w_3d
            card_pct_5d = idx_data["pct_5d"] if (idx_data and has_valid_idx_quote) else w_5d
            card_pct_wtd = idx_data["pct_wtd"] if (idx_data and has_valid_idx_quote) else w_wtd
            card_pct_mtd = idx_data["pct_mtd"] if (idx_data and has_valid_idx_quote) else w_mtd
            card_pct_custom = (idx_data["pct_custom"] if (idx_data and has_valid_idx_quote and idx_data["pct_custom"] is not None) else w_custom)

            val_info = dyn_valuations.get(g["id"], {})
            group_cards.append({
                "id": g["id"],
                "category": g["category"],
                "name": g["name"],
                "count": cnt,
                "index": idx_data if has_valid_idx_quote else None,
                "valuation": val_info,
                "avg_premium_pct": avg_prem,
                "pct_1d": card_pct_1d,
                "pct_3d": card_pct_3d,
                "pct_5d": card_pct_5d,
                "pct_wtd": card_pct_wtd,
                "pct_mtd": card_pct_mtd,
                "pct_custom": card_pct_custom,
                "amt_1d": amt_1d,
                "amt_3d": amt_3d,
                "amt_5d": amt_5d,
                "amt_wtd": amt_wtd,
                "amt_mtd": amt_mtd,
                "amt_custom": amt_custom,
                "has_share": has_sh,
                "has_share_custom": has_sh_custom,
                "scale_yi": scale_sum,
                "flow_1d": f_1d,
                "flow_3d": f_3d,
                "flow_5d": f_5d,
                "flow_wtd": f_wtd,
                "flow_mtd": f_mtd,
                "flow_custom": f_custom,
                "tags": g_tags,
            })

        heatmap_rows.sort(key=lambda x: x["sum5"], reverse=True)

        custom_label = ""
        if range_mode == "ndays":
            custom_label = f"近{n_days}日"
        elif range_mode == "date":
            matched = ref_custom["actual_start"] or start_date
            custom_label = f"{matched[5:]}(单日)" if len(matched) == 10 else "指定单日"
        elif range_mode == "range":
            as_d = ref_custom["actual_start"] or start_date
            ae_d = ref_custom["actual_end"] or end_date
            custom_label = f"{as_d[5:]}~{ae_d[5:]}" if (len(as_d) == 10 and len(ae_d) == 10) else "自定义区间"

        return {
            "server_time": bj_now().strftime("%Y-%m-%d %H:%M:%S"),
            "market_status": market_status,
            "share_date": latest_share_date,
            "share_days_count": len(all_share_dates),
            "kline_days_count": kline_days_count,
            "rt_iopv_count": rt_iopv_count,
            "universe_count": len(etf_rows),
            "date_bounds": {
                "kline_min": k_bounds["mn"] if k_bounds and k_bounds["mn"] else "",
                "kline_max": k_bounds["mx"] if k_bounds and k_bounds["mx"] else bj_now().strftime("%Y-%m-%d"),
                "share_min": s_bounds["mn"] if s_bounds and s_bounds["mn"] else "",
                "share_max": s_bounds["mx"] if s_bounds and s_bounds["mx"] else "",
            },
            "custom_period": {
                "active": range_mode != "preset",
                "mode": range_mode,
                "n_days": n_days,
                "start_date": start_date,
                "end_date": end_date,
                "actual_start": ref_custom["actual_start"],
                "actual_end": ref_custom["actual_end"],
                "trading_days": ref_custom["days"],
                "label": custom_label,
            },
            "sync_status": self.sync_status,
            "next_jobs": next_jobs or [],
            "categories": CATEGORIES,
            "groups": group_cards,
            "valuations": BENCHMARK_VALUATIONS,
            "holdings_summary": self.get_holdings_summary(quotes, etf_meta, group_cards, dyn_valuations=dyn_valuations),
            "heatmap": {"dates": [d[5:] for d in recent_5_dates], "rows": heatmap_rows[:12]},
            "etfs": list(etf_rows.values()),
        }

    # =========================================================
    # 7. 下钻双轴趋势数据
    # =========================================================
    def _calc_window_return(self, prices: List[Optional[float]], lookback: int) -> Optional[float]:
        valid = [p for p in prices if p is not None and p > 0]
        if len(valid) < 2:
            return None
        if lookback <= 0 or lookback >= len(valid):
            base = valid[0]
        else:
            base = valid[-lookback - 1] if len(valid) > lookback else valid[0]
        return round((valid[-1] / base - 1.0) * 100.0, 2) if base > 0 else None

    def _build_summary_metrics(
        self,
        all_dates: List[str],
        kline_count: int,
        all_prices: List[Optional[float]],
        all_shares: List[Optional[float]],
        all_flows: List[float],
        all_scales: List[float],
    ) -> dict:
        valid_pos = [i for i in range(len(all_dates)) if all_shares[i] is not None]
        ret_info = {
            "ret_1y": self._calc_window_return(all_prices, 250) if kline_count >= 200 else None,
            "ret_3y": self._calc_window_return(all_prices, 750) if kline_count >= 650 else None,
            "ret_5y": self._calc_window_return(all_prices, 1250) if kline_count >= 1100 else None,
            "ret_10y": self._calc_window_return(all_prices, 2500) if kline_count >= 2000 else None,
            "date_start": all_dates[0] if all_dates else "--",
            "date_end": all_dates[-1] if all_dates else "--",
        }
        if len(valid_pos) < 2:
            return {
                "has_share": False,
                "share_days": len(valid_pos),
                "history_days": kline_count,
                "flow_1d": None, "flow_5d": None, "flow_30d": None,
                "flow_60d": None, "flow_120d": None, "flow_250d": None,
                "rank_5d": None, "scale_yi": None, "pct_scale": None,
                "streak_days": 0, "streak_type": "flat",
                **ret_info,
            }

        flow_days = valid_pos[1:]
        v_flows = [all_flows[i] for i in flow_days]
        last_i = flow_days[-1]
        scale_yi = round(all_scales[last_i], 2) if all_scales[last_i] else 0.0
        f1 = round(v_flows[-1], 2)
        f5 = round(sum(v_flows[-5:]), 2)
        f30 = round(sum(v_flows[-30:]), 2) if len(v_flows) >= 5 else None
        f60 = round(sum(v_flows[-60:]), 2) if len(v_flows) >= 35 else None
        f120 = round(sum(v_flows[-120:]), 2) if len(v_flows) >= 70 else None
        f250 = round(sum(v_flows[-250:]), 2) if len(v_flows) >= 150 else None

        roll5 = [sum(v_flows[k - 4:k + 1]) for k in range(4, len(v_flows))]
        rank_5d = round(sum(1 for v in roll5 if v <= f5) / len(roll5) * 100) if roll5 else None

        streak = 0
        stype = "flat"
        if v_flows[-1] > 0.005:
            stype = "up"
            for v in reversed(v_flows):
                if v > 0.005:
                    streak += 1
                else:
                    break
        elif v_flows[-1] < -0.005:
            stype = "down"
            for v in reversed(v_flows):
                if v < -0.005:
                    streak += 1
                else:
                    break

        return {
            "has_share": True,
            "share_days": len(valid_pos),
            "history_days": kline_count,
            "flow_1d": f1,
            "flow_5d": f5,
            "flow_30d": f30,
            "flow_60d": f60,
            "flow_120d": f120,
            "flow_250d": f250,
            "rank_5d": rank_5d,
            "scale_yi": scale_yi,
            "pct_scale": round(f1 / scale_yi * 100, 2) if scale_yi > 0 else 0.0,
            "streak_days": streak,
            "streak_type": stype,
            **ret_info,
        }

    def get_detail(self, kind: str, key: str, days: int = 250) -> dict:
        groups, etf_meta, _ = self.get_universe()
        with self._conn() as conn:
            if kind == "etf":
                m = etf_meta.get(key)
                if not m:
                    return {"error": "未找到该 ETF"}
                k_rows = conn.execute(
                    "SELECT trade_date, close, amount_yi FROM daily_kline WHERE code=? ORDER BY trade_date ASC",
                    (m["tx_code"],),
                ).fetchall()
                k_by_d = {r["trade_date"]: {"close": r["close"], "amount_yi": round(r["amount_yi"] or 0.0, 2)} for r in k_rows}
                s_rows = {
                    r["trade_date"]: {
                        "shares_yi": r["shares_yi"],
                        "scale_yi": r["scale_yi"] or 0.0,
                        "net_flow_yi": r["net_flow_yi"] or 0.0,
                    }
                    for r in conn.execute("SELECT trade_date, shares_yi, scale_yi, net_flow_yi FROM daily_share WHERE code=?", (key,))
                }
                all_dates = sorted(set(k_by_d.keys()) | set(s_rows.keys()))
                all_prices = [k_by_d[d]["close"] if d in k_by_d else None for d in all_dates]
                all_amounts = [k_by_d[d]["amount_yi"] if d in k_by_d else 0.0 for d in all_dates]
                all_shares = [round(s_rows[d]["shares_yi"], 2) if d in s_rows else None for d in all_dates]
                all_scales = [round(s_rows[d]["scale_yi"], 2) if d in s_rows else 0.0 for d in all_dates]
                all_flows = [round(s_rows[d]["net_flow_yi"], 2) if d in s_rows else 0.0 for d in all_dates]

                summary = self._build_summary_metrics(all_dates, len(k_rows), all_prices, all_shares, all_flows, all_scales)
                cut = len(all_dates) if (days <= 0 or days >= len(all_dates)) else days
                return {
                    "title": f"{m['name']} ({key})",
                    "category_label": f"{m['group_name']} · 单只 ETF",
                    "subtitle": f"数据区间 {summary['date_start']} ~ {summary['date_end']}（日K {len(k_rows)} 个交易日，官方份额已落库 {summary['share_days']} 日）",
                    "price_label": "ETF 收盘价",
                    "requested_days": days,
                    "summary": summary,
                    "dates": all_dates[-cut:],
                    "prices": all_prices[-cut:],
                    "amounts": all_amounts[-cut:],
                    "shares": all_shares[-cut:],
                    "flows": all_flows[-cut:],
                    "constituent_codes": [],
                }

            g = next((x for x in groups if x["id"] == key), None)
            if not g:
                return {"error": "未找到该板块"}
            codes = [c for c, _ in g["etfs"]]
            tx_codes = [etf_meta[c]["tx_code"] for c in codes if c in etf_meta]

            ref_code = ""
            for ic in (g.get("index_codes") or ([g["index_code"]] if g.get("index_code") else [])):
                if ic:
                    cnt_r = conn.execute("SELECT COUNT(1) AS c FROM daily_kline WHERE code=?", (ic,)).fetchone()["c"]
                    if cnt_r > 0:
                        ref_code = ic
                        break
            if not ref_code and tx_codes:
                ref_code = tx_codes[0]

            price_label = f"{g['name']}指数点位" if (g.get("index_code") and ref_code.startswith(("sh000", "sh930", "sh931", "sh932", "sz399", "bj899"))) else "代表ETF价格"
            ref_rows = conn.execute(
                "SELECT trade_date, close FROM daily_kline WHERE code=? ORDER BY trade_date ASC",
                (ref_code,),
            ).fetchall() if ref_code else []

            price_by_d = {r["trade_date"]: r["close"] for r in ref_rows}
            amt_by_d, sh_by_d, sc_by_d, fl_by_d = {}, {}, {}, {}
            if tx_codes:
                sub_tx = tx_codes[:40]
                ph = ",".join("?" * len(sub_tx))
                for r in conn.execute(
                    f"SELECT trade_date, SUM(amount_yi) AS s_amt FROM daily_kline WHERE code IN ({ph}) GROUP BY trade_date",
                    sub_tx,
                ):
                    amt_by_d[r["trade_date"]] = round(r["s_amt"] or 0.0, 2)
            if codes:
                for i in range(0, len(codes), 80):
                    ch = codes[i:i + 80]
                    ph = ",".join("?" * len(ch))
                    for r in conn.execute(
                        f"""SELECT trade_date, SUM(shares_yi) AS s_sh, SUM(scale_yi) AS s_sc, SUM(net_flow_yi) AS s_fl
                            FROM daily_share WHERE code IN ({ph}) GROUP BY trade_date""",
                        ch,
                    ):
                        d_k = r["trade_date"]
                        sh_by_d[d_k] = round(sh_by_d.get(d_k, 0.0) + (r["s_sh"] or 0.0), 2)
                        sc_by_d[d_k] = round(sc_by_d.get(d_k, 0.0) + (r["s_sc"] or 0.0), 2)
                        fl_by_d[d_k] = round(fl_by_d.get(d_k, 0.0) + (r["s_fl"] or 0.0), 2)

            all_dates = sorted(set(price_by_d.keys()) | set(sh_by_d.keys()))
            all_prices = [price_by_d.get(d) for d in all_dates]
            all_amounts = [amt_by_d.get(d, 0.0) for d in all_dates]
            all_shares = [sh_by_d.get(d) for d in all_dates]
            all_scales = [sc_by_d.get(d, 0.0) for d in all_dates]
            all_flows = [fl_by_d.get(d, 0.0) for d in all_dates]

            summary = self._build_summary_metrics(all_dates, len(ref_rows), all_prices, all_shares, all_flows, all_scales)
            cut = len(all_dates) if (days <= 0 or days >= len(all_dates)) else days
            cat_name = next((c["name"] for c in CATEGORIES if c["id"] == g["category"]), "")
            return {
                "title": f"{g['name']} {g.get('index_display', '')}".strip(),
                "category_label": f"{cat_name} | 全市场共 {len(codes)} 只 ETF",
                "subtitle": f"数据区间 {summary['date_start']} ~ {summary['date_end']}（日K {ref_rows and len(ref_rows) or 0} 个交易日，官方份额已落库 {summary['share_days']} 日） | 蓝虚线={price_label}",
                "price_label": price_label,
                "requested_days": days,
                "summary": summary,
                "dates": all_dates[-cut:],
                "prices": all_prices[-cut:],
                "amounts": all_amounts[-cut:],
                "shares": all_shares[-cut:],
                "flows": all_flows[-cut:],
                "constituent_codes": codes,
            }



    # =========================================================
    # 9. 我的持仓管理与智能加减仓评判系统（v2.3）
    # =========================================================
    def get_user_holdings(self) -> List[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT code, cost_price, shares, buy_date, notes, updated_at FROM user_holdings ORDER BY updated_at DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def save_user_holding(self, code: str, cost_price: float, shares: float, buy_date: str = "", notes: str = "") -> dict:
        c = str(code).strip().zfill(6)
        if not c.isdigit() or len(c) != 6:
            return {"ok": False, "message": "基金代码必须为6位数字"}
        cp = max(float(cost_price or 0.0), 0.0001)
        sh = max(float(shares or 0.0), 1.0)
        now_s = bj_now().strftime("%Y-%m-%d %H:%M:%S")
        bd = (buy_date or bj_now().strftime("%Y-%m-%d")).strip()[:10]
        nt = str(notes or "").strip()

        with self.lock, self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_holdings (code, cost_price, shares, buy_date, notes, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (c, cp, sh, bd, nt, now_s))
            conn.commit()
        return {"ok": True, "code": c, "cost_price": cp, "shares": sh, "message": f"持仓 {c} 保存成功"}

    def delete_user_holding(self, code: str) -> dict:
        c = str(code).strip().zfill(6)
        with self.lock, self._conn() as conn:
            conn.execute("DELETE FROM user_holdings WHERE code=?", (c,))
            conn.commit()
        return {"ok": True, "code": c, "message": f"持仓 {c} 已删除"}

    def evaluate_single_holding(
        self,
        code: str,
        cost_price: float,
        shares: float,
        live_q: Optional[dict],
        etf_meta: dict,
        valuation_info: dict,
        flow_5d: float,
    ) -> dict:
        m = etf_meta.get(code, {})
        name = (live_q and live_q.get("name")) or m.get("name") or f"ETF-{code}"
        group_id = m.get("group_id", "")
        group_name = m.get("group_name", "其他方向")
        cur_price = (live_q and live_q.get("price")) or 0.0
        prem = (live_q and live_q.get("premium_pct"))

        cost_val = round(cost_price * shares, 2)
        market_val = round(cur_price * shares, 2) if cur_price > 0 else cost_val
        pnl = round(market_val - cost_val, 2)
        pnl_pct = round((cur_price / cost_price - 1.0) * 100.0, 2) if (cost_price > 0 and cur_price > 0) else 0.0

        pe_pct = valuation_info.get("pe_pct")
        val_status = valuation_info.get("status", "合理")

        # 智能加减仓综合决策算法
        action = "持有"
        action_level = "info"  # success (加仓) | danger (减仓/止盈) | warning (高溢价预警) | info (持有)
        reasons = []

        # 1. 减仓 / 止盈场景判断
        if pnl_pct >= 28.0:
            action = "分批止盈"
            action_level = "danger"
            reasons.append(f"浮盈达+{pnl_pct:.1f}%，超额收益显著，建议先止盈1/3或收回本金")
        elif pnl_pct >= 18.0 and pe_pct is not None and pe_pct >= 75.0:
            action = "分批减仓"
            action_level = "danger"
            reasons.append(f"浮盈+{pnl_pct:.1f}%且板块PE处于高分位({pe_pct}%)，防范均值回归回调")
        elif prem is not None and prem >= 2.0:
            action = "高溢价减仓"
            action_level = "warning"
            reasons.append(f"场内溢价达+{prem:.2f}%过高，警惕溢价平价挤压，建议逢高抛出或套利")
        # 2. 加仓 / 网格低吸场景判断
        elif pnl_pct <= -10.0 and pe_pct is not None and pe_pct <= 35.0:
            action = "网格加仓"
            action_level = "success"
            reasons.append(f"处于低估区间(PE分位{pe_pct}%)且浮亏{pnl_pct:.1f}%，安全垫充足，建议金字塔加仓1~2份拉低均价")
        elif pnl_pct <= -6.0 and "极度低估" in val_status:
            action = "积极补仓"
            action_level = "success"
            reasons.append(f"板块处于极度低估期({val_status})，浮亏达补仓区间，建议分步低吸")
        elif pnl_pct >= -3.0 and pnl_pct <= 4.0 and pe_pct is not None and pe_pct <= 25.0 and flow_5d > 1.0:
            action = "可加仓布局"
            action_level = "success"
            reasons.append(f"估值处于历史后25%低位，且5日主力净流入+{flow_5d:.1f}亿，顺势建仓")
        elif pnl_pct <= -18.0 and (pe_pct is None or pe_pct > 60.0):
            action = "谨慎观望"
            action_level = "warning"
            reasons.append(f"深度浮亏{pnl_pct:.1f}%但所属方向估值并未见底，不盲目接飞刀，等待右侧企稳")
        else:
            action = "耐心持有"
            action_level = "info"
            reasons.append(f"盈亏幅度({pnl_pct:+.1f}%)与估值({val_status})均在正常波动区间，耐心持有待轮动")

        return {
            "code": code,
            "name": name,
            "group_id": group_id,
            "group_name": group_name,
            "current_price": cur_price,
            "cost_price": cost_price,
            "shares": shares,
            "cost_value": cost_val,
            "market_value": market_val,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "premium_pct": prem,
            "pe": valuation_info.get("pe"),
            "pe_pct": pe_pct,
            "pb": valuation_info.get("pb"),
            "val_status": val_status,
            "action": action,
            "action_level": action_level,
            "reasons": reasons,
        }

    def get_holdings_summary(self, quotes: dict, etf_meta: dict, groups: list, dyn_valuations: Optional[dict] = None) -> dict:
        holdings = self.get_user_holdings()
        dyn_val = dyn_valuations or {g["id"]: g.get("valuation", {}) for g in groups}
        val_map = {g["id"]: dyn_val.get(g["id"], {}) for g in groups}
        
        items = []
        total_market_val = 0.0
        total_cost_val = 0.0

        for h in holdings:
            code = h["code"]
            m = etf_meta.get(code, {})
            gid = m.get("group_id", "")
            tx = m.get("tx_code", "sh" + code)
            q = quotes.get(tx)
            v_info = val_map.get(gid, {})

            # 提取所属分组的 5 日净流
            g_hit = next((x for x in groups if x["id"] == gid), None)
            f5 = float(g_hit.get("flow_5d") or 0.0) if g_hit else 0.0

            item = self.evaluate_single_holding(
                code=code,
                cost_price=float(h["cost_price"]),
                shares=float(h["shares"]),
                live_q=q,
                etf_meta=etf_meta,
                valuation_info=v_info,
                flow_5d=f5,
            )
            item["buy_date"] = h.get("buy_date", "")
            item["notes"] = h.get("notes", "")
            total_market_val += item["market_value"]
            total_cost_val += item["cost_value"]
            items.append(item)

        total_market_val = round(total_market_val, 2)
        total_cost_val = round(total_cost_val, 2)
        total_pnl = round(total_market_val - total_cost_val, 2)
        total_pnl_pct = round((total_market_val / total_cost_val - 1.0) * 100.0, 2) if total_cost_val > 0 else 0.0

        for it in items:
            it["weight_pct"] = round(it["market_value"] / total_market_val * 100.0, 2) if total_market_val > 0 else 0.0

        items.sort(key=lambda x: x["market_value"], reverse=True)
        bucket_totals = {"defensive": 0.0, "core_broad": 0.0, "hedge": 0.0, "satellite": 0.0}
        bucket_labels = {
            "defensive": "防御底仓(红利/债/货基)",
            "core_broad": "核心宽基(300/50/A500/500)",
            "hedge": "避险对冲(黄金/商品)",
            "satellite": "进攻卫星(科技/行业/QDII)",
        }
        weighted_pe_pct_num = 0.0
        weighted_pe_pct_den = 0.0
        for it in items:
            b_key = (ASSET_BUCKETS.get(it.get("group_id", "")) or {}).get("bucket", "satellite")
            it["bucket"] = b_key
            it["linked_fund"] = LINKED_FUND_MAP.get(it["code"])
            # 3~5档分批低吸参考价位（基于成本价与现价回撤）
            ref_base = it["current_price"] if it["current_price"] > 0 else it["cost_price"]
            it["batch_levels"] = [
                {"step": "第1档(-3%)", "price": round(ref_base * 0.97, 3), "weight": "20%"},
                {"step": "第2档(-6%)", "price": round(ref_base * 0.94, 3), "weight": "30%"},
                {"step": "第3档(-10%)", "price": round(ref_base * 0.90, 3), "weight": "50%"},
            ]
            bucket_totals[b_key] = round(bucket_totals.get(b_key, 0.0) + it["market_value"], 2)
            if it.get("pe_pct") is not None and it["market_value"] > 0:
                weighted_pe_pct_num += float(it["pe_pct"]) * it["market_value"]
                weighted_pe_pct_den += it["market_value"]

        allocation = []
        for b_key, val_amt in bucket_totals.items():
            pct_w = round(val_amt / total_market_val * 100.0, 1) if total_market_val > 0 else 0.0
            allocation.append({
                "key": b_key,
                "label": bucket_labels[b_key],
                "market_value": round(val_amt, 2),
                "weight_pct": pct_w,
            })

        portfolio_pe_pct = round(weighted_pe_pct_num / weighted_pe_pct_den, 1) if weighted_pe_pct_den > 0 else None
        max_single_weight = max((x.get("weight_pct") or 0.0) for x in items) if items else 0.0
        risk_warnings = []
        if max_single_weight >= 35.0:
            risk_warnings.append(f"单只标的仓位达 {max_single_weight:.1f}%，注意集中度回撤风险")
        sat_w = bucket_totals["satellite"] / total_market_val * 100.0 if total_market_val > 0 else 0.0
        def_w = (bucket_totals["defensive"] + bucket_totals["hedge"]) / total_market_val * 100.0 if total_market_val > 0 else 0.0
        if sat_w >= 65.0:
            risk_warnings.append(f"进攻卫星仓位占比 {sat_w:.1f}% 偏高，建议搭配红利低波/固收/黄金底仓平衡波动")
        if total_market_val > 0 and def_w < 15.0:
            risk_warnings.append(f"防御与对冲仓位仅 {def_w:.1f}%，震荡市抗跌垫偏薄")

        return {
            "total_market_value": total_market_val,
            "total_cost_value": total_cost_val,
            "total_pnl": total_pnl,
            "total_pnl_pct": total_pnl_pct,
            "holdings_count": len(items),
            "portfolio_pe_pct": portfolio_pe_pct,
            "allocation": allocation,
            "risk_warnings": risk_warnings,
            "trade_logs": self.get_trade_logs(30),
            "items": items,
        }

    # =========================================================
    # 8. 午盘 / 尾盘复盘快照留存与投资机会研判（v2.2）
    # =========================================================
    def capture_session_snapshot(self, phase: str, snapshot: Optional[dict] = None) -> int:
        """
        固化午盘（11:32）或尾盘/收盘（15:03+）关键截面数据，用于盘中/盘后复盘对比。
        phase: "am" (上午半日复盘) | "pm" (全天收盘复盘)
        """
        if phase not in ("am", "pm"):
            return 0
        snap = snapshot or self.get_dashboard_snapshot(force=False)
        session_date = bj_now().strftime("%Y-%m-%d")
        captured_at = bj_now().strftime("%Y-%m-%d %H:%M:%S")
        rows = []

        for g in snap.get("groups", []):
            rows.append((
                session_date, phase, "group", g["id"],
                float(g["index"]["point"]) if g.get("index") else 0.0,
                float(g.get("pct_1d") or 0.0),
                float(g.get("amt_1d") or 0.0),
                1.0,
                float(g.get("avg_premium_pct")) if g.get("avg_premium_pct") is not None else None,
                captured_at,
            ))

        for x in snap.get("etfs", []):
            rows.append((
                session_date, phase, "etf", x["code"],
                float(x.get("price") or 0.0),
                float(x.get("pct_1d") or 0.0),
                float(x.get("amt_1d") or 0.0),
                float(x.get("vol_ratio") or 1.0),
                float(x.get("premium_pct")) if x.get("premium_pct") is not None else None,
                captured_at,
            ))

        if not rows:
            return 0
        with self.lock, self._conn() as conn:
            conn.executemany("""
                INSERT OR REPLACE INTO intraday_snapshots
                (session_date, session_phase, target_type, target_key, price, pct_chg, amount_yi, vol_ratio, premium_pct, captured_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rows)
            conn.commit()
        print(f"[Review Snapshot] 已固化 {session_date} [{phase.upper()}] 复盘快照 {len(rows)} 条")
        return len(rows)

    def _auto_phase_for_review(self) -> str:
        """
        智能判断当前适合展示哪一档复盘：
        - 交易日 11:30 ~ 13:05（午间休市前后）：默认展示「上午半日复盘(am)」
        - 交易日 15:00 后或非交易日：默认展示「全天收盘复盘(pm)」
        - 早盘交易中：若今日已有午盘快照则看午盘，否则看最近一个全天收盘快照
        """
        now = bj_now()
        t = now.time()
        is_td = self.is_trading_day(now.date())
        if is_td and datetime.time(11, 25) <= t <= datetime.time(13, 10):
            return "am"
        return "pm"

    def _score_investment_candidates(
        self,
        groups: List[dict],
        etfs: List[dict],
        am_map: Dict[Tuple[str, str], dict],
        phase: str,
    ) -> dict:
        """
        基于多维量化规则输出可关注/可跟踪标的（仅供参考，不构成投资建议）：
        - 资金吸筹 + 放量确认 + 折溢价安全过滤（剔除高溢价 >= +1.5% 追高风险品种）
        - 区分「短线动能关注（放量+趋势/午后延续）」与「中线资金吸筹（连增/逆势净申购+低溢价）」
        """
        focus_groups = []
        for g in groups:
            if g.get("category") in ("bond",):
                continue
            p1 = float(g.get("pct_1d") or 0.0)
            p5 = float(g.get("pct_5d") or 0.0)
            f1 = float(g.get("flow_1d") or 0.0)
            f5 = float(g.get("flow_5d") or 0.0)
            amt1 = float(g.get("amt_1d") or 0.0)
            prem = g.get("avg_premium_pct")

            am_rec = am_map.get(("group", g["id"]))
            am_pct = float(am_rec["pct_chg"] or 0.0) if am_rec else None
            am_amt = float(am_rec["amount_yi"] or 0.0) if am_rec else None
            pm_delta_pct = round(p1 - am_pct, 2) if (phase == "pm" and am_pct is not None) else None

            reasons = []
            score = 0.0
            style = "观察池"

            # 1. 资金流入信号
            if f5 > 3.0 and f1 > 0:
                score += min(35.0, f5 * 1.4)
                reasons.append(f"5日净申购+{f5:.1f}亿")
                style = "资金吸筹"
            elif f1 > 1.5:
                score += min(22.0, f1 * 1.6)
                reasons.append(f"今日净申购+{f1:.1f}亿")

            # 2. 价格趋势与午后延续性
            if phase == "pm" and pm_delta_pct is not None and pm_delta_pct >= 0.4 and p1 > 0:
                score += min(25.0, pm_delta_pct * 12.0)
                reasons.append(f"午后走强+{pm_delta_pct:.2f}%")
                style = "强势延续"
            elif p1 >= 0.8 and p5 > 0:
                score += min(22.0, p1 * 6.0)
                reasons.append(f"单日涨{p1:+.2f}%·5日{p5:+.2f}%")
                style = "强势延续"
            elif f1 > 0.8 and p1 < -0.15:
                score += 20.0
                reasons.append(f"逆势吸筹(涨跌{p1:+.2f}%)")
                style = "逆势低吸"

            # 3. 流动性与折溢价风控
            if amt1 >= 15.0:
                score += 10.0
                reasons.append(f"成交活跃{amt1:.1f}亿")
            if prem is not None:
                if prem >= 1.5:
                    score -= 25.0
                    reasons.append(f"高溢价+{prem:.2f}%慎追")
                elif prem <= -0.3:
                    score += 8.0
                    reasons.append(f"折价{prem:.2f}%具安全边际")

            if score >= 18.0 and (prem is None or prem < 2.0):
                focus_groups.append({
                    "id": g["id"],
                    "name": g["name"],
                    "category": g["category"],
                    "score": round(score, 1),
                    "style": style,
                    "pct_1d": p1,
                    "pct_5d": p5,
                    "amt_1d": amt1,
                    "flow_1d": f1,
                    "flow_5d": f5,
                    "avg_premium_pct": prem,
                    "am_pct": am_pct,
                    "am_amt": am_amt,
                    "pm_delta_pct": pm_delta_pct,
                    "reasons": reasons[:3],
                })

        focus_groups.sort(key=lambda x: x["score"], reverse=True)

        focus_etfs = []
        for x in etfs:
            if x.get("category") in ("bond",):
                continue
            prem = x.get("premium_pct")
            if prem is not None and prem >= 1.5:
                continue  # 过滤高溢价追高标的
            amt1 = float(x.get("amt_1d") or 0.0)
            if amt1 < 1.5:
                continue  # 过滤流动性过弱标的

            p1 = float(x.get("pct_1d") or 0.0)
            p5 = float(x.get("pct_5d") or 0.0)
            vr = float(x.get("vol_ratio") or 1.0)
            f1 = float(x.get("flow_1d") or 0.0)
            f5 = float(x.get("flow_5d") or 0.0)
            streak = int(x.get("streak") or 0)

            am_rec = am_map.get(("etf", x["code"]))
            am_pct = float(am_rec["pct_chg"] or 0.0) if am_rec else None
            pm_delta_pct = round(p1 - am_pct, 2) if (phase == "pm" and am_pct is not None) else None

            score = 0.0
            reasons = []
            tag = "均衡关注"

            if vr >= 1.5 and p1 > 0.3:
                score += min(28.0, vr * 10.0 + p1 * 4.0)
                reasons.append(f"放量{vr:.2f}x·涨{p1:+.2f}%")
                tag = "放量突破"
            if f5 > 1.0 and f1 > 0:
                score += min(26.0, f5 * 2.2)
                reasons.append(f"5日净流+{f5:.1f}亿")
                tag = "资金吸筹"
            if streak >= 2:
                score += min(16.0, streak * 5.0)
                reasons.append(f"份额连增{streak}天")
            if f1 > 0.3 and p1 < -0.2:
                score += 18.0
                reasons.append(f"逆势净申购+{f1:.2f}亿")
                tag = "逆势低吸"
            if phase == "pm" and pm_delta_pct is not None and pm_delta_pct >= 0.5 and p1 > 0:
                score += min(20.0, pm_delta_pct * 10.0)
                reasons.append(f"午后拉升+{pm_delta_pct:.2f}%")
                tag = "尾盘强势"
            if prem is not None and prem <= -0.3:
                score += 8.0
                reasons.append(f"折价{prem:.2f}%")

            if score >= 20.0:
                focus_etfs.append({
                    "code": x["code"],
                    "name": x["name"],
                    "group_name": x["group_name"],
                    "price": x.get("price"),
                    "ask1": x.get("ask1"),
                    "premium_pct": prem,
                    "pct_1d": p1,
                    "pct_5d": p5,
                    "amt_1d": amt1,
                    "vol_ratio": vr,
                    "flow_1d": f1,
                    "flow_5d": f5,
                    "streak": streak,
                    "pm_delta_pct": pm_delta_pct,
                    "score": round(score, 1),
                    "tag": tag,
                    "reasons": reasons[:3],
                })

        focus_etfs.sort(key=lambda x: x["score"], reverse=True)
        return {
            "groups": focus_groups[:8],
            "etfs": focus_etfs[:12],
        }

    def get_session_review(self, phase: str = "auto", session_date: str = "") -> dict:
        """
        生成午盘复盘 (phase="am") 或全天收盘复盘 (phase="pm") 报告。
        若尚未触发定时快照，则自动用当前盘面/历史库实时生成一份即时复盘，确保随时可看。
        """
        snap = self.get_dashboard_snapshot(force=False)
        chosen_phase = phase if phase in ("am", "pm") else self._auto_phase_for_review()
        target_date = (session_date or "").strip()[:10]

        with self._conn() as conn:
            if not target_date:
                r = conn.execute(
                    "SELECT MAX(session_date) AS sd FROM intraday_snapshots WHERE session_phase=?",
                    (chosen_phase,),
                ).fetchone()
                target_date = r["sd"] if (r and r["sd"]) else bj_now().strftime("%Y-%m-%d")

            am_rows = conn.execute(
                "SELECT * FROM intraday_snapshots WHERE session_date=? AND session_phase='am'",
                (target_date,),
            ).fetchall()
            pm_rows = conn.execute(
                "SELECT * FROM intraday_snapshots WHERE session_date=? AND session_phase='pm'",
                (target_date,),
            ).fetchall()

        am_map = {(r["target_type"], r["target_key"]): dict(r) for r in am_rows}
        pm_map = {(r["target_type"], r["target_key"]): dict(r) for r in pm_rows}

        has_saved_snapshot = bool(pm_rows if chosen_phase == "pm" else am_rows)
        if not has_saved_snapshot and snap.get("groups"):
            # 若当日该时段快照尚未落库，自动保存一份即时截面，方便对比
            self.capture_session_snapshot(chosen_phase, snap)
            with self._conn() as conn:
                if chosen_phase == "am":
                    am_rows = conn.execute(
                        "SELECT * FROM intraday_snapshots WHERE session_date=? AND session_phase='am'",
                        (target_date,),
                    ).fetchall()
                    am_map = {(r["target_type"], r["target_key"]): dict(r) for r in am_rows}
                else:
                    pm_rows = conn.execute(
                        "SELECT * FROM intraday_snapshots WHERE session_date=? AND session_phase='pm'",
                        (target_date,),
                    ).fetchall()
                    pm_map = {(r["target_type"], r["target_key"]): dict(r) for r in pm_rows}

        groups = snap.get("groups", [])
        etfs = snap.get("etfs", [])

        # 板块涨跌与资金汇总
        by_pct = sorted(groups, key=lambda x: x.get("pct_1d") or 0.0, reverse=True)
        top_gainers = by_pct[:5]
        top_losers = list(reversed(by_pct[-5:])) if len(by_pct) >= 5 else []

        with_share_g = [g for g in groups if g.get("has_share")]
        by_flow = sorted(with_share_g, key=lambda x: x.get("flow_1d") or 0.0, reverse=True)
        top_inflow = [g for g in by_flow if (g.get("flow_1d") or 0.0) > 0][:5]
        top_outflow = [g for g in reversed(by_flow) if (g.get("flow_1d") or 0.0) < 0][:5]

        total_amt = round(sum(x.get("amt_1d") or 0.0 for x in groups), 2)
        total_flow_1d = round(sum(x.get("flow_1d") or 0.0 for x in with_share_g), 2)
        up_groups_cnt = sum(1 for g in groups if (g.get("pct_1d") or 0.0) > 0)

        # 上午 vs 全天对比（下午复盘时展示午后变化）
        am_vs_pm = []
        if chosen_phase == "pm" and am_map:
            for g in groups:
                rec = am_map.get(("group", g["id"]))
                if rec:
                    am_p = float(rec["pct_chg"] or 0.0)
                    pm_p = float(g.get("pct_1d") or 0.0)
                    am_a = float(rec["amount_yi"] or 0.0)
                    pm_a = float(g.get("amt_1d") or 0.0)
                    am_vs_pm.append({
                        "id": g["id"],
                        "name": g["name"],
                        "am_pct": round(am_p, 2),
                        "pm_pct": round(pm_p, 2),
                        "pm_shift_pct": round(pm_p - am_p, 2),
                        "am_amt": round(am_a, 1),
                        "pm_amt": round(pm_a, 1),
                    })
            am_vs_pm.sort(key=lambda x: abs(x["pm_shift_pct"]), reverse=True)

        candidates = self._score_investment_candidates(groups, etfs, am_map, chosen_phase)

        phase_title = "上午半日复盘（午间休市）" if chosen_phase == "am" else "全天收盘复盘（盘后总结）"
        summary_line = (
            f"{target_date} {phase_title}：监控 {len(groups)} 个方向中 {up_groups_cnt} 个上涨，"
            f"代表 ETF 合计成交 {total_amt:.1f} 亿"
            + (f"，最新份额日合计净申购 {total_flow_1d:+.2f} 亿" if with_share_g else "")
            + ("（已对比上午半日截面）" if (chosen_phase == "pm" and am_map) else "")
        )

        return {
            "session_date": target_date,
            "phase": chosen_phase,
            "phase_title": phase_title,
            "has_saved_snapshot": has_saved_snapshot,
            "has_am_comparison": bool(chosen_phase == "pm" and am_map),
            "has_pm_snapshot": bool(pm_rows),
            "summary_line": summary_line,
            "metrics": {
                "total_groups": len(groups),
                "up_groups": up_groups_cnt,
                "total_amt_yi": total_amt,
                "total_flow_1d_yi": total_flow_1d,
                "share_date": snap.get("share_date") or "--",
            },
            "top_gainers": top_gainers,
            "top_losers": top_losers,
            "top_inflow": top_inflow,
            "top_outflow": top_outflow,
            "am_vs_pm": am_vs_pm[:8],
            "candidates": candidates,
            "disclaimer": "以下标的基于盘面涨跌、成交放量、官方份额净申购及折溢价规则自动筛选，仅作研究与盯盘参考，不构成投资建议。",
        }


    def get_dynamic_valuations(self, kline_map: Dict[str, List[dict]], quotes: dict) -> Dict[str, dict]:
        """
        基于基准估值 + 标的/指数近1年相对高低位动态微调 PE/PB 历史分位数，使估值随市场行情滚动。
        """
        dyn = {}
        for gid, base in BENCHMARK_VALUATIONS.items():
            item = dict(base)
            item["as_of"] = VALUATION_AS_OF
            # 找该分组参考K线
            ref_tx = None
            if gid == "hs300":
                ref_tx = "sh000300"
            elif gid == "sz50":
                ref_tx = "sh000016"
            elif gid == "zz500":
                ref_tx = "sh000905"
            elif gid == "zz1000":
                ref_tx = "sh000852"
            elif gid == "cyb":
                ref_tx = "sz399006"
            elif gid == "kc50":
                ref_tx = "sh000688"
            elif gid == "semi":
                ref_tx = "sh512480"
            elif gid == "div_lv":
                ref_tx = "sh512890"
            elif gid == "gold":
                ref_tx = "sh518880"

            base_pct = float(base.get("pe_pct") or 50.0)
            if ref_tx and kline_map.get(ref_tx):
                closes = [x["close"] for x in kline_map[ref_tx][-250:] if x.get("close") and x["close"] > 0]
                q = quotes.get(ref_tx)
                cur = (q and q.get("price")) or (closes[-1] if closes else 0.0)
                if len(closes) >= 20 and cur > 0:
                    lo, hi = min(closes), max(closes)
                    if hi > lo:
                        pos_1y = (cur - lo) / (hi - lo) * 100.0
                        # 融合基准分位与近1年区间位置，保持合理平稳
                        adj_pct = round(base_pct * 0.65 + pos_1y * 0.35, 1)
                        adj_pct = max(2.0, min(98.5, adj_pct))
                        item["pe_pct"] = adj_pct
                        if base.get("pe") and base["pe"] > 0:
                            item["pe"] = round(float(base["pe"]) * (0.85 + adj_pct / 100.0 * 0.3), 1)
                        if adj_pct <= 15.0:
                            item["status"] = "极度低估"
                        elif adj_pct <= 32.0:
                            item["status"] = "低估"
                        elif adj_pct <= 68.0:
                            item["status"] = "合理"
                        elif adj_pct <= 85.0:
                            item["status"] = "偏高"
                        else:
                            item["status"] = "极度高估"
            dyn[gid] = item
        return dyn

    def get_trade_logs(self, limit: int = 50) -> List[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, code, name, op_type, price, amount_yuan, reason, created_at FROM trade_logs ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_trade_log(self, code: str, op_type: str, price: float, amount_yuan: float, reason: str = "") -> dict:
        c = str(code).strip().zfill(6)
        if not c.isdigit() or len(c) != 6:
            return {"ok": False, "message": "基金代码必须为6位数字"}
        _, etf_meta, _ = self.get_universe()
        nm = (etf_meta.get(c) or {}).get("name") or f"ETF-{c}"
        op = str(op_type or "加仓").strip()
        pr = max(float(price or 0.0), 0.0)
        amt = max(float(amount_yuan or 0.0), 0.0)
        rsn = str(reason or "").strip() or "按估值与资金纪律执行"
        now_s = bj_now().strftime("%Y-%m-%d %H:%M:%S")
        with self.lock, self._conn() as conn:
            conn.execute(
                "INSERT INTO trade_logs (code, name, op_type, price, amount_yuan, reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (c, nm, op, pr, amt, rsn, now_s),
            )
            conn.commit()
        return {"ok": True, "message": f"已记录 {c} {op} 笔记"}

    def delete_trade_log(self, log_id: int) -> dict:
        with self.lock, self._conn() as conn:
            conn.execute("DELETE FROM trade_logs WHERE id=?", (int(log_id),))
            conn.commit()
        return {"ok": True, "message": "调仓记录已删除"}

    @staticmethod
    def _f(v) -> float:
        try:
            if v is None or v == "" or str(v) == "nan":
                return 0.0
            return float(v)
        except Exception:
            return 0.0

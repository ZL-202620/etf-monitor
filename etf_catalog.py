# -*- coding: utf-8 -*-
"""
A股全维度 ETF v2.1 全市场自动归类引擎 + 7大类分类字典 + 13大宽基指数映射
"""

CATEGORIES = [
    {"id": "broad", "name": "宽基指数"},
    {"id": "industry", "name": "行业板块"},
    {"id": "theme", "name": "主题概念"},
    {"id": "style", "name": "风格策略"},
    {"id": "cross", "name": "跨境QDII"},
    {"id": "commodity", "name": "商品大宗"},
    {"id": "bond", "name": "债券货币"},
]

GROUPS = [
    # ===================== 1. 宽基指数 =====================
    {
        "id": "hs300", "category": "broad", "name": "沪深300",
        "index_code": "sh000300", "index_codes": ["sh000300"], "index_display": "000300.SH",
        "kw": ["沪深300", "300ETF"],
        "etfs": [("510300", "华泰柏瑞沪深300"), ("510310", "易方达沪深300"), ("510330", "华夏沪深300"), ("159919", "嘉实沪深300")],
    },
    {
        "id": "sz50", "category": "broad", "name": "上证50",
        "index_code": "sh000016", "index_codes": ["sh000016"], "index_display": "000016.SH",
        "kw": ["上证50", "50ETF"],
        "etfs": [("510050", "华夏上证50"), ("510710", "博时上证50"), ("510100", "易方达上证50")],
    },
    {
        "id": "zza500", "category": "broad", "name": "中证A500",
        "index_code": "sh000510", "index_codes": ["sh000510", "sh000300"], "index_display": "000510.CSI",
        "kw": ["A500", "a500"],
        "etfs": [("512050", "华夏中证A500"), ("159338", "国泰中证A500"), ("560530", "广发中证A500"), ("159351", "嘉实中证A500")],
    },
    {
        "id": "zza50", "category": "broad", "name": "中证A50",
        "index_code": "sh930050", "index_codes": ["sh930050", "sh000016"], "index_display": "930050.CSI",
        "kw": ["中证A50", "中证a50", "A50ETF"],
        "etfs": [("159593", "平安中证A50"), ("560350", "富国中证A50"), ("159591", "大成中证A50")],
    },
    {
        "id": "zz500", "category": "broad", "name": "中证500",
        "index_code": "sh000905", "index_codes": ["sh000905"], "index_display": "000905.SH",
        "kw": ["中证500", "500ETF"],
        "etfs": [("510500", "南方中证500"), ("512500", "华夏中证500"), ("159922", "嘉实中证500")],
    },
    {
        "id": "zz1000", "category": "broad", "name": "中证1000",
        "index_code": "sh000852", "index_codes": ["sh000852"], "index_display": "000852.SH",
        "kw": ["中证1000", "1000ETF"],
        "etfs": [("512100", "南方中证1000"), ("159845", "华夏中证1000"), ("560010", "广发中证1000")],
    },
    {
        "id": "zz2000", "category": "broad", "name": "中证2000",
        "index_code": "sh932000", "index_codes": ["sh932000", "sh000852"], "index_display": "932000.CSI",
        "kw": ["中证2000", "2000ETF"],
        "etfs": [("563300", "华泰柏瑞中证2000"), ("159531", "南方中证2000")],
    },
    {
        "id": "cyb", "category": "broad", "name": "创业板指",
        "index_code": "sz399006", "index_codes": ["sz399006"], "index_display": "399006.SZ",
        "kw": ["创业板指", "创业板ETF"],
        "etfs": [("159915", "易方达创业板"), ("159952", "广发创业板"), ("159977", "天弘创业板")],
    },
    {
        "id": "cyb50", "category": "broad", "name": "创业板50",
        "index_code": "sz399673", "index_codes": ["sz399673"], "index_display": "399673.SZ",
        "kw": ["创业板50", "创50"],
        "etfs": [("159949", "华安创业板50"), ("159682", "景顺创业板50")],
    },
    {
        "id": "kc50", "category": "broad", "name": "科创50",
        "index_code": "sh000688", "index_codes": ["sh000688"], "index_display": "000688.SH",
        "kw": ["科创50", "科创板50"],
        "etfs": [("588000", "华夏科创50"), ("588080", "易方达科创50"), ("588050", "工银科创50")],
    },
    {
        "id": "kc100", "category": "broad", "name": "科创100",
        "index_code": "sh000698", "index_codes": ["sh000698"], "index_display": "000698.SH",
        "kw": ["科创100", "科创板100"],
        "etfs": [("588800", "华夏科创100"), ("588190", "银华科创100"), ("588220", "鹏华科创100")],
    },
    {
        "id": "kccy50", "category": "broad", "name": "科创创业50",
        "index_code": "sh931643", "index_codes": ["sh931643", "sh000688"], "index_display": "931643.CSI",
        "kw": ["双创50", "科创创业"],
        "etfs": [("159781", "易方达双创50"), ("588300", "南方双创50")],
    },
    {
        "id": "bz50", "category": "broad", "name": "北证50",
        "index_code": "bj899050", "index_codes": ["bj899050"], "index_display": "899050.BJ",
        "kw": ["北证50"],
        "etfs": [],
    },
    {
        "id": "broad_other", "category": "broad", "name": "其他宽基",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["中证800", "上证180", "深证100", "深证成指", "中证100", "深100", "180ETF", "800ETF"],
        "etfs": [("515800", "汇添富中证800"), ("510180", "华安上证180"), ("159901", "易方达深100")],
    },

    # ===================== 2. 行业板块 =====================
    {
        "id": "semi", "category": "industry", "name": "半导体芯片",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["半导体", "芯片", "集成电路", "光刻", "晶圆", "封测"],
        "etfs": [("512480", "国联安半导体"), ("588200", "嘉实科创芯片"), ("159995", "华夏芯片"), ("588170", "华夏科创半导体"), ("159516", "国泰半导体设备")],
    },
    {
        "id": "comm", "category": "industry", "name": "通信设备",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["通信", "5G", "6G", "光模块", "运营商"],
        "etfs": [("515880", "国泰通信ETF"), ("159507", "华夏5G通信")],
    },
    {
        "id": "med", "category": "industry", "name": "医药医疗",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["医药", "医疗", "生物", "创新药", "中药", "制药", "器械"],
        "etfs": [("512170", "华宝医疗ETF"), ("512010", "易方达医药"), ("159992", "银华创新药")],
    },
    {
        "id": "broker", "category": "industry", "name": "证券非银",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["证券", "券商", "非银", "保险", "金融"],
        "etfs": [("512880", "国泰证券ETF"), ("512000", "华宝券商ETF"), ("512070", "易方达非银")],
    },
    {
        "id": "bank", "category": "industry", "name": "银行",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["银行"],
        "etfs": [("512800", "华宝银行ETF"), ("512700", "南方银行ETF")],
    },
    {
        "id": "metal", "category": "industry", "name": "有色金属",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["有色", "稀土", "黄金股", "铜", "铝", "锂矿", "金属"],
        "etfs": [("512400", "南方有色金属"), ("159871", "博时有色金属")],
    },
    {
        "id": "coal_power", "category": "industry", "name": "煤炭电力",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["煤炭", "电力", "公用事业", "火电", "水电", "绿电"],
        "etfs": [("515220", "国泰煤炭ETF"), ("159611", "广发电力ETF")],
    },
    {
        "id": "military", "category": "industry", "name": "国防军工",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["军工", "国防", "航空航天", "大飞机", "卫星"],
        "etfs": [("512660", "国泰军工ETF"), ("512710", "富国军工龙头")],
    },
    {
        "id": "consumer", "category": "industry", "name": "消费白酒",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["酒", "消费", "食品", "饮料", "家电", "家居", "农业", "养殖", "猪"],
        "etfs": [("512690", "鹏华酒ETF"), ("159928", "汇添富消费")],
    },
    {
        "id": "media", "category": "industry", "name": "传媒游戏",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["传媒", "游戏", "影视", "动漫", "文化"],
        "etfs": [("512980", "广发传媒ETF"), ("159869", "华夏游戏ETF")],
    },
    {
        "id": "pv", "category": "industry", "name": "光伏新能源",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["光伏", "新能源", "电池", "储能", "锂电", "电车", "汽车", "碳中和"],
        "etfs": [("515790", "华泰柏瑞光伏"), ("516160", "南方新能源")],
    },
    {
        "id": "ind_other", "category": "industry", "name": "其他行业",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["化工", "建材", "建筑", "房地产", "地产", "物流", "航运", "交运", "环保", "机械", "钢铁"],
        "etfs": [("516020", "华宝化工"), ("512420", "招商基建")],
    },

    # ===================== 3. 主题概念 =====================
    {
        "id": "ai", "category": "theme", "name": "人工智能",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["人工智能", "AI", "ai", "大模型", "智算"],
        "etfs": [("159819", "易方达AI"), ("515070", "华夏AI"), ("588760", "科创AI")],
    },
    {
        "id": "robot", "category": "theme", "name": "机器人",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["机器人", "人形机器人", "智能制造", "工业母机"],
        "etfs": [("562500", "华夏机器人"), ("159770", "天弘机器人"), ("159530", "易方达机器人")],
    },
    {
        "id": "fintech", "category": "theme", "name": "金融科技",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["金融科技", "数字经济", "支付"],
        "etfs": [("159851", "华宝金融科技"), ("516860", "博时金融科技")],
    },
    {
        "id": "compute", "category": "theme", "name": "算力软件",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["算力", "软件", "计算机", "云计算", "大数据", "信创", "工业软件"],
        "etfs": [("516510", "易方达云计算"), ("515230", "国泰软件ETF"), ("159998", "天弘计算机")],
    },
    {
        "id": "celec", "category": "theme", "name": "消费电子",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["消费电子", "智能驾驶", "智能汽车", "物联网", "VR", "MR"],
        "etfs": [("159732", "华夏消费电子"), ("561600", "平安消费电子")],
    },
    {
        "id": "soe", "category": "theme", "name": "央国企主题",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["央企", "国企", "国资", "中特估", "低空", "专精特新"],
        "etfs": [("517090", "国泰央企共赢"), ("510720", "国泰国企红利")],
    },

    # ===================== 4. 风格策略 =====================
    {
        "id": "div_lv", "category": "style", "name": "红利低波",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["红利低波", "低波红利", "红利质量", "红利价值", "标普红利"],
        "etfs": [("512890", "华泰柏瑞红利低波"), ("563020", "易方达红利低波"), ("159547", "华夏红利低波"), ("515100", "景顺红利低波100")],
    },
    {
        "id": "div", "category": "style", "name": "红利高股息",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["红利", "高股息", "股息"],
        "etfs": [("510880", "华泰柏瑞红利"), ("515080", "招商中证红利"), ("561580", "华泰央企红利")],
    },
    {
        "id": "fcf", "category": "style", "name": "自由现金流",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["自由现金流", "现金流"],
        "etfs": [("159201", "华夏自由现金流"), ("159399", "国泰现金流")],
    },
    {
        "id": "growth", "category": "style", "name": "成长风格",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["成长", "动量", "高弹性"],
        "etfs": [("159967", "华夏创成长"), ("588020", "易方达科创成长")],
    },
    {
        "id": "value", "category": "style", "name": "价值风格",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["价值", "低波动", "低波"],
        "etfs": [("512040", "富国中证价值"), ("510030", "华宝上证价值")],
    },

    # ===================== 5. 跨境 / QDII =====================
    {
        "id": "hstech", "category": "cross", "name": "恒生科技",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["恒生科技", "港股通科技", "恒生互联网", "港股互联网", "中概互联"],
        "etfs": [("513180", "华夏恒生科技"), ("513130", "华泰恒生科技"), ("513330", "华夏恒生互联")],
    },
    {
        "id": "hk_div", "category": "cross", "name": "港股红利医药",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["港股", "恒生", "H股", "香港", "港股通"],
        "etfs": [("513530", "华泰港股红利"), ("513120", "广发港股创新药"), ("159920", "华夏恒生ETF")],
    },
    {
        "id": "us_eq", "category": "cross", "name": "美股纳指标普",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["纳斯达克", "纳指", "标普500", "标普", "美国", "美股"],
        "etfs": [("513100", "国泰纳指100"), ("159941", "广发纳指100"), ("513500", "博商标普500")],
    },
    {
        "id": "asia_eu", "category": "cross", "name": "中韩日德跨境",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["中韩", "日经", "德国", "法国", "越南", "沙特", "东南亚", "QDII", "跨境"],
        "etfs": [("513310", "华泰中韩半导体"), ("513520", "华夏日经225"), ("513030", "华安德国DAX")],
    },

    # ===================== 6. 商品大宗 =====================
    {
        "id": "gold", "category": "commodity", "name": "黄金贵金属",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["黄金", "金ETF", "上海金", "白银", "贵金属"],
        "etfs": [("518880", "华安黄金ETF"), ("159934", "易方达黄金"), ("518800", "国泰黄金ETF")],
    },
    {
        "id": "comm_other", "category": "commodity", "name": "豆粕能化商品",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["豆粕", "能源", "原油", "期货", "商品", "有色期货"],
        "etfs": [("159985", "华夏豆粕ETF"), ("159981", "建信能源化工"), ("159980", "大成有色期货")],
    },

    # ===================== 7. 债券货币 =====================
    {
        "id": "gov_bond", "category": "bond", "name": "国债政金债",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["国债", "政金债", "城投债", "信用债", "基准做市", "债券", "债ETF"],
        "etfs": [("511090", "鹏扬30年国债"), ("511260", "国泰十年国债"), ("511520", "富国政金债券")],
    },
    {
        "id": "cb_bond", "category": "bond", "name": "可转债",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["可转债", "转债"],
        "etfs": [("511380", "博时可转债"), ("511180", "海富通可转债")],
    },
    {
        "id": "money_etf", "category": "bond", "name": "短融货币",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["短融", "货币", "添益", "日利", "理财", "现金"],
        "etfs": [("511360", "海富通短融"), ("511990", "华宝添益"), ("511880", "银华日利")],
    },
]

_CLASSIFY_ORDER = [
    "gold", "comm_other", "gov_bond", "cb_bond", "money_etf",
    "hstech", "us_eq", "hk_div", "asia_eu",
    "div_lv", "fcf", "div", "growth", "value",
    "kccy50", "kc100", "kc50", "cyb50", "cyb", "zza500", "zza50", "hs300", "sz50", "zz500", "zz1000", "zz2000", "bz50",
    "robot", "fintech", "compute", "celec", "ai", "soe",
    "semi", "comm", "med", "broker", "bank", "metal", "coal_power", "military", "consumer", "media", "pv",
    "broad_other", "ind_other",
]

_GROUP_BY_ID = {g["id"]: g for g in GROUPS}
_SEED_GROUP_BY_CODE = {c: g["id"] for g in GROUPS for c, _ in g["etfs"]}


def to_tx_code(code: str) -> str:
    code = str(code).strip()
    if code.startswith(("sh", "sz", "bj")):
        return code
    if code.startswith(("5", "6")):
        return f"sh{code}"
    if code.startswith(("0", "1", "3")):
        return f"sz{code}"
    return f"sh{code}"


def classify_etf_name(code: str, name: str) -> str:
    c = str(code).strip().zfill(6)
    if c in _SEED_GROUP_BY_CODE:
        return _SEED_GROUP_BY_CODE[c]
    nm = (name or "").strip()
    if not nm:
        return "broad_other" if c.startswith(("51", "159")) else "ind_other"

    for gid in _CLASSIFY_ORDER:
        g = _GROUP_BY_ID.get(gid)
        if not g:
            continue
        for kw in g.get("kw", []):
            if kw in nm:
                return gid

    if any(x in nm for x in ("债", "国债", "政金", "转债")):
        return "gov_bond"
    if any(x in nm for x in ("金", "银", "油", "豆", "期货", "商品")):
        return "comm_other"
    if any(x in nm for x in ("港", "恒生", "纳指", "标普", "美", "日经", "德国", "QDII")):
        return "asia_eu"
    return "broad_other" if ("中证" in nm or "上证" in nm or "深证" in nm or "创业板" in nm or "科创" in nm) else "ind_other"


def build_universe_from_discovered(discovered: dict):
    groups_out = []
    grouped_map = {g["id"]: list(g["etfs"]) for g in GROUPS}
    seen_codes = {c for lst in grouped_map.values() for c, _ in lst}

    if discovered:
        for raw_code, raw_name in discovered.items():
            c = str(raw_code).strip().zfill(6)
            if not c.isdigit() or len(c) != 6:
                continue
            nm = str(raw_name or "").strip() or f"ETF-{c}"
            if any(bad in nm for bad in ("分级", "C类", "A类")):
                continue
            gid = classify_etf_name(c, nm)
            if c not in seen_codes:
                grouped_map.setdefault(gid, []).append((c, nm))
                seen_codes.add(c)
            else:
                for idx_i, (ec, en) in enumerate(grouped_map[gid]):
                    if ec == c and (not en or en.startswith("ETF-")):
                        grouped_map[gid][idx_i] = (c, nm)

    for g in GROUPS:
        groups_out.append({
            "id": g["id"],
            "category": g["category"],
            "name": g["name"],
            "index_code": g["index_code"],
            "index_codes": list(g.get("index_codes") or ([g["index_code"]] if g.get("index_code") else [])),
            "index_display": g["index_display"],
            "etfs": grouped_map.get(g["id"], []),
        })

    meta = {}
    for g in groups_out:
        for code, name in g["etfs"]:
            if code not in meta:
                meta[code] = {
                    "code": code,
                    "tx_code": to_tx_code(code),
                    "name": name,
                    "group_id": g["id"],
                    "group_name": g["name"],
                    "category": g["category"],
                }

    idx_codes = []
    for g in groups_out:
        for ic in g.get("index_codes") or []:
            if ic and ic not in idx_codes:
                idx_codes.append(ic)

    return groups_out, meta, idx_codes


def get_all_etf_meta():
    _, meta, _ = build_universe_from_discovered({})
    return meta


def get_all_index_codes():
    _, _, idx_codes = build_universe_from_discovered({})
    return idx_codes

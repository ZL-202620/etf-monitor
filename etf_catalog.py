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

    {
        "id": "semi_equip", "category": "industry", "name": "半导体设备",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["半导体设备", "芯片设备", "刻蚀", "薄膜", "光刻胶", "半导体材料"],
        "etfs": [("159516", "国泰半导体设备"), ("560080", "半导体设备ETF"), ("159632", "南方半导体"), ("588170", "华夏科创半导体")],
    },
    {
        "id": "grid_equip", "category": "industry", "name": "电网设备",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["电网", "特高压", "输变电", "智能电网", "电力设备"],
        "etfs": [("159326", "电网设备ETF"), ("561380", "广发电网设备"), ("159611", "广发电力ETF"), ("563170", "易方达绿色电力")],
    },
    {
        "id": "chem_mat", "category": "industry", "name": "化工新材料",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["化工", "新材料", "氟化工", "有机硅", "磷化工", "化纤"],
        "etfs": [("516020", "华宝化工"), ("159870", "鹏华化工ETF"), ("516570", "易方达化工"), ("516100", "万家新材料")],
    },
    {
        "id": "agri_food", "category": "industry", "name": "农业养殖",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["农业", "养殖", "畜牧", "猪", "种业", "粮食", "农产品"],
        "etfs": [("159865", "国泰养殖ETF"), ("516760", "农业ETF"), ("159825", "银华农业50"), ("159985", "华夏豆粕ETF")],
    },

    {
        "id": "gold_stock", "category": "industry", "name": "黄金股票",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["黄金股", "贵金属", "白银", "金矿"],
        "etfs": [("159562", "黄金股ETF"), ("517520", "黄金股ETF"), ("159871", "博时有色金属"), ("512400", "南方有色金属")],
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

    {
        "id": "low_alt_aero", "category": "theme", "name": "低空与商业航天",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["低空", "商业航天", "卫星", "大飞机", "通用航空", "无人机"],
        "etfs": [("159227", "低空经济ETF"), ("159206", "卫星ETF"), ("512660", "国泰军工ETF"), ("512710", "富国军工龙头")],
    },
    {
        "id": "smart_drive", "category": "theme", "name": "智能驾驶",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["智能驾驶", "智能汽车", "车联网", "自动驾驶", "汽车电子"],
        "etfs": [("159897", "嘉实智能汽车"), ("516520", "鹏华智能驾驶"), ("516110", "鹏华汽车ETF"), ("159732", "华夏消费电子")],
    },
    {
        "id": "innov_drug", "category": "theme", "name": "创新药CXO",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["创新药", "生物医药", "CXO", "细胞", "基因"],
        "etfs": [("159992", "银华创新药"), ("512290", "国泰生物医药"), ("159858", "易方达创新药"), ("513120", "广发港股创新药")],
    },
    {
        "id": "rare_earth", "category": "theme", "name": "稀土小金属",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["稀土", "小金属", "钨", "锑", "锗", "镓", "永磁"],
        "etfs": [("516780", "万家稀土ETF"), ("159690", "南方稀土ETF"), ("512400", "南方有色金属"), ("159871", "博时有色金属")],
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
        "id": "gold_etf", "category": "commodity", "name": "黄金ETF板块",
        "index_code": "", "index_codes": [], "index_display": "",
        "kw": ["黄金ETF", "金ETF", "上海金", "黄金"],
        "etfs": [("518880", "华安黄金ETF"), ("159934", "易方达黄金"), ("518800", "国泰黄金ETF"), ("518680", "黄金ETF基金")],
    },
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


# 各板块与宽基基准估值数据字典（含 PE-TTM、PE历史分位数%、PB、PB历史分位数%、股息率%）
# 估值状态：极度低估(<10%) | 低估(10-30%) | 合理(30-70%) | 偏高(70-90%) | 极度高估(>90%)
BENCHMARK_VALUATIONS = {
    # 宽基指数
    "hs300": {"pe": 12.6, "pe_pct": 28.5, "pb": 1.32, "pb_pct": 19.8, "div_yield": 3.12, "status": "低估", "advice": "处于历史后30%低估区间，安全边际高，适合底仓定投配置"},
    "sz50": {"pe": 10.8, "pe_pct": 26.2, "pb": 1.18, "pb_pct": 16.5, "div_yield": 3.65, "status": "低估", "advice": "股息率优渥，大盘蓝筹估值处于偏低分位，防守反击优选"},
    "zza500": {"pe": 13.8, "pe_pct": 32.0, "pb": 1.45, "pb_pct": 27.0, "div_yield": 2.85, "status": "合理偏低", "advice": "新核心资产宽基，均衡覆盖各行业龙头，适合长期分批配置"},
    "zza50": {"pe": 12.1, "pe_pct": 29.0, "pb": 1.35, "pb_pct": 25.0, "div_yield": 3.30, "status": "低估", "advice": "各细分行业第一龙头，估值水平低于历史均值，具备配置价值"},
    "zz500": {"pe": 24.5, "pe_pct": 23.4, "pb": 1.76, "pb_pct": 14.8, "div_yield": 1.88, "status": "低估", "advice": "PB处于历史极低分位(15%)，中盘成长性价比高，适宜逢低布局"},
    "zz1000": {"pe": 36.8, "pe_pct": 29.8, "pb": 2.05, "pb_pct": 18.2, "div_yield": 1.45, "status": "低估", "advice": "小盘成长代表，历史分位不足30%，反弹弹性大，适合定投"},
    "zz2000": {"pe": 48.2, "pe_pct": 36.5, "pb": 2.22, "pb_pct": 24.0, "div_yield": 1.15, "status": "合理偏低", "advice": "微盘成长风格，波动剧烈，建议网格分批或控制仓位布局"},
    "cyb": {"pe": 31.5, "pe_pct": 21.0, "pb": 3.85, "pb_pct": 22.5, "div_yield": 1.05, "status": "低估", "advice": "历史分位处于20%极佳击球区，业绩消化估值充分，宜分批低吸"},
    "cyb50": {"pe": 28.2, "pe_pct": 18.5, "pb": 3.62, "pb_pct": 19.0, "div_yield": 1.20, "status": "低估", "advice": "创业板核心权重大票，估值极度压缩，具备高赔率反弹空间"},
    "kc50": {"pe": 46.8, "pe_pct": 38.0, "pb": 3.95, "pb_pct": 26.5, "div_yield": 0.85, "status": "合理偏低", "advice": "硬科技核心载体，估值已从高位回落至合理偏下区间，建议逢跌低吸"},
    "kc100": {"pe": 42.5, "pe_pct": 34.0, "pb": 3.35, "pb_pct": 21.0, "div_yield": 0.75, "status": "合理偏低", "advice": "中小硬科技弹性品种，分位数处于较低水平，适合波段配置"},
    "kccy50": {"pe": 33.2, "pe_pct": 24.5, "pb": 3.80, "pb_pct": 23.0, "div_yield": 0.95, "status": "低估", "advice": "双创龙头合集，高成长高弹性，处于估值低谷期，适合分步建仓"},
    "bz50": {"pe": 38.5, "pe_pct": 42.0, "pb": 3.10, "pb_pct": 45.0, "div_yield": 0.90, "status": "合理", "advice": "流动性受政策与行情情绪驱动，中枢合理，建议右侧波段参与"},
    "broad_other": {"pe": 16.5, "pe_pct": 35.0, "pb": 1.55, "pb_pct": 28.0, "div_yield": 2.65, "status": "合理偏低", "advice": "综合宽基体系，整体估值平稳"},

    # 行业板块
    "semi": {"pe": 58.5, "pe_pct": 48.0, "pb": 4.15, "pb_pct": 38.0, "div_yield": 0.65, "status": "合理", "advice": "产业周期筑底回升，估值处于中枢附近，可逢回调分批配置设备与龙头"},
    "comm": {"pe": 26.8, "pe_pct": 39.5, "pb": 2.75, "pb_pct": 36.0, "div_yield": 2.10, "status": "合理", "advice": "算力光模块景气度高，业绩支撑扎实，可结合回踩关键均线关注"},
    "med": {"pe": 27.2, "pe_pct": 14.5, "pb": 3.05, "pb_pct": 12.0, "div_yield": 1.75, "status": "极度低估", "advice": "处近10年极低估值分位(14%)，机构配置与情绪见底，赔率极佳"},
    "broker": {"pe": 21.5, "pe_pct": 42.0, "pb": 1.28, "pb_pct": 22.0, "div_yield": 2.45, "status": "合理偏低", "advice": "PB处于22%偏低分位，属于典型行情牛市放大器，建议左侧低吸右侧持有"},
    "bank": {"pe": 5.9, "pe_pct": 45.0, "pb": 0.62, "pb_pct": 38.0, "div_yield": 4.85, "status": "合理", "advice": "破净常态化，但股息率接近5%，高股息红利防御配置首选"},
    "metal": {"pe": 18.5, "pe_pct": 35.0, "pb": 2.30, "pb_pct": 41.0, "div_yield": 2.25, "status": "合理", "advice": "受益降息与通胀预期，估值合理偏低，可分批关注工业金属与贵金属"},
    "coal_power": {"pe": 12.2, "pe_pct": 38.0, "pb": 1.48, "pb_pct": 36.0, "div_yield": 4.30, "status": "合理", "advice": "高股息防御属性突出，现金流充沛，处于估值中枢，适宜底仓配置"},
    "military": {"pe": 52.0, "pe_pct": 27.0, "pb": 2.85, "pb_pct": 21.5, "div_yield": 0.85, "status": "低估", "advice": "订单下发预期升温，估值处于历史偏低分位，弹性充足"},
    "consumer": {"pe": 22.5, "pe_pct": 16.0, "pb": 4.60, "pb_pct": 18.0, "div_yield": 2.95, "status": "极度低估", "advice": "白酒与消费龙头估值消化充分，处于后16%分位，股息具备吸引力"},
    "media": {"pe": 32.0, "pe_pct": 46.0, "pb": 2.45, "pb_pct": 39.0, "div_yield": 1.40, "status": "合理", "advice": "AI应用与游戏出海催化，估值处于合理区间，宜紧跟事件驱动"},
    "pv": {"pe": 17.5, "pe_pct": 11.5, "pb": 1.85, "pb_pct": 9.5, "div_yield": 2.40, "status": "极度低估", "advice": "产能出清阵痛期，PB分位数不足10%处于历史底部，长线资金可分批左侧试探"},
    "ind_other": {"pe": 20.0, "pe_pct": 40.0, "pb": 1.80, "pb_pct": 35.0, "div_yield": 2.50, "status": "合理", "advice": "细分行业综合估值合理"},

    # 主题概念
    "semi_equip": {"pe": 54.0, "pe_pct": 44.0, "pb": 4.50, "pb_pct": 35.0, "div_yield": 0.55, "status": "合理", "advice": "国产替代与晶圆厂扩产主线，设备与材料具备高景气弹性"},
    "grid_equip": {"pe": 24.5, "pe_pct": 42.0, "pb": 2.90, "pb_pct": 38.0, "div_yield": 1.65, "status": "合理偏低", "advice": "主网改造与出海订单景气延续，估值处于中枢偏下"},
    "chem_mat": {"pe": 18.0, "pe_pct": 26.5, "pb": 1.65, "pb_pct": 21.0, "div_yield": 2.60, "status": "低估", "advice": "周期底部震荡磨底，部分细分材料PB分位处于历史低位"},
    "agri_food": {"pe": 24.0, "pe_pct": 22.0, "pb": 2.55, "pb_pct": 19.5, "div_yield": 1.80, "status": "低估", "advice": "养殖与种业周期处于历史偏低区间，具备逆周期对冲弹性"},
    "low_alt_aero": {"pe": 56.0, "pe_pct": 53.0, "pb": 4.10, "pb_pct": 46.0, "div_yield": 0.70, "status": "合理", "advice": "政策与产业催化密集，波动较大，建议分批逢低跟踪"},
    "smart_drive": {"pe": 32.0, "pe_pct": 35.0, "pb": 2.85, "pb_pct": 29.0, "div_yield": 1.25, "status": "合理偏低", "advice": "智驾平权与端到端落地加速，估值分位相对温和"},
    "innov_drug": {"pe": 28.5, "pe_pct": 16.5, "pb": 3.20, "pb_pct": 14.0, "div_yield": 1.40, "status": "极度低估", "advice": "创新药出海BD与国内支付改善预期下，处于历史低位分位"},
    "rare_earth": {"pe": 25.0, "pe_pct": 33.5, "pb": 2.65, "pb_pct": 30.0, "div_yield": 1.50, "status": "合理偏低", "advice": "供给配额管控严格，稀土小金属对需求回暖敏感"},
    "ai": {"pe": 52.0, "pe_pct": 52.0, "pb": 4.20, "pb_pct": 45.0, "div_yield": 0.80, "status": "合理", "advice": "算力与算法持续迭代，估值处于中位数附近，适宜波段与定投结合"},
    "robot": {"pe": 48.0, "pe_pct": 49.0, "pb": 3.65, "pb_pct": 42.0, "div_yield": 0.95, "status": "合理", "advice": "具身智能产业化提速，概念炒作伴随估值波动，可逢急跌关注"},
    "fintech": {"pe": 38.5, "pe_pct": 47.0, "pb": 3.10, "pb_pct": 41.0, "div_yield": 1.15, "status": "合理", "advice": "金融信创与券商交易高频标的，弹性突出，估值合理"},
    "compute": {"pe": 45.0, "pe_pct": 46.0, "pb": 3.50, "pb_pct": 39.0, "div_yield": 1.05, "status": "合理", "advice": "信创自主可控与国产算力，估值居中，逢回调可分步参与"},
    "celec": {"pe": 31.0, "pe_pct": 34.0, "pb": 2.95, "pb_pct": 28.0, "div_yield": 1.35, "status": "低估", "advice": "AI端侧硬件与换机周期共振，历史分位偏低，具备较佳配置性价比"},
    "soe": {"pe": 10.5, "pe_pct": 33.0, "pb": 1.05, "pb_pct": 24.0, "div_yield": 3.85, "status": "低估", "advice": "中特估市值管理催化，高股息低PB破净率高，估值优势明确"},

    # 风格策略
    "div_lv": {"pe": 6.8, "pe_pct": 29.0, "pb": 0.72, "pb_pct": 25.0, "div_yield": 5.20, "status": "低估", "advice": "股息率超5%，兼具低波动与高分红防御，长线大资金压舱石"},
    "div": {"pe": 7.5, "pe_pct": 35.0, "pb": 0.85, "pb_pct": 31.0, "div_yield": 4.90, "status": "合理偏低", "advice": "高分红红利标杆，现金回报稳定，适合震荡市定期定投"},
    "fcf": {"pe": 11.2, "pe_pct": 28.0, "pb": 1.25, "pb_pct": 22.0, "div_yield": 3.75, "status": "低估", "advice": "自由现金流充裕企业，盈利质量高抗周期，处于偏低分位"},
    "growth": {"pe": 32.0, "pe_pct": 25.0, "pb": 3.70, "pb_pct": 24.0, "div_yield": 1.10, "status": "低估", "advice": "成长风格经过深度杀估值，进入高胜率配置区间"},
    "value": {"pe": 8.8, "pe_pct": 27.0, "pb": 0.92, "pb_pct": 21.0, "div_yield": 4.25, "status": "低估", "advice": "深度价值破净风格，安全垫高"},

    # 跨境 QDII
    "hstech": {"pe": 19.5, "pe_pct": 18.0, "pb": 2.15, "pb_pct": 15.0, "div_yield": 1.95, "status": "极度低估", "advice": "互联网巨头大额回购加持，历史分位仅18%，港股科技弹性龙头"},
    "hk_div": {"pe": 6.2, "pe_pct": 26.0, "pb": 0.65, "pb_pct": 19.0, "div_yield": 6.30, "status": "低估", "advice": "港股通红利股息率高达6%以上，免受A股红利挤压，极具配置价值"},
    "us_eq": {"pe": 33.5, "pe_pct": 82.0, "pb": 7.80, "pb_pct": 86.0, "div_yield": 0.65, "status": "偏高", "advice": "美股大盘处于历史高分位数(82%)，注意溢价率与短线回调风险，不建议激进追高"},
    "asia_eu": {"pe": 21.0, "pe_pct": 65.0, "pb": 1.85, "pb_pct": 58.0, "div_yield": 2.10, "status": "合理", "advice": "跨境配置分散单一市场风险，警惕场内高溢价"},

    # 商品与债券
    "gold_etf": {"pe": 0.0, "pe_pct": 75.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 0.0, "status": "中枢偏高", "advice": "紧跟上海金/国际金价，适合作为组合避险底仓与分批配置"},
    "gold_stock": {"pe": 19.5, "pe_pct": 42.0, "pb": 2.45, "pb_pct": 38.0, "div_yield": 1.95, "status": "合理", "advice": "金矿股弹性高于实物黄金ETF，受金价与吨金成本利润双重驱动"},
    "gold": {"pe": 0.0, "pe_pct": 75.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 0.0, "status": "中枢偏高", "advice": "全球央行购金与地缘避险，金价处于高位，宜以对冲定投为主"},
    "comm_other": {"pe": 0.0, "pe_pct": 45.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 0.0, "status": "合理", "advice": "大宗商品跟随宏观供需波动"},
    "gov_bond": {"pe": 0.0, "pe_pct": 20.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 2.30, "status": "收益率低位", "advice": "长债收益率偏低，警惕波动，适合流动性与避险管理"},
    "cb_bond": {"pe": 0.0, "pe_pct": 35.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 1.20, "status": "合理偏低", "advice": "转债价格中枢回落，抗跌跟涨属性恢复"},
    "money_etf": {"pe": 0.0, "pe_pct": 50.0, "pb": 0.0, "pb_pct": 0.0, "div_yield": 1.85, "status": "现金管理", "advice": "闲置资金T+0流动性工具"},
}

# 场外联接基金对照表（当场内 ETF 溢价偏高时，提示可改走场外联接/定投）
LINKED_FUND_MAP = {
    "510300": {"code": "005660", "name": "华泰柏瑞沪深300ETF联接A"},
    "510050": {"code": "001548", "name": "华夏上证50ETF联接A"},
    "512050": {"code": "022430", "name": "华夏中证A500ETF联接A"},
    "159338": {"code": "022448", "name": "国泰中证A500ETF联接A"},
    "510500": {"code": "002900", "name": "南方中证500ETF联接A"},
    "512100": {"code": "016580", "name": "南方中证1000ETF联接A"},
    "159915": {"code": "001556", "name": "易方达创业板ETF联接A"},
    "588000": {"code": "011608", "name": "华夏上证科创板50ETF联接A"},
    "512480": {"code": "007300", "name": "国联安中证全指半导体ETF联接A"},
    "588200": {"code": "021599", "name": "嘉实上证科创板芯片ETF联接A"},
    "512170": {"code": "012323", "name": "华宝中证医疗ETF联接A"},
    "512880": {"code": "004069", "name": "国泰中证全指证券公司ETF联接A"},
    "512800": {"code": "013425", "name": "华宝中证银行ETF联接A"},
    "512400": {"code": "004432", "name": "南方中证申万有色金属ETF联接A"},
    "515220": {"code": "018164", "name": "国泰中证煤炭ETF联接A"},
    "512660": {"code": "003017", "name": "国泰中证军工ETF联接A"},
    "512690": {"code": "005827", "name": "易方达蓝筹精选 / 场外白酒参考"},
    "515790": {"code": "012722", "name": "华泰柏瑞中证光伏产业ETF联接A"},
    "159819": {"code": "012733", "name": "易方达中证人工智能主题ETF联接A"},
    "562500": {"code": "020972", "name": "华夏中证机器人ETF联接A"},
    "159851": {"code": "023481", "name": "华宝中证金融科技主题ETF联接A"},
    "512890": {"code": "007466", "name": "华泰柏瑞上证红利低波动ETF联接A"},
    "563020": {"code": "020412", "name": "易方达中证红利低波动ETF联接A"},
    "510880": {"code": "005051", "name": "华泰柏瑞上证红利ETF联接A"},
    "159201": {"code": "023397", "name": "华夏国证自由现金流ETF联接A"},
    "513180": {"code": "013402", "name": "华夏恒生科技ETF发起式联接(QDII)A"},
    "513100": {"code": "018064", "name": "国泰纳斯达克100指数(QDII)A"},
    "513500": {"code": "050025", "name": "博时标普500ETF联接(QDII-人民币)A"},
    "513310": {"code": "021491", "name": "华泰柏瑞中韩半导体ETF联接(QDII)A"},
    "518880": {"code": "002611", "name": "华安易富黄金ETF联接A"},
    "511090": {"code": "019528", "name": "鹏扬中债-30年期国债ETF联接A"},
}

# 核心-卫星资产大类映射（用于组合底仓 vs 进攻卫星占比与集中度诊断）
ASSET_BUCKETS = {
    "div_lv": {"bucket": "defensive", "label": "红利低波底仓"},
    "div": {"bucket": "defensive", "label": "高股息底仓"},
    "value": {"bucket": "defensive", "label": "价值防御底仓"},
    "gov_bond": {"bucket": "defensive", "label": "利率债底仓"},
    "money_etf": {"bucket": "defensive", "label": "现金货基底仓"},
    "gold": {"bucket": "hedge", "label": "黄金避险对冲"},
    "comm_other": {"bucket": "hedge", "label": "大宗商品对冲"},
    "hs300": {"bucket": "core_broad", "label": "核心宽基"},
    "sz50": {"bucket": "core_broad", "label": "核心宽基"},
    "zza500": {"bucket": "core_broad", "label": "核心宽基"},
    "zza50": {"bucket": "core_broad", "label": "核心宽基"},
    "zz500": {"bucket": "core_broad", "label": "核心宽基"},
    "broad_other": {"bucket": "core_broad", "label": "核心宽基"},
    "hk_div": {"bucket": "defensive", "label": "港股红利底仓"},
    "semi": {"bucket": "satellite", "label": "科技/成长卫星"},
    "comm": {"bucket": "satellite", "label": "科技/成长卫星"},
    "ai": {"bucket": "satellite", "label": "科技/成长卫星"},
    "robot": {"bucket": "satellite", "label": "科技/成长卫星"},
    "fintech": {"bucket": "satellite", "label": "科技/成长卫星"},
    "compute": {"bucket": "satellite", "label": "科技/成长卫星"},
    "celec": {"bucket": "satellite", "label": "科技/成长卫星"},
    "kc50": {"bucket": "satellite", "label": "科技/成长卫星"},
    "kc100": {"bucket": "satellite", "label": "科技/成长卫星"},
    "kccy50": {"bucket": "satellite", "label": "科技/成长卫星"},
    "cyb": {"bucket": "satellite", "label": "科技/成长卫星"},
    "cyb50": {"bucket": "satellite", "label": "科技/成长卫星"},
    "zz1000": {"bucket": "satellite", "label": "科技/成长卫星"},
    "zz2000": {"bucket": "satellite", "label": "科技/成长卫星"},
    "bz50": {"bucket": "satellite", "label": "科技/成长卫星"},
    "growth": {"bucket": "satellite", "label": "科技/成长卫星"},
    "hstech": {"bucket": "satellite", "label": "港股/海外卫星"},
    "us_eq": {"bucket": "satellite", "label": "港股/海外卫星"},
    "asia_eu": {"bucket": "satellite", "label": "港股/海外卫星"},
    "med": {"bucket": "satellite", "label": "行业轮动卫星"},
    "broker": {"bucket": "satellite", "label": "行业轮动卫星"},
    "bank": {"bucket": "defensive", "label": "红利低波底仓"},
    "metal": {"bucket": "hedge", "label": "大宗商品对冲"},
    "coal_power": {"bucket": "defensive", "label": "高股息底仓"},
    "military": {"bucket": "satellite", "label": "行业轮动卫星"},
    "consumer": {"bucket": "satellite", "label": "行业轮动卫星"},
    "media": {"bucket": "satellite", "label": "行业轮动卫星"},
    "pv": {"bucket": "satellite", "label": "行业轮动卫星"},
    "ind_other": {"bucket": "satellite", "label": "行业轮动卫星"},
    "soe": {"bucket": "defensive", "label": "高股息底仓"},
    "fcf": {"bucket": "defensive", "label": "红利低波底仓"},
    "cb_bond": {"bucket": "defensive", "label": "利率债底仓"},
}

VALUATION_AS_OF = "2026-11-30"

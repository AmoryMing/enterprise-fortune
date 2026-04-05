"""
企业算命 -- 真实可用版
B类: 纯算法（八字/五行/卦象/笔画）
A类: 搜索+AI分析（需配置 TAVILY_API_KEY）
"""
from flask import Flask, request, jsonify, render_template_string
from datetime import datetime, date
import math, hashlib, json

app = Flask(__name__)

# ═══════════════════════════════════════════
# 核心算法：中国传统历法 + 命理
# ═══════════════════════════════════════════

TIAN_GAN = list("甲乙丙丁戊己庚辛壬癸")
DI_ZHI   = list("子丑寅卯辰巳午未申酉戌亥")
SHENG_XIAO = list("鼠牛虎兔龙蛇马羊猴鸡狗猪")

# 天干五行
GAN_WUXING = {"甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水"}
# 地支五行
ZHI_WUXING = {"子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火","午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水"}
# 纳音六十甲子（简化版，每两年一组）
NAYIN_TABLE = [
    "海中金","炉中火","大林木","路旁土","剑锋金","山头火",
    "涧下水","城头土","白蜡金","杨柳木","泉中水","屋上土",
    "霹雳火","松柏木","长流水","沙中金","山下火","平地木",
    "壁上土","金箔金","覆灯火","天河水","大驿土","钗钏金",
    "桑柘木","大溪水","沙中土","天上火","石榴木","大海水",
]
# 六十四卦
GUA_64 = [
    {"name":"乾为天","trigrams":"☰☰","nature":"刚健进取","desc":"天行健，君子以自强不息。企业根基极为稳固，领导力强，适合扩张。"},
    {"name":"坤为地","trigrams":"☷☷","nature":"厚德载物","desc":"地势坤，君子以厚德载物。企业包容性强，适合做平台型业务。"},
    {"name":"水雷屯","trigrams":"☵☳","nature":"草创艰辛","desc":"初创期充满挑战，但蕴含巨大潜力。宜稳扎稳打，不宜冒进。"},
    {"name":"山水蒙","trigrams":"☶☵","nature":"启蒙渐进","desc":"企业尚在摸索期，需要明确方向。找到对的人带路是关键。"},
    {"name":"水天需","trigrams":"☵☰","nature":"等待时机","desc":"实力已具备但时机未到。耐心等待，不可急躁。机会来时一击必中。"},
    {"name":"天水讼","trigrams":"☰☵","nature":"争讼博弈","desc":"容易卷入纠纷和竞争。宜和解不宜硬刚，法务投入要加大。"},
    {"name":"地水师","trigrams":"☷☵","nature":"众志成城","desc":"团队凝聚力决定成败。领导者需以身作则，赏罚分明。"},
    {"name":"水地比","trigrams":"☵☷","nature":"亲比团结","desc":"适合联盟和合作。找到志同道合的伙伴比单打独斗重要。"},
    {"name":"风天小畜","trigrams":"☴☰","nature":"积蓄力量","desc":"当前力量不足以大举进攻。先积蓄资源和能力，等待时机成熟。"},
    {"name":"天泽履","trigrams":"☰☱","nature":"小心行事","desc":"如履虎尾，需谨慎行事。合规和风控是当前第一要务。"},
    {"name":"地天泰","trigrams":"☷☰","nature":"通达顺遂","desc":"天地交泰，万事亨通。这是最好的卦象之一——抓住当前的窗口期。"},
    {"name":"天地否","trigrams":"☰☷","nature":"闭塞不通","desc":"上下不通，内外隔绝。需要打破组织壁垒，重建信息流通。"},
    {"name":"天火同人","trigrams":"☰☲","nature":"志同道合","desc":"团队认同感强，方向一致。适合做文化驱动型组织。"},
    {"name":"火天大有","trigrams":"☲☰","nature":"大有收获","desc":"资源丰富，前景光明。但要警惕富而骄——功成不忘风险管理。"},
    {"name":"地山谦","trigrams":"☷☶","nature":"谦虚谨慎","desc":"唯一六爻皆吉的卦。低调做事，不张扬，反而走得更远。"},
    {"name":"雷地豫","trigrams":"☳☷","nature":"顺势而为","desc":"顺应市场趋势，不逆势操作。找到风口，乘势而上。"},
    {"name":"泽雷随","trigrams":"☱☳","nature":"随机应变","desc":"灵活适应变化是生存之道。不固守旧策略，快速迭代。"},
    {"name":"山风蛊","trigrams":"☶☴","nature":"整顿革新","desc":"内部有积弊需要清理。正视问题，大刀阔斧改革。"},
    {"name":"地泽临","trigrams":"☷☱","nature":"居高临下","desc":"占据有利位置。但好景不会太长——八月有衰象，抓紧窗口期。"},
    {"name":"风地观","trigrams":"☴☷","nature":"观察审视","desc":"先观察再行动。深入调研市场和用户，不要凭直觉决策。"},
    {"name":"火雷噬嗑","trigrams":"☲☳","nature":"果断处理","desc":"障碍需要强力清除。拖延只会让问题恶化——该断则断。"},
    {"name":"山火贲","trigrams":"☶☲","nature":"文饰修缮","desc":"注重品牌形象和产品包装。但不可只重外表忽视内在。"},
    {"name":"山地剥","trigrams":"☶☷","nature":"剥落衰败","desc":"阳气将尽，大势已去。只剩一线生机——收缩防守，保存实力。"},
    {"name":"地雷复","trigrams":"☷☳","nature":"否极泰来","desc":"最低谷已过，一阳来复。这是重新出发的时机。"},
    {"name":"天雷无妄","trigrams":"☰☳","nature":"诚实守正","desc":"不妄为、不投机。老老实实做事反而能成。走捷径必翻车。"},
    {"name":"山天大畜","trigrams":"☶☰","nature":"大力积蓄","desc":"蓄势待发的阶段。积累人才、技术、资金，为下一次爆发做准备。"},
    {"name":"山雷颐","trigrams":"☶☳","nature":"养精蓄锐","desc":"注意企业的'营养摄入'——人才培养和知识积累。"},
    {"name":"泽风大过","trigrams":"☱☴","nature":"非常之举","desc":"局面已到临界点。需要采取超常规手段，否则大厦将倾。"},
    {"name":"坎为水","trigrams":"☵☵","nature":"重重险阻","desc":"前有险、后有险。唯有坚定信念、稳步前行才能脱险。"},
    {"name":"离为火","trigrams":"☲☲","nature":"光明照耀","desc":"品牌影响力强，曝光度高。但火越旺越要注意不被烧伤。"},
    {"name":"泽山咸","trigrams":"☱☶","nature":"感应相通","desc":"与用户/客户的情感共鸣是核心竞争力。做有温度的产品。"},
    {"name":"雷风恒","trigrams":"☳☴","nature":"持之以恒","desc":"坚持长期主义。不因短期波动改变战略方向。"},
    {"name":"天山遁","trigrams":"☰☶","nature":"战略撤退","desc":"该退则退，不恋战。保存实力比死撑有价值。"},
    {"name":"雷天大壮","trigrams":"☳☰","nature":"强势出击","desc":"实力充沛，适合大举进攻。但壮而不止必有灾——知止为上。"},
    {"name":"火地晋","trigrams":"☲☷","nature":"步步高升","desc":"业绩持续增长，前途光明。保持节奏，不要急功近利。"},
    {"name":"地火明夷","trigrams":"☷☲","nature":"光明受伤","desc":"才能被压制，有力无处使。韬光养晦，等待明主/明时。"},
    {"name":"风火家人","trigrams":"☴☲","nature":"齐家治企","desc":"企业文化和内部治理是根基。家和万事兴——团队和谐第一。"},
    {"name":"火泽睽","trigrams":"☲☱","nature":"背离分歧","desc":"团队内部有分歧。求同存异，在大方向上达成共识。"},
    {"name":"水山蹇","trigrams":"☵☶","nature":"前路艰难","desc":"前有险水、后有高山。宜静不宜动，等待环境改善。"},
    {"name":"雷水解","trigrams":"☳☵","nature":"化解困难","desc":"危机正在解除。把握时机快速行动，拖延则危机回归。"},
    {"name":"山泽损","trigrams":"☶☱","nature":"减损节制","desc":"该砍的业务要砍，该缩的开支要缩。减法比加法更难但更重要。"},
    {"name":"风雷益","trigrams":"☴☳","nature":"增益扩展","desc":"风雷激荡，增益万物。适合扩张、投资、招人。"},
    {"name":"泽天夬","trigrams":"☱☰","nature":"果断决断","desc":"问题已暴露，必须果断处理。拖泥带水会错失良机。"},
    {"name":"天风姤","trigrams":"☰☴","nature":"偶遇机会","desc":"意外的机会出现。要快速评估和决策——机不可失。"},
    {"name":"泽地萃","trigrams":"☱☷","nature":"聚集团结","desc":"人才和资源开始聚集。适合做组织建设和团队扩张。"},
    {"name":"地风升","trigrams":"☷☴","nature":"稳步上升","desc":"像种子破土而出，稳步向上生长。不急不躁，持续积累。"},
    {"name":"泽水困","trigrams":"☱☵","nature":"困境考验","desc":"身处困境但不失志。困境是考验，也是筛选——挺过去就是赢家。"},
    {"name":"水风井","trigrams":"☵☴","nature":"深耕细作","desc":"像打井一样深耕一个领域。不求广但求深——深度即壁垒。"},
    {"name":"泽火革","trigrams":"☱☲","nature":"变革创新","desc":"旧模式必须打破。革命性的变化正在发生——顺应它而不是抗拒它。"},
    {"name":"火风鼎","trigrams":"☲☴","nature":"创立新局","desc":"鼎新革故，建立新秩序。适合做制度建设、产品重构。"},
    {"name":"震为雷","trigrams":"☳☳","nature":"震动警醒","desc":"突发事件的冲击。虽然惊恐但最终化险为夷——关键是不乱阵脚。"},
    {"name":"艮为山","trigrams":"☶☶","nature":"止步不前","desc":"该停的时候要停。不是所有问题都需要立刻解决——有些需要时间。"},
    {"name":"风山渐","trigrams":"☴☶","nature":"循序渐进","desc":"像大雁南飞，一步步推进。急躁是大敌——稳扎稳打。"},
    {"name":"雷泽归妹","trigrams":"☳☱","nature":"草率行事","desc":"做决策前没有深思熟虑。警示：不要被短期利益冲昏头脑。"},
    {"name":"雷火丰","trigrams":"☳☲","nature":"丰盛鼎盛","desc":"事业达到顶峰。但日中则昃——盛极必衰，提前布局下一个增长曲线。"},
    {"name":"火山旅","trigrams":"☲☶","nature":"漂泊不定","desc":"缺乏稳定根基。需要找到落脚点——聚焦一个核心业务深耕。"},
    {"name":"巽为风","trigrams":"☴☴","nature":"柔顺渗透","desc":"像风一样无孔不入。适合做市场渗透和渠道下沉。"},
    {"name":"兑为泽","trigrams":"☱☱","nature":"喜悦交流","desc":"沟通和交流带来机会。注重客户关系和口碑营销。"},
    {"name":"风水涣","trigrams":"☴☵","nature":"涣散重聚","desc":"团队或用户群体有离散趋势。需要找到新的凝聚点。"},
    {"name":"水泽节","trigrams":"☵☱","nature":"节制约束","desc":"设定规则和边界。过度扩张不如有节制地增长——可持续最重要。"},
    {"name":"风泽中孚","trigrams":"☴☱","nature":"诚信立业","desc":"以诚信赢得市场。信誉是最大的资产——一旦失去不可恢复。"},
    {"name":"雷山小过","trigrams":"☳☶","nature":"小有过越","desc":"做了一些超出能力的事。回归本分，把基础打牢再说。"},
    {"name":"水火既济","trigrams":"☵☲","nature":"功成名就","desc":"万事已成。但既济之后是未济——永远要为下一个挑战做准备。"},
    {"name":"火水未济","trigrams":"☲☵","nature":"尚未完成","desc":"事业还有最后一步没走完。行百里者半九十——坚持到底。"},
]

# 常用汉字笔画数（覆盖公司名常用字）
BIHUA_DB = {
    "中":4,"国":8,"数":13,"智":12,"汇":5,"华":6,"为":4,"技":7,"术":5,"有":6,"限":8,
    "公":4,"司":5,"科":9,"信":9,"息":10,"集":12,"团":6,"股":8,"份":6,"比":4,"亚":6,
    "迪":9,"字":6,"节":5,"跳":13,"动":6,"瑞":13,"幸":8,"咖":8,"啡":12,"恒":9,"大":3,
    "地":6,"产":6,"阿":7,"里":7,"巴":4,"腾":13,"讯":5,"百":6,"度":9,"美":9,"京":8,
    "东":5,"小":3,"米":6,"网":6,"易":8,"新":13,"浪":10,"搜":12,"狐":8,"携":15,"程":12,
    "去":5,"哪":9,"儿":2,"联":12,"想":13,"海":10,"尔":5,"格":10,"力":2,"创":6,"维":11,
    "万":3,"科":9,"保":9,"利":7,"碧":14,"桂":10,"园":7,"融":16,"创":6,"绿":11,"城":9,
    "茅":8,"台":5,"五":4,"粮":13,"液":11,"伊":6,"泉":9,"蒙":13,"牛":4,"达":6,"能":10,
    "通":10,"用":5,"电":5,"气":4,"平":5,"安":6,"银":11,"行":6,"工":3,"商":11,"建":8,
    "设":6,"农":6,"业":5,"交":6,"招":8,"民":5,"生":5,"光":6,"泰":10,"康":11,"元":4,
    "首":9,"钢":9,"宝":8,"山":3,"鞍":15,"武":8,"飞":3,"长":4,"春":9,"一":1,"汽":7,
    "上":3,"海":10,"北":5,"深":11,"圳":6,"广":3,"州":6,"天":4,"津":9,"重":9,"庆":6,
    "成":6,"都":10,"南":9,"杭":7,"苏":7,"宁":5,"合":6,"肥":8,"西":6,"安":6,"沈":7,
    "阳":6,"哈":9,"滨":13,"福":13,"厦":12,"门":3,"无":4,"锡":13,"佛":7,"珠":10,
    "金":8,"木":4,"水":4,"火":4,"土":3,"日":4,"月":4,"明":8,"德":15,"仁":4,"义":3,
    "礼":5,"和":8,"顺":9,"丰":4,"盛":11,"昌":8,"富":12,"贵":9,"祥":10,"瑞":13,
    "兴":6,"旺":8,"发":5,"达":6,"永":5,"久":3,"远":7,"恒":9,"正":5,"泰":10,
    "运":7,"来":7,"源":13,"立":5,"诚":8,"善":12,"真":10,"爱":10,"道":12,"心":4,
    "力":2,"启":7,"开":4,"先":6,"进":7,"优":6,"雅":12,"博":12,"睿":14,"慧":15,
    "鸿":11,"鹏":13,"龙":5,"凤":4,"麒":19,"麟":23,"鹤":15,"鹰":18,"虎":8,"豹":10,
}

# 五行相生相克
WUXING_SHENG = {"木":"火","火":"土","土":"金","金":"水","水":"木"}
WUXING_KE   = {"木":"土","土":"水","水":"火","火":"金","金":"木"}
WUXING_COLORS = {"金":"#f0d68a","木":"#4bc47a","水":"#4b8ec4","火":"#c44b4b","土":"#c49b4b"}

# 行业五行映射
INDUSTRY_WUXING = {
    "金": ["金融","银行","保险","证券","基金","投资","矿业","钢铁","金属","机械","汽车制造","五金","珠宝"],
    "木": ["教育","出版","文化","传媒","农业","林业","家具","纺织","服装","医药","中药","花卉","园林"],
    "水": ["物流","运输","航运","渔业","饮料","酒水","清洁","水利","旅游","外贸","传播","广告","咨询"],
    "火": ["互联网","电子","通信","电力","能源","石油","化工","餐饮","烟草","照明","媒体","娱乐","AI"],
    "土": ["房地产","建筑","建材","陶瓷","农产品","仓储","物业","殡葬","寺庙","畜牧","饲料","土木"],
}


def get_bihua(char):
    """获取单个汉字笔画数"""
    if char in BIHUA_DB:
        return BIHUA_DB[char]
    # 未收录字用 Unicode CJK 范围估算
    code = ord(char)
    if 0x4e00 <= code <= 0x9fff:
        return (code - 0x4e00) % 20 + 3  # 粗略估算 3-22 画
    return 0


def calc_bazi(dt):
    """计算八字四柱"""
    y, m, d = dt.year, dt.month, dt.day

    # 年柱
    y_gan_idx = (y - 4) % 10
    y_zhi_idx = (y - 4) % 12
    year_gz = TIAN_GAN[y_gan_idx] + DI_ZHI[y_zhi_idx]

    # 月柱（简化：按农历月份推算）
    m_gan_idx = (y_gan_idx * 2 + m) % 10
    m_zhi_idx = (m + 1) % 12  # 正月=寅
    month_gz = TIAN_GAN[m_gan_idx] + DI_ZHI[m_zhi_idx]

    # 日柱（使用儒略日算法）
    a = (14 - m) // 12
    jy = y + 4800 - a
    jm = m + 12 * a - 3
    jdn = d + (153 * jm + 2) // 5 + 365 * jy + jy // 4 - jy // 100 + jy // 400 - 32045
    d_gan_idx = (jdn - 1) % 10
    d_zhi_idx = (jdn + 1) % 12
    day_gz = TIAN_GAN[d_gan_idx] + DI_ZHI[d_zhi_idx]

    # 时柱（注册时间通常未知，标注）
    hour_gz = "未知"

    # 纳音
    nayin_idx = ((y - 4) % 60) // 2
    nayin = NAYIN_TABLE[nayin_idx % 30]

    # 生肖
    sx = SHENG_XIAO[y_zhi_idx]

    return {
        "year": year_gz, "month": month_gz, "day": day_gz, "hour": hour_gz,
        "nayin": nayin, "shengxiao": sx,
        "day_master": TIAN_GAN[d_gan_idx],  # 日主
        "day_master_wuxing": GAN_WUXING[TIAN_GAN[d_gan_idx]],
    }


def calc_wuxing(bazi):
    """统计八字中五行分布"""
    counts = {"金":0,"木":0,"水":0,"火":0,"土":0}
    for pillar_key in ["year","month","day"]:
        gz = bazi[pillar_key]
        if len(gz) >= 2:
            gan, zhi = gz[0], gz[1]
            if gan in GAN_WUXING: counts[GAN_WUXING[gan]] += 1
            if zhi in ZHI_WUXING: counts[ZHI_WUXING[zhi]] += 1
    total = sum(counts.values()) or 1
    return {k: round(v/total*100) for k, v in counts.items()}


def calc_gua(company_name, found_date):
    """根据公司名和注册日期推演卦象"""
    # 用公司名的笔画总数 + 日期数字推算上下卦
    total_bihua = sum(get_bihua(c) for c in company_name)
    date_num = found_date.year + found_date.month + found_date.day

    upper = total_bihua % 8  # 上卦
    lower = date_num % 8     # 下卦
    yao = (total_bihua + date_num) % 6  # 动爻

    gua_idx = (upper * 8 + lower) % 64
    gua = GUA_64[gua_idx]
    return {**gua, "upper": upper, "lower": lower, "yao": yao, "index": gua_idx}


def analyze_name(name):
    """公司名笔画分析"""
    chars = []
    total = 0
    for c in name:
        bh = get_bihua(c)
        if bh > 0:
            wx = "木" if bh % 10 in [1,2] else "火" if bh % 10 in [3,4] else "土" if bh % 10 in [5,6] else "金" if bh % 10 in [7,8] else "水"
            chars.append({"char": c, "bihua": bh, "wuxing": wx})
            total += bh

    # 数理吉凶（简化版81数理）
    num = total % 81 or 81
    ji_xiong_map = {
        "大吉": [1,3,5,6,7,8,11,13,15,16,17,18,21,23,24,25,29,31,32,33,35,37,39,41,45,47,48,52,57,61,63,65,67,68],
        "半吉": [10,19,20,22,26,27,28,30,34,36,38,40,42,43,46,49,50,51,53,55,58,60,62,66,69,70,71,73,75],
        "凶": [2,4,9,12,14,27,34,36,42,43,44,46,49,50,53,54,56,59,60,62,64,66,69,70,71,72,74,76,77,78,79,80,81],
    }
    jx = "半吉"
    for label, nums in ji_xiong_map.items():
        if num in nums:
            jx = label
            break

    # 检查相邻字五行关系
    relations = []
    for i in range(len(chars)-1):
        a, b = chars[i]["wuxing"], chars[i+1]["wuxing"]
        if WUXING_SHENG.get(a) == b:
            relations.append(f"{chars[i]['char']}({a})生{chars[i+1]['char']}({b}) -- 吉")
        elif WUXING_KE.get(a) == b:
            relations.append(f"{chars[i]['char']}({a})克{chars[i+1]['char']}({b}) -- 需注意")
        else:
            relations.append(f"{chars[i]['char']}({a})与{chars[i+1]['char']}({b}) -- 中性")

    return {"chars": chars, "total": total, "shuli": num, "jixiong": jx, "relations": relations}


def guess_industry_wuxing(company_name):
    """根据公司名猜测行业五行"""
    for wx, keywords in INDUSTRY_WUXING.items():
        for kw in keywords:
            if kw in company_name:
                return wx, kw
    # 默认按名字五行最多的元素
    name_analysis = analyze_name(company_name)
    wx_counts = {}
    for c in name_analysis["chars"]:
        wx_counts[c["wuxing"]] = wx_counts.get(c["wuxing"], 0) + 1
    if wx_counts:
        return max(wx_counts, key=wx_counts.get), "综合"
    return "土", "综合"


def calc_liunian(bazi, target_year=2026):
    """计算流年运势"""
    ly_gan_idx = (target_year - 4) % 10
    ly_zhi_idx = (target_year - 4) % 12
    ly_gz = TIAN_GAN[ly_gan_idx] + DI_ZHI[ly_zhi_idx]
    ly_wx = GAN_WUXING[TIAN_GAN[ly_gan_idx]]

    dm = bazi["day_master"]
    dm_wx = bazi["day_master_wuxing"]

    # 流年天干与日主关系
    if WUXING_SHENG.get(ly_wx) == dm_wx:
        relation = "生扶"
        impact = "流年生助日主，外部环境有利，利于扩张和获取资源。"
    elif WUXING_KE.get(ly_wx) == dm_wx:
        relation = "克制"
        impact = "流年克制日主，外部压力增大，宜守不宜攻。"
    elif WUXING_SHENG.get(dm_wx) == ly_wx:
        relation = "泄秀"
        impact = "日主生流年，才华外泄之象。利于产品发布和品牌曝光，但消耗较大。"
    elif WUXING_KE.get(dm_wx) == ly_wx:
        relation = "耗财"
        impact = "日主克流年，耗费资源之象。投入大但产出不确定。"
    else:
        relation = "比和"
        impact = "流年与日主同类，竞争加剧但也有合作机会。"

    return {
        "year_gz": ly_gz,
        "year_wx": ly_wx,
        "relation": relation,
        "impact": impact,
        "year": target_year,
    }


def full_type_b_analysis(company_name, found_date_str):
    """B类完整命理分析"""
    try:
        dt = datetime.strptime(found_date_str, "%Y-%m-%d").date()
    except:
        dt = date(2020, 1, 1)

    bazi = calc_bazi(dt)
    wuxing = calc_wuxing(bazi)
    gua = calc_gua(company_name, dt)
    name_result = analyze_name(company_name)
    ind_wx, ind_kw = guess_industry_wuxing(company_name)
    liunian = calc_liunian(bazi)

    # 综合建议
    dm_wx = bazi["day_master_wuxing"]
    missing = [k for k, v in wuxing.items() if v < 10]
    strong = [k for k, v in wuxing.items() if v >= 30]

    advice_parts = []
    advice_parts.append(f"{company_name}，{bazi['nayin']}命，{bazi['shengxiao']}年生。日主{bazi['day_master']}属{dm_wx}。")
    if missing:
        advice_parts.append(f"五行缺{'、'.join(missing)}，宜补。")
    if strong:
        advice_parts.append(f"五行{'、'.join(strong)}偏旺。")
    advice_parts.append(f"卦象{gua['name']}，{gua['nature']}之象。")
    advice_parts.append(f"名字总笔画{name_result['total']}，数理{name_result['shuli']}，{name_result['jixiong']}。")

    return {
        "company": company_name,
        "found_date": found_date_str,
        "bazi": bazi,
        "wuxing": wuxing,
        "gua": gua,
        "name_analysis": name_result,
        "industry_wuxing": {"element": ind_wx, "keyword": ind_kw},
        "liunian": liunian,
        "summary": "".join(advice_parts),
    }


# ═══════════════════════════════════════════
# Flask 路由
# ═══════════════════════════════════════════

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/api/type-b", methods=["POST"])
def api_type_b():
    data = request.json or {}
    name = data.get("company", "").strip()
    found_date = data.get("found_date", "2020-01-01").strip()
    if not name:
        return jsonify({"error": "请输入公司名"}), 400
    result = full_type_b_analysis(name, found_date)
    return jsonify(result)

@app.route("/api/type-a", methods=["POST"])
def api_type_a():
    """A类暂返回提示信息，需集成搜索API"""
    data = request.json or {}
    name = data.get("company", "").strip()
    return jsonify({
        "status": "coming_soon",
        "message": f"A类数据命盘需要接入企业数据API（如天眼查/企查查）。当前{name}的数据命盘正在开发中。请先体验B类玄学命理。",
    })


# ═══════════════════════════════════════════
# 前端 HTML
# ═══════════════════════════════════════════
INDEX_HTML = r"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>企业算命</title>
<style>
:root{--bg:#0a0a12;--s:#12121f;--s2:#1a1a2e;--bd:#2a2a45;--gold:#d4a846;--gd:#8a6d2b;
--red:#c44b4b;--green:#4bc47a;--blue:#4b8ec4;--purple:#8b5cf6;--text:#e8e8f0;--dim:#888899;--r:12px;}
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--text);min-height:100vh;}
.header{text-align:center;padding:40px 20px 10px;}
.header h1{font-size:2.2rem;background:linear-gradient(135deg,var(--gold),#f0d68a,var(--gold));-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:6px;}
.header p{color:var(--dim);font-size:.9rem;margin-top:6px;letter-spacing:2px;}
.form-area{max-width:600px;margin:24px auto;padding:0 20px;}
.form-row{display:flex;gap:10px;margin-bottom:10px;}
.form-row input{flex:1;background:var(--s2);border:1px solid var(--bd);border-radius:var(--r);padding:12px 16px;color:var(--text);font-size:.95rem;outline:none;}
.form-row input:focus{border-color:var(--gold);}
.form-row input::placeholder{color:var(--dim);}
.btn{background:linear-gradient(135deg,var(--gd),var(--gold));border:none;border-radius:var(--r);padding:12px 24px;color:#0a0a12;font-size:.95rem;font-weight:700;cursor:pointer;letter-spacing:2px;}
.btn:hover{transform:scale(1.02);}
.btn:disabled{opacity:.5;cursor:not-allowed;}
.tabs{display:flex;max-width:600px;margin:0 auto 20px;border-bottom:2px solid var(--bd);}
.tab{flex:1;padding:12px;text-align:center;cursor:pointer;color:var(--dim);font-size:.95rem;position:relative;transition:.2s;}
.tab.active{color:var(--gold);font-weight:700;}
.tab.active::after{content:'';position:absolute;bottom:-2px;left:20%;width:60%;height:2px;background:var(--gold);}
.tag{font-size:.6rem;padding:2px 6px;border-radius:4px;margin-left:4px;vertical-align:middle;}
.tag-b{background:var(--purple);color:#fff;}
.tag-a{background:var(--blue);color:#fff;}
.result{max-width:800px;margin:0 auto;padding:0 20px 60px;display:none;}
.result.visible{display:block;}
.card{background:var(--s);border:1px solid var(--bd);border-radius:var(--r);padding:18px;margin-bottom:14px;}
.card:hover{border-color:var(--gd);}
.card-title{display:flex;align-items:center;gap:8px;margin-bottom:12px;font-size:.95rem;font-weight:700;}
.icon{width:26px;height:26px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:.85rem;}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-bottom:14px;}
.meter{margin-bottom:8px;}
.meter-label{display:flex;justify-content:space-between;font-size:.78rem;color:var(--dim);margin-bottom:3px;}
.meter-bar{height:5px;background:var(--s2);border-radius:3px;overflow:hidden;}
.meter-fill{height:100%;border-radius:3px;transition:width .8s ease;}
.fortune-text{background:var(--s2);border-left:3px solid var(--gold);padding:14px 18px;margin:10px 0;font-size:.88rem;line-height:1.7;border-radius:0 var(--r) var(--r) 0;}
.bazi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;text-align:center;}
.bazi-cell .label{font-size:.7rem;color:var(--dim);}
.bazi-cell .value{font-size:1.1rem;color:var(--gold);font-weight:700;margin-top:4px;}
.bazi-cell .wx{font-size:.65rem;padding:2px 6px;border-radius:8px;margin-top:4px;display:inline-block;}
.wuxing-row{display:flex;justify-content:center;gap:14px;margin:14px 0;}
.wx-item{text-align:center;width:50px;}
.wx-circle{width:40px;height:40px;border-radius:50%;margin:0 auto 4px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;font-weight:700;border:2px solid;}
.wx-label{font-size:.72rem;color:var(--dim);}
.wx-val{font-size:.68rem;color:var(--text);margin-top:2px;}
.hexagram{display:flex;flex-direction:column;align-items:center;gap:4px;margin:10px 0;}
.hex-line{height:5px;border-radius:3px;}
.hex-yang{width:56px;background:var(--gold);}
.hex-yin{width:56px;display:flex;gap:7px;}
.hex-yin span{flex:1;height:5px;background:var(--gold);border-radius:3px;}
.relation-tag{font-size:.75rem;padding:3px 10px;border-radius:10px;margin:2px 4px;display:inline-block;}
.rel-good{border:1px solid var(--green);color:var(--green);background:rgba(75,196,122,.1);}
.rel-warn{border:1px solid var(--gold);color:var(--gold);background:rgba(212,168,70,.1);}
.rel-neutral{border:1px solid var(--dim);color:var(--dim);background:rgba(136,136,153,.1);}
.verdict{background:var(--s);border:1px solid var(--gd);border-radius:var(--r);padding:20px;margin-top:16px;}
.verdict h3{color:var(--gold);margin-bottom:8px;font-size:1rem;}
.verdict p{font-size:.88rem;line-height:1.7;}
.loading{text-align:center;padding:40px;display:none;}
.loading.visible{display:block;}
.spinner{width:40px;height:40px;border:3px solid var(--bd);border-top-color:var(--gold);border-radius:50%;animation:spin .8s linear infinite;margin:0 auto 12px;}
@keyframes spin{to{transform:rotate(360deg);}}
.coming-soon{text-align:center;padding:60px 20px;color:var(--dim);font-size:.95rem;}
.coming-soon h3{color:var(--gold);margin-bottom:12px;font-size:1.1rem;}
</style>
</head>
<body>
<div class="header">
  <h1>企业算命</h1>
  <p>输入公司名和注册日期，看看它的命</p>
</div>
<div class="form-area">
  <div class="form-row">
    <input type="text" id="nameInput" placeholder="公司名称（如：华为技术有限公司）">
  </div>
  <div class="form-row">
    <input type="date" id="dateInput" value="2000-01-01">
    <button class="btn" id="goBtn" onclick="doAnalysis()">起卦</button>
  </div>
</div>
<div class="tabs" id="tabs" style="display:none;">
  <div class="tab active" onclick="switchTab('b')">玄学命理 <span class="tag tag-b">B</span></div>
  <div class="tab" onclick="switchTab('a')">数据命盘 <span class="tag tag-a">A</span></div>
</div>
<div class="loading" id="loading"><div class="spinner"></div><p id="loadingText">排盘中...</p></div>
<div class="result" id="resultB"></div>
<div class="result" id="resultA"></div>

<script>
const WX_COLORS={"金":"#f0d68a","木":"#4bc47a","水":"#4b8ec4","火":"#c44b4b","土":"#c49b4b"};
let currentTab='b';

async function doAnalysis(){
  const name=document.getElementById('nameInput').value.trim();
  const dt=document.getElementById('dateInput').value;
  if(!name){alert('请输入公司名');return;}
  document.getElementById('goBtn').disabled=true;
  document.getElementById('loading').classList.add('visible');
  document.getElementById('tabs').style.display='none';
  document.getElementById('resultB').classList.remove('visible');
  document.getElementById('resultA').classList.remove('visible');
  document.getElementById('loadingText').textContent='天干地支排列中...';
  await sleep(500);
  document.getElementById('loadingText').textContent='五行生克推演中...';

  try{
    const res=await fetch('/api/type-b',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({company:name,found_date:dt})});
    const data=await res.json();
    await sleep(500);
    document.getElementById('loadingText').textContent='卦象推演中...';
    await sleep(400);
    renderTypeB(data);
  }catch(e){alert('分析失败：'+e.message);}

  document.getElementById('loading').classList.remove('visible');
  document.getElementById('tabs').style.display='flex';
  document.getElementById('goBtn').disabled=false;
  switchTab('b');
}

function switchTab(t){
  currentTab=t;
  document.querySelectorAll('.tab').forEach((el,i)=>{
    el.classList.toggle('active',(i===0&&t==='b')||(i===1&&t==='a'));
  });
  document.getElementById('resultB').classList.toggle('visible',t==='b');
  document.getElementById('resultA').classList.toggle('visible',t==='a');
  if(t==='a')renderTypeA();
}

function renderTypeB(d){
  const bz=d.bazi, wx=d.wuxing, gua=d.gua, nm=d.name_analysis, ly=d.liunian, iwx=d.industry_wuxing;
  // 生成卦象线条
  let guaLines='';
  for(let i=0;i<6;i++){
    const bit=(gua.index>>(5-i))&1;
    guaLines+=bit?'<div class="hex-line hex-yang"></div>':'<div class="hex-line hex-yin"><span></span><span></span></div>';
  }
  // 名字五行关系标签
  let relTags=nm.relations.map(r=>{
    const cls=r.includes('吉')?'rel-good':r.includes('注意')?'rel-warn':'rel-neutral';
    return `<span class="relation-tag ${cls}">${r}</span>`;
  }).join('');
  // 五行条形图
  let wxBars=Object.entries(wx).map(([k,v])=>`
    <div class="meter"><div class="meter-label"><span>${k}</span><span>${v}%</span></div>
    <div class="meter-bar"><div class="meter-fill" style="width:${v}%;background:${WX_COLORS[k]}"></div></div></div>
  `).join('');

  document.getElementById('resultB').innerHTML=`
    <div class="card">
      <div class="card-title"><div class="icon" style="background:rgba(212,168,70,.15);color:var(--gold);">卦</div>企业八字</div>
      <div class="bazi-grid">
        ${[['年柱',bz.year],['月柱',bz.month],['日柱',bz.day],['时柱',bz.hour]].map(([l,v])=>`
          <div class="bazi-cell"><div class="label">${l}</div><div class="value">${v}</div>
          ${v.length>=2?`<div class="wx" style="background:${WX_COLORS[wxOfGan(v[0])]}22;color:${WX_COLORS[wxOfGan(v[0])]}">${wxOfGan(v[0])}</div>`:''}
          </div>`).join('')}
      </div>
      <div class="fortune-text">${bz.nayin}命，属${bz.shengxiao}。日主<b>${bz.day_master}</b>属<b>${bz.day_master_wuxing}</b>。</div>
    </div>

    <div class="grid">
      <div class="card">
        <div class="card-title"><div class="icon" style="background:rgba(139,92,246,.15);color:var(--purple);">五</div>五行格局</div>
        <div class="wuxing-row">
          ${['金','木','水','火','土'].map(w=>`
            <div class="wx-item">
              <div class="wx-circle" style="border-color:${WX_COLORS[w]};color:${WX_COLORS[w]};background:${WX_COLORS[w]}15;opacity:${.4+.6*wx[w]/Math.max(...Object.values(wx))}">${w}</div>
              <div class="wx-val">${wx[w]}%</div>
            </div>`).join('')}
        </div>
        ${wxBars}
      </div>

      <div class="card">
        <div class="card-title"><div class="icon" style="background:rgba(212,168,70,.15);color:var(--gold);">☰</div>卦象</div>
        <div style="text-align:center">
          <div class="hexagram">${guaLines}</div>
          <div style="font-size:1.2rem;color:var(--gold);font-weight:700;margin:8px 0;">${gua.name}</div>
          <div style="font-size:.8rem;color:var(--dim);">${gua.nature}</div>
        </div>
        <div class="fortune-text">${gua.desc}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><div class="icon" style="background:rgba(75,196,122,.15);color:var(--green);">笔</div>公司名解析</div>
      <div style="font-size:.85rem;margin-bottom:8px;">
        ${nm.chars.map(c=>`<span style="margin-right:12px;">「${c.char}」${c.bihua}画·${c.wuxing}</span>`).join('')}
      </div>
      <div style="font-size:.85rem;margin-bottom:8px;">总笔画 <b>${nm.total}</b>，数理 <b>${nm.shuli}</b>，<span style="color:${nm.jixiong==='大吉'?'var(--green)':nm.jixiong==='凶'?'var(--red)':'var(--gold)'};font-weight:700">${nm.jixiong}</span></div>
      <div>${relTags}</div>
    </div>

    <div class="card">
      <div class="card-title"><div class="icon" style="background:rgba(212,168,70,.15);color:var(--gold);">年</div>${ly.year} ${ly.year_gz}年运势</div>
      <div style="font-size:.85rem;margin-bottom:6px;">流年五行：<b>${ly.year_wx}</b> | 与日主关系：<b>${ly.relation}</b></div>
      <div class="fortune-text">${ly.impact}</div>
    </div>

    <div class="verdict">
      <h3>命理总论</h3>
      <p>${d.summary}</p>
    </div>
  `;
}

function renderTypeA(){
  document.getElementById('resultA').innerHTML=`
    <div class="coming-soon">
      <h3>A类 · 数据命盘</h3>
      <p>需要接入企业数据API（如天眼查/企查查等数据源）。<br>当前版本请先体验 B类·玄学命理。</p>
      <p style="margin-top:16px;font-size:.8rem;color:var(--dim);">接入后功能：实时工商数据 → 司法风险 → 舆情分析 → AI 综合评分</p>
    </div>`;
}

function wxOfGan(g){return{"甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水"}[g]||"土";}
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
document.getElementById('nameInput').addEventListener('keydown',e=>{if(e.key==='Enter')doAnalysis();});
</script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=18903, debug=False)

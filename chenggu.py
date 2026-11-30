"""Offline Yuan Tiangang Chenggu (称骨算命) calculation using integer qian (1两=10钱)."""
from datetime import date
from lunar import solar_to_lunar, MONTH_NAMES, DAY_NAMES, SHICHEN_NAMES


STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'

# 60 Jiazi year weights in qian (1 liang = 10 qian)
YEAR_WEIGHTS = {
    '甲子': 12, '丙子': 16, '戊子': 15, '庚子': 7, '壬子': 5,
    '乙丑': 9, '丁丑': 8, '己丑': 7, '辛丑': 7, '癸丑': 7,
    '丙寅': 6, '戊寅': 8, '庚寅': 9, '壬寅': 9, '甲寅': 12,
    '丁卯': 7, '己卯': 19, '辛卯': 12, '癸卯': 12, '乙卯': 8,
    '戊辰': 12, '庚辰': 12, '壬辰': 10, '甲辰': 8, '丙辰': 8,
    '己巳': 5, '辛巳': 6, '癸巳': 7, '乙巳': 7, '丁巳': 6,
    '庚午': 9, '壬午': 8, '甲午': 15, '丙午': 13, '戊午': 19,
    '辛未': 8, '癸未': 7, '乙未': 6, '丁未': 5, '己未': 6,
    '壬申': 7, '甲申': 5, '丙申': 5, '戊申': 14, '庚申': 8,
    '癸酉': 8, '乙酉': 15, '丁酉': 14, '己酉': 5, '辛酉': 16,
    '甲戌': 15, '丙戌': 6, '戊戌': 14, '庚戌': 9, '壬戌': 10,
    '乙亥': 9, '丁亥': 16, '己亥': 9, '辛亥': 17, '癸亥': 7,
}

# Lunar month 1..12 weights in qian
MONTH_WEIGHTS = [6, 7, 18, 9, 5, 16, 9, 15, 18, 8, 9, 5]

# Lunar day 1..30 weights in qian
DAY_WEIGHTS = [
    5, 10, 8, 15, 16, 15, 8, 16, 8, 16,
    9, 17, 8, 17, 10, 8, 9, 18, 5, 15,
    10, 9, 8, 9, 15, 18, 7, 8, 16, 6,
]

# Shichen 1..12 (子..亥) weights in qian
SHICHEN_WEIGHTS = [16, 6, 7, 10, 9, 16, 10, 8, 8, 9, 6, 6]

CN_DIGITS = '零一二三四五六七八九'

# Classic Yuan Tiangang Chenggu verses (21 = 二两一钱 .. 71 = 七两一钱)
VERSES = {
    21: '短命非业谓大空，平生灾难事重重，凶祸频临陷逆境，终世困苦事不成。',
    22: '身寒骨冷苦伶仃，此命推来行乞人，劳劳碌碌无度日，终年打拱过平生。',
    23: '此命推来骨肉轻，求谋做事事难成，妻儿兄弟应难许，别处他乡作散人。',
    24: '此命推来福禄无，门庭困苦总难荣，六亲骨肉皆无靠，流浪他乡作老翁。',
    25: '此命推来祖业微，门庭营度似稀奇，六亲骨肉如冰炭，一世勤劳自把持。',
    26: '平生衣禄苦中求，独自营谋事不休，离祖出门宜早计，晚来衣禄自无忧。',
    27: '一生作事少商量，难靠祖宗作主张，独马单枪空做去，早年晚岁总无长。',
    28: '一生行事似飘蓬，祖宗产业在梦中，若不过房改名姓，也当移徒二三通。',
    29: '初年运限未曾亨，纵有功名在后成，须过四旬才可立，移居改姓始为良。',
    30: '劳劳碌碌苦中求，东奔西走何日休，若使终身勤与俭，老来稍可免忧愁。',
    31: '忙忙碌碌苦中求，何日云开见日头，难得祖基家可立，中年衣食渐无忧。',
    32: '初年运蹇事难谋，渐有财源如水流，到得中年衣食旺，那时名利一齐收。',
    33: '早年做事事难成，百计徒劳枉费心，半世自如流水去，后来运到得黄金。',
    34: '此命福气果如何，僧道门中衣禄多，离祖出家方为妙，朝晚拜佛念弥陀。',
    35: '生平福量不周全，祖业根基觉少传，营事生涯宜守旧，时来衣食胜从前。',
    36: '不须劳碌过平生，独自成家福不轻，早有福星常照命，任君行去百般成。',
    37: '此命般般事不成，弟兄少力自孤行，虽然祖业须微有，来得明时去不明。',
    38: '一身骨肉最清高，早入簧门姓氏标，待到年将三十六，蓝衫脱去换红袍。',
    39: '此命终身运不通，劳劳作事尽皆空，苦心竭力成家计，到得那时在梦中。',
    40: '平生衣禄是绵长，件件心中自主张，前面风霜多受过，后来必定享安康。',
    41: '此命推来事不同，为人能干异凡庸，中年还有逍遥福，不比前时运未通。',
    42: '得宽怀处且宽怀，何用双眉皱不开，若使中年命运济，那时名利一起来。',
    43: '为人心性最聪明，作事轩昂近贵人，衣禄一生天数定，不须劳碌过平生。',
    44: '来事由天莫苦求，须知福禄胜前途，当年财帛难如意，晚景欣然便不忧。',
    45: '名利推来竟若何，前番辛苦后奔波，命中难养男和女，骨肉扶持也不多。',
    46: '东西南北尽皆通，出姓移居更觉隆，衣禄无穷无数定，中年晚景一般同。',
    47: '此命推来旺末年，妻荣子贵自怡然，平生原有滔滔福，财源滚滚似水源。',
    48: '初年运道未曾通，几许蹉跎命亦穷，兄弟六亲无依靠，一生事业晚来整。',
    49: '此命推来福不轻，自成自立显门庭，从来富贵人钦敬，使婢差奴过一生。',
    50: '为利为名终日劳，中年福禄也多遭，老来自有财星照，不比前番目下高。',
    51: '一世荣华事事通，不须劳碌自亨通，弟兄叔侄皆如意，家业成时福禄宏。',
    52: '一世亨通事事能，不须劳思自然宁，宗族欣然心皆好，家业丰亨自称心。',
    53: '此格推来气象真，兴家发达在其中，一生福禄安排定，却是人间一富翁。',
    54: '此命推来厚且清，诗书满腹看功成，丰衣足食自然稳，正是人间有福人。',
    55: '走马扬鞭争利名，少年作事费筹论，一朝福禄源源至，富贵荣华显六亲。',
    56: '此格推来礼义通，一身福禄用无穷，甜酸苦辣皆尝过，滚滚财源稳且丰。',
    57: '福禄盈盈万事全，一生荣耀显双亲，名扬威震人钦敬，处世逍遥似遇春。',
    58: '平生福禄自然来，名利兼全福寿偕，雁塔题名为贵客，紫袍金带走金阶。',
    59: '细推此格妙且清，必定才高礼义通，甲第之中应有分，扬鞭走马显威荣。',
    60: '一朝金榜快题名，显祖荣宗立大功，衣食定然原裕足，田园财帛更丰隆。',
    61: '不作朝中金榜客，定为世上大财翁，聪明天赋经书熟，名显高科自是荣。',
    62: '此命生来福不穷，读书必定显亲宗，紫衣金带为卿相，富贵荣华皆可同。',
    63: '命主为官福禄长，得来富贵定非常，名题金塔传金榜，定中高科天下扬。',
    64: '此格威权不可当，紫袍金带尘高堂，荣华富贵谁能及，积玉堆金满储仓。',
    65: '细推此命福不轻，安国安邦极品人，文绣雕梁政富贵，威声照耀四方闻。',
    66: '此格人间一福人，堆金积玉满堂春，从来富贵由天定，正笏垂绅谒圣君。',
    67: '此命生来福自宏，田园家业最高隆，平生衣禄丰盈足，一世荣华万事通。',
    68: '富贵由天莫苦求，万金家计不须谋，如今不比前番事，祖业根基水上舟。',
    69: '君是人间衣禄星，一生富贵众人钦，总然福禄由天定，安享荣华过一生。',
    70: '此命推来福不轻，何须愁虑苦劳心，一生天定衣与禄，富贵荣华主一生。',
    71: '此命生成大不同，公侯卿相在其中，一生自有逍遥福，富贵荣华极品隆。',
}


def get_verse(qian):
    return VERSES.get(int(qian), '')


def year_ganzhi(lunar_year):
    idx = (lunar_year - 4) % 60
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def format_weight(qian):
    liang, rem = divmod(int(qian), 10)
    if liang == 0:
        return f'{CN_DIGITS[rem]}钱'
    if rem == 0:
        return f'{CN_DIGITS[liang]}两'
    return f'{CN_DIGITS[liang]}两{CN_DIGITS[rem]}钱'


def compute_chenggu(calendar, year, month, day, shichen):
    """Compute Chenggu bone weights from solar or lunar birth date and shichen (1..12)."""
    if calendar not in ('solar', 'lunar'):
        raise ValueError('历法仅支持公历（solar）或农历（lunar）')
    if not (1900 <= year <= 2100):
        raise ValueError('年份需在 1900 至 2100 之间')
    if not (1 <= shichen <= 12):
        raise ValueError('时辰序号需在 1（子时）至 12（亥时）之间')

    if calendar == 'solar':
        try:
            solar_d = date(year, month, day)
        except ValueError as exc:
            raise ValueError('公历日期无效，请检查年、月、日') from exc
        lunar_year, lunar_month, lunar_day, is_leap = solar_to_lunar(solar_d)
        source_label = f'公历 {year:04d}-{month:02d}-{day:02d} {SHICHEN_NAMES[shichen - 1]}时'
    else:
        if not (1 <= month <= 12) or not (1 <= day <= 30):
            raise ValueError('农历月份需在 1–12，日期需在 1–30')
        lunar_year, lunar_month, lunar_day, is_leap = year, month, day, False
        source_label = f'农历 {year}年{MONTH_NAMES[month - 1]}月{DAY_NAMES[day - 1]} {SHICHEN_NAMES[shichen - 1]}时'

    gz = year_ganzhi(lunar_year)
    w_year = YEAR_WEIGHTS[gz]
    w_month = MONTH_WEIGHTS[lunar_month - 1]
    w_day = DAY_WEIGHTS[lunar_day - 1]
    w_hour = SHICHEN_WEIGHTS[shichen - 1]
    total = w_year + w_month + w_day + w_hour

    month_name = ('闰' if is_leap else '') + MONTH_NAMES[lunar_month - 1] + '月'
    day_name = DAY_NAMES[lunar_day - 1]
    sc_name = SHICHEN_NAMES[shichen - 1] + '时'

    return dict(
        calendar=calendar,
        input_year=year,
        input_month=month,
        input_day=day,
        source_label=source_label,
        lunar_year=lunar_year,
        lunar_month=lunar_month,
        lunar_day=lunar_day,
        is_leap=is_leap,
        shichen=shichen,
        pillars=[
            dict(name='年骨', label=f'{gz}年', qian=w_year, text=format_weight(w_year)),
            dict(name='月骨', label=month_name, qian=w_month, text=format_weight(w_month)),
            dict(name='日骨', label=day_name, qian=w_day, text=format_weight(w_day)),
            dict(name='时骨', label=sc_name, qian=w_hour, text=format_weight(w_hour)),
        ],
        total_qian=total,
        total_text=format_weight(total),
        verse=get_verse(total),
    )

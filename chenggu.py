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
    )

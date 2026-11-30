"""Offline Chinese lunar calendar conversion (1900-2100) with zero dependencies."""
from datetime import date, timedelta


# Standard 1900-2100 lunar year bitmasks:
# bits 0-3: leap month (0 if none)
# bits 4-15: 12 regular months (bit 15 = month 1 ... bit 4 = month 12; 1=30d, 0=29d)
# bit 16: leap month days (1=30d, 0=29d)
LUNAR_INFO = [
    0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,
    0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x1d255, 0x0b540, 0x0d6a0, 0x0ada2, 0x095b0, 0x14977,
    0x04970, 0x0a4b0, 0x0b4b5, 0x06a50, 0x06d40, 0x1ab54, 0x02b60, 0x09570, 0x052f2, 0x04970,
    0x06566, 0x0d4a0, 0x0ea50, 0x06e95, 0x05ad0, 0x02b60, 0x186e3, 0x092e0, 0x1c8d7, 0x0c950,
    0x0d4a0, 0x1d8a6, 0x0b550, 0x056a0, 0x1a5b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0b557,
    0x06ca0, 0x0b550, 0x15355, 0x04da0, 0x0a5b0, 0x14573, 0x052b0, 0x0a9a8, 0x0e950, 0x06aa0,
    0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05260, 0x0f263, 0x0d950, 0x05b57, 0x056a0,
    0x096d0, 0x04dd5, 0x04ad0, 0x0a4d0, 0x0d4d4, 0x0d250, 0x0d558, 0x0b540, 0x0b6a0, 0x195a6,
    0x095b0, 0x049b0, 0x0a974, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0af46, 0x0ab60, 0x09570,
    0x04af5, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06b58, 0x05ac0, 0x0ab60, 0x096d5, 0x092e0,
    0x0c960, 0x0d954, 0x0d4a0, 0x0da50, 0x07552, 0x056a0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,
    0x0a950, 0x0b4a0, 0x0baa4, 0x0ad50, 0x055d9, 0x04ba0, 0x0a5b0, 0x15176, 0x052b0, 0x0a930,
    0x07954, 0x06aa0, 0x0ad50, 0x05b52, 0x04b60, 0x0a6e6, 0x0a4e0, 0x0d260, 0x0ea65, 0x0d530,
    0x05aa0, 0x076a3, 0x096d0, 0x04afb, 0x04ad0, 0x0a4d0, 0x1d0b6, 0x0d250, 0x0d520, 0x0dd45,
    0x0b5a0, 0x056d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0aa50, 0x1b255, 0x06d20, 0x0ada0,
    0x14b63, 0x09370, 0x049f8, 0x04970, 0x064b0, 0x168a6, 0x0ea50, 0x06b20, 0x1a6c4, 0x0aae0,
    0x092e0, 0x0d2e3, 0x0c960, 0x0d557, 0x0d4a0, 0x0da50, 0x05d55, 0x056a0, 0x0a6d0, 0x055d4,
    0x052d0, 0x0a9b8, 0x0a950, 0x0b4a0, 0x0b6a6, 0x0ad50, 0x055a0, 0x0aba4, 0x0a5b0, 0x052b0,
    0x0b273, 0x06930, 0x07337, 0x06aa0, 0x0ad50, 0x14b55, 0x04b60, 0x0a570, 0x054e4, 0x0d160,
    0x0e968, 0x0d520, 0x0daa0, 0x16aa6, 0x056d0, 0x04ae0, 0x0a9d4, 0x0a2d0, 0x0d150, 0x0f252,
    0x0d520,
]

MONTH_NAMES = ['正', '二', '三', '四', '五', '六', '七', '八', '九', '十', '冬', '腊']
DAY_NAMES = [
    '初一', '初二', '初三', '初四', '初五', '初六', '初七', '初八', '初九', '初十',
    '十一', '十二', '十三', '十四', '十五', '十六', '十七', '十八', '十九', '二十',
    '廿一', '廿二', '廿三', '廿四', '廿五', '廿六', '廿七', '廿八', '廿九', '三十',
]
SHICHEN_NAMES = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']


def _leap_month(year):
    return LUNAR_INFO[year - 1900] & 0xf


def _leap_days(year):
    if _leap_month(year):
        return 30 if (LUNAR_INFO[year - 1900] & 0x10000) else 29
    return 0


def _month_days(year, month):
    return 30 if (LUNAR_INFO[year - 1900] & (0x10000 >> month)) else 29


def _year_days(year):
    total = 348
    info = LUNAR_INFO[year - 1900]
    mask = 0x8000
    while mask > 0x8:
        if info & mask:
            total += 1
        mask >>= 1
    return total + _leap_days(year)


def solar_to_lunar(solar_date):
    """Return (lunar_year, lunar_month, lunar_day, is_leap) for a datetime.date."""
    base = date(1900, 1, 31)
    offset = (solar_date - base).days
    if offset < 0 or solar_date.year > 2100:
        raise ValueError('仅支持 1900-01-31 至 2100-12-31 的离线农历换算')
    year = 1900
    while year < 2101:
        days = _year_days(year)
        if offset < days:
            break
        offset -= days
        year += 1

    leap = _leap_month(year)
    is_leap = False
    month = 1
    while month <= 12:
        if leap > 0 and month == leap + 1 and not is_leap:
            month -= 1
            is_leap = True
            days = _leap_days(year)
        else:
            days = _month_days(year, month)
        if offset < days:
            break
        offset -= days
        if is_leap and month == leap:
            is_leap = False
        month += 1
    return year, month, offset + 1, is_leap


def shichen_index(hour):
    """Return 1-based shichen index (1=子 .. 12=亥) for hour 0..23."""
    return ((hour + 1) // 2) % 12 + 1


def lunar_time_info(dt):
    """Return dict with lunar date, shichen index/name, and 3 numbers [month, day, shichen]."""
    year, month, day, is_leap = solar_to_lunar(dt.date())
    sc = shichen_index(dt.hour)
    month_label = ('闰' if is_leap else '') + MONTH_NAMES[month - 1] + '月'
    day_label = DAY_NAMES[day - 1]
    sc_label = SHICHEN_NAMES[sc - 1] + '时'
    return dict(
        lunar_year=year,
        lunar_month=month,
        lunar_day=day,
        is_leap=is_leap,
        shichen=sc,
        label=f'农历{month_label}{day_label} · {sc_label}',
        numbers=[month, day, sc],
    )

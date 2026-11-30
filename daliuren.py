"""Offline Da Liuren (大六壬) chart engine following 《大六壬指南》 conventions."""
from datetime import date, datetime, timezone, timedelta
import math


STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'

# Five elements: 0=木, 1=火, 2=土, 3=金, 4=水
STEM_WUXING = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]
BRANCH_WUXING = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4]

# Ten stems -> earthly branch residence (十干寄宫)
JIGONG = [2, 4, 5, 7, 5, 7, 8, 10, 11, 1]

# Reverse mapping: branch -> list of stems residing there (for 涉害)
BRANCH_STEMS = [[] for _ in range(12)]
for _s, _b in enumerate(JIGONG):
    BRANCH_STEMS[_b].append(_s)

# Five combinations of stems (天干五合): 甲己(0-5), 乙庚(1-6), 丙辛(2-7), 丁壬(3-8), 戊癸(4-9)
HE_STEM = [5, 6, 7, 8, 9, 0, 1, 2, 3, 4]

# Punishment map (地支相刑) for 伏吟
XING_MAP = {
    0: 3, 3: 0,           # 子刑卯, 卯刑子
    2: 5, 5: 8, 8: 2,     # 寅刑巳, 巳刑申, 申刑寅
    1: 10, 10: 7, 7: 1,   # 丑刑戌, 戌刑未, 未刑丑
    4: 4, 6: 6, 9: 9, 11: 11,  # 辰午酉亥自刑
}
SELF_XING = {4, 6, 9, 11}

# Post-horse (驿马) by branch % 4: 申子辰(0)->寅(2), 巳酉丑(1)->亥(11), 寅午戌(2)->申(8), 亥卯未(3)->巳(5)
YIMA = {0: 2, 1: 11, 2: 8, 3: 5}

# Twelve heavenly generals (十二天将)
GENERALS_SHORT = ['贵', '蛇', '朱', '六', '勾', '青', '空', '白', '常', '玄', '阴', '后']
GENERALS_FULL = ['贵人', '腾蛇', '朱雀', '六合', '勾陈', '青龙', '天空', '白虎', '太常', '玄武', '太阴', '天后']

# Day/Night Nobleman (甲戊庚牛羊, 乙己鼠猴乡, 丙丁猪鸡位, 壬癸兔蛇藏, 六辛逢马虎)
DAY_GUIREN = [1, 0, 11, 11, 1, 0, 1, 6, 3, 3]
NIGHT_GUIREN = [7, 8, 9, 9, 7, 8, 7, 2, 5, 5]

# Month general names (十二月将)
YUEJIANG_NAMES = {
    11: '登明', 10: '河魁', 9: '从魁', 8: '传送', 7: '小吉', 6: '胜光',
    5: '太乙', 4: '天罡', 3: '太冲', 2: '功曹', 1: '大吉', 0: '神后',
}

# Monthly general order by solar longitude (330..360 -> 亥, 0..30 -> 戌, ...)
YUEJIANG_BY_SECTOR = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0]

# Six relatives (六亲) relative to day stem's five element
LIUQIN_BY_DIFF = {0: '兄弟', 1: '子孙', 2: '妻财', 3: '官鬼', 4: '父母'}


def controls(w1, w2):
    """Return True if five-element w1 controls (克) w2."""
    return (w1 + 2) % 5 == w2


def solar_longitude(dt):
    """Return apparent solar ecliptic longitude in degrees [0, 360) using Meeus formula."""
    utc = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone(timedelta(hours=8))).astimezone(timezone.utc)
    y, m = utc.year, utc.month
    d = utc.day + (utc.hour + (utc.minute + utc.second / 60.0) / 60.0) / 24.0
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    jd = int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    mean_anom = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360.0)
    c = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(mean_anom)
         + (0.019993 - 0.000101 * t) * math.sin(2 * mean_anom)
         + 0.000289 * math.sin(3 * mean_anom))
    omega = math.radians(125.04 - 1934.136 * t)
    apparent = (l0 + c - 0.00569 - 0.00478 * math.sin(omega)) % 360.0
    return apparent


def four_pillars_and_general(dt):
    """Compute GanZhi four pillars, xunkong, and month general (中气换月将) for dt."""
    lon = solar_longitude(dt)
    # Year pillar changes at Lichun (315 deg)
    gz_year = dt.year - 1 if (dt.month <= 2 and 270.0 <= lon < 315.0) else dt.year
    year_idx = (gz_year - 4) % 60
    year_s, year_b = year_idx % 10, year_idx % 12

    # Month pillar changes at 12 Jie solar terms starting from Lichun (315 deg -> 寅)
    m_offset = int(((lon - 315.0) % 360.0) // 30)
    month_b = (2 + m_offset) % 12
    month_s = ((year_s % 5) * 2 + 2 + m_offset) % 10

    # Day pillar (anchor 2000-01-01 = 戊午, idx 54)
    day_idx = (54 + (dt.date() - date(2000, 1, 1)).days) % 60
    day_s, day_b = day_idx % 10, day_idx % 12

    # Hour pillar (standard 2-hour shichen)
    hour_b = ((dt.hour + 1) // 2) % 12
    hour_s = ((day_s % 5) * 2 + hour_b) % 10

    # Month general changes at 12 Zhongqi (330 deg 雨水 -> 亥, 0 deg 春分 -> 戌, ...)
    yj_sector = int(((lon + 30.0) % 360.0) // 30)
    yue_jiang = YUEJIANG_BY_SECTOR[yj_sector]

    xun_start_b = (day_b - day_s) % 12
    xunkong = [(xun_start_b - 2) % 12, (xun_start_b - 1) % 12]

    return dict(
        year=(year_s, year_b),
        month=(month_s, month_b),
        day=(day_s, day_b),
        hour=(hour_s, hour_b),
        yue_jiang=yue_jiang,
        xunkong=xunkong,
        solar_lon=round(lon, 2),
    )


def _shehai_depth(sky_b, earth_b, is_zei):
    """Count how many times sky_b encounters control (克) walking earth_b -> sky_b."""
    w_sky = BRANCH_WUXING[sky_b]
    depth = 0
    pos = earth_b
    for _ in range(12):
        # Check earth branch at pos
        w_pos = BRANCH_WUXING[pos]
        if is_zei:
            if controls(w_pos, w_sky):
                depth += 1
            for st in BRANCH_STEMS[pos]:
                if controls(STEM_WUXING[st], w_sky):
                    depth += 1
        else:
            if controls(w_sky, w_pos):
                depth += 1
            for st in BRANCH_STEMS[pos]:
                if controls(w_sky, STEM_WUXING[st]):
                    depth += 1
        if pos == sky_b:
            break
        pos = (pos + 1) % 12
    return depth


def _pick_by_biyong_shehai(candidates, day_s, is_zei, c1, c3):
    """Resolve multiple 贼/克 candidates via 比用 -> 涉害 -> 孟仲季 -> 复等."""
    # Deduplicate by upper branch, preserving lesson order
    seen = set()
    uniq = []
    for upper, lower_earth in candidates:
        if upper not in seen:
            seen.add(upper)
            uniq.append((upper, lower_earth))
    if len(uniq) == 1:
        return uniq[0][0], ('重审' if is_zei else '元首')

    # 比用: same Yin-Yang as day stem (even = Yang, odd = Yin)
    matched = [(u, e) for u, e in uniq if (u % 2) == (day_s % 2)]
    if len(matched) == 1:
        return matched[0][0], '比用'

    pool = matched if matched else uniq
    # 涉害
    scored = [(_shehai_depth(u, e, is_zei), u, e) for u, e in pool]
    max_depth = max(s[0] for s in scored)
    top = [(u, e) for d, u, e in scored if d == max_depth]
    if len(top) == 1:
        return top[0][0], '涉害'

    # 孟 (寅申巳亥: 2,5,8,11) -> 仲 (子午卯酉: 0,3,6,9)
    meng = [(u, e) for u, e in top if e in (2, 5, 8, 11)]
    if len(meng) == 1:
        return meng[0][0], '见机'
    zhong = [(u, e) for u, e in top if e in (0, 3, 6, 9)]
    if len(zhong) == 1:
        return zhong[0][0], '察微'

    # 复等: Yang day takes c1, Yin day takes c3
    return (c1 if day_s % 2 == 0 else c3), '复等'


def _compute_sanchuan(day_s, day_b, yue_jiang, zhan_shi, sky, earth, lessons):
    """Compute (初传, 中传, 末传, 课体) using the nine methods (九宗门)."""
    c1, c2, c3, c4 = [u for u, _ in lessons]
    g = JIGONG[day_s]

    # Collect 贼 (lower controls upper) and 克 (upper controls lower)
    zei = []
    ke = []
    lesson_meta = [
        (c1, STEM_WUXING[day_s], g),
        (c2, BRANCH_WUXING[c1], c1),
        (c3, BRANCH_WUXING[day_b], day_b),
        (c4, BRANCH_WUXING[c3], c3),
    ]
    for upper, lower_wx, lower_earth in lesson_meta:
        upper_wx = BRANCH_WUXING[upper]
        if controls(lower_wx, upper_wx):
            zei.append((upper, lower_earth))
        elif controls(upper_wx, lower_wx):
            ke.append((upper, lower_earth))

    # Special case: 伏吟 (yue_jiang == zhan_shi)
    if yue_jiang == zhan_shi:
        if zei or ke:
            chu, _ = _pick_by_biyong_shehai(zei or ke, day_s, bool(zei), c1, c3)
            zhong = XING_MAP[chu] if chu not in SELF_XING else (c3 if day_s % 2 == 0 else c1)
        else:
            if day_s % 2 == 0:
                chu = c1
                zhong = XING_MAP[chu] if chu not in SELF_XING else c3
            else:
                chu = c3
                zhong = XING_MAP[chu] if chu not in SELF_XING else c1
        if zhong in SELF_XING or XING_MAP[zhong] == chu:
            mo = (zhong + 6) % 12
        else:
            mo = XING_MAP[zhong]
        return [chu, zhong, mo], '伏吟'

    is_fanyin = (yue_jiang - zhan_shi) % 12 == 6

    # 1-3. 贼克 / 比用 / 涉害
    if zei:
        chu, keti = _pick_by_biyong_shehai(zei, day_s, True, c1, c3)
        return [chu, sky(chu), sky(sky(chu))], (f'返吟·{keti}' if is_fanyin else keti)
    if ke:
        chu, keti = _pick_by_biyong_shehai(ke, day_s, False, c1, c3)
        return [chu, sky(chu), sky(sky(chu))], (f'返吟·{keti}' if is_fanyin else keti)

    # 返吟无克 (井栏射)
    if is_fanyin:
        chu = YIMA[day_b % 4]
        return [chu, c3, c1], '返吟'

    # 4. 遥克 (only when 4 lessons are not 八专; check lessons 2, 3, 4 vs day_s)
    if g != day_b:
        w_day = STEM_WUXING[day_s]
        haoshi = [(u, e) for u, _, e in lesson_meta[1:] if controls(BRANCH_WUXING[u], w_day)]
        if haoshi:
            chu, _ = _pick_by_biyong_shehai(haoshi, day_s, False, c1, c3)
            return [chu, sky(chu), sky(sky(chu))], '遥克·蒿矢'
        tanshe = [(u, e) for u, _, e in lesson_meta[1:] if controls(w_day, BRANCH_WUXING[u])]
        if tanshe:
            chu, _ = _pick_by_biyong_shehai(tanshe, day_s, True, c1, c3)
            return [chu, sky(chu), sky(sky(chu))], '遥克·弹射'

    # 7. 八专 (干寄宫 == 日支)
    if g == day_b:
        chu = (c1 + 2) % 12 if day_s % 2 == 0 else (c4 - 2) % 12
        return [chu, c1, c1], '八专'

    # 6. 别责 (四课不全，即有重课)
    distinct_lessons = {(c1, g), (c2, c1), (c3, day_b), (c4, c3)}
    if len(distinct_lessons) < 4:
        if day_s % 2 == 0:
            chu = sky(JIGONG[HE_STEM[day_s]])
        else:
            chu = (day_b + 4) % 12
        return [chu, c1, c1], '别责'

    # 5. 昴星
    if day_s % 2 == 0:
        return [sky(9), c3, c1], '昴星·虎视'
    return [earth(9), c1, c3], '昴星·冬蛇'


def compute_daliuren(dt, yue_jiang_override=None, is_day_override=None):
    """Compute a complete Da Liuren chart for a datetime (aware or local naive)."""
    info = four_pillars_and_general(dt)
    year_s, year_b = info['year']
    month_s, month_b = info['month']
    day_s, day_b = info['day']
    hour_s, hour_b = info['hour']
    zhan_shi = hour_b
    yue_jiang = info['yue_jiang'] if yue_jiang_override is None else int(yue_jiang_override) % 12

    def sky(earth_b):
        return (earth_b - zhan_shi + yue_jiang) % 12

    def earth(sky_b):
        return (sky_b - yue_jiang + zhan_shi) % 12

    # Sky board indexed by earth branch 0..11
    sky_board = [sky(eb) for eb in range(12)]

    # Day / Night nobleman (卯..申 = 3..8 is daytime)
    is_day = (3 <= zhan_shi <= 8) if is_day_override is None else bool(is_day_override)
    guiren_sky = DAY_GUIREN[day_s] if is_day else NIGHT_GUIREN[day_s]
    guiren_earth = earth(guiren_sky)
    # 亥子丑寅卯辰 (11,0,1,2,3,4) -> 顺布 (+1); 巳午未申酉戌 (5..10) -> 逆布 (-1)
    direction = 1 if guiren_earth in (11, 0, 1, 2, 3, 4) else -1

    # General placed on each earth branch (0..11)
    generals_by_earth = [''] * 12
    generals_by_sky = [''] * 12
    for offset, g_short in enumerate(GENERALS_SHORT):
        eb = (guiren_earth + direction * offset) % 12
        sb = sky_board[eb]
        generals_by_earth[eb] = g_short
        generals_by_sky[sb] = g_short

    # Four lessons
    g = JIGONG[day_s]
    c1 = sky(g)
    c2 = sky(c1)
    c3 = sky(day_b)
    c4 = sky(c3)
    lessons = [(c1, g), (c2, c1), (c3, day_b), (c4, c3)]

    # Three transmissions (三传)
    sanchuan_idx, keti = _compute_sanchuan(day_s, day_b, yue_jiang, zhan_shi, sky, earth, lessons)

    def liuqin(branch_idx):
        diff = (BRANCH_WUXING[branch_idx] - STEM_WUXING[day_s]) % 5
        return LIUQIN_BY_DIFF[diff]

    xunkong_set = set(info['xunkong'])
    sanchuan = [
        dict(
            stage=stage,
            branch=BRANCHES[b],
            general=generals_by_sky[b],
            liuqin=liuqin(b),
            kong=(b in xunkong_set),
        )
        for stage, b in zip(('初传', '中传', '末传'), sanchuan_idx)
    ]

    sike = [
        dict(name='一课', upper=BRANCHES[c1], lower=STEMS[day_s], general=generals_by_sky[c1]),
        dict(name='二课', upper=BRANCHES[c2], lower=BRANCHES[c1], general=generals_by_sky[c2]),
        dict(name='三课', upper=BRANCHES[c3], lower=BRANCHES[day_b], general=generals_by_sky[c3]),
        dict(name='四课', upper=BRANCHES[c4], lower=BRANCHES[c3], general=generals_by_sky[c4]),
    ]

    return dict(
        pillars=[
            STEMS[year_s] + BRANCHES[year_b],
            STEMS[month_s] + BRANCHES[month_b],
            STEMS[day_s] + BRANCHES[day_b],
            STEMS[hour_s] + BRANCHES[hour_b],
        ],
        yue_jiang=BRANCHES[yue_jiang],
        yue_jiang_name=YUEJIANG_NAMES[yue_jiang],
        zhan_shi=BRANCHES[zhan_shi],
        guiren_mode='昼贵' if is_day else '夜贵',
        xunkong=[BRANCHES[b] for b in info['xunkong']],
        keti=keti,
        sky_board=[BRANCHES[b] for b in sky_board],
        generals_by_earth=generals_by_earth,
        sike=sike,
        sanchuan=sanchuan,
        solar_lon=info['solar_lon'],
    )

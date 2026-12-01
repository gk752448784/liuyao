// Offline core engine for 指间 · 推步记 (Android WebView / Mobile Web)
// 100% algorithmic parity with lunar.py, chenggu.py, daliuren.py, and core.py.
(function (root) {
  'use strict';

  const STEMS = '甲乙丙丁戊己庚辛壬癸';
  const BRANCHES = '子丑寅卯辰巳午未申酉戌亥';
  const CN_DIGITS = '零一二三四五六七八九';

  // ---------------- 1. Offline Lunar Calendar (1900-2100) ----------------
  const LUNAR_INFO = [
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
  ];
  const MONTH_NAMES = ['正', '二', '三', '四', '五', '六', '七', '八', '九', '十', '冬', '腊'];
  const DAY_NAMES = [
    '初一', '初二', '初三', '初四', '初五', '初六', '初七', '初八', '初九', '初十',
    '十一', '十二', '十三', '十四', '十五', '十六', '十七', '十八', '十九', '二十',
    '廿一', '廿二', '廿三', '廿四', '廿五', '廿六', '廿七', '廿八', '廿九', '三十',
  ];
  const SHICHEN_NAMES = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];

  function leapMonth(y) { return LUNAR_INFO[y - 1900] & 0xf; }
  function leapDays(y) { return leapMonth(y) ? ((LUNAR_INFO[y - 1900] & 0x10000) ? 30 : 29) : 0; }
  function monthDays(y, m) { return (LUNAR_INFO[y - 1900] & (0x10000 >> m)) ? 30 : 29; }
  function yearDays(y) {
    let total = 348;
    const info = LUNAR_INFO[y - 1900];
    for (let mask = 0x8000; mask > 0x8; mask >>= 1) {
      if (info & mask) total += 1;
    }
    return total + leapDays(y);
  }

  function solarToLunar(year, month, day) {
    const base = Date.UTC(1900, 0, 31);
    const target = Date.UTC(year, month - 1, day);
    let offset = Math.round((target - base) / 86400000);
    if (offset < 0 || year > 2100) {
      throw new Error('仅支持 1900-01-31 至 2100-12-31 的离线农历换算');
    }
    let y = 1900;
    while (y < 2101) {
      const days = yearDays(y);
      if (offset < days) break;
      offset -= days;
      y += 1;
    }
    const leap = leapMonth(y);
    let isLeap = false;
    let m = 1;
    while (m <= 12) {
      let days;
      if (leap > 0 && m === leap + 1 && !isLeap) {
        m -= 1;
        isLeap = true;
        days = leapDays(y);
      } else {
        days = monthDays(y, m);
      }
      if (offset < days) break;
      offset -= days;
      if (isLeap && m === leap) isLeap = false;
      m += 1;
    }
    return { lunarYear: y, lunarMonth: m, lunarDay: offset + 1, isLeap };
  }

  function shichenIndex(hour) {
    return (Math.floor((hour + 1) / 2) % 12) + 1;
  }

  function lunarTimeInfo(dt) {
    const { lunarYear, lunarMonth, lunarDay, isLeap } = solarToLunar(dt.getFullYear(), dt.getMonth() + 1, dt.getDate());
    const sc = shichenIndex(dt.getHours());
    const mLabel = (isLeap ? '闰' : '') + MONTH_NAMES[lunarMonth - 1] + '月';
    const dLabel = DAY_NAMES[lunarDay - 1];
    const scLabel = SHICHEN_NAMES[sc - 1] + '时';
    return {
      lunarYear, lunarMonth, lunarDay, isLeap, shichen: sc,
      label: `农历${mLabel}${dLabel} · ${scLabel}`,
      numbers: [lunarMonth, lunarDay, sc],
    };
  }

  function formatIsoLocal(dt) {
    const pad = (n) => String(n).padStart(2, '0');
    const offMin = -dt.getTimezoneOffset();
    const sign = offMin >= 0 ? '+' : '-';
    const absMin = Math.abs(offMin);
    const oh = pad(Math.floor(absMin / 60));
    const om = pad(absMin % 60);
    return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}:${pad(dt.getSeconds())}${sign}${oh}:${om}`;
  }

  // ---------------- 2. Cryptographic Random (CSPRNG) ----------------
  function secureRandBelow(n) {
    const cryptoObj = (typeof crypto !== 'undefined' && crypto.getRandomValues) ? crypto : null;
    if (!cryptoObj) throw new Error('当前环境不支持加密安全随机数');
    const maxUnbiased = Math.floor(0x100000000 / n) * n;
    const buf = new Uint32Array(1);
    let val;
    do {
      cryptoObj.getRandomValues(buf);
      val = buf[0];
    } while (val >= maxUnbiased);
    return val % n;
  }

  // ---------------- 3. Liuyao ----------------
  const LIUYAO_NAMES = { 6: '老阴 · 动爻', 7: '少阳', 8: '少阴', 9: '老阳 · 动爻' };
  const POSITIONS = ['初爻', '二爻', '三爻', '四爻', '五爻', '上爻'];

  function toss() {
    return [2 + secureRandBelow(2), 2 + secureRandBelow(2), 2 + secureRandBelow(2)];
  }

  function yaoLine(v) {
    return (v % 2) ? '━━━━━━━' : '━━━　━━━';
  }

  // ---------------- 4. Xiao Liuren (6 & 9 palace) ----------------
  const PALACES_6 = ['大安', '留连', '速喜', '赤口', '小吉', '空亡'];
  const PALACES_9 = ['大安', '留连', '速喜', '赤口', '小吉', '空亡', '病符', '桃花', '天德'];
  const XLR_MODES = { 6: PALACES_6, 9: PALACES_9 };
  const XLR_METHODS = {
    time: '时间起课（离线农历月、日、时辰）',
    numbers: '报数起课（手动输入三个正整数）',
    random: '随机起课（系统加密随机源独立抽取三数）',
  };

  function randomXlrNumbers(mode) {
    const palaces = XLR_MODES[Number(mode)];
    if (!palaces) throw new Error('宫制仅支持 6 或 9');
    return [1 + secureRandBelow(palaces.length), 1 + secureRandBelow(palaces.length), 1 + secureRandBelow(palaces.length)];
  }

  function computeXiaoliuren(numbers, mode) {
    const palaces = XLR_MODES[Number(mode)];
    if (!palaces) throw new Error('宫制仅支持 6 或 9');
    if (!Array.isArray(numbers) || numbers.length !== 3 || numbers.some((n) => !Number.isInteger(n) || n < 1)) {
      throw new Error('起课需要三个正整数（≥ 1）');
    }
    const total = palaces.length;
    const idx1 = (numbers[0] - 1) % total;
    const idx2 = (idx1 + numbers[1] - 1) % total;
    const idx3 = (idx2 + numbers[2] - 1) % total;
    return [palaces[idx1], palaces[idx2], palaces[idx3]];
  }

  // ---------------- 5. Chenggu (袁天罡称骨) ----------------
  const YEAR_WEIGHTS = {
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
  };
  const MONTH_WEIGHTS = [6, 7, 18, 9, 5, 16, 9, 15, 18, 8, 9, 5];
  const DAY_WEIGHTS = [
    5, 10, 8, 15, 16, 15, 8, 16, 8, 16,
    9, 17, 8, 17, 10, 8, 9, 18, 5, 15,
    10, 9, 8, 9, 15, 18, 7, 8, 16, 6,
  ];
  const SHICHEN_WEIGHTS = [16, 6, 7, 10, 9, 16, 10, 8, 8, 9, 6, 6];
  const VERSES = {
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
  };

  function mod(a, b) { return ((a % b) + b) % b; }
  function yearGanzhi(lunarYear) {
    const idx = mod(lunarYear - 4, 60);
    return STEMS[idx % 10] + BRANCHES[idx % 12];
  }
  function formatWeight(qian) {
    const liang = Math.floor(qian / 10);
    const rem = qian % 10;
    if (liang === 0) return `${CN_DIGITS[rem]}钱`;
    if (rem === 0) return `${CN_DIGITS[liang]}两`;
    return `${CN_DIGITS[liang]}两${CN_DIGITS[rem]}钱`;
  }

  function computeChenggu(calendar, year, month, day, shichen, gender) {
    if (calendar !== 'solar' && calendar !== 'lunar') throw new Error('历法仅支持公历或农历');
    if (year < 1900 || year > 2100) throw new Error('年份需在 1900 至 2100 之间');
    if (shichen < 1 || shichen > 12) throw new Error('时辰序号需在 1 至 12 之间');
    let lunarYear, lunarMonth, lunarDay, isLeap, sourceLabel;
    if (calendar === 'solar') {
      const check = new Date(Date.UTC(year, month - 1, day));
      if (check.getUTCFullYear() !== year || check.getUTCMonth() + 1 !== month || check.getUTCDate() !== day) {
        throw new Error('公历日期无效，请检查年、月、日');
      }
      ({ lunarYear, lunarMonth, lunarDay, isLeap } = solarToLunar(year, month, day));
      const p2 = (n) => String(n).padStart(2, '0');
      sourceLabel = `公历 ${year}-${p2(month)}-${p2(day)} ${SHICHEN_NAMES[shichen - 1]}时`;
    } else {
      if (month < 1 || month > 12 || day < 1 || day > 30) throw new Error('农历月份需在 1–12，日期需在 1–30');
      lunarYear = year; lunarMonth = month; lunarDay = day; isLeap = false;
      sourceLabel = `农历 ${year}年${MONTH_NAMES[month - 1]}月${DAY_NAMES[day - 1]} ${SHICHEN_NAMES[shichen - 1]}时`;
    }
    const gz = yearGanzhi(lunarYear);
    const wY = YEAR_WEIGHTS[gz];
    const wM = MONTH_WEIGHTS[lunarMonth - 1];
    const wD = DAY_WEIGHTS[lunarDay - 1];
    const wH = SHICHEN_WEIGHTS[shichen - 1];
    const total = wY + wM + wD + wH;
    const monthName = (isLeap ? '闰' : '') + MONTH_NAMES[lunarMonth - 1] + '月';
    const dayName = DAY_NAMES[lunarDay - 1];
    const scName = SHICHEN_NAMES[shichen - 1] + '时';
    return {
      calendar, input_year: year, input_month: month, input_day: day,
      source_label: sourceLabel, gender: gender || '通用',
      lunar_year: lunarYear, lunar_month: lunarMonth, lunar_day: lunarDay, is_leap: isLeap, shichen,
      pillars: [
        { name: '年骨', label: `${gz}年`, qian: wY, text: formatWeight(wY) },
        { name: '月骨', label: monthName, qian: wM, text: formatWeight(wM) },
        { name: '日骨', label: dayName, qian: wD, text: formatWeight(wD) },
        { name: '时骨', label: scName, qian: wH, text: formatWeight(wH) },
      ],
      total_qian: total,
      total_text: formatWeight(total),
      verse: VERSES[total] || '',
    };
  }

  // ---------------- 6. Da Liuren (大六壬 · 720 课九宗门) ----------------
  const STEM_WUXING = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4];
  const BRANCH_WUXING = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4];
  const JIGONG = [2, 4, 5, 7, 5, 7, 8, 10, 11, 1];
  const BRANCH_STEMS = Array.from({ length: 12 }, () => []);
  JIGONG.forEach((b, s) => BRANCH_STEMS[b].push(s));
  const HE_STEM = [5, 6, 7, 8, 9, 0, 1, 2, 3, 4];
  const XING_MAP = { 0: 3, 3: 0, 2: 5, 5: 8, 8: 2, 1: 10, 10: 7, 7: 1, 4: 4, 6: 6, 9: 9, 11: 11 };
  const SELF_XING = new Set([4, 6, 9, 11]);
  const YIMA = { 0: 2, 1: 11, 2: 8, 3: 5 };
  const GENERALS_SHORT = ['贵', '蛇', '朱', '六', '勾', '青', '空', '白', '常', '玄', '阴', '后'];
  const DAY_GUIREN = [1, 0, 11, 11, 1, 0, 1, 6, 3, 3];
  const NIGHT_GUIREN = [7, 8, 9, 9, 7, 8, 7, 2, 5, 5];
  const YUEJIANG_NAMES = {
    11: '登明', 10: '河魁', 9: '从魁', 8: '传送', 7: '小吉', 6: '胜光',
    5: '太乙', 4: '天罡', 3: '太冲', 2: '功曹', 1: '大吉', 0: '神后',
  };
  const YUEJIANG_BY_SECTOR = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0];
  const LIUQIN_BY_DIFF = { 0: '兄弟', 1: '子孙', 2: '妻财', 3: '官鬼', 4: '父母' };

  function controls(w1, w2) { return ((w1 + 2) % 5) === w2; }

  function solarLongitude(dt) {
    let y = dt.getUTCFullYear();
    let m = dt.getUTCMonth() + 1;
    const d = dt.getUTCDate() + (dt.getUTCHours() + (dt.getUTCMinutes() + dt.getUTCSeconds() / 60) / 60) / 24;
    if (m <= 2) { y -= 1; m += 12; }
    const a = Math.floor(y / 100);
    const b = 2 - a + Math.floor(a / 4);
    const jd = Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + d + b - 1524.5;
    const t = (jd - 2451545.0) / 36525.0;
    const l0 = mod(280.46646 + 36000.76983 * t + 0.0003032 * t * t, 360.0);
    const ma = mod(357.52911 + 35999.05029 * t - 0.0001537 * t * t, 360.0) * Math.PI / 180;
    const c = (1.914602 - 0.004817 * t - 0.000014 * t * t) * Math.sin(ma)
      + (0.019993 - 0.000101 * t) * Math.sin(2 * ma)
      + 0.000289 * Math.sin(3 * ma);
    const omega = (125.04 - 1934.136 * t) * Math.PI / 180;
    return mod(l0 + c - 0.00569 - 0.00478 * Math.sin(omega), 360.0);
  }

  function fourPillarsAndGeneral(dt) {
    const lon = solarLongitude(dt);
    const yr = dt.getFullYear();
    const mo = dt.getMonth() + 1;
    const da = dt.getDate();
    const hr = dt.getHours();
    const gzYear = (mo <= 2 && lon >= 270.0 && lon < 315.0) ? yr - 1 : yr;
    const yearIdx = mod(gzYear - 4, 60);
    const yearS = yearIdx % 10, yearB = yearIdx % 12;
    const mOffset = Math.floor(mod(lon - 315.0, 360.0) / 30);
    const monthB = (2 + mOffset) % 12;
    const monthS = ((yearS % 5) * 2 + 2 + mOffset) % 10;
    const daysSince2000 = Math.round((Date.UTC(yr, mo - 1, da) - Date.UTC(2000, 0, 1)) / 86400000);
    const dayIdx = mod(54 + daysSince2000, 60);
    const dayS = dayIdx % 10, dayB = dayIdx % 12;
    const hourB = Math.floor((hr + 1) / 2) % 12;
    const hourS = ((dayS % 5) * 2 + hourB) % 10;
    const yjSector = Math.floor(mod(lon + 30.0, 360.0) / 30);
    const yueJiang = YUEJIANG_BY_SECTOR[yjSector];
    const xunStartB = mod(dayB - dayS, 12);
    const xunkong = [mod(xunStartB - 2, 12), mod(xunStartB - 1, 12)];
    return {
      year: [yearS, yearB], month: [monthS, monthB], day: [dayS, dayB], hour: [hourS, hourB],
      yueJiang, xunkong, solarLon: Math.round(lon * 100) / 100,
    };
  }

  function shehaiDepth(skyB, earthB, isZei) {
    const wSky = BRANCH_WUXING[skyB];
    let depth = 0, pos = earthB;
    for (let i = 0; i < 12; i++) {
      const wPos = BRANCH_WUXING[pos];
      if (isZei) {
        if (controls(wPos, wSky)) depth += 1;
        for (const st of BRANCH_STEMS[pos]) if (controls(STEM_WUXING[st], wSky)) depth += 1;
      } else {
        if (controls(wSky, wPos)) depth += 1;
        for (const st of BRANCH_STEMS[pos]) if (controls(wSky, STEM_WUXING[st])) depth += 1;
      }
      if (pos === skyB) break;
      pos = (pos + 1) % 12;
    }
    return depth;
  }

  function pickByBiyongShehai(candidates, dayS, isZei, c1, c3) {
    const seen = new Set();
    const uniq = [];
    for (const item of candidates) {
      if (!seen.has(item[0])) { seen.add(item[0]); uniq.push(item); }
    }
    if (uniq.length === 1) return [uniq[0][0], isZei ? '重审' : '元首'];
    const matched = uniq.filter(([u]) => (u % 2) === (dayS % 2));
    if (matched.length === 1) return [matched[0][0], '比用'];
    const pool = matched.length ? matched : uniq;
    const scored = pool.map(([u, e]) => [shehaiDepth(u, e, isZei), u, e]);
    const maxD = Math.max(...scored.map((s) => s[0]));
    const top = scored.filter((s) => s[0] === maxD).map((s) => [s[1], s[2]]);
    if (top.length === 1) return [top[0][0], '涉害'];
    const meng = top.filter(([, e]) => e === 2 || e === 5 || e === 8 || e === 11);
    if (meng.length === 1) return [meng[0][0], '见机'];
    const zhong = top.filter(([, e]) => e === 0 || e === 3 || e === 6 || e === 9);
    if (zhong.length === 1) return [zhong[0][0], '察微'];
    return [dayS % 2 === 0 ? c1 : c3, '复等'];
  }

  function computeSanchuan(dayS, dayB, yueJiang, zhanShi, sky, earth, lessons) {
    const [c1, c2, c3, c4] = lessons.map((x) => x[0]);
    const g = JIGONG[dayS];
    const zei = [], ke = [];
    const meta = [
      [c1, STEM_WUXING[dayS], g],
      [c2, BRANCH_WUXING[c1], c1],
      [c3, BRANCH_WUXING[dayB], dayB],
      [c4, BRANCH_WUXING[c3], c3],
    ];
    for (const [upper, lowerWx, lowerEarth] of meta) {
      const upperWx = BRANCH_WUXING[upper];
      if (controls(lowerWx, upperWx)) zei.push([upper, lowerEarth]);
      else if (controls(upperWx, lowerWx)) ke.push([upper, lowerEarth]);
    }
    if (yueJiang === zhanShi) {
      let chu, zhong, mo;
      if (zei.length || ke.length) {
        [chu] = pickByBiyongShehai(zei.length ? zei : ke, dayS, zei.length > 0, c1, c3);
        zhong = !SELF_XING.has(chu) ? XING_MAP[chu] : (dayS % 2 === 0 ? c3 : c1);
      } else {
        chu = dayS % 2 === 0 ? c1 : c3;
        zhong = !SELF_XING.has(chu) ? XING_MAP[chu] : (dayS % 2 === 0 ? c3 : c1);
      }
      mo = (SELF_XING.has(zhong) || XING_MAP[zhong] === chu) ? (zhong + 6) % 12 : XING_MAP[zhong];
      return [[chu, zhong, mo], '伏吟'];
    }
    const isFanyin = mod(yueJiang - zhanShi, 12) === 6;
    if (zei.length) {
      const [chu, kt] = pickByBiyongShehai(zei, dayS, true, c1, c3);
      return [[chu, sky(chu), sky(sky(chu))], isFanyin ? `返吟·${kt}` : kt];
    }
    if (ke.length) {
      const [chu, kt] = pickByBiyongShehai(ke, dayS, false, c1, c3);
      return [[chu, sky(chu), sky(sky(chu))], isFanyin ? `返吟·${kt}` : kt];
    }
    if (isFanyin) return [[YIMA[dayB % 4], c3, c1], '返吟'];
    if (g !== dayB) {
      const wDay = STEM_WUXING[dayS];
      const haoshi = meta.slice(1).filter(([u]) => controls(BRANCH_WUXING[u], wDay)).map(([u, , e]) => [u, e]);
      if (haoshi.length) {
        const [chu] = pickByBiyongShehai(haoshi, dayS, false, c1, c3);
        return [[chu, sky(chu), sky(sky(chu))], '遥克·蒿矢'];
      }
      const tanshe = meta.slice(1).filter(([u]) => controls(wDay, BRANCH_WUXING[u])).map(([u, , e]) => [u, e]);
      if (tanshe.length) {
        const [chu] = pickByBiyongShehai(tanshe, dayS, true, c1, c3);
        return [[chu, sky(chu), sky(sky(chu))], '遥克·弹射'];
      }
    }
    if (g === dayB) {
      const chu = dayS % 2 === 0 ? (c1 + 2) % 12 : mod(c4 - 2, 12);
      return [[chu, c1, c1], '八专'];
    }
    const distinct = new Set([`${c1},${g}`, `${c2},${c1}`, `${c3},${dayB}`, `${c4},${c3}`]);
    if (distinct.size < 4) {
      const chu = dayS % 2 === 0 ? sky(JIGONG[HE_STEM[dayS]]) : (dayB + 4) % 12;
      return [[chu, c1, c1], '别责'];
    }
    if (dayS % 2 === 0) return [[sky(9), c3, c1], '昴星·虎视'];
    return [[earth(9), c1, c3], '昴星·冬蛇'];
  }

  function computeDaliuren(dt) {
    const info = fourPillarsAndGeneral(dt);
    const [yearS, yearB] = info.year;
    const [monthS, monthB] = info.month;
    const [dayS, dayB] = info.day;
    const [hourS, hourB] = info.hour;
    const zhanShi = hourB;
    const yueJiang = info.yueJiang;
    const sky = (eb) => mod(eb - zhanShi + yueJiang, 12);
    const earth = (sb) => mod(sb - yueJiang + zhanShi, 12);
    const skyBoard = Array.from({ length: 12 }, (_, eb) => sky(eb));
    const isDay = zhanShi >= 3 && zhanShi <= 8;
    const guirenSky = isDay ? DAY_GUIREN[dayS] : NIGHT_GUIREN[dayS];
    const guirenEarth = earth(guirenSky);
    const dir = (guirenEarth === 11 || guirenEarth <= 4) ? 1 : -1;
    const generalsByEarth = new Array(12).fill('');
    const generalsBySky = new Array(12).fill('');
    GENERALS_SHORT.forEach((gs, off) => {
      const eb = mod(guirenEarth + dir * off, 12);
      generalsByEarth[eb] = gs;
      generalsBySky[skyBoard[eb]] = gs;
    });
    const g = JIGONG[dayS];
    const c1 = sky(g), c2 = sky(c1), c3 = sky(dayB), c4 = sky(c3);
    const lessons = [[c1, g], [c2, c1], [c3, dayB], [c4, c3]];
    const [scIdx, keti] = computeSanchuan(dayS, dayB, yueJiang, zhanShi, sky, earth, lessons);
    const liuqin = (b) => LIUQIN_BY_DIFF[mod(BRANCH_WUXING[b] - STEM_WUXING[dayS], 5)];
    const xkSet = new Set(info.xunkong);
    const stages = ['初传', '中传', '末传'];
    return {
      pillars: [
        STEMS[yearS] + BRANCHES[yearB],
        STEMS[monthS] + BRANCHES[monthB],
        STEMS[dayS] + BRANCHES[dayB],
        STEMS[hourS] + BRANCHES[hourB],
      ],
      yue_jiang: BRANCHES[yueJiang],
      yue_jiang_name: YUEJIANG_NAMES[yueJiang],
      zhan_shi: BRANCHES[zhanShi],
      guiren_mode: isDay ? '昼贵' : '夜贵',
      xunkong: info.xunkong.map((b) => BRANCHES[b]),
      keti,
      sky_board: skyBoard.map((b) => BRANCHES[b]),
      generals_by_earth: generalsByEarth,
      sike: [
        { name: '一课', upper: BRANCHES[c1], lower: STEMS[dayS], general: generalsBySky[c1] },
        { name: '二课', upper: BRANCHES[c2], lower: BRANCHES[c1], general: generalsBySky[c2] },
        { name: '三课', upper: BRANCHES[c3], lower: BRANCHES[dayB], general: generalsBySky[c3] },
        { name: '四课', upper: BRANCHES[c4], lower: BRANCHES[c3], general: generalsBySky[c4] },
      ],
      sanchuan: scIdx.map((b, i) => ({
        stage: stages[i], branch: BRANCHES[b], general: generalsBySky[b], liuqin: liuqin(b), kong: xkSet.has(b),
      })),
      solar_lon: info.solarLon,
    };
  }

  // ---------------- 7. AI Export ----------------
  const DISCLAIMER = '注：传统术数推演仅供文化研究与娱乐参考，请理性看待，不作为现实决策依据。';

  function exportText(record) {
    if (record.kind === 'xiaoliuren') {
      const mode = Number(record.mode);
      const palaces = XLR_MODES[mode];
      const lines = [
        `问题：${record.question || '未填写'}`,
        `起课时间：${record.started}`,
        `宫制：${mode === 9 ? '道家九宫小六壬' : '传统六宫小六壬'}（${palaces.join(' → ')}）`,
        `方式：${XLR_METHODS[record.method] || record.method}`,
      ];
      if (record.meta) lines.push(`历法换算：${record.meta}（按本地公历日界与时辰）`);
      lines.push(
        `起课三数：${record.numbers.join('、')}`, '', '三步落宫：',
        `初传（第一数 ${record.numbers[0]}）：${record.steps[0]}`,
        `中传（第二数 ${record.numbers[1]}）：${record.steps[1]}`,
        `末传（第三数 ${record.numbers[2]}）：${record.steps[2]}`, '',
        `结果：${record.steps.join(' → ')}（终宫：${record.steps[2]}）`, '',
        '请依据以上小六壬原始记录进行解读，结合三传宫位与生克关系说明思路；不确定处请明确指出。',
        DISCLAIMER
      );
      return lines.join('\n');
    }
    if (record.kind === 'chenggu') {
      const lines = [
        `备注/姓名：${record.question || '未填写'}`,
        `记录时间：${record.started}`,
        `出生信息：${record.source_label}`,
        `性别选项：${record.gender || '通用'}`, '',
        '四项骨重明细（袁天罡称骨表）：',
        ...record.pillars.map((p) => `${p.name}（${p.label}）：${p.text}`), '',
        `总骨重：${record.total_text}（合 ${(record.total_qian / 10).toFixed(1)} 两）`,
        `传统称骨歌：${record.verse || VERSES[record.total_qian] || ''}`, '',
        '请依据以上称骨原始明细与称骨歌，给出白话解读；若男命/女命版本存在差异请一并说明。',
        DISCLAIMER,
      ];
      return lines.join('\n');
    }
    if (record.kind === 'daliuren') {
      const p = record.pillars;
      const rev = [...record.sike].reverse();
      const skyPairs = record.sky_board.map((sb, i) => `${BRANCHES[i]}上${sb}(${record.generals_by_earth[i]})`).join('、');
      return [
        `问题：${record.question || '未填写'}`,
        `起课时间：${record.started}`,
        `四柱：${p[0]}年　${p[1]}月　${p[2]}日　${p[3]}时（旬空：${record.xunkong.join('、')}）`,
        `月将占时：${record.yue_jiang}将（${record.yue_jiang_name}）加${record.zhan_shi}时 · ${record.guiren_mode} · 课体：${record.keti}`,
        '历法规则：节气换月、中气换月将（天文黄经推算），九宗门按《大六壬指南》取三传。', '',
        '四课（自右向左：一课至四课）：',
        `天将：${rev.map((k) => k.general).join('　')}`,
        `上神：${rev.map((k) => k.upper).join('　')}`,
        `下神：${rev.map((k) => k.lower).join('　')}`, '',
        '三传：',
        ...record.sanchuan.map((s) => `${s.stage}：${s.liuqin} ${s.branch} · ${s.general}${s.kong ? '（空）' : ''}`), '',
        `天地盘（地盘上临天盘与天将）：${skyPairs}`, '',
        '请依据以上大六壬排盘进行断课解读，结合课体、四课、三传、天将与神煞说明思路；不确定处请明确指出。',
        DISCLAIMER,
      ].join('\n');
    }
    // Liuyao
    const lines = [
      `问题：${record.question || '未填写'}`,
      `起卦时间：${record.started}`,
      '方式：程序模拟三枚独立、公平硬币；数字面=2，另一面=3。',
      '顺序：第一次为初爻（最下），第六次为上爻（最上）。',
      '规则：6=老阴（变阳），7=少阳，8=少阴，9=老阳（变阴）。', '',
    ];
    record.casts.forEach((coins, i) => {
      const sum = coins[0] + coins[1] + coins[2];
      const faces = coins.map((c) => (c === 2 ? '数字面(2)' : '另一面(3)')).join('、');
      lines.push(`第${i + 1}次 / ${POSITIONS[i]}：${faces}；合计 ${sum}，${LIUYAO_NAMES[sum]}`);
    });
    const values = record.casts.map((c) => c[0] + c[1] + c[2]);
    lines.push('', '六次结果（从下往上）：' + values.join('、'),
      `状态：${values.length === 6 ? '已完成' : `未完成（${values.length}/6）`}`);
    if (values.length === 6) {
      lines.push('', '卦象（从上往下）：', '本卦　　　　　变卦');
      for (let i = 5; i >= 0; i--) {
        const v = values[i];
        const ch = v === 6 ? 7 : (v === 9 ? 8 : v);
        lines.push(`${yaoLine(v)}　 ${yaoLine(ch)}${(v === 6 || v === 9) ? '　动' : ''}`);
      }
      lines.push('', '请依据以上原始记录排盘并解释，说明采用的历法和换日规则；不确定处请明确指出。', DISCLAIMER);
    }
    return lines.join('\n');
  }

  root.TuibuCore = {
    STEMS, BRANCHES, SHICHEN_NAMES, LIUYAO_NAMES, POSITIONS, XLR_MODES, YUEJIANG_NAMES, VERSES,
    solarToLunar, lunarTimeInfo, formatIsoLocal, toss, randomXlrNumbers, computeXiaoliuren,
    computeChenggu, fourPillarsAndGeneral, computeDaliuren, computeSanchuan, exportText, JIGONG,
  };
})(typeof window !== 'undefined' ? window : globalThis);

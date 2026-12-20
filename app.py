import streamlit as st
import sxtwl
from datetime import datetime, timedelta, timezone, date, time
import ephem
import warnings
import re

warnings.filterwarnings('ignore')
st.set_page_config(page_title="Ngọa Long Kỳ Môn", layout="wide", initial_sidebar_state="collapsed")

# ==========================================
# 1. DỮ LIỆU CƠ BẢN & HẰNG SỐ CHÂN TRUYỀN
# ==========================================
thien_can = "甲乙丙丁戊己庚辛壬癸"
dia_chi = "子丑寅卯辰巳午未申酉戌亥"
luc_nghi = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]

WOLONG_OUTER_PALACES = [4, 9, 2, 7, 6, 1, 8, 3] 
WOLONG_FLYING_PATH = [5, 6, 7, 8, 9, 1, 2, 3, 4] 
WOLONG_NUM_TO_STEM = {1: "癸", 2: "丁", 3: "丙", 4: "乙", 5: "戊", 6: "己", 7: "庚", 8: "辛", 9: "壬", 0: "甲"}
WOLONG_ORIGINAL_GATES = {1: "休门", 8: "生门", 3: "伤门", 4: "杜门", 9: "景门", 2: "死门", 7: "惊门", 6: "开门"}
WOLONG_CLOCKWISE_GATES = ["景门", "死门", "惊门", "开门", "休门", "生门", "伤门", "杜门"]

wolong_jq_order = ["大雪", "冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪"]

GATE_TO_TRIGRAM = {"休门": "地", "生门": "雷", "伤门": "火", "杜门": "泽", "景门": "天", "死门": "风", "惊门": "水", "开门": "山"}
TIEN_THIEN_MAP = {9: "天", 1: "地", 3: "火", 7: "水", 6: "山", 2: "风", 8: "雷", 4: "泽"}

# Hào từ dưới lên trên: (Hào 1, Hào 2, Hào 3) -> 1 là Dương, 0 là Âm
TRIGRAM_TO_BITS = {
    "天": (1, 1, 1),
    "泽": (1, 1, 0),
    "火": (1, 0, 1),
    "雷": (1, 0, 0),
    "风": (0, 1, 1),
    "水": (0, 1, 0),
    "山": (0, 0, 1),
    "地": (0, 0, 0),
}
BITS_TO_TRIGRAM = {v: k for k, v in TRIGRAM_TO_BITS.items()}

EVAL_DICT = {
    "风": {"泽":"〇", "天":"△", "风":"✕", "火":"〇", "水":"△", "雷":"〇", "地":"✕", "山":"〇"},
    "天": {"泽":"✕", "天":"△", "风":"✕", "火":"〇", "水":"✕", "雷":"△", "地":"✕", "山":"✕"},
    "水": {"泽":"✕", "天":"✕", "风":"✕", "火":"〇", "水":"✕", "雷":"✕", "地":"〇", "山":"✕"},
    "泽": {"泽":"△", "天":"✕", "风":"✕", "火":"✕", "水":"✕", "雷":"✕", "地":"〇", "山":"〇"},
    "山": {"泽":"△", "天":"〇", "风":"✕", "火":"✕", "水":"✕", "雷":"〇", "地":"✕", "山":"✕"},
    "火": {"泽":"✕", "天":"〇", "风":"〇", "火":"✕", "水":"✕", "雷":"△", "地":"〇", "山":"✕"},
    "地": {"泽":"〇", "天":"〇", "风":"〇", "火":"✕", "水":"✕", "雷":"〇", "地":"△", "山":"△"},
    "雷": {"泽":"✕", "天":"△", "风":"〇", "火":"〇", "水":"〇", "雷":"△", "地":"〇", "山":"✕"}
}

HEX_CHINESE_DICT = {
    ("天","天"): (1, "乾"), ("地","地"): (2, "坤"), ("水","雷"): (3, "屯"), ("山","水"): (4, "蒙"),
    ("水","天"): (5, "需"), ("天","水"): (6, "訟"), ("地","水"): (7, "師"), ("水","地"): (8, "比"),
    ("风","天"): (9, "小畜"), ("天","泽"): (10, "履"), ("地","天"): (11, "泰"), ("天","地"): (12, "否"),
    ("天","火"): (13, "同人"), ("火","天"): (14, "大有"), ("地","山"): (15, "謙"), ("雷","地"): (16, "豫"),
    ("泽","雷"): (17, "隨"), ("山","风"): (18, "蠱"), ("地","泽"): (19, "臨"), ("风","地"): (20, "觀"),
    ("火","雷"): (21, "噬嗑"), ("山","火"): (22, "賁"), ("山","地"): (23, "剝"), ("地","雷"): (24, "復"),
    ("天","雷"): (25, "無妄"), ("山","天"): (26, "大畜"), ("山","雷"): (27, "頤"), ("泽","风"): (28, "大過"),
    ("水","水"): (29, "坎"), ("火","火"): (30, "離"), ("泽","山"): (31, "咸"), ("雷","风"): (32, "恆"),
    ("天","山"): (33, "遯"), ("雷","天"): (34, "大壯"), ("火","地"): (35, "晉"), ("地","火"): (36, "明夷"),
    ("风","火"): (37, "家人"), ("火","泽"): (38, "睽"), ("水","山"): (39, "蹇"), ("雷","水"): (40, "解"),
    ("山","泽"): (41, "損"), ("风","雷"): (42, "益"), ("泽","天"): (43, "夬"), ("天","风"): (44, "姤"),
    ("泽","地"): (45, "萃"), ("地","风"): (46, "升"), ("泽","水"): (47, "困"), ("水","风"): (48, "井"),
    ("泽","火"): (49, "革"), ("火","风"): (50, "鼎"), ("雷","雷"): (51, "震"), ("山","山"): (52, "艮"),
    ("风","山"): (53, "漸"), ("雷","泽"): (54, "歸妹"), ("雷","火"): (55, "豐"), ("火","山"): (56, "旅"),
    ("风","风"): (57, "巽"), ("泽","泽"): (58, "兌"), ("风","水"): (59, "渙"), ("水","泽"): (60, "節"),
    ("风","泽"): (61, "中孚"), ("雷","山"): (62, "小過"), ("水","火"): (63, "既濟"), ("火","水"): (64, "未濟")
}

ORIGINAL_STARS = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽", 6: "天心", 7: "天柱", 8: "天任", 9: "天英"}
DEITIES = ["值符", "螣蛇", "太阴", "六合", "勾陈", "朱雀", "九地", "九天"] 

KIGAKU_OPPOSITE = {1: 9, 2: 8, 3: 7, 4: 6, 6: 4, 7: 3, 8: 2, 9: 1, 5: 5}
KIGAKU_HOME = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9}
KIGAKU_COMPATIBILITY = {
    1: [3, 4, 6, 7], 2: [6, 7, 8, 9], 3: [1, 4, 9], 4: [1, 3, 9], 5: [2, 6, 7, 8, 9],
    6: [1, 2, 7, 8], 7: [1, 2, 6, 8], 8: [2, 6, 7, 9], 9: [2, 3, 4, 8]
}
BRANCH_TO_PALACE = {"子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4, "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6}

# ==========================================
# 2. LOGIC LỊCH (NHẬT BÀN 360 NGÀY ÂM LỊCH)
# ==========================================
def get_xun_leader(can, chi):
    return {"子":"戊", "戌":"己", "申":"庚", "午":"辛", "辰":"壬", "寅":"癸"}[dia_chi[(dia_chi.index(chi) - thien_can.index(can)) % 12]]

def get_hour_nine_star(day_branch, hour_branch, dun_type):
    hb_idx = dia_chi.index(hour_branch) 
    start_star = 1 if day_branch in ["子","午","卯","酉"] else (4 if day_branch in ["辰","戌","丑","未"] else 7)
    if dun_type == "阴遁": start_star = 7 if day_branch in ["辰","戌","丑","未"] else (4 if day_branch in ["寅","申","巳","亥"] else 1)
    res = (start_star + hb_idx) % 9 if dun_type == "阳遁" else (start_star - hb_idx) % 9
    return 9 if res == 0 else res

def calculate_correct_ju(nguyen, can_gio, chi_gio, tiet_khi):
    base_ju_dict = {"夏至":9,"小暑":7,"大暑":6,"立秋":5,"处暑":6,"白露":5,"秋分":4,"寒露":9,"霜降":8,"立冬":7,"小雪":2,"大雪":1,"冬至":1,"小寒":3,"大寒":4,"立春":5,"雨水":4,"惊蛰":5,"春分":6,"清明":1,"谷雨":2,"立夏":3,"小满":8,"芒种":9}
    yin_dun_terms = ["夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]
    dun_type = -1 if tiet_khi in yin_dun_terms else 1
    tuan_index = ((thien_can.index(can_gio) - dia_chi.index(chi_gio)) % 12) // 2
    nguyen_multiplier = 0 if nguyen == "上" else 1 if nguyen == "中" else 2
    raw_ju = base_ju_dict[tiet_khi] + (dun_type * (tuan_index + 6 * nguyen_multiplier))
    return (raw_ju - 1) % 9 + 1

def get_wushu_dun(day_stem, hour_branch):
    return thien_can[((thien_can.index(day_stem) % 5) * 2 + dia_chi.index(hour_branch)) % 10]

def get_custom_lunar_day_data(solar_date):
    """ 360 NGÀY ÂM LỊCH TÍNH CẢ TIẾT KHÍ """
    day_obj = sxtwl.fromSolar(solar_date.year, solar_date.month, solar_date.day)
    l_month = day_obj.getLunarMonth()
    l_day = day_obj.getLunarDay()
    is_leap = day_obj.isLunarLeap()
    
    L = (l_month - 1) * 30 + l_day
    
    if 136 <= L <= 315:
        dun_type = "阴遁"
        offset = L - 136
        star = 9 - (offset % 9)
        if star == 0: star = 9
    else:
        dun_type = "阳遁"
        offset = L - 316 if L >= 316 else 44 + L 
        star = (offset % 9) + 1
        
    can = thien_can[offset % 10]
    chi = dia_chi[offset % 12]
    
    # --- TÍNH TIẾT KHÍ & TAM NGUYÊN ---
    abs_day = ((l_month - 11) % 12) * 30 + (l_day - 1)
    wl_jieqi = wolong_jq_order[abs_day // 15 % 24]
    day_in_jq = abs_day % 15
    wl_yuan = "上" if day_in_jq < 5 else "中" if day_in_jq < 10 else "下"
    
    return l_month, l_day, is_leap, can, chi, dun_type, star, wl_jieqi, wl_yuan

def get_hour_nine_star_book(day_branch, hour_branch, dun_type):
    """Cửu cung giờ Lịch Dương (Âm Độn khởi 9 / 6 / 3)."""
    hb_idx = dia_chi.index(hour_branch)
    if dun_type == "阳遁":
        start_star = 1 if day_branch in ["子","午","卯","酉"] else (4 if day_branch in ["辰","戌","丑","未"] else 7)
        res = (start_star + hb_idx) % 9
    else:
        start_star = 9 if day_branch in ["子","午","卯","酉"] else (6 if day_branch in ["辰","戌","丑","未"] else 3)
        res = (start_star - hb_idx) % 9
    return 9 if res == 0 else res

def calculate_correct_ju_book(nguyen, can_gio, chi_gio, tiet_khi):
    """Cục số Thời Bàn Lịch Dương."""
    base_ju_dict_book = {
        "夏至":9,"小暑":8,"大暑":7,"立秋":2,"处暑":1,"白露":9,"秋分":7,"寒露":6,"霜降":5,"立冬":6,"小雪":5,"大雪":4,
        "冬至":1,"小寒":2,"大寒":3,"立春":8,"雨水":9,"惊蛰":1,"春分":3,"清明":4,"谷雨":5,"立夏":4,"小满":5,"芒种":6
    }
    yin_dun_terms = ["夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]
    dun_type = -1 if tiet_khi in yin_dun_terms else 1
    tuan_index = ((thien_can.index(can_gio) - dia_chi.index(chi_gio)) % 12) // 2
    nguyen_multiplier = 0 if nguyen == "上" else 1 if nguyen == "中" else 2
    raw_ju = base_ju_dict_book[tiet_khi] + (dun_type * (tuan_index + 6 * nguyen_multiplier))
    return (raw_ju - 1) % 9 + 1

def get_tiandi_stem_pairs(can, chi, dun_type, ju_num):
    WOLONG_STEM_TO_NUM = {"癸":1, "丁":2, "丙":3, "乙":4, "戊":5, "己":6, "庚":7, "辛":8, "壬":9}
    RING_8 = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛"]

    current_val = (10 - ju_num) if dun_type == "阳遁" else ju_num
    step_dir = 1 if dun_type == "阳遁" else -1
    dia_ban = {}
    for cung in WOLONG_FLYING_PATH:
        dia_ban[cung] = WOLONG_NUM_TO_STEM[current_val]
        current_val += step_dir
        if current_val > 9: current_val = 1
        elif current_val < 1: current_val = 9

    tuan_stem = get_xun_leader(can, chi)
    target_stem = tuan_stem if can == "甲" else can
    p_circle = [c for c, s in dia_ban.items() if s == tuan_stem][0]
    p_day_stem = [c for c, s in dia_ban.items() if s == target_stem][0]

    if dun_type == "阴遁":
        base_dia = ["癸", "甲", "辛", "丙", "己", "乙", "庚", "丁", "戊"]
        shift = (ju_num - 1) % 9
        dia_row = base_dia[-shift:] + base_dia[:-shift] if shift else base_dia[:]
        fixed_stem = "癸"
    else:
        base_dia = ["戊", "丁", "庚", "乙", "己", "丙", "辛", "甲", "壬"]
        shift = (ju_num - 1) % 9
        dia_row = base_dia[shift:] + base_dia[:shift]
        fixed_stem = "壬"

    thien_row = dia_row[:]
    if p_circle == 5 or p_day_stem == 5:
        if can != "甲":
            i1 = WOLONG_STEM_TO_NUM[tuan_stem] - 1
            i2 = WOLONG_STEM_TO_NUM[target_stem] - 1
            thien_row[i1], thien_row[i2] = thien_row[i2], thien_row[i1]
    else:
        idx_src = WOLONG_OUTER_PALACES.index(p_circle)
        idx_tgt = WOLONG_OUTER_PALACES.index(p_day_stem)
        offset = (idx_tgt - idx_src) % 8
        for i, d_s in enumerate(dia_row):
            if d_s != fixed_stem:
                thien_row[i] = RING_8[(RING_8.index(d_s) + offset) % 8]

    return {i + 1: (thien_row[i], dia_row[i]) for i in range(9)}

def get_solar_solstice(year, s_type, local_tz):
    if s_type == "DC":
        s = ephem.next_winter_solstice(f"{year}-11-01")
    else:
        s = ephem.next_summer_solstice(f"{year}-05-01")
    return s.datetime().replace(tzinfo=timezone.utc).astimezone(local_tz).date()

def get_closest_giap_ty(target_date):
    """Tìm ngày Giáp Tý gần nhất; nếu khoảng cách bằng nhau thì lấy ngày sau."""
    gt_before, d_before = None, 0
    for i in range(60):
        d = target_date - timedelta(days=i)
        gz = sxtwl.fromSolar(d.year, d.month, d.day).getDayGZ()
        if gz.tg == 0 and gz.dz == 0:
            gt_before, d_before = d, i
            break
    gt_after, d_after = None, 0
    for i in range(60):
        d = target_date + timedelta(days=i)
        gz = sxtwl.fromSolar(d.year, d.month, d.day).getDayGZ()
        if gz.tg == 0 and gz.dz == 0:
            gt_after, d_after = d, i
            break
    return gt_before if d_before < d_after else gt_after

def get_solar_360_day_data(solar_date, tz_hours=7):
    """
    阳历三百六十日 (Lịch Dương):
    - Can Chi ngày thật từ sxtwl.
    - Neo Giáp Tý gần Đông Chí / Hạ Chí nhất (cách >= 30 ngày thì nhuận 60 ngày).
    - Khi nhuận: lặp giống hệt 2 tháng (Ngọ–Mùi hoặc Tý–Sửu), is_leap_4m = True suốt 4 tháng (120 ngày).
    - Trả về: (is_leap_4m, can, chi, dun_type, star, wl_jieqi, wl_yuan)
    """
    local_tz = timezone(timedelta(hours=tz_hours))
    day_obj = sxtwl.fromSolar(solar_date.year, solar_date.month, solar_date.day)
    gz = day_obj.getDayGZ()
    can = thien_can[gz.tg]
    chi = dia_chi[gz.dz]

    y = solar_date.year
    solstices = [
        (get_solar_solstice(y - 2, "DC", local_tz), "冬至"),
        (get_solar_solstice(y - 1, "HC", local_tz), "夏至"),
        (get_solar_solstice(y - 1, "DC", local_tz), "冬至"),
        (get_solar_solstice(y,     "HC", local_tz), "夏至"),
        (get_solar_solstice(y,     "DC", local_tz), "冬至"),
        (get_solar_solstice(y + 1, "HC", local_tz), "夏至"),
        (get_solar_solstice(y + 1, "DC", local_tz), "冬至"),
    ]
    anchors = [(get_closest_giap_ty(sd), stype) for sd, stype in solstices]

    idx = 0
    for i in range(len(anchors) - 1):
        if anchors[i][0] <= solar_date < anchors[i + 1][0]:
            idx = i
            break

    a_prev, t_prev = anchors[idx]
    a_curr, t_curr = anchors[idx + 1]
    interval_len = (a_curr - a_prev).days
    prev_interval_len = (a_prev - anchors[idx - 1][0]).days if idx > 0 else 180
    k = (solar_date - a_prev).days

    is_leap_4m = (
        (interval_len == 240 and k >= 165)
        or (prev_interval_len == 240 and k < 45)
    )

    yang_jq = ["冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种"]
    yin_jq  = ["夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]

    if k < 180:
        if t_prev == "冬至":
            dun_type = "阳遁"
            star = (k % 9) + 1
            wl_jieqi = yang_jq[k // 15]
        else:
            dun_type = "阴遁"
            star = 9 - (k % 9)
            wl_jieqi = yin_jq[k // 15]
        day_in_jq = k % 15
    else:
        # 60 ngày lặp giống hệt 2 tháng trước (cả tiết khí, độn và cửu cung ngày)
        m = k - 180
        day_in_jq = m % 15
        if t_curr == "夏至":  # Lặp Ngọ–Mùi
            if m < 15:
                wl_jieqi, dun_type, star = "夏至", "阴遁", 9 - (m % 9)
            elif m < 30:
                wl_jieqi, dun_type, star = "小暑", "阴遁", (3 - (m - 15) - 1) % 9 + 1
            elif m < 45:
                wl_jieqi, dun_type, star = "大暑", "阴遁", (6 - (m - 30) - 1) % 9 + 1
            else:
                wl_jieqi, dun_type, star = "芒种", "阳遁", (4 + (m - 45) - 1) % 9 + 1
        else:  # Lặp Tý–Sửu
            if m < 15:
                wl_jieqi, dun_type, star = "冬至", "阳遁", (m % 9) + 1
            elif m < 30:
                wl_jieqi, dun_type, star = "小寒", "阳遁", (7 + (m - 15) - 1) % 9 + 1
            elif m < 45:
                wl_jieqi, dun_type, star = "大寒", "阳遁", (4 + (m - 30) - 1) % 9 + 1
            else:
                wl_jieqi, dun_type, star = "大雪", "阴遁", (6 - (m - 45) - 1) % 9 + 1

    wl_yuan = "上" if day_in_jq < 5 else "中" if day_in_jq < 10 else "下"
    return is_leap_4m, can, chi, dun_type, star, wl_jieqi, wl_yuan

def get_menh_cung(b_day_star, b_hour_star):
    """Đặt sao giờ sinh vào trung cung bay thuận, tìm vị trí sao ngày sinh ra Mệnh Cung"""
    idx = (b_day_star - b_hour_star) % 9
    return WOLONG_FLYING_PATH[idx]

# ================= LOGIC NGŨ ĐỘN =================

def get_tdn_data(lunar_month, lunar_day, chi_gio_idx, is_leap=False):
    ss_base_ch = ['贵人', '印财', '退财', '五鬼', '阳虎', '阴虎']
    hour_num = chi_gio_idx + 1
    base_month = (lunar_month - 2) % 6
    e1_day = (base_month + lunar_day) % 6
    e2_hour = (e1_day + hour_num) % 6
    e3_month = (e2_hour + lunar_month) % 6
    e4_day = (e3_month + lunar_day) % 6
    e5_hour = (e4_day + hour_num) % 6
    
    raw_ss = [ss_base_ch[e1_day], ss_base_ch[e2_hour], ss_base_ch[e3_month], ss_base_ch[e4_day], ss_base_ch[e5_hour]]
    has_yin, has_gui, has_tui = '印财' in raw_ss, '贵人' in raw_ss, '退财' in raw_ss
    can_transform = (has_yin or has_gui) and not has_tui
    
    final_ss = []
    count_qui_nhan = 0
    count_ngu_quy = 0
    
    for ss in raw_ss:
        if ss == '阳虎' and can_transform: final_ss.append('正官')
        elif ss == '阴虎' and can_transform: final_ss.append('副官')
        elif ss == '退财': final_ss.append("<span style='color:#000000;'>退财</span>") 
        else: 
            final_ss.append(ss)
            if ss == '贵人': count_qui_nhan += 1
            if ss == '五鬼': count_ngu_quy += 1

    ss_set = set(re.sub(r"<[^>]+>", "", item) for item in final_ss) # Dọn HTML để check logic
    
    # LUẬT ĐÁNH GIÁ
    wd_status = "XẤU" 
    
    if '退财' in ss_set: 
        if '贵人' in ss_set and '五鬼' not in ss_set: wd_status = "平"
    else:
        if '印财' in ss_set:
            wd_status = "吉"
        elif '五鬼' in ss_set and '贵人' in ss_set and count_qui_nhan >= count_ngu_quy:
            wd_status = "平"

    calc_month = lunar_month
    if is_leap:
        if lunar_day >= 16:
            calc_month = lunar_month + 1
            if calc_month > 12: calc_month = 1

    idx_month = (calc_month - 1) % 6
    idx_day = (idx_month + lunar_day - 1) % 6
    idx_hour = (idx_day + hour_num - 1) % 6
    
    names = ['大安', '留连', '速喜', '赤口', '小吉', '空亡']
    elements = ['木', '土', '火', '金', '水', '土']
    
    def get_luc_than(khach_idx, ta_idx):
        e_khach, e_ta = elements[khach_idx], elements[ta_idx]
        if e_khach == e_ta: return '兄弟'
        sinh = {'木':'火', '火':'土', '土':'金', '金':'水', '水':'木'}
        khac = {'木':'土', '土':'水', '水':'火', '火':'金', '金':'木'}
        if sinh[e_khach] == e_ta: return '父母'
        if sinh[e_ta] == e_khach: return '子孙'
        if khac[e_khach] == e_ta: return '官鬼'
        if khac[e_ta] == e_khach: return '妻财'

    str_thang_html = f"{get_luc_than(idx_month, idx_hour)} - {names[idx_month]}"
    str_ngay_html  = f"{get_luc_than(idx_day, idx_hour)} - {names[idx_day]}"
    str_gio_html   = f"{names[idx_hour]}"
    final_liu_yao_html = f"{str_thang_html}<br>{str_ngay_html}<br>{str_gio_html}"
    
    str_thang_text = f"{names[idx_month]} ({get_luc_than(idx_month, idx_hour)})"
    str_ngay_text  = f"{names[idx_day]} ({get_luc_than(idx_day, idx_hour)})"
    str_gio_text   = f"{names[idx_hour]}"
    final_liu_yao_text = f"[{str_thang_text}, {str_ngay_text}, {str_gio_text}]"
        
    return final_ss, final_liu_yao_html, str_gio_text, final_liu_yao_text, wd_status

# ==========================================
# 3. LẬP BÀN TOÁN HỌC 
# ==========================================
def lap_que_wolong(can_ngay, chi_ngay, dun_type, ju_num, daily_star):
    cung_data = {i: {'dia': '', 'mon': '', 'thien': '', 'sao': '', 'than': '', 'day_star': ''} for i in range(1, 10)}
    
    current_val = (10 - ju_num) if dun_type == "阳遁" else ju_num
    step_dir = 1 if dun_type == "阳遁" else -1
    dia_ban = {}
    for cung in WOLONG_FLYING_PATH:
        can = WOLONG_NUM_TO_STEM.get(current_val, "")
        dia_ban[cung] = can
        cung_data[cung]['dia'] = can
        current_val += step_dir
        if current_val > 9: current_val = 1
        elif current_val < 1: current_val = 9

    luc_nghi_ngay = get_xun_leader(can_ngay, chi_ngay)
    p_circle_list = [c for c, can in dia_ban.items() if can == luc_nghi_ngay] 
    p_circle = p_circle_list[0] if p_circle_list else 5

    target_stem = luc_nghi_ngay if can_ngay == '甲' else can_ngay
    p_day_stem_list = [c for c, can in dia_ban.items() if can == target_stem]
    p_day_stem = p_day_stem_list[0] if p_day_stem_list else 5

    # LẬP THIÊN BÀN CAN
    if p_circle == 5:
        for i in WOLONG_OUTER_PALACES: cung_data[i]['thien'] = dia_ban[i]
        cung_data[5]['thien'] = dia_ban[p_day_stem]
        cung_data[p_day_stem]['thien'] = dia_ban[5]
    elif p_day_stem == 5:
        for i in WOLONG_OUTER_PALACES: cung_data[i]['thien'] = dia_ban[i] 
        cung_data[5]['thien'] = dia_ban[5] 
    else:
        idx_source = WOLONG_OUTER_PALACES.index(p_circle)
        idx_target = WOLONG_OUTER_PALACES.index(p_day_stem)
        offset = (idx_target - idx_source) % 8
        for i in range(8):
            cung_data[WOLONG_OUTER_PALACES[i]]['thien'] = dia_ban[WOLONG_OUTER_PALACES[(i - offset) % 8]]
        cung_data[5]['thien'] = dia_ban[5]

    # LẬP BÁT MÔN
    s_steps = thien_can.index(can_ngay)
    seq = [1, 2, 3, 4, 5, 6, 7, 8, 9] if dun_type == "阳遁" else [9, 8, 7, 6, 5, 4, 3, 2, 1]
    p_land = seq[(seq.index(p_circle) + s_steps) % 9]

    if p_circle == 5 or s_steps == 0 or p_land == 5:
        for p, door in WOLONG_ORIGINAL_GATES.items(): cung_data[p]['mon'] = door
    else:
        g_start = WOLONG_ORIGINAL_GATES[p_circle]
        idx_land = WOLONG_OUTER_PALACES.index(p_land)
        idx_gate = WOLONG_CLOCKWISE_GATES.index(g_start)
        for i in range(8):
            cung_data[WOLONG_OUTER_PALACES[(idx_land + i) % 8]]['mon'] = WOLONG_CLOCKWISE_GATES[(idx_gate + i) % 8]

    # LẬP CỬU TINH
    curr_star = daily_star 
    for cung in WOLONG_FLYING_PATH:
        cung_data[cung]['day_star'] = curr_star
        curr_star = 1 if curr_star == 9 else curr_star + 1

    luoshu_9 = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    idx_base_star = luoshu_9.index(p_circle)
    idx_target_star = luoshu_9.index(p_day_stem)
    shift_for_star = (idx_target_star - idx_base_star) % 9
    for i in range(1, 10):
        idx_new = (luoshu_9.index(i) + shift_for_star) % 9
        cung_data[luoshu_9[idx_new]]['sao'] = ORIGINAL_STARS[i]
    cung_data[5]['sao'] = ""

    anchor_palace = p_day_stem
    if anchor_palace == 5: anchor_palace = 8 if dun_type == "阳遁" else 7

    idx_anchor = WOLONG_OUTER_PALACES.index(anchor_palace)
    for i in range(8):
        if dun_type == "阳遁": cung_data[WOLONG_OUTER_PALACES[(idx_anchor + i) % 8]]['than'] = DEITIES[i]
        else: cung_data[WOLONG_OUTER_PALACES[(idx_anchor - i) % 8]]['than'] = DEITIES[i]
    cung_data[5]['than'] = ""

    cung_phi_tinh = cung_data[5]['day_star']
    return cung_data, p_circle, cung_phi_tinh, p_land

# ==========================================
# 4. MODULE PHÂN TÍCH CAN - MÔN - QUẺ DỊCH
# ==========================================
def analyze_wolong_board(cung_data, can_tuan):
    can_can_data = {
        '甲':{'甲':'吉','乙':'吉','丙':'吉','丁':'吉','戊':'凶','己':'吉','庚':'大凶','辛':'凶','壬':'凶','癸':'吉'},
        '乙':{'甲':'吉','乙':'凶','丙':'吉','丁':'吉','戊':'吉','己':'吉','庚':'凶','辛':'大凶','壬':'吉','癸':'凶'},
        '丙':{'甲':'吉','乙':'吉','丙':'凶','丁':'吉','戊':'吉','己':'吉','庚':'大凶','辛':'吉','壬':'吉','癸':'凶'},
        '丁':{'甲':'吉','乙':'吉','丙':'凶','丁':'吉','戊':'吉','己':'凶','庚':'吉','辛':'凶','壬':'吉','癸':'大凶'},
        '戊':{'甲':'凶','乙':'吉','丙':'吉','丁':'吉','戊':'凶','己':'凶','庚':'凶','辛':'凶','壬':'吉','癸':'凶'},
        '己':{'甲':'凶','乙':'吉','丙':'凶','丁':'凶','戊':'吉','己':'凶','庚':'凶','辛':'凶','壬':'凶','癸':'凶'},
        '庚':{'甲':'大凶','乙':'凶','丙':'大凶','丁':'吉','戊':'凶','己':'大凶','庚':'大凶','辛':'凶','壬':'大凶','癸':'大凶'},
        '辛':{'甲':'凶','乙':'大凶','丙':'吉','丁':'吉','戊':'凶','己':'凶','庚':'凶','辛':'凶','壬':'凶','癸':'凶'},
        '壬':{'甲':'凶','乙':'凶','丙':'凶','丁':'吉','戊':'吉','己':'凶','庚':'凶','辛':'吉','壬':'凶','癸':'凶'},
        '癸':{'甲':'吉','乙':'凶','丙':'吉','丁':'大凶','戊':'吉','己':'凶','庚':'大凶','辛':'凶','壬':'凶','癸':'凶'}
    }
    cat_mon = {"休门", "生门", "景门", "开门"}

    stem_colors = {i: "#000000" for i in range(1, 10)}
    mon_colors = {i: "#000000" for i in range(1, 10)}

    for p in range(1, 10):
        if p == 5 or p not in cung_data: continue

        t_can = '甲' if cung_data[p]['thien'] == can_tuan else cung_data[p]['thien']
        d_can = '甲' if cung_data[p]['dia'] == can_tuan else cung_data[p]['dia']
        if t_can in can_can_data and d_can in can_can_data[t_can]:
            eval_res = can_can_data[t_can][d_can]
            stem_colors[p] = "#000000" if "凶" in eval_res else "#CC0000"

        mon_colors[p] = "#CC0000" if cung_data[p]['mon'] in cat_mon else "#000000"

    return stem_colors, mon_colors

def analyze_formations(cung_data, can_tuan, p_land):
    FORMATION_RANKS = {
        "天遁": 1, "地遁": 1, "人遁": 1, "神遁": 1, "鬼遁": 1,
        "大格": 1, "小格": 1, "刑格": 1, "戦格": 1, "戰格": 1, "飛宮格": 1, "伏宮格": 1, 
        "青竜逃走": 1, "青龙逃走": 1, "白虎猖狂": 1, "熒惑入白": 1, "太白入熒": 1, "朱雀投江": 1, "螣蛇妖嬌": 1,
        "青竜返首": 2, "青龙返首": 2, "飛鳥跌穴": 2, "玉女守門": 2, "乙奇得使": 2, "丙奇得使": 2, "丁奇得使": 2, 
        "竜遁": 2, "龙遁": 2, "虎遁": 2, "風遁": 2, "雲遁": 2, 
        "乙奇入墓": 2, "丙奇入墓": 2, "丁奇入墓": 2,
        "干伏吟": 2, "干反吟": 2, 
        "乙奇昇殿": 3, "丙奇昇殿": 3, "丁奇昇殿": 3,
        "八門受制": 3, "八门受制": 3, "六儀撃刑": 3, "六儀擊刑": 3
    }

    cung_status = {i: [] for i in range(1, 10)}
    def get_actual(can): return '甲' if can == can_tuan else can

    for p, d in cung_data.items():
        if p == 5: continue 
        raw_t, raw_d = d.get('thien', ''), d.get('dia', '')
        if not raw_t or not raw_d: continue

        t_can, d_can = get_actual(raw_t), get_actual(raw_d)
        mon, sao, than = d.get('mon', ''), d.get('sao', ''), d.get('than', '')

        if t_can == '甲' and d_can == '丙': cung_status[p].append(("青龙返首", "#CC0000"))
        if t_can == '丙' and d_can == '甲': cung_status[p].append(("飛鳥跌穴", "#CC0000"))
        if t_can == '丁' and p == p_land: cung_status[p].append(("玉女守門", "#CC0000"))
        if t_can == '乙' and p == 3: cung_status[p].append(("乙奇昇殿", "#CC0000"))
        if t_can == '丙' and p == 9: cung_status[p].append(("丙奇昇殿", "#CC0000"))
        if t_can == '丁' and p == 7: cung_status[p].append(("丁奇昇殿", "#CC0000")) 
        if t_can == '乙' and d_can == '己': cung_status[p].append(("乙奇得使", "#CC0000"))
        if t_can == '丙' and d_can == '戊': cung_status[p].append(("丙奇得使", "#CC0000"))
        if t_can == '丁' and d_can == '壬': cung_status[p].append(("丁奇得使", "#CC0000"))
        
        if t_can == '丙' and d_can == '戊' and mon == "生门": cung_status[p].append(("天遁", "#CC0000"))
        if t_can == '乙' and d_can == '己' and mon == "开门": cung_status[p].append(("地遁", "#CC0000"))
        if t_can == '丁' and mon == "休门" and than == "太阴": cung_status[p].append(("人遁", "#CC0000"))
        if t_can == '丙' and mon == "生门" and than == "九天": cung_status[p].append(("神遁", "#CC0000"))
        if t_can == '丁' and mon == "开门" and than == "九地": cung_status[p].append(("鬼遁", "#CC0000"))
        if (t_can == '乙' and mon == "开门") or (t_can == '乙' and p == 6 and mon in ["休门", "生门"]): cung_status[p].append(("龙遁", "#CC0000"))
        if (t_can == '乙' and mon == "生门") or (t_can == '乙' and p == 8 and mon in ["休门", "开门"]): cung_status[p].append(("虎遁", "#CC0000"))
        if t_can == '乙' and p == 4 and mon in ["休门", "生门", "开门"]: cung_status[p].append(("風遁", "#CC0000"))
        if t_can == '乙' and p == 2 and mon in ["休门", "生门", "开门"]: cung_status[p].append(("雲遁", "#CC0000"))

        if (t_can == '己' and p == 2) or (t_can == '辛' and p == 9) or (t_can == '壬' and p == 4) or (t_can == '癸' and p == 4) or (t_can == '戊' and p == 3) or (t_can == '庚' and p == 8): 
            cung_status[p].append(("六儀撃刑", "#000000"))
            
        if t_can == '乙' and p == 2: cung_status[p].append(("乙奇入墓", "#000000"))
        if t_can == '丙' and p == 6: cung_status[p].append(("丙奇入墓", "#000000"))
        if t_can == '丁' and p == 6: cung_status[p].append(("丁奇入墓", "#000000"))
        if t_can == '庚' and d_can == '癸': cung_status[p].append(("大格", "#000000"))
        if t_can == '庚' and d_can == '壬': cung_status[p].append(("小格", "#000000"))
        if t_can == '庚' and d_can == '己': cung_status[p].append(("刑格", "#000000"))
        if t_can == '庚' and d_can == '庚': cung_status[p].append(("戦格", "#000000"))
        if t_can == '庚' and d_can == '甲': cung_status[p].append(("伏宮格", "#000000"))
        if t_can == '甲' and d_can == '庚': cung_status[p].append(("飛宮格", "#000000"))
        if t_can == '乙' and d_can == '辛': cung_status[p].append(("青龙逃走", "#000000"))
        if t_can == '辛' and d_can == '乙': cung_status[p].append(("白虎猖狂", "#000000"))
        if t_can == '丙' and d_can == '庚': cung_status[p].append(("熒惑入白", "#000000"))
        if t_can == '庚' and d_can == '丙': cung_status[p].append(("太白入熒", "#000000"))
        if t_can == '丁' and d_can == '癸': cung_status[p].append(("朱雀投江", "#000000"))
        if t_can == '癸' and d_can == '丁': cung_status[p].append(("螣蛇妖嬌", "#000000"))

        if (mon == "休门" and p == 9) or (mon == "景门" and p == 7) or (mon == "生门" and p == 1) or (mon == "开门" and p == 3):
            cung_status[p].append(("八門受制", "#000000"))

        if t_can == d_can and t_can not in ['甲', '丁']: cung_status[p].append(("干伏吟", "#000000"))
        if (t_can, d_can) in [('戊','辛'), ('辛','戊'), ('己','壬'), ('壬','己'), ('庚','癸'), ('癸','庚')]:
            cung_status[p].append(("干反吟", "#000000"))

    for p in cung_status:
        cung_status[p].sort(key=lambda x: FORMATION_RANKS.get(x[0], 99))
        formatted_list = []
        for raw_name, color in cung_status[p]:
            rank = FORMATION_RANKS.get(raw_name)
            if rank == 3: continue 
            vert_text = "<br>".join(list(raw_name))
            if rank: display_name = f"<div style='text-align: center; line-height: 1.15;'>{vert_text}<div style='font-size: 0.9em; font-weight: normal; color: #666; margin-top: 3px;'>({rank})</div></div>"
            else: display_name = f"<div style='text-align: center; line-height: 1.15;'>{vert_text}</div>"
            formatted_list.append((display_name, color))
        cung_status[p] = formatted_list

    return cung_status

def calculate_center_hexagram(cung_data, menh_cung, p_circle, sel_hour=None, sel_minute=None):
    """
    Tính Quẻ Dịch Đầu ở Trung Cung cho Thời Bàn, kèm vị trí hào động (20 phút) và màu Quẻ Cuối:
    - Thượng Quái: Bát Môn tại Mệnh Cung
    - Hạ Quái: Bát Môn tại vị trí Tuần Thủ Giáp trên Địa Bàn (p_circle)
    - Nếu menh_cung == 5 hoặc p_circle == 5: trả về None
    """
    if menh_cung == 5 or p_circle == 5:
        return None

    upper_gate = cung_data[menh_cung]['mon']
    lower_gate = cung_data[p_circle]['mon']
    if not upper_gate or not lower_gate:
        return None

    upper_tri = GATE_TO_TRIGRAM.get(upper_gate)
    lower_tri = GATE_TO_TRIGRAM.get(lower_gate)
    if not upper_tri or not lower_tri:
        return None

    init_bits = list(TRIGRAM_TO_BITS[lower_tri] + TRIGRAM_TO_BITS[upper_tri])
    eval_color_map = {"〇": "#CC0000", "△": "#D4AF37", "✕": "#000000"}

    init_num, init_name = HEX_CHINESE_DICT[(upper_tri, lower_tri)]
    init_eval = EVAL_DICT[upper_tri][lower_tri]

    hao_idx = None
    final_color = eval_color_map[init_eval]
    # if sel_hour is not None and sel_minute is not None:
    #     minutes_in_branch = sel_minute if sel_hour % 2 == 1 else (60 + sel_minute)
    #     hao_idx = minutes_in_branch // 20  # 0..5 (Hào 1 -> Hào 6)
    #     final_bits = list(init_bits)
    #     final_bits[hao_idx] = 1 - final_bits[hao_idx]
    #     final_lower_tri = BITS_TO_TRIGRAM[tuple(final_bits[:3])]
    #     final_upper_tri = BITS_TO_TRIGRAM[tuple(final_bits[3:])]
    #     final_eval = EVAL_DICT[final_upper_tri][final_lower_tri]
    #     final_color = eval_color_map[final_eval]

    return {
        'init_bits': init_bits,
        'init_num': init_num,
        'init_name': init_name,
        'init_eval': init_eval,
        'init_color': eval_color_map[init_eval],
        'hao_idx': hao_idx,
        'final_color': final_color
    }

def evaluate_kigaku_formations(birth_star, current_stars, breaker_branch, mode="日家"):
    k_data = {i: {'stars': {}, 'honmei': False} for i in range(1, 10)}
    
    cung_ngu_hoang_d = [p for p, s in current_stars.items() if s == 5][0]
    cung_ban_menh_d = [p for p, s in current_stars.items() if s == birth_star][0]
    
    for p in range(1, 10):
        s_val = current_stars[p]
        is_bad = False
        
        if p != 5: 
            if p == cung_ban_menh_d: 
                k_data[p]['honmei'] = True
                is_bad = True
            if cung_ban_menh_d != 5 and p == KIGAKU_OPPOSITE[cung_ban_menh_d]: 
                is_bad = True
            if p == cung_ngu_hoang_d: 
                is_bad = True
            if cung_ngu_hoang_d != 5 and p == KIGAKU_OPPOSITE[cung_ngu_hoang_d]: 
                is_bad = True
            if p == KIGAKU_OPPOSITE[BRANCH_TO_PALACE[breaker_branch]]: 
                is_bad = True  

        if s_val == 5 or is_bad:
            color = "#000000"
        else:
            color = "#CC0000"
            
        k_data[p]['stars']['d'] = (s_val, color) 
            
    return k_data

def calculate_direction_hexagrams(cung_data, cung_phi_tinh, dun_type):
    """
    Tính Quẻ Dịch 8 cung hướng theo Lịch Dương:
    - Nếu cung_phi_tinh == 5: Dương Độn -> 杜门 (泽), Âm Độn -> 开门 (山)
      (chỉ xử lý nội bộ, không sửa cung_data[5]['mon'])
    - Cát hung & màu sắc dùng EVAL_DICT của code chính.
    """
    if cung_phi_tinh == 5:
        global_lower_gate = "杜门" if dun_type == "阳遁" else "开门"
    else:
        global_lower_gate = cung_data[cung_phi_tinh]['mon']

    global_lower_tri = GATE_TO_TRIGRAM.get(global_lower_gate, "天")
    eval_color_map = {"〇": "#CC0000", "△": "#D4AF37", "✕": "#000000"}

    dir_hex_data = {}
    for p in range(1, 10):
        if p == 5:
            continue
        upper_tri = TIEN_THIEN_MAP[p]
        hex_bits = list(TRIGRAM_TO_BITS[global_lower_tri] + TRIGRAM_TO_BITS[upper_tri])
        hex_num, hex_name = HEX_CHINESE_DICT[(upper_tri, global_lower_tri)]
        hex_eval = EVAL_DICT[upper_tri][global_lower_tri]
        dir_hex_data[p] = {
            'bits': hex_bits,
            'num': hex_num,
            'name': hex_name,
            'eval': hex_eval,
            'color': eval_color_map[hex_eval]
        }
    return dir_hex_data

def evaluate_stem_pair_color(t_can, d_can):
    """Tô màu cặp Thiên/Địa Can theo bảng can_can_data của code chính."""
    can_can_data = {
        '甲':{'甲':'吉','乙':'吉','丙':'吉','丁':'吉','戊':'凶','己':'吉','庚':'大凶','辛':'凶','壬':'凶','癸':'吉'},
        '乙':{'甲':'吉','乙':'凶','丙':'吉','丁':'吉','戊':'吉','己':'吉','庚':'凶','辛':'大凶','壬':'吉','癸':'凶'},
        '丙':{'甲':'吉','乙':'吉','丙':'凶','丁':'吉','戊':'吉','己':'吉','庚':'大凶','辛':'吉','壬':'吉','癸':'凶'},
        '丁':{'甲':'吉','乙':'吉','丙':'凶','丁':'吉','戊':'吉','己':'凶','庚':'吉','辛':'凶','壬':'吉','癸':'大凶'},
        '戊':{'甲':'凶','乙':'吉','丙':'吉','丁':'吉','戊':'凶','己':'凶','庚':'凶','辛':'凶','壬':'吉','癸':'凶'},
        '己':{'甲':'凶','乙':'吉','丙':'凶','丁':'凶','戊':'吉','己':'凶','庚':'凶','辛':'凶','壬':'凶','癸':'凶'},
        '庚':{'甲':'大凶','乙':'凶','丙':'大凶','丁':'吉','戊':'凶','己':'大凶','庚':'大凶','辛':'凶','壬':'大凶','癸':'大凶'},
        '辛':{'甲':'凶','乙':'大凶','丙':'吉','丁':'吉','戊':'凶','己':'凶','庚':'凶','辛':'凶','壬':'凶','癸':'凶'},
        '壬':{'甲':'凶','乙':'凶','丙':'凶','丁':'吉','戊':'吉','己':'凶','庚':'凶','辛':'吉','壬':'凶','癸':'凶'},
        '癸':{'甲':'吉','乙':'凶','丙':'吉','丁':'大凶','戊':'吉','己':'凶','庚':'大凶','辛':'凶','壬':'凶','癸':'凶'}
    }
    eval_res = can_can_data.get(t_can, {}).get(d_can, '')
    return "#000000" if "凶" in eval_res else "#CC0000"

def evaluate_new_hour_kigaku(day_center_star, hour_stars_map):
    """
    Đánh giá Cửu Cung Giờ Lịch Dương dựa trên Cửu Cung Ngày Lịch Dương (day_center_star):
    - Xấu (#000000): sao 5 (Ngũ Hoàng) & cung đối diện 5 (Ám Kiếm). Không xét Bản Mệnh/Đích/Thời Phá.
    - Tốt (#CC0000): cung nằm trong tập cát ứng với diff = (h_center - day_center_star) % 9.
    - Bình (#666666): các ô còn lại.
    """
    h_center = hour_stars_map[5]
    diff = (h_center - day_center_star) % 9

    GOOD_PALACES_BY_DIFF = {
        0: set(),
        1: {6},
        2: {4, 9, 2, 7, 8, 1, 6},
        3: {8},
        4: {9},
        5: {1},
        6: {2},
        7: {3},
        8: {4, 9, 2, 3, 7, 8, 1},
    }
    good_palaces = GOOD_PALACES_BY_DIFF[diff]
    cung_ngu_hoang = [p for p, s in hour_stars_map.items() if s == 5][0]
    cung_am_kiem = KIGAKU_OPPOSITE[cung_ngu_hoang] if cung_ngu_hoang != 5 else None

    result = {}
    for p in range(1, 10):
        s_val = hour_stars_map[p]
        if s_val == 5 or (p != 5 and p == cung_am_kiem):
            color = "#000000"
        elif p in good_palaces:
            color = "#CC0000"
        else:
            color = "#666666"
        result[p] = (s_val, color)
    return result

def evaluate_new_day_kigaku(day_stars_map):
    cung_ngu_hoang = [p for p, s in day_stars_map.items() if s == 5][0]
    cung_am_kiem = KIGAKU_OPPOSITE[cung_ngu_hoang] if cung_ngu_hoang != 5 else None
    result = {}
    for p in range(1, 10):
        s_val = day_stars_map[p]
        if s_val == 5 or (p != 5 and p == cung_am_kiem):
            color = "#000000"
        else:
            color = "#666666"
        result[p] = (s_val, color)
    return result

# ==========================================
# 5. GIAO DIỆN HTML RENDER
# ==========================================
def render_html_table(cung_data, center_hex, stem_colors, mon_colors, can_tuan, kigaku_data, tdn_data=None, loai_ban="日家", cung_status=None, dir_hex_data=None, new_kigaku=None, tiandi_center=None):
    luoi_lac_thu = [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
    GATE_SHORT = {"休门": "休", "生门": "生", "伤门": "伤", "杜门": "杜", "景门": "景", "死门": "死", "惊门": "惊", "开门": "开"}
    DEITY_SHORT = {"值符": "符", "螣蛇": "蛇", "太阴": "阴", "六合": "合", "勾陈": "陈", "朱雀": "雀", "九地": "地", "九天": "天"}
    
    tbl_w, tbl_h = "100%", "100%"
    f_can = "5.5cqw"       
    f_k_star = "5.5cqw"    
    f_form = "2.4cqw"  
        
    html = f"""
    <style>
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; padding: 0; }}
        .responsive-container {{ width: 100%; margin: 0 auto; container-type: inline-size; display: flex; justify-content: center; }}
        .qmdj-wrapper {{ width: 100%; aspect-ratio: 1 / 1; position: relative; font-family: sans-serif; display: flex; justify-content: center; align-items: center; }}
        .qmdj-table {{ border-collapse: collapse; width: {tbl_w}; height: {tbl_h}; table-layout: fixed; background: #fff; z-index: 2; }}
        .qmdj-td {{ border: 1px solid #aaa; width: 33.33%; position: relative; vertical-align: top; padding: 1.5cqw; }}
        
        .top-right-panel {{ position: absolute; top: 1cqw; right: 1.5cqw; display: flex; flex-direction: row-reverse; gap: 1cqw; align-items: flex-start;}}
        .formation-item {{ display: flex; flex-direction: column; align-items: center; justify-content: flex-start; font-weight: bold; color: #000; font-size: 2.4cqw;}}
        
        .top-left-stems {{ position: absolute; top: 1.5cqw; left: 1.5cqw; display: flex; flex-direction: column; align-items: center; gap: 0.5cqw; }}
        
        .bottom-left-godgate {{ position: absolute; bottom: 1.5cqw; left: 1.5cqw; display: flex; flex-direction: column; align-items: center; gap: 0.5cqw; font-size: {f_can}; font-weight: bold; line-height: 1; }}
        
        .kigaku-col {{ position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1.8cqw; }}
        .k-row {{ display: flex; flex-direction: row; align-items: center; justify-content: center; gap: 1cqw; }}
        .k-star {{ font-size: {f_k_star}; font-weight: bold; text-align: center; line-height: 1; }}
    </style>

    <div class="responsive-container">
        <div class="qmdj-wrapper">
    """

    def build_hex_block(bits, num, name, color, hao_idx=None, final_color=None):
        lines_html = ""
        for idx, b in enumerate(bits):
            bar_color = final_color if (hao_idx is not None and idx == hao_idx and final_color) else color
            if b == 1:
                lines_html += f"<div style='flex: 1; display: flex; align-items: center; width: 100%;'><div style='width: 100%; height: 0.9cqw; background-color: {bar_color};'></div></div>"
            else:
                lines_html += f"<div style='flex: 1; display: flex; align-items: center; justify-content: space-between; width: 100%;'><div style='width: 42%; height: 0.9cqw; background-color: {bar_color};'></div><div style='width: 42%; height: 0.9cqw; background-color: {bar_color};'></div></div>"
        return (
            f"<div style='display: flex; flex-direction: row; align-items: stretch; height: 100%; gap: 0.4cqw;'>"
            f"<div style='display: flex; flex-direction: column; height: 100%; align-items: flex-end; color: {color}; font-weight: bold;'>"
            f"<div style='height: 50%; display: flex; align-items: center; justify-content: flex-end; font-size: 2.9cqw; line-height: 1;'>{num}</div>"
            f"<div style='height: 50%; display: flex; align-items: center; justify-content: flex-end; font-size: 2.9cqw; line-height: 1; white-space: nowrap;'>{name}</div>"
            f"</div>"
            f"<div style='display: flex; flex-direction: column-reverse; height: 100%; width: 4.2cqw;'>{lines_html}</div>"
            f"</div>"
        )

    html += '<table class="qmdj-table">'
    for row in luoi_lac_thu:
        html += "<tr>"
        for p in row:
            d = cung_data[p]
            k_d = kigaku_data[p]
            
            t_can, d_can = d.get('thien', ''), d.get('dia', '')
            base_color = stem_colors.get(p, "#000000") 
            t_decor = "underline" if t_can == can_tuan else "none"
            d_decor = "underline" if d_can == can_tuan else "none"
            
            t_style = f"font-weight: bold; color: {base_color}; font-size: {f_can}; text-decoration: {t_decor}; text-underline-offset: 3px; text-decoration-thickness: 2px; line-height: 1;"
            d_style = f"font-weight: bold; color: {base_color}; font-size: {f_can}; text-decoration: {d_decor}; text-underline-offset: 3px; text-decoration-thickness: 2px; line-height: 1;"

            mon_km = d.get('mon', '')
            mon_col = mon_colors.get(p, "#000000")

            ds_val, ds_col = k_d['stars']['d']
            ds_decor = "underline" if k_d.get('honmei') else "none"
            new_k_row = ""
            if new_kigaku and p in new_kigaku:
                ns_val, ns_col = new_kigaku[p]
                new_k_row = f'<div class="k-row"><div class="k-star" style="color:{ns_col};">{ns_val}</div></div>'
            kigaku_html = f'<div class="kigaku-col"><div class="k-row"><div class="k-star" style="color:{ds_col}; text-decoration:{ds_decor}; text-decoration-color:#000000; text-underline-offset:3px; text-decoration-thickness:2px;">{ds_val}</div></div>{new_k_row}</div>'
            stems_html = f'<div class="top-left-stems"><div style="{t_style}">{t_can}</div><div style="{d_style}">{d_can}</div></div>'

            if p == 5:
                td_html = ""
                if tiandi_center:
                    td_t, td_d, td_col = tiandi_center
                    td_html = (
                        f"<div style='position: absolute; top: 1.5cqw; right: 1.5cqw; "
                        f"display: flex; flex-direction: column; align-items: center; gap: 0.5cqw; "
                        f"color: {td_col}; font-size: {f_can}; line-height: 1; font-weight: bold;'>"
                        f"<div>{td_t}</div><div>{td_d}</div></div>"
                    )

                center_hex_html = ""
                if loai_ban == "时家" and center_hex:
                    init_block = build_hex_block(
                        center_hex['init_bits'],
                        center_hex['init_num'],
                        center_hex['init_name'],
                        center_hex['init_color'],
                        center_hex.get('hao_idx'),
                        center_hex.get('final_color')
                    )

                    center_hex_html = (
                        f"<div style='position: absolute; bottom: 1.5cqw; right: 1.8cqw; height: 11.5cqw; display: flex; flex-direction: row; align-items: stretch;'>"
                        f"{init_block}"
                        f"</div>"
                    )

                html += f'<td class="qmdj-td">{kigaku_html}{td_html}{stems_html}{center_hex_html}</td>'
            else:
                than_km = d.get('than', '')
                than_short = DEITY_SHORT.get(than_km, than_km)
                mon_short = GATE_SHORT.get(mon_km, mon_km)
                godgate_html = f'<div class="bottom-left-godgate"><div style="color:#666666;">{than_short}</div><div style="color:{mon_col};">{mon_short}</div></div>'
                form_html = ""
                if cung_status and p in cung_status and cung_status[p]:
                    items = "".join([f"<div class='formation-item' style='color:{f_color};'>{f_name}</div>" for f_name, f_color in cung_status[p]])
                    form_html = f"<div class='top-right-panel'>{items}</div>"
                dir_hex_html = ""
                if dir_hex_data and p in dir_hex_data:
                    dh = dir_hex_data[p]
                    dir_block = build_hex_block(dh['bits'], dh['num'], dh['name'], dh['color'])
                    dir_hex_html = (
                        f"<div style='position: absolute; bottom: 1.5cqw; right: 1.8cqw; height: 11.5cqw; display: flex; flex-direction: row; align-items: stretch;'>"
                        f"{dir_block}"
                        f"</div>"
                    )
                html += f'<td class="qmdj-td">{kigaku_html}{form_html}{stems_html}{godgate_html}{dir_hex_html}</td>'
        html += "</tr>"
    html += "</table></div></div>"
    return html

# ==========================================
# 6. STREAMLIT APP MAIN
# ==========================================
def get_current_vn_time(): return datetime.now(timezone(timedelta(hours=7)))
if "init_dt" not in st.session_state: st.session_state.init_dt = get_current_vn_time()

col1, col2, col3, col4, col5, col6, col7, col8 = st.columns([1, 0.7, 0.7, 1, 0.7, 0.7, 0.8, 0.8])

with col1: selected_date = st.date_input("Ngày Xem", value=st.session_state.init_dt.date(), min_value=date(1901, 1, 1), max_value=date(2100, 12, 31))
with col2: selected_hour = st.selectbox("Giờ Xem", options=list(range(24)), index=st.session_state.init_dt.hour)
with col3: selected_minute = st.selectbox("Phút Xem", options=list(range(60)), index=st.session_state.init_dt.minute)
with col4: birth_date = st.date_input("Ngày Sinh", value=date(1993, 1, 7), min_value=date(1901, 1, 1), max_value=date(2100, 12, 31))
with col5: birth_hour = st.selectbox("Giờ Sinh", options=list(range(24)), index=8)
with col6: birth_minute = st.selectbox("Phút Sinh", options=list(range(60)), index=15)
with col7: selected_tz = st.selectbox("Múi Giờ", options=list(range(-12, 15)), index=19, format_func=lambda x: f"UTC{'+' if x>=0 else ''}{x}")
with col8: loai_ban = st.selectbox("Loại Bàn", options=["日家", "时家"], index=1)

# --- TÍNH TOÁN SAO BẢN MỆNH & MỆNH CUNG (LỊCH ÂM) ---
actual_birth_date = birth_date + timedelta(days=1) if birth_hour >= 23 else birth_date
_, _, _, b_can_ngay, b_chi_ngay, b_dun, b_day_star, _, _ = get_custom_lunar_day_data(actual_birth_date)

b_chi_gio_idx = 0 if birth_hour >= 23 else (birth_hour + 1) // 2 % 12
b_chi_gio = dia_chi[b_chi_gio_idx]
b_hour_star = get_hour_nine_star(b_chi_ngay, b_chi_gio, b_dun)

user_birth_star = b_day_star if loai_ban == "日家" else b_hour_star
user_menh_cung = get_menh_cung(b_day_star, b_hour_star)

hoa_giap_60 = [thien_can[i%10] + dia_chi[i%12] for i in range(60)]
cuc_so_list = [f"阳遁{i}局" for i in range(1, 10)] + [f"阴遁{i}局" for i in range(1, 10)]

st.markdown("<div style='height: 5px;'></div>", unsafe_allow_html=True)

_, col_opt1, col_opt2, col_opt3, _ = st.columns([1.5, 2, 2, 2, 1.5])
with col_opt1: manual_hoagiap = st.selectbox("Hoa Giáp", options=["Tùy Chọn"] + hoa_giap_60)
with col_opt2: manual_cucso = st.selectbox("Cục Số", options=["Tùy Chọn"] + cuc_so_list)
with col_opt3: manual_cuutinh = st.selectbox("Cửu Tinh", options=["Tùy Chọn"] + [str(i) for i in range(1, 10)])

user_dt = datetime.combine(selected_date, time(selected_hour, selected_minute))
actual_date = user_dt.date() + timedelta(days=1) if user_dt.hour >= 23 else user_dt.date()

# 1. Tính toán gốc: Lịch Âm (bàn chính) & Lịch Dương (quẻ 8 hướng, cửu cung dưới, 中宫天地干)
l_month, l_day, is_leap, can_ngay_str, chi_ngay_str, base_dun, base_ju, wl_jieqi, wl_yuan = get_custom_lunar_day_data(actual_date)
is_leap_4m, can_new, chi_new, dun_new, day_star_new, jieqi_new, yuan_new = get_solar_360_day_data(actual_date, selected_tz)
ngay_can_chi = can_ngay_str + chi_ngay_str

chi_gio_idx = 0 if user_dt.hour >= 23 else (user_dt.hour + 1) // 2 % 12
chi_gio_str = dia_chi[chi_gio_idx]
can_gio_str = get_wushu_dun(can_ngay_str, chi_gio_str)
can_gio_new = get_wushu_dun(can_new, chi_gio_str)

# 2. Phân nhánh dữ liệu theo Loại Bàn
if loai_ban == "日家":
    wl_can = can_ngay_str
    wl_chi = chi_ngay_str
    wl_dun = base_dun
    wl_ju = base_ju
    actual_daily_star = base_ju
else:
    wl_can = can_gio_str
    wl_chi = chi_gio_str
    wl_dun = base_dun
    wl_ju = calculate_correct_ju(wl_yuan, wl_can, wl_chi, wl_jieqi)
    actual_daily_star = get_hour_nine_star(chi_ngay_str, wl_chi, wl_dun)
    wl_ju_new = calculate_correct_ju_book(yuan_new, can_gio_new, chi_gio_str, jieqi_new)
    hour_star_new = get_hour_nine_star_book(chi_new, chi_gio_str, dun_new)

# 3. GHI ĐÈ DỮ LIỆU TỪ MENU LỰA CHỌN (bàn Lịch Âm)
if manual_hoagiap != "Tùy Chọn":
    wl_can = manual_hoagiap[0]
    wl_chi = manual_hoagiap[1]
    if loai_ban == "日家": 
        ngay_can_chi = manual_hoagiap

if manual_cucso != "Tùy Chọn":
    wl_dun = "阳遁" if "阳" in manual_cucso else "阴遁"
    wl_ju = int(manual_cucso.replace("阳遁", "").replace("阴遁", "").replace("局", ""))

if manual_cuutinh != "Tùy Chọn":
    actual_daily_star = int(manual_cuutinh) 

# 4. TẠO TIÊU ĐỀ 2 DÒNG (阴历 & 阳历) CHO CẢ NHẬT BÀN VÀ THỜI BÀN
yin_color = "#D4AF37" if is_leap else "#555"
yin_weight = "bold" if is_leap else "normal"
nhuan_str = "Nhuận " if is_leap else ""
new_ju_color = "#D4AF37" if is_leap_4m else "#555"
new_ju_weight = "bold" if is_leap_4m else "normal"

if loai_ban == "日家":
    line_yin = f"阴历: {nhuan_str}{l_day}/{l_month} | {ngay_can_chi}日 | {wl_jieqi} {wl_yuan}元 | {wl_dun}{wl_ju}局"
    line_yang = f"阳历: {actual_date.day}/{actual_date.month} | {can_new}{chi_new}日 | {jieqi_new} {yuan_new}元 | <span style='color:{new_ju_color}; font-weight:{new_ju_weight};'>{dun_new}{day_star_new}局</span>"
else:
    line_yin = f"阴历: {nhuan_str}{l_day}/{l_month} | {ngay_can_chi}日 {wl_can}{wl_chi}时 | {wl_jieqi} {wl_yuan}元 | {wl_dun}{wl_ju}局"
    line_yang = f"阳历: {actual_date.day}/{actual_date.month} | {can_new}{chi_new}日 {can_gio_new}{chi_gio_str}时 | {jieqi_new} {yuan_new}元 | <span style='color:{new_ju_color}; font-weight:{new_ju_weight};'>{dun_new}{wl_ju_new}局</span>"

sub_title = (
    f"<h4 style='margin:0px 0px 4px 0px; font-family:sans-serif; color:{yin_color}; font-weight:{yin_weight}; font-size:16px; text-align:center;'>{line_yin}</h4>"
    f"<h4 style='margin:0px 0px 12px 0px; font-family:sans-serif; color:#555; font-weight:normal; font-size:16px; text-align:center;'>{line_yang}</h4>"
)

# 5. LẬP BÀN CHÍNH (LỊCH ÂM) VÀ BÀN NGẦM (LỊCH DƯƠNG)
data, p_circle, cung_phi_tinh, p_land = lap_que_wolong(wl_can, wl_chi, wl_dun, wl_ju, actual_daily_star)

can_tuan = get_xun_leader(wl_can, wl_chi)
stem_colors, mon_colors = analyze_wolong_board(data, can_tuan)
cung_st = analyze_formations(data, can_tuan, p_land)
title = ""

center_hex = None
new_kigaku = None
if loai_ban == "时家":
    center_hex = calculate_center_hexagram(data, user_menh_cung, p_circle, selected_hour, selected_minute)
    data_new, _, cung_phi_tinh_new, _ = lap_que_wolong(can_gio_new, chi_gio_str, dun_new, wl_ju_new, hour_star_new)
    dir_hex_data = calculate_direction_hexagrams(data_new, cung_phi_tinh_new, dun_new)
    hour_stars_new_map = {p: data_new[p]['day_star'] for p in range(1, 10)}
    new_kigaku = evaluate_new_hour_kigaku(day_star_new, hour_stars_new_map)
    t_new, d_new = get_tiandi_stem_pairs(can_gio_new, chi_gio_str, dun_new, wl_ju_new)[cung_phi_tinh_new]
    t_new_col = evaluate_stem_pair_color(t_new, d_new)
    tiandi_center = (t_new, d_new, t_new_col)
else:
    data_new, _, cung_phi_tinh_new, _ = lap_que_wolong(can_new, chi_new, dun_new, day_star_new, day_star_new)
    dir_hex_data = calculate_direction_hexagrams(data_new, cung_phi_tinh_new, dun_new)
    day_stars_new_map = {p: data_new[p]['day_star'] for p in range(1, 10)}
    new_kigaku = evaluate_new_day_kigaku(day_stars_new_map)
    t_new, d_new = get_tiandi_stem_pairs(can_new, chi_new, dun_new, day_star_new)[cung_phi_tinh_new]
    t_new_col = evaluate_stem_pair_color(t_new, d_new)
    tiandi_center = (t_new, d_new, t_new_col)

# 6. KHÍ HỌC (LỊCH ÂM)
cung_day_stars = {p: data[p]['day_star'] for p in range(1, 10)}
breaker_chi = wl_chi 
kigaku_data = evaluate_kigaku_formations(user_birth_star, cung_day_stars, breaker_chi, loai_ban)

tdn_data = None
qimen_board_html = render_html_table(data, center_hex, stem_colors, mon_colors, can_tuan, kigaku_data, tdn_data, loai_ban, cung_st, dir_hex_data, new_kigaku, tiandi_center)

combined_html = f"""
<div style="width: 100%; max-width: 450px; margin: 0 auto; display: flex; flex-direction: column; align-items: center; justify-content: center; padding-top: 10px;">
    {title}{sub_title}{qimen_board_html}
</div>
"""
st.components.v1.html(combined_html, height=575, scrolling=False)


# ==========================================
# 7. MODULE SCAN: DỤNG SỰ
# ==========================================
st.markdown("---")
st.markdown("<h3 style='text-align: center; color: #333; font-family: sans-serif; margin-bottom: 20px;'>DỤNG SỰ</h3>", unsafe_allow_html=True)

huong_list = {"": None, "坎 (345 - 15)": 1, "艮 (15 - 75)": 8, "震 (75 - 105)": 3, "巽 (105 - 165)": 4, "離 (165 - 195)": 9, "坤 (195 - 255)": 2, "兌 (255 - 285)": 7, "乾 (285 - 345)": 6}

can_list = ["", "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
mon_list = ["", "休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门"]

def fmt_scan_stem(raw_can, tuan_can):
    """Chỉ đổi hiển thị Tuần Thủ thành 甲 ở kết quả Dụng Sự."""
    return "甲" if raw_can == tuan_can else raw_can

with st.container():
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    
    # HÀNG 1: Hướng -> Giờ -> Thiên Bàn -> Địa Bàn -> Bát Môn
    _, c1, c_gio, c2, c3, c4, _ = st.columns([0.1, 1, 1, 1, 1, 1, 0.1])
    loc_huong = c1.selectbox("方向 (Hướng)", options=list(huong_list.keys()))
    loc_gio = c_gio.selectbox("时辰 (Giờ)", options=[""] + list(dia_chi), disabled=(loai_ban=="日家"))
    loc_thien_can = c2.selectbox("天盤 (Thiên Bàn)", options=can_list)
    loc_dia_can = c3.selectbox("地盤 (Địa Bàn)", options=can_list)
    loc_mon = c4.selectbox("八门 (Bát Môn)", options=mon_list)
    
    # HÀNG 2: Thiên Thời -> Nhân Hòa -> Địa Lợi -> Nhật Bàn -> Cát Thời
    _, c11, c12, c_dialoi, c13, c15, _ = st.columns([0.1, 1, 1, 1, 1, 1, 0.1])
    loc_thien_thoi = c11.selectbox("天时 (Thiên Thời)", options=["", "吉"])
    
    options_nhan_hoa = ["", "个人", "通用", "两者"] if loai_ban == "时家" else ["", "个人"]
    loc_nhan_hoa = c12.selectbox("人和 (Nhân Hòa)", options=options_nhan_hoa)
    
    loc_dia_loi = c_dialoi.selectbox("地利 (Địa Lợi)", options=["", "易经", "八门", "两者"])
    
    options_thoi = ["", "吉"] if loai_ban == "时家" else [""]
    options_cat_thoi = ["", "天时", "地利", "两者"] if loai_ban == "时家" else [""] 
    
    loc_cat_nhat = c13.selectbox("天-人-地 (Nhật Bàn)", options=options_thoi, disabled=(loai_ban=="日家"))
    loc_cat_thoi = c15.selectbox("吉时 (Cát Thời)", options=options_cat_thoi, disabled=(loai_ban=="日家"))

if st.button("TÌM KIẾM", use_container_width=True):
    with st.spinner('Đang quét dữ liệu tương lai...'):
        results = []
        max_limit = 365 if loai_ban == "日家" else 1080 
        
        if loai_ban == "时家":
            if user_dt.hour % 2 == 0: current_scan_dt = (user_dt - timedelta(hours=1)).replace(minute=0, second=0)
            else: current_scan_dt = user_dt.replace(minute=0, second=0)
            current_scan_dt -= timedelta(hours=2) 
        else:
            current_scan_dt = datetime.combine(selected_date, time(selected_hour, selected_minute))
        
        loops = 0
        while loops < max_limit: 
            if len(results) >= 10: break 
            
            loops += 1
            center_hex_scan = None
            new_kigaku_scan = None
            dir_hex_scan = None
            t_new_scan, d_new_scan, t_new_col_scan = "", "", "#000000"
            
            if loai_ban == "日家":
                current_scan_dt += timedelta(days=1)
                s_date = current_scan_dt.date() + timedelta(days=1) if current_scan_dt.hour >= 23 else current_scan_dt.date()
                _, _, _, can_ngay_scan, chi_ngay_scan, wl_dun_s, day_star_s, _, wl_yuan_s = get_custom_lunar_day_data(s_date)
                _, can_new_s, chi_new_s, dun_new_s, day_star_new_s, _, _ = get_solar_360_day_data(s_date, selected_tz)
                
                wl_ju_s = day_star_s
                scan_data, p_circle_scan, cung_phi_tinh_scan, p_land_scan = lap_que_wolong(can_ngay_scan, chi_ngay_scan, wl_dun_s, wl_ju_s, day_star_s)
                can_tuan_scan = get_xun_leader(can_ngay_scan, chi_ngay_scan)
                
                data_new_scan, _, cung_phi_tinh_new_scan, _ = lap_que_wolong(can_new_s, chi_new_s, dun_new_s, day_star_new_s, day_star_new_s)
                dir_hex_scan = calculate_direction_hexagrams(data_new_scan, cung_phi_tinh_new_scan, dun_new_s)
                day_stars_new_scan_map = {p: data_new_scan[p]['day_star'] for p in range(1, 10)}
                new_kigaku_scan = evaluate_new_day_kigaku(day_stars_new_scan_map)
                t_new_scan, d_new_scan = get_tiandi_stem_pairs(can_new_s, chi_new_s, dun_new_s, day_star_new_s)[cung_phi_tinh_new_scan]
                t_new_col_scan = evaluate_stem_pair_color(t_new_scan, d_new_scan)
                
                time_str = f"{s_date.strftime('%d/%m/%Y')}"
                c_str = f"{wl_dun_s}{wl_ju_s}局 | {dun_new_s}{day_star_new_s}局 | Ngày {can_ngay_scan}{chi_ngay_scan}"
                
            else:
                current_scan_dt += timedelta(hours=2) 
                s_date = current_scan_dt.date() + timedelta(days=1) if current_scan_dt.hour >= 23 else current_scan_dt.date()
                l_month_s, l_day_s, is_leap_s, can_ngay_scan, chi_ngay_scan, wl_dun_s, day_star_s, wl_jieqi_s, wl_yuan_s = get_custom_lunar_day_data(s_date)
                _, can_new_s, chi_new_s, dun_new_s, day_star_new_s, jieqi_new_s, yuan_new_s = get_solar_360_day_data(s_date, selected_tz)
                
                chi_gio_idx = 0 if current_scan_dt.hour >= 23 else (current_scan_dt.hour + 1) // 2 % 12
                chi_gio_scan = dia_chi[chi_gio_idx]
                
                if loc_gio and chi_gio_scan != loc_gio: continue
                    
                can_gio_scan = get_wushu_dun(can_ngay_scan, chi_gio_scan)
                wl_ju_s = calculate_correct_ju(wl_yuan_s, can_gio_scan, chi_gio_scan, wl_jieqi_s)
                daily_star_scan = get_hour_nine_star(chi_ngay_scan, chi_gio_scan, wl_dun_s)

                can_gio_new_s = get_wushu_dun(can_new_s, chi_gio_scan)
                wl_ju_new_s = calculate_correct_ju_book(yuan_new_s, can_gio_new_s, chi_gio_scan, jieqi_new_s)
                hour_star_new_s = get_hour_nine_star_book(chi_new_s, chi_gio_scan, dun_new_s)
                
                scan_data, p_circle_scan, cung_phi_tinh_scan, p_land_scan = lap_que_wolong(can_gio_scan, chi_gio_scan, wl_dun_s, wl_ju_s, daily_star_scan)
                can_tuan_scan = get_xun_leader(can_gio_scan, chi_gio_scan)

                data_new_scan, _, cung_phi_tinh_new_scan, _ = lap_que_wolong(can_gio_new_s, chi_gio_scan, dun_new_s, wl_ju_new_s, hour_star_new_s)
                dir_hex_scan = calculate_direction_hexagrams(data_new_scan, cung_phi_tinh_new_scan, dun_new_s)
                hour_stars_new_scan_map = {p: data_new_scan[p]['day_star'] for p in range(1, 10)}
                new_kigaku_scan = evaluate_new_hour_kigaku(day_star_new_s, hour_stars_new_scan_map)
                t_new_scan, d_new_scan = get_tiandi_stem_pairs(can_gio_new_s, chi_gio_scan, dun_new_s, wl_ju_new_s)[cung_phi_tinh_new_scan]
                t_new_col_scan = evaluate_stem_pair_color(t_new_scan, d_new_scan)

                center_hex_scan = calculate_center_hexagram(scan_data, user_menh_cung, p_circle_scan)

                # LỌC 吉时 (CÁT THỜI)
                if loc_cat_thoi in ("天时", "两者") and t_new_col_scan != "#CC0000":
                    continue
                if loc_cat_thoi in ("地利", "两者"):
                    if not center_hex_scan or center_hex_scan['init_eval'] not in ("〇", "△"):
                        continue
                
                time_str = f"{current_scan_dt.strftime('%d/%m/%Y')} {current_scan_dt.strftime('%H:%M')}"
                c_str = f"Ngày {can_ngay_scan}{chi_ngay_scan} {can_gio_scan}{chi_gio_scan}时 | {wl_dun_s}{wl_ju_s}局 | {dun_new_s}{wl_ju_new_s}局"

            stem_colors_scan, mon_colors_scan = analyze_wolong_board(scan_data, can_tuan_scan)
            cung_st_scan = analyze_formations(scan_data, can_tuan_scan, p_land_scan)
            cung_day_stars_scan = {p: scan_data[p]['day_star'] for p in range(1, 10)}
            breaker_chi_scan = chi_ngay_scan if loai_ban == "日家" else chi_gio_scan
            kigaku_data_scan = evaluate_kigaku_formations(user_birth_star, cung_day_stars_scan, breaker_chi_scan, loai_ban)

            # LẬP NHẬT BÀN NGẦM (KHI LỌC CÁT NHẬT)
            day_stem_colors_scan = {}
            day_mon_colors_scan = {}
            day_kigaku_scan = {}
            day_dir_hex_scan = {}
            if loai_ban == "时家" and loc_cat_nhat == "吉":
                day_wl_ju = day_star_s
                day_scan_data, _, _, _ = lap_que_wolong(can_ngay_scan, chi_ngay_scan, wl_dun_s, day_wl_ju, day_star_s)
                day_can_tuan_leader = get_xun_leader(can_ngay_scan, chi_ngay_scan)
                day_stem_colors_scan, day_mon_colors_scan = analyze_wolong_board(day_scan_data, day_can_tuan_leader)
                
                day_cung_day_stars = {p: day_scan_data[p]['day_star'] for p in range(1, 10)}
                day_kigaku_scan = evaluate_kigaku_formations(b_day_star, day_cung_day_stars, chi_ngay_scan, "日家")

                day_new_scan_data, _, day_cung_phi_tinh_new_filter, _ = lap_que_wolong(can_new_s, chi_new_s, dun_new_s, day_star_new_s, day_star_new_s)
                day_dir_hex_scan = calculate_direction_hexagrams(day_new_scan_data, day_cung_phi_tinh_new_filter, dun_new_s)

            target_palace = huong_list[loc_huong] 

            def check_match(p):
                d = scan_data[p]
                t_chk = '甲' if d['thien'] == can_tuan_scan else d['thien']
                d_chk = '甲' if d['dia'] == can_tuan_scan else d['dia']
                
                # 1. Lọc Cơ bản (Lịch Âm)
                if loc_thien_can and t_chk != loc_thien_can: return False
                if loc_dia_can and d_chk != loc_dia_can: return False
                if loc_mon and d['mon'] != loc_mon: return False
                    
                # 2. LỌC THIÊN THỜI (Lịch Âm)
                if loc_thien_thoi == "吉":
                    if stem_colors_scan.get(p, "#000000") == "#000000": return False
                    
                # 3. LỌC NHÂN HÒA (个人 = Lịch Âm / 通用 = Lịch Dương / 两者 = cả hai)
                if loc_nhan_hoa in ("个人", "两者"):
                    _, current_k_col = kigaku_data_scan[p]['stars']['d']
                    if current_k_col == "#000000": return False
                if loai_ban == "时家" and loc_nhan_hoa in ("通用", "两者"):
                    _, new_k_col = new_kigaku_scan[p]
                    if new_k_col != "#CC0000": return False

                # 4. LỌC ĐỊA LỢI (易经 = Lịch Dương / 八门 = Lịch Âm / 两者 = cả hai)
                if loc_dia_loi in ("易经", "两者"):
                    dh_p = dir_hex_scan.get(p) if dir_hex_scan else None
                    if not dh_p or dh_p['eval'] not in ("〇", "△"): return False
                if loc_dia_loi in ("八门", "两者"):
                    if mon_colors_scan.get(p, "#000000") == "#000000": return False

                # 5. LỌC CÁT NHẬT (Thiên Địa Can + Nhân Hòa + Bát Môn Lịch Âm + Quẻ Dịch Lịch Dương cát/bình)
                if loai_ban == "时家" and loc_cat_nhat == "吉":
                    if day_stem_colors_scan.get(p, "#000000") == "#000000": return False
                    if day_mon_colors_scan.get(p, "#000000") == "#000000": return False
                    _, day_k_col = day_kigaku_scan[p]['stars']['d']
                    if day_k_col == "#000000": return False
                    day_dh_p = day_dir_hex_scan.get(p)
                    if not day_dh_p or day_dh_p['eval'] not in ("〇", "△"): return False

                return True

            is_match = False
            
            if target_palace:
                if target_palace != 5: 
                    is_match = check_match(target_palace)
            else:
                for p in range(1, 10):
                    if p == 5: continue
                    is_match = check_match(p)
                    if is_match:
                        target_palace = p
                        break
                        
            if is_match:
                ten_cung = [k for k, v in huong_list.items() if v == target_palace][0]
                
                res_mon = scan_data[target_palace]['mon']
                res_mon_col = mon_colors_scan.get(target_palace, "#000000")
                res_than = scan_data[target_palace]['than']
                res_thien_disp = fmt_scan_stem(scan_data[target_palace]['thien'], can_tuan_scan)
                res_dia_disp = fmt_scan_stem(scan_data[target_palace]['dia'], can_tuan_scan)
                res_stem_col = stem_colors_scan.get(target_palace, "#000000")
                res_stems_html = f"<span style='color:{res_stem_col}; font-weight:bold;'>{res_thien_disp}</span>/<span style='color:{res_stem_col}; font-weight:bold;'>{res_dia_disp}</span>"

                d_star_val, d_star_col = kigaku_data_scan[target_palace]['stars']['d']
                d_decor = "underline" if kigaku_data_scan[target_palace].get('honmei') else "none"
                d_style = f"color:{d_star_col}; font-weight:bold; font-size:16px; text-decoration:{d_decor}; text-decoration-color:#000000; text-underline-offset:2px; text-decoration-thickness:2px;"
                if new_kigaku_scan:
                    n_star_val, n_star_col = new_kigaku_scan[target_palace]
                    n_style = f"color:{n_star_col}; font-weight:bold; font-size:16px;"
                    kigaku_result_html = f" | Cửu Tinh: <span style='{d_style}'>{d_star_val}</span> - <span style='{n_style}'>{n_star_val}</span>"
                else:
                    kigaku_result_html = f" | Cửu Tinh: <span style='{d_style}'>{d_star_val}</span>"

                dir_hex_html = ""
                if dir_hex_scan and target_palace in dir_hex_scan:
                    dh_res = dir_hex_scan[target_palace]
                    dir_hex_html = f" | <span style='color:{dh_res['color']}; font-weight:bold;'>{dh_res['num']} {dh_res['name']}</span>"

                td_res_html = f" | <span style='color:{t_new_col_scan}; font-weight:bold;'>{t_new_scan}/{d_new_scan}</span>"
                
                day_board_html = ""
                if loai_ban == "时家":
                    day_wl_ju = day_star_s
                    day_scan_data, _, _, day_p_land = lap_que_wolong(can_ngay_scan, chi_ngay_scan, wl_dun_s, day_wl_ju, day_star_s)
                    day_can_tuan = get_xun_leader(can_ngay_scan, chi_ngay_scan)
                    
                    day_stem_colors, day_mon_colors = analyze_wolong_board(day_scan_data, day_can_tuan)
                    day_cung_st = analyze_formations(day_scan_data, day_can_tuan, day_p_land)
                    
                    day_cung_day_stars = {p: day_scan_data[p]['day_star'] for p in range(1, 10)}
                    day_kigaku = evaluate_kigaku_formations(b_day_star, day_cung_day_stars, chi_ngay_scan, "日家")

                    day_new_out_data, _, day_cung_phi_tinh_new_out, _ = lap_que_wolong(can_new_s, chi_new_s, dun_new_s, day_star_new_s, day_star_new_s)
                    day_dir_hex_out = calculate_direction_hexagrams(day_new_out_data, day_cung_phi_tinh_new_out, dun_new_s)
                    day_stars_new_out_map = {p: day_new_out_data[p]['day_star'] for p in range(1, 10)}
                    nd_val, nd_col = evaluate_new_day_kigaku(day_stars_new_out_map)[target_palace]
                    
                    d_mon = day_scan_data[target_palace]['mon']
                    d_than = day_scan_data[target_palace]['than']
                    d_thien_disp = fmt_scan_stem(day_scan_data[target_palace]['thien'], day_can_tuan)
                    d_dia_disp = fmt_scan_stem(day_scan_data[target_palace]['dia'], day_can_tuan)
                    
                    d_mon_col = day_mon_colors.get(target_palace, "#000000")
                    d_stem_col = day_stem_colors.get(target_palace, "#000000")

                    d_star_val2, d_star_col2 = day_kigaku[target_palace]['stars']['d']
                    d_decor2 = "underline" if day_kigaku[target_palace].get('honmei') else "none"
                    d_style2 = f"color:{d_star_col2}; font-weight:bold; font-size:16px; text-decoration:{d_decor2}; text-decoration-color:#000000; text-underline-offset:2px; text-decoration-thickness:2px;"
                    kigaku_day_html = f" | Cửu Tinh: <span style='{d_style2}'>{d_star_val2}</span> - <span style='color:{nd_col}; font-weight:bold; font-size:16px;'>{nd_val}</span>"
                    
                    day_dir_hex_html = ""
                    if day_dir_hex_out and target_palace in day_dir_hex_out:
                        ddh = day_dir_hex_out[target_palace]
                        day_dir_hex_html = f" | <span style='color:{ddh['color']}; font-weight:bold;'>{ddh['num']} {ddh['name']}</span>"

                    day_cc_html = ""
                    if day_cung_st.get(target_palace):
                        day_cc_items = []
                        for f_name, f_color in day_cung_st[target_palace]:
                            clean_name = re.sub(r"<[^>]+>", "", f_name)
                            day_cc_items.append(f"<span style='color:{f_color}; font-weight:bold;'>{clean_name}</span>")
                        day_cc_html = " | " + ", ".join(day_cc_items)

                    dt_new, dd_new = get_tiandi_stem_pairs(can_new_s, chi_new_s, dun_new_s, day_star_new_s)[day_cung_phi_tinh_new_out]
                    dt_new_col = evaluate_stem_pair_color(dt_new, dd_new)
                    day_td_html = f" | <span style='color:{dt_new_col}; font-weight:bold;'>{dt_new}/{dd_new}</span>"

                    day_stems_html = f"<span style='color:{d_stem_col}; font-weight:bold;'>{d_thien_disp}</span>/<span style='color:{d_stem_col}; font-weight:bold;'>{d_dia_disp}</span>"
                    day_board_html = f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;↳ <b>[Nhật Bàn]</b> | {day_stems_html} | <span style='color:{d_mon_col}; font-weight:bold;'>{d_mon}</span> | <span style='color:#666666; font-weight:bold;'>{d_than}</span>{day_cc_html}{kigaku_day_html}{day_dir_hex_html}{day_td_html}"

                res_hex_html = ""
                if loai_ban == "时家" and center_hex_scan:
                    res_hex_html = f" | <span style='color:{center_hex_scan['init_color']}; font-weight:bold;'>{center_hex_scan['init_num']} {center_hex_scan['init_name']}</span>"

                cach_cuc_html = ""
                if cung_st_scan.get(target_palace):
                    cc_items = []
                    for f_name, f_color in cung_st_scan[target_palace]:
                        clean_name = re.sub(r"<[^>]+>", "", f_name)
                        cc_items.append(f"<span style='color:{f_color}; font-weight:bold;'>{clean_name}</span>")
                    cach_cuc_html = " | " + ", ".join(cc_items)

                results.append((time_str, c_str, ten_cung, kigaku_result_html, res_mon, res_mon_col, res_than, day_board_html, res_stems_html, dir_hex_html, td_res_html, res_hex_html, cach_cuc_html))

        if results:
            st.success(f"**TÌM THẤY {len(results)} KẾT QUẢ:**")
            for idx, (t_str, canchi_str, cung_str, kigaku_html, m_name, m_col, t_than, day_board_html, stems_html, dir_hex_html, td_html, hex_html, cc_html) in enumerate(results):
                h_text = f" | Hướng: {cung_str}" if cung_str else ""
                mon_html = f" | <span style='color:{m_col}; font-weight:bold;'>{m_name}</span>"
                than_html = f" | <span style='color:#666666; font-weight:bold;'>{t_than}</span>" if t_than else ""
                
                if loai_ban == "时家":
                    st.markdown(f"{idx+1}. {t_str}{h_text} | {stems_html}{mon_html}{than_html}{cc_html}{kigaku_html}{dir_hex_html}{td_html}{hex_html}", unsafe_allow_html=True)
                else:
                    st.markdown(f"{idx+1}. {t_str} | {canchi_str}{h_text} | {stems_html}{mon_html}{than_html}{cc_html}{kigaku_html}{dir_hex_html}{td_html}", unsafe_allow_html=True)
                if day_board_html:
                    st.markdown(day_board_html, unsafe_allow_html=True)
                st.markdown("<div style='height: 5px;'></div>", unsafe_allow_html=True)
        else:
            st.warning("Không tìm thấy ngày nào thỏa mãn TẤT CẢ các điều kiện trong 1 năm tới.")

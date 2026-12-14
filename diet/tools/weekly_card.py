#!/usr/bin/env python3
"""주간 DUSK 상태 카드(SVG)를 daily-log.csv에서 만든다.

사용법:
    python3 diet/tools/weekly_card.py            # 기록이 있는 마지막 주
    python3 diet/tools/weekly_card.py --week 3   # 3주차
    python3 diet/tools/weekly_card.py --demo-weight 80 --demo-workouts 40 --out /tmp/x.svg

결과: diet/progress/week-NN.svg
"""
import argparse
import csv
import datetime as dt
import math
from pathlib import Path

DIET = Path(__file__).resolve().parent.parent
LOG = DIET / "daily-log.csv"
OUT_DIR = DIET / "progress"

START_DATE = dt.date(2026, 12, 14)
START_KG, GOAL_KG = 87.0, 77.0
TOTAL_WEEKS = 17
GYM_PER_WEEK, TENNIS_PER_WEEK = 4, 1
TOTAL_WORKOUTS = (GYM_PER_WEEK + TENNIS_PER_WEEK) * TOTAL_WEEKS
PROTEIN_G = 170
KCAL_FLOOR = 1800
KCAL_BY_DAY = {"gym": 2200, "tennis": 2300, "rest": 1900}

NAVY, CHAR, CAPE, AMBER = "#1E2A4A", "#3A3D42", "#4A4D52", "#F2A33A"
SKIN, BG1, BG2, INK, MUTE = "#E9C2A0", "#141A2B", "#232A3A", "#F4F1EA", "#9AA3B5"
FONT = "'Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic','WenQuanYi Zen Hei',sans-serif"


# ---------- 기록 읽기 ----------

def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def day_kind(row):
    """workout 칸(상체A/하체B/헬스/테니스/휴식)이나 day_type 칸으로 요일 유형을 정한다."""
    w = (row.get("workout") or "") + " " + (row.get("day_type") or "")
    if "테니스" in w or "tennis" in w.lower():
        return "tennis"
    if any(k in w for k in ("상체", "하체", "헬스")) or "gym" in w.lower():
        return "gym"
    return "rest"


def load_rows():
    rows = []
    with LOG.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                r["_date"] = dt.date.fromisoformat(r["date"].strip())
            except (KeyError, ValueError):
                continue
            rows.append(r)
    return sorted(rows, key=lambda r: r["_date"])


def week_of(d):
    return (d - START_DATE).days // 7 + 1


def summarize(rows, week):
    wk = [r for r in rows if week_of(r["_date"]) == week]
    upto = [r for r in rows if week_of(r["_date"]) <= week]

    weights = [fnum(r["weight_kg"]) for r in wk if fnum(r["weight_kg"])]
    all_w = [fnum(r["weight_kg"]) for r in upto if fnum(r["weight_kg"])]
    weight = sum(weights) / len(weights) if weights else (all_w[-1] if all_w else START_KG)

    prev = [fnum(r["weight_kg"]) for r in rows if week_of(r["_date"]) == week - 1 and fnum(r["weight_kg"])]
    delta = weight - (sum(prev) / len(prev)) if prev else None

    kinds = [day_kind(r) for r in wk]
    gym = kinds.count("gym")
    tennis = kinds.count("tennis")
    workouts_total = sum(1 for r in upto if day_kind(r) != "rest")

    kcal_days = [r for r in wk if fnum(r["kcal"])]
    kcal_ok = sum(1 for r in kcal_days
                  if KCAL_FLOOR <= fnum(r["kcal"]) <= KCAL_BY_DAY[day_kind(r)] * 1.05)
    prot_days = [r for r in wk if fnum(r["protein_g"])]
    prot_ok = sum(1 for r in prot_days if fnum(r["protein_g"]) >= PROTEIN_G * 0.9)

    def avg(col):
        v = [fnum(r[col]) for r in wk if fnum(r[col])]
        return sum(v) / len(v) if v else None

    return {
        "week": week, "weight": weight, "delta": delta,
        "gym": gym, "tennis": tennis, "workouts_total": workouts_total,
        "kcal_ok": kcal_ok, "kcal_days": len(kcal_days),
        "prot_ok": prot_ok, "prot_days": len(prot_days),
        "fat_phys": avg("fatigue_physical"), "fat_attn": avg("fatigue_attention"),
        "fat_alarm": avg("fatigue_alarm"), "sleep": avg("sleep_h"),
        "logged_days": len(wk),
    }


# ---------- 캐릭터 ----------

def lerp(a, b, t):
    return a + (b - a) * t


def character(fat_loss, muscle):
    """fat_loss 0(87kg)→1(77kg): 배가 들어간다. muscle 0→1: 어깨·팔이 커진다."""
    cx = 300
    belly = lerp(1.0, 0.0, fat_loss)          # 배 볼록함
    sh = lerp(88, 112, muscle)                 # 어깨 반폭
    waist = lerp(80, 58, fat_loss)             # 허리 반폭
    arm = lerp(19, 27, muscle)                 # 팔 굵기
    bulge = 34 * belly                         # 배가 옆으로 나오는 정도
    chest_y, waist_y, hip_y = 330, 520, 590

    torso = (f"M{cx-sh},{chest_y} Q{cx-sh-6},{chest_y+60} {cx-waist-bulge*0.6},{chest_y+120} "
             f"Q{cx-waist-bulge},{waist_y-40} {cx-waist},{waist_y} L{cx-waist+4},{hip_y} "
             f"L{cx+waist-4},{hip_y} L{cx+waist},{waist_y} "
             f"Q{cx+waist+bulge},{waist_y-40} {cx+waist+bulge*0.6},{chest_y+120} "
             f"Q{cx+sh+6},{chest_y+60} {cx+sh},{chest_y} "
             f"Q{cx},{chest_y-30} {cx-sh},{chest_y} Z")
    # 배 볼록 하이라이트
    belly_shape = ""
    if belly > 0.05:
        belly_shape = (f'<ellipse cx="{cx}" cy="{waist_y-45}" rx="{waist+bulge*0.7}" ry="{60+18*belly}" '
                       f'fill="#26345A" opacity="{0.55*belly:.2f}"/>')
    # 근육 음영(가슴·복근)
    defs = ""
    if muscle > 0.3:
        o = min(1, (muscle - 0.3) / 0.7) * 0.5
        defs += (f'<path d="M{cx-sh+18},{chest_y+48} Q{cx-30},{chest_y+78} {cx-4},{chest_y+52}" '
                 f'stroke="#101833" stroke-width="4" fill="none" opacity="{o:.2f}"/>'
                 f'<path d="M{cx+sh-18},{chest_y+48} Q{cx+30},{chest_y+78} {cx+4},{chest_y+52}" '
                 f'stroke="#101833" stroke-width="4" fill="none" opacity="{o:.2f}"/>')
    if fat_loss > 0.6:
        o = (fat_loss - 0.6) / 0.4 * 0.45
        for i in range(3):
            y = chest_y + 110 + i * 32
            defs += (f'<line x1="{cx-16}" y1="{y}" x2="{cx+16}" y2="{y}" stroke="#101833" '
                     f'stroke-width="3" opacity="{o:.2f}"/>')
    defs += f'<line x1="{cx}" y1="{chest_y+100}" x2="{cx}" y2="{waist_y-10}" stroke="#101833" stroke-width="3" opacity="{0.35*fat_loss:.2f}"/>'

    def arm_path(side):
        s = -1 if side == "l" else 1
        x0 = cx + s * (sh - 6)
        # 위팔은 옆으로, 아래팔은 위로 (덤벨 컬)
        ex, ey = x0 + s * 38, chest_y + 120
        hx, hy = ex + s * 10, chest_y + 20
        return (f'<path d="M{x0},{chest_y+8} L{ex},{ey} L{hx},{hy}" stroke="{NAVY}" '
                f'stroke-width="{arm*2}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
                f'<path d="M{x0},{chest_y+8} L{ex},{ey}" stroke="#2A3A66" stroke-width="{arm*0.9}" '
                f'stroke-linecap="round" opacity="{0.25+0.5*muscle:.2f}"/>'
                f'<circle cx="{hx}" cy="{hy}" r="{arm*0.95}" fill="{NAVY}"/>'
                f'<rect x="{hx-arm*0.95}" y="{hy+arm*0.6}" width="{arm*1.9}" height="6" fill="{AMBER}"/>'
                # 덤벨
                f'<rect x="{hx-34}" y="{hy-6}" width="68" height="12" rx="3" fill="#8A8F98"/>'
                f'<rect x="{hx-46}" y="{hy-22}" width="18" height="44" rx="5" fill="#22252B"/>'
                f'<rect x="{hx+28}" y="{hy-22}" width="18" height="44" rx="5" fill="#22252B"/>')

    head_y = chest_y - 70
    jaw = lerp(46, 40, fat_loss)
    return f'''
  <g>
    <!-- 망토 -->
    <path d="M{cx-sh+10},{chest_y} L{cx-sh-26},{waist_y+10} L{cx+sh+26},{waist_y+10} L{cx+sh-10},{chest_y} Z" fill="{CAPE}"/>
    <!-- 다리 -->
    <path d="M{cx-waist+8},{hip_y-6} L{cx-34},{hip_y+190}" stroke="{NAVY}" stroke-width="{lerp(56,46,fat_loss)}" stroke-linecap="round"/>
    <path d="M{cx+waist-8},{hip_y-6} L{cx+34},{hip_y+190}" stroke="{NAVY}" stroke-width="{lerp(56,46,fat_loss)}" stroke-linecap="round"/>
    <rect x="{cx-70}" y="{hip_y+178}" width="64" height="34" rx="12" fill="{NAVY}"/>
    <rect x="{cx+6}" y="{hip_y+178}" width="64" height="34" rx="12" fill="{NAVY}"/>
    <rect x="{cx-66}" y="{hip_y+172}" width="56" height="6" fill="{AMBER}"/>
    <rect x="{cx+10}" y="{hip_y+172}" width="56" height="6" fill="{AMBER}"/>
    <!-- 몸통 -->
    <path d="{torso}" fill="{NAVY}"/>
    {belly_shape}
    {defs}
    <!-- 벨트 -->
    <rect x="{cx-waist-2}" y="{waist_y-6}" width="{2*waist+4}" height="22" rx="4" fill="{CHAR}"/>
    <circle cx="{cx}" cy="{waist_y+5}" r="12" fill="{AMBER}"/>
    <!-- 엠블럼: 초승달 + 덤벨 -->
    <g transform="translate({cx},{chest_y+62})">
      <circle r="30" fill="{AMBER}"/><circle cx="12" cy="-6" r="26" fill="{NAVY}"/>
      <rect x="-12" y="-3" width="26" height="6" fill="{AMBER}"/>
      <rect x="-16" y="-9" width="6" height="18" rx="2" fill="{AMBER}"/>
      <rect x="12" y="-9" width="6" height="18" rx="2" fill="{AMBER}"/>
    </g>
    {arm_path("l")}
    {arm_path("r")}
    <!-- 망토 고리 -->
    <circle cx="{cx-sh+26}" cy="{chest_y+4}" r="8" fill="{AMBER}"/>
    <circle cx="{cx+sh-26}" cy="{chest_y+4}" r="8" fill="{AMBER}"/>
    <!-- 머리 -->
    <rect x="{cx-22}" y="{head_y+50}" width="44" height="34" fill="{SKIN}"/>
    <ellipse cx="{cx}" cy="{head_y+22}" rx="{jaw}" ry="58" fill="{SKIN}"/>
    <path d="M{cx-jaw-2},{head_y+20} Q{cx-jaw},{head_y-48} {cx},{head_y-50} Q{cx+jaw},{head_y-48} {cx+jaw+2},{head_y+20} L{cx+jaw-4},{head_y+18} Q{cx},{head_y+30} {cx-jaw+4},{head_y+18} Z" fill="{CHAR}"/>
    <path d="M{cx-34},{head_y-34} L{cx-28},{head_y-74} L{cx-14},{head_y-44} Z" fill="{CHAR}"/>
    <path d="M{cx+34},{head_y-34} L{cx+28},{head_y-74} L{cx+14},{head_y-44} Z" fill="{CHAR}"/>
    <path d="M{cx-jaw+4},{head_y+18} Q{cx},{head_y+30} {cx+jaw-4},{head_y+18}" stroke="{AMBER}" stroke-width="4" fill="none"/>
    <ellipse cx="{cx-17}" cy="{head_y-4}" rx="12" ry="7" fill="#FFFFFF"/>
    <ellipse cx="{cx+17}" cy="{head_y-4}" rx="12" ry="7" fill="#FFFFFF"/>
    <path d="M{cx-18},{head_y+44} Q{cx},{head_y+58} {cx+18},{head_y+44}" stroke="#5A2E1E" stroke-width="4" fill="none" stroke-linecap="round"/>
  </g>'''


# ---------- 카드 ----------

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bar(x, y, w, label, value, total, color=AMBER, text=None):
    frac = 0 if not total else max(0, min(1, value / total))
    t = text if text is not None else f"{value}/{total}"
    return (f'<text x="{x}" y="{y}" font-size="26" fill="{INK}">{esc(label)}</text>'
            f'<text x="{x+w}" y="{y}" font-size="26" fill="{INK}" text-anchor="end" font-weight="700">{esc(t)}</text>'
            f'<rect x="{x}" y="{y+12}" width="{w}" height="14" rx="7" fill="#2E3648"/>'
            f'<rect x="{x}" y="{y+12}" width="{w*frac:.1f}" height="14" rx="7" fill="{color}"/>')


def fatigue_row(x, y, w, label, v):
    if v is None:
        return bar(x, y, w, label, 0, 5, MUTE, "기록 없음")
    color = "#5BC27A" if v <= 3 else ("#F2A33A" if v < 5 else "#E5534B")
    return bar(x, y, w, label, v, 5, color, f"{v:.1f} / 5")


def status_text(s):
    f = [v for v in (s["fat_phys"], s["fat_attn"], s["fat_alarm"]) if v is not None]
    if not f:
        return "피로 기록 없음", MUTE
    if max(f) >= 5:
        return "경고 · 휴식 우선", "#E5534B"
    if max(f) >= 4 or sum(f) >= 10:
        return "주의 · 강도 한 단계 낮춤", AMBER
    return "정상 · 계획대로", "#5BC27A"


def caption(s):
    if s["logged_days"] <= 1 and s["week"] == 1:
        return "Day 1. The training begins."
    lost = START_KG - s["weight"]
    if s["weight"] <= GOAL_KG:
        return "Goal reached. DUSK is ready."
    if lost >= 7:
        return "The finish line is in sight."
    if lost >= 4:
        return "The suit is getting loose."
    if s["gym"] >= GYM_PER_WEEK:
        return "Every session counts."
    return "Keep showing up."


def render(s):
    fat_loss = max(0.0, min(1.0, (START_KG - s["weight"]) / (START_KG - GOAL_KG)))
    muscle = max(0.0, min(1.0, s["workouts_total"] / TOTAL_WORKOUTS))
    st, st_color = status_text(s)
    delta = "" if s["delta"] is None else f"  ({s['delta']:+.1f} kg)"
    lost = START_KG - s["weight"]
    px, pw = 600, 420

    kcal_t = f"{s['kcal_ok']}/{s['kcal_days']}일" if s["kcal_days"] else "기록 없음"
    prot_t = f"{s['prot_ok']}/{s['prot_days']}일" if s["prot_days"] else "기록 없음"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG2}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
  </defs>
  <rect width="1080" height="1080" fill="url(#bg)"/>
  <rect x="60" y="300" width="22" height="560" fill="#2B3142"/><rect x="200" y="300" width="22" height="560" fill="#2B3142"/>
  <rect x="50" y="300" width="182" height="16" fill="#2B3142"/>
  <rect x="0" y="880" width="1080" height="200" fill="#10141F"/>
  <!-- 상단 배너 -->
  <rect width="1080" height="110" fill="{NAVY}"/>
  <text x="540" y="72" font-size="46" font-weight="800" text-anchor="middle" fill="{INK}">WEEK {s['week']}  ·  {s['weight']:.1f} kg  <tspan fill="{AMBER}">→ goal {GOAL_KG:.0f} kg</tspan></text>
  {character(fat_loss, muscle)}
  <!-- 오른쪽 패널 -->
  <rect x="{px-30}" y="150" width="{pw+60}" height="700" rx="24" fill="#0E1322" opacity="0.82"/>
  <text x="{px}" y="205" font-size="30" font-weight="800" fill="{AMBER}">이번 주 미션</text>
  {bar(px, 255, pw, "헬스", s["gym"], GYM_PER_WEEK)}
  {bar(px, 325, pw, "테니스", s["tennis"], TENNIS_PER_WEEK)}
  {bar(px, 395, pw, "칼로리 목표 지킨 날", s["kcal_ok"], max(s["kcal_days"], 1), text=kcal_t)}
  {bar(px, 465, pw, "단백질 153g 이상", s["prot_ok"], max(s["prot_days"], 1), text=prot_t)}
  <text x="{px}" y="550" font-size="30" font-weight="800" fill="{AMBER}">피로도 (주 평균)</text>
  {fatigue_row(px, 600, pw, "육체적", s["fat_phys"])}
  {fatigue_row(px, 670, pw, "주의력", s["fat_attn"])}
  {fatigue_row(px, 740, pw, "경보", s["fat_alarm"])}
  <text x="{px}" y="820" font-size="26" font-weight="700" fill="{st_color}">● {esc(st)}</text>
  <!-- 하단 진행 바 -->
  <text x="60" y="935" font-size="28" fill="{INK}">감량 {lost:.1f} / {START_KG-GOAL_KG:.0f} kg{esc(delta)}</text>
  <text x="1020" y="935" font-size="28" fill="{INK}" text-anchor="end">{s['week']} / {TOTAL_WEEKS} 주차 · 운동 누적 {s['workouts_total']}회</text>
  <rect x="60" y="955" width="960" height="22" rx="11" fill="#2E3648"/>
  <rect x="60" y="955" width="{960*fat_loss:.1f}" height="22" rx="11" fill="{AMBER}"/>
  <text x="540" y="1040" font-size="30" font-style="italic" text-anchor="middle" fill="{MUTE}">{esc(caption(s))}</text>
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int)
    ap.add_argument("--out")
    ap.add_argument("--demo-weight", type=float, help="미리보기용: 체중을 이 값으로 가정")
    ap.add_argument("--demo-workouts", type=int, help="미리보기용: 누적 운동 횟수 가정")
    a = ap.parse_args()

    rows = load_rows()
    week = a.week or (week_of(rows[-1]["_date"]) if rows else 1)
    s = summarize(rows, week)
    if a.demo_weight is not None:
        s.update(weight=a.demo_weight, delta=None, logged_days=7)
    if a.demo_workouts is not None:
        s["workouts_total"] = a.demo_workouts

    out = Path(a.out) if a.out else OUT_DIR / f"week-{week:02d}.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(s), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()

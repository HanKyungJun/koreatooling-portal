# -*- coding: utf-8 -*-
"""CADCraft 공구 도면 기본 틀(A4 가로) 교체 시안 3종 — 빈 양식 + v6 공구로 채운 미리보기. 2026-11-30 B(하단 띠형)를 기본 틀 v2 로 지정(decisions 2026-11-30 (2)) — 양식 DXF 는 make_drawing_tpl_v2.py 로 만든다.
사용: python frames.py <v6.dxf> <출력 폴더>
시안 A 상단 헤더형(참고 시안) · B 하단 띠형 · C 우측 세로 띠형. 용지 · 여백은 ISO 5457(왼쪽 20 · 나머지 10 mm) 유지.
"""
import math, os, sys, copy
import ezdxf
from ezdxf import bbox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tool_gen as T

W, H = 297.0, 210.0
FR = (20.0, 10.0, 287.0, 200.0)
K = math.tan(math.radians(22.5))          # 90° 둥근 모서리 bulge

# ── 기본 그리기 ──
class P:
    def __init__(self, m):
        self.m = m
    def line(self, a, b, layer="TB_LINE"):
        self.m.add_line(a, b, dxfattribs={"layer": layer})
    def rect(self, x0, y0, x1, y1, layer="TB_LINE", r=0.0):
        if r <= 0:
            self.m.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": layer})
            return
        pts = [(x0 + r, y0, 0), (x1 - r, y0, K), (x1, y0 + r, 0), (x1, y1 - r, K),
               (x1 - r, y1, 0), (x0 + r, y1, K), (x0, y1 - r, 0), (x0, y0 + r, K)]
        self.m.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in pts], format="xyseb", close=True, dxfattribs={"layer": layer})
    def text(self, s, x, y, h=2.5, layer="TB_VALUE", style="KOR", maxw=None, align=None):
        if maxw:
            h = min(h, maxw / max((1.3 if style == "KOR_B" else 1.15) * T.text_w(s, 1.0), 0.1))   # CADCraft 글꼴이 추정보다 넓음(2026-11-30 실측)
        t = self.m.add_text(s, height=h, dxfattribs={"layer": layer, "style": style})
        if align == "C":
            t.set_placement((x, y), align=ezdxf.enums.TextEntityAlignment.BOTTOM_CENTER)
        else:
            t.dxf.insert = (x, y)
        return t
    def cell(self, x0, y0, x1, y1, label, value="", vh=3.0, style="KOR"):
        """칸: 위 왼쪽 작은 회색 이름 + 아래 값 (참고 시안 방식)."""
        self.text(label, x0 + 1.2, y1 - 3.0, 1.8, "TB_LABEL", maxw=x1 - x0 - 2.4)
        if value:
            self.text(value, x0 + 1.5, y0 + 1.5, vh, "TB_VALUE", style, maxw=x1 - x0 - 3.0)

def wrap(s, h, width):
    out, cur = [], ""
    for word in s.split(" "):
        cand = (cur + " " + word).strip()
        if 1.12 * T.text_w(cand, h) <= width or not cur:
            cur = cand
        else:
            out.append(cur)
            cur = "   " + word
    if cur:
        out.append(cur)
    return out

def centering_marks(p):
    """ISO 5457 중심 표시 — 용지 끝에서 틀까지 (틀 안으로는 안 넣음: 표 · 띠와 겹침 방지)."""
    cx, cy = (FR[0] + FR[2]) / 2, (FR[1] + FR[3]) / 2
    p.line((cx, 0), (cx, FR[1]), "TB_FRAME"); p.line((cx, H), (cx, FR[3]), "TB_FRAME")
    p.line((0, cy), (FR[0], cy), "TB_FRAME"); p.line((W, cy), (FR[2], cy), "TB_FRAME")

def proj_symbol(p, x, y, s=1.0):
    """3각법 기호 (ISO 128 / ISO 5456-2) — 원뿔대 정면 + 동심원, 원뿔대가 왼쪽, 좁은 끝이 동심원 쪽(2026-12-28 정정, 이전은 1각법 모양)."""
    p.m.add_lwpolyline([(x, y - 2.2 * s), (x + 5 * s, y - 1.2 * s), (x + 5 * s, y + 1.2 * s), (x, y + 2.2 * s)], close=True, dxfattribs={"layer": "TB_LINE"})
    p.m.add_circle((x + 9.5 * s, y), 2.2 * s, dxfattribs={"layer": "TB_LINE"})
    p.m.add_circle((x + 9.5 * s, y), 1.2 * s, dxfattribs={"layer": "TB_LINE"})
    p.line((x - 1 * s, y), (x + 12.5 * s, y), "CENTER")

# ── 공구 값 (v6 도면에서 읽음) ──
def read_values(doc):
    m = doc.modelspace()
    lab = {round(e.dxf.insert.y, 1): e.dxf.text for e in m if e.dxftype() == "TEXT" and e.dxf.layer == "TB_LABEL" and abs(e.dxf.insert.x - 208.5) < 0.1}
    spec = {}
    for e in m:
        if e.dxftype() == "TEXT" and e.dxf.layer == "TB_VALUE" and abs(e.dxf.insert.x - 239.0) < 0.1:
            y = min(lab, key=lambda k: abs(k - e.dxf.insert.y))
            spec[lab[y]] = e.dxf.text
    tb = {}
    for e in m:
        if e.dxftype() == "TEXT" and e.dxf.layer == "TB_VALUE" and e.dxf.insert.y < 52:
            tb[e.dxf.text] = (e.dxf.insert.x, e.dxf.insert.y)
    title = next(t for t, (x, y) in tb.items() if y > 42 and x > 170)
    number = next(t for t, (x, y) in tb.items() if 34 < y < 39 and x < 250)
    rev = next(t for t, (x, y) in tb.items() if 34 < y < 39 and x > 250)
    scale = next(t for t, (x, y) in tb.items() if 26 < y < 31 and x < 190)
    date = next(t for t, (x, y) in tb.items() if y < 16 and x < 220)
    fname = next(t for t, (x, y) in tb.items() if y < 16 and x > 220)
    notes = [e.dxf.text for e in sorted((e for e in m if e.dxftype() == "TEXT" and e.dxf.layer == "NOTE" and e.dxf.insert.y < 50), key=lambda e: -e.dxf.insert.y)]
    return dict(spec=spec, title=title, number=number, rev=rev, scale=scale, date=date, fname=fname, notes=notes)

# ── 뷰 묶음: 틀 지우고 (끝면도+정면도) 줄 · 상세도로 나눔 ──
def strip_and_group(doc):
    m = doc.modelspace()
    for e in list(m):
        if e.dxftype() == "DIMENSION":
            e.explode()
    row, det = [], []
    for e in list(m):
        ly = e.dxf.layer
        if ly.startswith("TB_") or (ly == "NOTE" and e.dxf.insert.y < 50) or (ly == "CENTER" and bbox.extents([e]).extmax.y < 60):
            m.delete_entity(e)
            continue
        b = bbox.extents([e])
        if not b.has_data:
            continue
        (row if b.center.y > 135 else det).append(e)
    return row, det

def place(ents, x, y_top):
    b = bbox.extents(ents)
    dx, dy = x - b.extmin.x, y_top - b.extmax.y
    for e in ents:
        e.translate(dx, dy, 0)
    b = bbox.extents(ents)
    return (b.extmin.x, b.extmin.y, b.extmax.x, b.extmax.y)

def short(v):
    """사양표 값에서 ISO 13399 괄호 떼기."""
    return v.split("  (")[0] if v else v

# ── 공통 블록 ──
def notes_block(p, notes, x0, y_top, width, h=2.2, gap=1.35, head=True):
    y = y_top
    if head:
        p.text("주기", x0, y - 3.2, 2.8, "NOTE", "KOR_B")
        p.text("(따로 적지 않으면)", x0 + 8.5, y - 3.2, 2.0, "TB_LABEL")
        y -= 3.2 + 2.6
    for s in notes:
        s = s.replace("[주기] ", "0. ") if s.startswith("[주기]") else s
        for ln in wrap(s, h, width):
            y -= h + gap
            p.text(ln, x0, y, h, "NOTE")
    return y

def rev_table(p, x0, y0, x1, y1, rows=2):
    hh = (y1 - y0) / (rows + 1)
    p.rect(x0, y0, x1, y1, "TB_LINE")
    w_ = x1 - x0
    cols = [x0, x0 + 0.13 * w_, x0 + 0.38 * w_, x1 - 0.17 * w_, x1]
    for c in cols[1:-1]:
        p.line((c, y0), (c, y1), "TB_THIN")
    for i in range(1, rows + 1):
        p.line((x0, y0 + hh * i), (x1, y0 + hh * i), "TB_THIN")
    for c0, c1, t in zip(cols, cols[1:], ["판", "날짜", "개정 내용", "작성"]):
        p.text(t, (c0 + c1) / 2, y1 - hh + (hh - 1.8) / 2, 1.8, "TB_LABEL", align="C")

def sign_row(p, x0, y0, x1, y1, labels=("작성", "검토", "승인"), outline=True):
    w = (x1 - x0) / len(labels)
    if outline:
        p.rect(x0, y0, x1, y1, "TB_LINE")
    else:                                   # 둥근 틀 모서리와 겹치지 않게 윗선만
        p.line((x0, y1), (x1, y1), "TB_LINE")
    for i, t in enumerate(labels):
        if i:
            p.line((x0 + w * i, y0), (x0 + w * i, y1), "TB_THIN")
        p.cell(x0 + w * i, y0, x0 + w * (i + 1), y1, t)

def key_strip(p, x0, y0, x1, y1, items, vh=3.5):
    w = (x1 - x0) / len(items)
    for i, (lab, val) in enumerate(items):
        if i:
            p.line((x0 + w * i, y0 + 1.5), (x0 + w * i, y1 - 1.5), "TB_THIN")
        p.cell(x0 + w * i, y0, x0 + w * (i + 1), y1, lab, val, vh)

def strip_items(v, with_mat=False):
    s = v["spec"]
    neck = short(s.get("목경 × 목길이", "—"))
    it = [("D · 날경 (DC)", short(s.get("D (날경)", ""))), ("d · 생크경 (DMM)", short(s.get("d (생크경)", ""))),
          ("L · 전장 (OAL)", short(s.get("L (전장)", ""))), ("Lc · 날장 (APMX)", short(s.get("날장", ""))),
          ("dn × L2 · 넥 (DN×LU)", neck), ("R · 코너/볼 R (RE)", short(s.get("볼 R / 코너 R", ""))),
          ("Z · 날 수 (NOF)", short(s.get("날 수", ""))), ("β · 나선각 (FHA)", short(s.get("나선각", "")))]
    if with_mat:
        it += [("소재 (등급)", ""), ("코팅", "")]
    return it

def spec_table(p, x0, y_top, x1, v, rh=5.0, head="공구 사양"):
    s = v["spec"]
    rows = [(k, short(s.get(k, ""))) for k in ["공구 종류", "날 수", "D (날경)", "d (생크경)", "L (전장)", "날장",
                                               "목경 × 목길이", "볼 R / 코너 R", "나선각"]] + [("소재 (등급)", ""), ("코팅", ""), ("비고", s.get("비고", ""))]
    y = y_top
    p.text(head, x0 + 1.2, y - 4.0, 2.8, "TB_VALUE", "KOR_B")
    y -= 5.5
    p.line((x0, y), (x1, y), "TB_LINE")
    xm = x0 + (x1 - x0) * 0.42
    for k, val in rows:
        p.text(k, x0 + 1.2, y - rh + 1.4, 2.0, "TB_LABEL", maxw=xm - x0 - 2)
        if val:
            p.text(val, xm + 1.2, y - rh + 1.4, 2.3, "TB_VALUE", maxw=x1 - xm - 2.4)
        y -= rh
        p.line((x0, y), (x1, y), "TB_THIN")
    p.line((xm, y_top - 5.5), (xm, y), "TB_THIN")
    return y

# ── 시안 A: 상단 헤더형 (참고 시안 2026-11-25 방식) ──
def frame_A(p, v, fill):
    p.rect(*FR, "TB_FRAME", r=4.0)
    centering_marks(p)
    yH, yS = 176.0, 163.0                     # 헤더 아래 · 값 띠 아래
    p.line((FR[0], yH), (FR[2], yH), "TB_LINE")
    p.line((FR[0], yS), (FR[2], yS), "TB_LINE")
    # 제목 칸
    xT = 150.0
    p.line((xT, yH), (xT, FR[3]), "TB_LINE")
    p.text("공구 제작 도면  ·  (주)코리아툴링", FR[0] + 3, FR[3] - 4.2, 2.0, "TB_LABEL")
    p.text(v["title"] if fill else "(도면명)", FR[0] + 3, FR[3] - 13.5, 5.0, "TB_VALUE", "KOR_B", maxw=xT - FR[0] - 6)
    p.text((v["fname"] if fill else "(파일명)"), FR[0] + 3, yH + 2.5, 2.0, "TB_LABEL", maxw=xT - FR[0] - 6)
    # 오른쪽 4 × 2 칸
    cols = [xT, 197.0, 222.0, 252.0, FR[2]]
    ym = (yH + FR[3]) / 2
    p.line((xT, ym), (FR[2], ym), "TB_THIN")
    for c in cols[1:-1]:
        p.line((c, yH), (c, FR[3]), "TB_THIN")
    r1 = [("도면 번호", v["number"] if fill else "(도면번호)"), ("판", v["rev"] if fill else "v1"),
          ("작성일", v["date"] if fill else "YYYY-MM-DD"), ("시트", "1 / 1")]
    r2 = [("척도", v["scale"] if fill else "1:1"), ("단위 · 용지", "mm · A4"), ("투상법", ""), ("일반 공차", "ISO 2768-m")]
    for (c0, c1), (lab, val) in zip(zip(cols, cols[1:]), r1):
        p.cell(c0, ym, c1, FR[3], lab, val, 3.0)
    for (c0, c1), (lab, val) in zip(zip(cols, cols[1:]), r2):
        p.cell(c0, yH, c1, ym, lab, val, 3.0)
    proj_symbol(p, cols[2] + 2.0, yH + 4.0, 0.75); p.text("3각법", cols[2] + 13.0, yH + 2.6, 2.5)
    # 값 띠
    key_strip(p, FR[0], yS, FR[2], yH, strip_items(v) if fill else [(a, "") for a, _ in strip_items(v)])
    # 오른쪽 기둥: 주기 · 재료 · 개정 · 결재
    xC = 214.0
    p.line((xC, FR[1]), (xC, yS), "TB_LINE")
    yN = notes_block(p, v["notes"] if fill else ["(주기)"], xC + 2.5, yS - 1.0, FR[2] - xC - 4.5, h=1.9, gap=1.25)
    y0 = FR[1]
    sign_row(p, xC, y0, FR[2], y0 + 10.0, outline=False)
    rev_table(p, xC, y0 + 10.0, FR[2], y0 + 26.0, rows=2)
    # 재료 (도면 작성 때 기입)
    p.rect(xC, y0 + 26.0, FR[2], y0 + 38.0, "TB_LINE")
    p.line(((xC + FR[2]) / 2, y0 + 26.0), ((xC + FR[2]) / 2, y0 + 38.0), "TB_THIN")
    p.cell(xC, y0 + 26.0, (xC + FR[2]) / 2, y0 + 38.0, "소재 (등급)")
    p.cell((xC + FR[2]) / 2, y0 + 26.0, FR[2], y0 + 38.0, "코팅")
    return dict(area=(FR[0], FR[1], xC, yS), notes_end=yN, limit=y0 + 38.0)

# ── 시안 B: 하단 띠형 (긴 공구용 — 그림 칸 전체 폭) ──
def frame_B(p, v, fill):
    p.rect(*FR, "TB_FRAME")
    centering_marks(p)
    yB, yS = 46.0, 58.0
    p.line((FR[0], yS), (FR[2], yS), "TB_LINE")
    p.line((FR[0], yB), (FR[2], yB), "TB_LINE")
    key_strip(p, FR[0], yB, FR[2], yS, strip_items(v, True) if fill else [(a, "") for a, _ in strip_items(v, True)], 3.0)
    xN, xR, xT = 124.0, 175.0, FR[2] - 112.0
    # 주기
    notes_block(p, v["notes"] if fill else ["(주기)"], FR[0] + 2.5, yB - 0.3, xN - FR[0] - 4, h=1.8, gap=0.9)
    p.line((xN, FR[1]), (xN, yB), "TB_LINE")
    # 개정 · 결재
    rev_table(p, xN, FR[1] + 12.0, xT, yB, rows=3)
    sign_row(p, xN, FR[1], xT, FR[1] + 12.0)
    # 표제란 112 × 36 (ISO 7200 폭 180 이하)
    p.rect(xT, FR[1], FR[2], yB, "TB_LINE")
    ys = [FR[1], FR[1] + 9, FR[1] + 18, FR[1] + 27, yB]
    for y in ys[1:-1]:
        p.line((xT, y), (FR[2], y), "TB_THIN")
    p.cell(xT, ys[3], FR[2] - 30, yB, "도면명", v["title"] if fill else "(도면명)", 3.5, "KOR_B")
    p.line((FR[2] - 30, ys[3]), (FR[2] - 30, yB), "TB_THIN")
    p.text("(주)코리아툴링", FR[2] - 15, ys[3] + 3.2, 2.6, "TB_VALUE", "KOR_B", align="C", maxw=28)
    c2 = [xT, xT + 62, xT + 84, FR[2]]
    for c in c2[1:-1]:
        p.line((c, ys[2]), (c, ys[3]), "TB_THIN")
    for (a, b), (lab, val) in zip(zip(c2, c2[1:]), [("도면 번호", v["number"] if fill else "(도면번호)"), ("판", v["rev"] if fill else "v1"), ("시트", "1 / 1")]):
        p.cell(a, ys[2], b, ys[3], lab, val, 2.8)
    c3 = [xT, xT + 22, xT + 44, xT + 80, FR[2]]
    for c in c3[1:-1]:
        p.line((c, ys[1]), (c, ys[2]), "TB_THIN")
    for (a, b), (lab, val) in zip(zip(c3, c3[1:]), [("척도", v["scale"] if fill else "1:1"), ("단위 · 용지", "mm · A4"), ("투상법", ""), ("일반 공차", "ISO 2768-m")]):
        p.cell(a, ys[1], b, ys[2], lab, val, 2.8)
    proj_symbol(p, c3[2] + 2, ys[1] + 3.2, 0.6); p.text("3각법", c3[2] + 11, ys[1] + 1.8, 2.3)
    c4 = [xT, xT + 40, FR[2]]
    p.line((c4[1], ys[0]), (c4[1], ys[1]), "TB_THIN")
    p.cell(c4[0], ys[0], c4[1], ys[1], "작성일", v["date"] if fill else "YYYY-MM-DD", 2.8)
    p.cell(c4[1], ys[0], c4[2], ys[1], "파일", v["fname"] if fill else "(파일명)", 2.5)
    return dict(area=(FR[0], yS, FR[2], FR[3]))

# ── 시안 C: 우측 세로 띠형 (모든 표를 오른쪽 한 기둥에) ──
def frame_C(p, v, fill):
    p.rect(*FR, "TB_FRAME")
    centering_marks(p)
    xC = 222.0
    p.line((xC, FR[1]), (xC, FR[3]), "TB_LINE")
    x1 = FR[2]
    y = FR[3]
    # 회사 · 도면명
    p.text("(주)코리아툴링", xC + 2.5, y - 6.5, 3.5, "TB_VALUE", "KOR_B")
    p.text("공구 제작 도면", x1 - 3.0 - 1.35 * T.text_w("공구 제작 도면", 1.8), y - 6.0, 1.8, "TB_LABEL")
    y -= 9.5; p.line((xC, y), (x1, y), "TB_LINE")
    p.cell(xC, y - 13, x1, y, "도면명", "", 3.5)
    tl = wrap(v["title"] if fill else "(도면명)", 3.3, x1 - xC - 4)
    for i, ln in enumerate(tl[:2]):
        p.text(ln.strip(), xC + 1.5, y - 7.0 - i * 4.6, 3.3, "TB_VALUE", "KOR_B", maxw=x1 - xC - 3)
    y -= 13; p.line((xC, y), (x1, y), "TB_LINE")
    grid = [[("도면 번호", v["number"] if fill else "(도면번호)", 0.72), ("판", v["rev"] if fill else "v1", 0.28)],
            [("척도", v["scale"] if fill else "1:1", 0.33), ("단위 · 용지", "mm · A4", 0.34), ("시트", "1 / 1", 0.33)],
            [("투상법", "", 0.5), ("일반 공차", "ISO 2768-m", 0.5)],
            [("작성일", v["date"] if fill else "YYYY-MM-DD", 1.0)],
            [("파일", v["fname"] if fill else "(파일명)", 1.0)]]
    for row in grid:
        x = xC
        for lab, val, fr in row:
            xe = x + (x1 - xC) * fr
            if x > xC:
                p.line((x, y - 8.5), (x, y), "TB_THIN")
            p.cell(x, y - 8.5, xe, y, lab, val, 2.7)
            if lab == "투상법":
                proj_symbol(p, x + 2.5, y - 5.6, 0.6); p.text("3각법", x + 11.5, y - 7.0, 2.2)
            x = xe
        y -= 8.5; p.line((xC, y), (x1, y), "TB_THIN")
    p.line((xC, y), (x1, y), "TB_LINE")
    y = spec_table(p, xC, y, x1, v if fill else dict(spec={}), rh=5.0)
    p.line((xC, y), (x1, y), "TB_LINE")
    sign_row(p, xC, FR[1], x1, FR[1] + 10)
    rev_table(p, xC, FR[1] + 10, x1, FR[1] + 30, rows=3)
    # 주기는 그림 칸 왼쪽 아래
    nb = (FR[0], FR[1], 122.0, 46.0)
    p.line((nb[0], nb[3]), (nb[2], nb[3]), "TB_THIN"); p.line((nb[2], nb[1]), (nb[2], nb[3]), "TB_THIN")
    notes_block(p, v["notes"] if fill else ["(주기)"], nb[0] + 2.0, nb[3] - 0.3, nb[2] - nb[0] - 3.5, h=1.8, gap=0.9)
    return dict(area=(FR[0], nb[3], xC, FR[3]), side_free=(y, FR[1] + 16))

FRAMES = {"A_상단헤더형": frame_A, "B_하단띠형": frame_B, "C_우측세로띠형": frame_C}

def build(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    v = read_values(ezdxf.readfile(src))
    report = {}
    for key, fn in FRAMES.items():
        # 1) 빈 양식
        doc = ezdxf.readfile(src)
        m = doc.modelspace()
        for e in list(m):
            m.delete_entity(e)
        fn(P(m), v, False)
        stem = f"도면양식_A4가로_공구용_v2시안{key}"
        doc.saveas(os.path.join(outdir, stem + ".dxf"))
        T.render(doc, os.path.join(outdir, stem + ".png"), os.path.join(outdir, stem + ".pdf"))
        # 2) v6 공구로 채운 미리보기
        doc = ezdxf.readfile(src)
        row, det = strip_and_group(doc)
        info = fn(P(doc.modelspace()), v, True)
        ax0, ay0, ax1, ay1 = info["area"]
        rb = place(row, ax0 + 4.0, ay1 - 3.0)
        if key.startswith("B"):
            db = place(det, rb[2] + 12.0, ay1 - 8.0)
        else:
            db = place(det, ax0 + 8.0, rb[1] - 6.0)
        stem2 = f"미리보기_{key}_EM4F_D6R0.5_d6_L50_N5.7x18"
        doc.saveas(os.path.join(outdir, stem2 + ".dxf"))
        T.render(doc, os.path.join(outdir, stem2 + ".png"), os.path.join(outdir, stem2 + ".pdf"))
        inside = (rb[0] >= ax0 and rb[1] >= ay0 and rb[2] <= ax1 and rb[3] <= ay1 and
                  db[0] >= ax0 and db[1] >= ay0 and db[2] <= ax1 and db[3] <= ay1)
        report[key] = dict(area=info["area"], row=[round(q, 1) for q in rb], detail=[round(q, 1) for q in db], inside=inside,
                           area_mm2=round((ax1 - ax0) * (ay1 - ay0)))
    return report

if __name__ == "__main__":
    import json
    print(json.dumps(build(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))

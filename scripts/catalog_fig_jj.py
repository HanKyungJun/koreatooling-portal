# -*- coding: utf-8 -*-
"""카탈로그(JJ 모양) 엔드밀 그림 — tool_gen.py 사양 한 줄 → 끝면도 + 명암 정면도 + 기호 치수.

   방식: 날 단면(tool_gen.rk_polygon)을 나선으로 돌린 3D 표면을 정면에서 투영(깊이 버퍼)해
         ① 표면 기울기로 명암 ② 랜드 · 홈 · 경사면 경계와 깊이 단절에 윤곽선을 그린다.
         → 날부 윗선 · 아랫선이 홈 자리에서 파이고, 홈 끝이 둥근 잎 모양으로 빠진다(숫돌 빠짐).
   - 제작 도면 아님(축척 · 공차값 · 표제란 없음). 비례는 카탈로그용 대표 비례.
   - 사용: python catalog_fig_jj.py "EM 4날 D6 d6 L50 Lc9 R0.5 넥5.7×18 헬릭스35" --out <폴더> [--sym lc]
       기본 기호 = 카탈로그식(L1 · L2) · --sym lc 는 위키 기호(Lc · L2)
"""
import argparse, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for up in (HERE, os.path.join(HERE, "..", "..", "..", "scripts"), os.path.join(HERE, "..", "..", "scripts")):
    if os.path.exists(os.path.join(up, "tool_gen.py")):
        sys.path.insert(0, os.path.abspath(up)); break
import numpy as np                                      # noqa: E402
import tool_gen as tg                                   # noqa: E402
import matplotlib                                       # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                         # noqa: E402
from matplotlib import font_manager                     # noqa: E402
from matplotlib.patches import Polygon as MPoly, FancyArrowPatch, ArrowStyle   # noqa: E402

for f in ("Arial", "Liberation Sans", "Helvetica", "DejaVu Sans"):
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f; break
KFONT = next((f for f in ("Malgun Gothic", "Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic")
              if any(f == x.name for x in font_manager.fontManager.ttflist)), "DejaVu Sans")   # 한글(기호 설명)
plt.rcParams["mathtext.default"] = "regular"            # L₁ 아래첨자도 같은 글꼴

INK = "#111111"
# 그림 스타일(변형 시안). base = 기준모델 v1 과 같은 값
STYLES = {
    "base":  dict(shade=True, lo=0.72, hi=1.00, edge=(0.07, 0.07, 0.07), thick=True, ink="#111111", dim="#111111",
                  ev_fill="#ececec", tint=None, sym="jj", center=False, legend=False),
    "line":  dict(shade=False, lo=1.0, hi=1.0, edge=(0.0, 0.0, 0.0), thick=True, ink="#000000", dim="#000000",
                  ev_fill="#ffffff", tint=None, sym="jj", center=False, legend=False),
    "soft":  dict(shade=True, lo=0.84, hi=1.00, edge=(0.33, 0.33, 0.33), thick=False, ink="#333333", dim="#666666",
                  ev_fill="#f3f3f3", tint=None, sym="jj", center=False, legend=False),
    "brand": dict(shade=True, lo=0.74, hi=1.00, edge=(0.137, 0.122, 0.125), thick=True, ink="#231f20", dim="#231f20",
                  ev_fill="#e4e0f0", tint=(0.894, 0.878, 0.941), sym="jj", center=False, legend=False),
    "edu":   dict(shade=True, lo=0.72, hi=1.00, edge=(0.07, 0.07, 0.07), thick=True, ink="#111111", dim="#111111",
                  ev_fill="#ececec", tint=None, sym="lc", center=True, legend=True),
}
ST = dict(STYLES["base"])
PPU = 40.0                       # 깊이 버퍼 해상도(픽셀 / 그림 단위)
FS = 15                          # 글자 크기(pt)


# ───────────────────────── 1. 대표 비례 ─────────────────────────
def layout(g):
    D, d, L, Lc = g["D"], g["d"], g["L"], g["Lc"]
    Hmax = max(D, d)
    ratio = min(max(Hmax / L, 0.085), 0.13)              # 최대경 ÷ 전장 — 카탈로그 그림 범위
    ky = 100.0 * ratio / Hmax                             # 지름 방향 배율
    kx = 100.0 / L
    Dd, dd = D * ky, d * ky
    Lcd = min(max(Lc * kx, 16.0), 40.0)
    t = math.tan(math.radians(g["taper_deg"]))
    lay = dict(ky=ky, Dd=Dd, dd=dd, Lcd=Lcd, exag=[])
    prof = [(0.0, Dd / 2), (Lcd, Dd / 2)]
    if g["neck"]:
        DN, L2 = g["neck"]
        DNd = DN * ky                                     # 실제 비례(2026-12-28). 이전: min(DN * ky, Dd - 0.9, dd - 0.9) = 단차 과장
        L2d = Lcd + min(max((L2 - Lc) * kx, 10.0), 30.0)
        st = (Dd - DNd) / 2 if g["neck_step"] else 0.0
        prof += [(Lcd + max(st, 0.05), DNd / 2), (L2d, DNd / 2)]
        x2 = L2d + (dd / 2 - DNd / 2) / t
        prof.append((x2, dd / 2))
        lay.update(DNd=DNd, L2d=L2d)
    elif abs(D - d) > 1e-9:
        x2 = Lcd + abs(dd / 2 - Dd / 2) / t
        prof.append((x2, dd / 2))
    else:
        x2 = Lcd
    c = max(g["C"] * ky, 0.35)
    prof += [(100.0 - c, dd / 2), (100.0, dd / 2 - c)]
    lay.update(prof=prof, x2=x2, c=c)
    if g["shape"] == "ball":
        lay["Rt"] = Dd / 2
    elif g["shape"] == "corner":
        lay["Rt"] = max(g["R"] * ky, 0.45)
        if lay["Rt"] > g["R"] * ky + 1e-6:
            lay["exag"].append("코너 R")
    else:
        lay["Rt"] = 0.0
    lay["run"] = 0.7 * Dd                                # 홈 빠짐 길이(그림용)
    return lay


# ───────────────────────── 2. 단면 점 · 이름표 ─────────────────────────
def section_points(g, Rd, ds):
    """단면 둘레를 고르게 나눈 점(그림 단위) + 이름표 0 랜드 · 1 홈 곡선 · 2 경사면."""
    rk = g["rk"]; z = g["z"]
    sc = Rd / (g["D"] / 2)
    n_arc = 96
    dense = tg.rk_dense_arcs(rk, 40)                      # 그림은 꺾은선(3D 교차용) 대신 원호 곡선
    blk = n_arc + len(dense)
    land = rk["Th"] - rk["phf"]
    poly = []
    for k in range(z):
        base = k * rk["Th"]
        poly += [(rk["R"] * math.cos(base + land * i / n_arc), rk["R"] * math.sin(base + land * i / n_arc)) for i in range(n_arc)]
        poly += [tg.rk_rot(p_, base) for p_ in dense]
    poly = np.array(poly) * sc
    lab0 = np.array(([0] * n_arc + [1] * len(dense)) * z)
    P, LB = [], []
    N = len(poly)
    for i in range(N):
        j = (i + 1) % N
        a, b = poly[i], poly[j]
        if (i % blk) == blk - 1:
            lb = 2                                        # 홈 끝 A → 다음 날 끝 P = 경사면
        else:
            lb = lab0[i] if lab0[i] == lab0[j] else 1
        n = max(1, int(math.ceil(np.hypot(*(b - a)) / ds)))
        tt = np.arange(n) / n
        P.append(a[None, :] + (b - a)[None, :] * tt[:, None]); LB.append(np.full(n, lb))
    P = np.vstack(P); LB = np.concatenate(LB)
    tips = poly[::blk]                                    # 날 끝(랜드 시작)
    return P, LB, poly, tips, blk


# ───────────────────────── 3. 깊이 버퍼 투영 ─────────────────────────
def render_body(g, lay):
    Rd = lay["Dd"] / 2
    rc = Rd * g["core_pct"] / 100.0
    pts, lab, poly, tips, blk = section_points(g, Rd, 0.006)
    r = np.hypot(pts[:, 0], pts[:, 1]); ux, uy = pts[:, 0] / r, pts[:, 1] / r
    q = np.clip((Rd - r) / (Rd - rc), 0, 1)               # 홈 깊이 비율(0 랜드 ~ 1 심압)
    xs_p = [p[0] for p in lay["prof"]]; rs_p = [p[1] for p in lay["prof"]]
    Ymax = max(lay["Dd"], lay["dd"]) / 2 + 0.3
    ncol = int(100.0 * PPU) + 1; nrow = int(2 * Ymax * PPU) + 1
    Z = np.full((nrow, ncol), np.nan); LAB = np.full((nrow, ncol), -1, dtype=np.int8)
    sgn = 1 if g["hand"] == "R" else -1
    kap = math.tan(math.radians(g["helix"])) / Rd
    Lc, run, Rt = lay["Lcd"], lay["run"], lay["Rt"]
    circ = np.linspace(0, 2 * np.pi, 2400, endpoint=False)
    for col in range(ncol):
        x = col / PPU
        Ro = float(np.interp(x, xs_p, rs_p))
        # 홈 빠짐: 숫돌이 바깥으로 들리며 빠진다 — 홈 단면이 통째로 lift 만큼 얕아져 얕은 곳(홈 가장자리)부터 사라진다
        if x <= Lc:
            lift = 0.0
        elif x < Lc + run:
            t = (x - Lc) / run; lift = 1.0 - math.sqrt(max(0.0, 1 - t * t))
        else:
            lift = 1.0
        if lift < 1.0:
            dep = np.maximum(0.0, q - lift) * (Ro - rc)           # 홈 깊이(그림 단위)
            rho = Ro - dep
            L_ = np.where(dep < 0.004, 0, lab)
            cx, cy = ux, uy
        else:                                             # 생크 · 넥 · 테이퍼 = 원
            rho = np.full(circ.shape, Ro); L_ = np.zeros(circ.shape, dtype=np.int8)
            cx, cy = np.cos(circ), np.sin(circ)
        if Rt > 0 and x < Rt:                             # 날 끝 R · 볼
            lim = (Rd - Rt) + math.sqrt(max(0.0, Rt * Rt - (Rt - x) ** 2)) if g["shape"] == "corner" else math.sqrt(max(0.0, Rt * Rt - (Rt - x) ** 2))
            rho = np.minimum(rho, lim)
        al = sgn * kap * x
        ca, sa = math.cos(al), math.sin(al)
        y = rho * (cx * ca - cy * sa); zz = rho * (cx * sa + cy * ca)
        row = np.round((Ymax - y) * PPU).astype(int)
        o = np.lexsort((zz, row)); rs = row[o]
        last = np.r_[rs[1:] != rs[:-1], True]
        sel = o[last]
        Z[row[sel], col] = zz[sel]; LAB[row[sel], col] = np.asarray(L_)[sel]
    return Z, LAB, Ymax, poly, tips, blk


def shade(Z, LAB):
    M = ~np.isnan(Z)
    Zf = np.where(M, Z, 0.0)
    gy, gx = np.gradient(Zf)
    gx *= PPU; gy *= -PPU                                  # 행은 아래로 → y 는 위로
    gx = np.clip(gx, -4, 4); gy = np.clip(gy, -4, 4)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Lv = np.array([-0.15, -0.35, 1.0]); Lv /= np.linalg.norm(Lv)
    I = np.clip((n * Lv).sum(-1), 0, 1)
    gray = ST["lo"] + (ST["hi"] - ST["lo"]) * I ** 2.0 if ST["shade"] else np.ones_like(I)
    # 윤곽선: 이름표 바뀜 · 깊이 단절 · 실루엣
    E = np.zeros_like(M)
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        A = np.roll(np.roll(LAB, dr, 0), dc, 1); ZA = np.roll(np.roll(Z, dr, 0), dc, 1)
        MA = np.roll(np.roll(M, dr, 0), dc, 1)
        both = M & MA
        E |= both & (A != LAB)
        E |= both & (np.abs(ZA - Z) > 2.2 / PPU * 3)
        E |= M ^ MA
    E2 = (E | np.roll(E, 1, 0) | np.roll(E, 1, 1)) if ST["thick"] else E
    img = np.ones(Z.shape + (4,))
    img[..., 0] = img[..., 1] = img[..., 2] = gray
    if ST["tint"] is not None:                             # 홈 · 경사면(날부 홈)만 연보라로
        fl = M & (LAB > 0)
        for ch in range(3):
            img[..., ch] = np.where(fl, gray * ST["tint"][ch], img[..., ch])
    img[..., 3] = M.astype(float)
    img[E2 & M] = ST["edge"] + (1.0,)
    sil = (M ^ np.roll(M, 1, 0)) | (M ^ np.roll(M, -1, 0)) | (M ^ np.roll(M, 1, 1)) | (M ^ np.roll(M, -1, 1))
    sil = sil | np.roll(sil, 1, 0) | np.roll(sil, 1, 1)
    img[sil] = ST["edge"] + (1.0,)
    return img


# ───────────────────────── 3-A. 끝면도(카탈로그식) ─────────────────────────
def end_view(g, R, z):
    """카탈로그식 끝면도(중심 0, 1번 날 끝날 = +y). 날은 반시계로 돌고 날 몸체는 끝날의 시계 방향 쪽.
       날 등 = 날 끝(R)에서 볼록 곡선으로 심압(rc = 코어 %D/2)까지 → 다음 날 경사면(끝날 직선)을 따라 바깥으로.
       선: 끝날(중심 → 날 끝) · 마진 선(끝날과 나란히 0.14R) · 갭 선(중심 → 마진 안쪽 끝 → 날 등) · 코너 R 혹(코너 R 공구)."""
    from shapely.geometry import Polygon as SP, Point, LineString
    rc = R * g["core_pct"] / 100.0
    pitch = 2 * math.pi / z
    fil = math.radians(7.0)                                  # 날 등 끝 → 경사면 이음(오목) 각
    pts = []
    for k in range(z):
        th = math.pi / 2 - k * pitch                          # 시계 방향으로 돌며 그린다
        for i in range(0, 61):
            t = i / 60
            r = rc + (R - rc) * math.cos(math.pi / 2 * t) ** 2.2
            ph = th - t * (pitch - fil)
            pts.append((r * math.cos(ph), r * math.sin(ph)))
        thn = th - pitch                                      # 다음 날 끝날 선
        for i in range(1, 7):                                 # 오목 이음 → 경사면 시작(rc)
            ph = th - (pitch - fil) - fil * i / 6
            pts.append((rc * math.cos(ph), rc * math.sin(ph)))
        for i in range(1, 11):                                # 경사면 = 끝날 선을 따라 rc → R
            r = rc + (R - rc) * i / 10
            pts.append((r * math.cos(thn), r * math.sin(thn)))
    poly = SP(pts).buffer(0)
    lines = []
    knob = g["shape"] == "corner"
    for k in range(z):
        th = math.pi / 2 - k * pitch
        e = np.array([math.cos(th), math.sin(th)])            # 끝날 방향
        b = np.array([math.cos(th - math.pi / 2), math.sin(th - math.pi / 2)])   # 날 몸체 쪽
        if knob:
            c = e * R * 0.985 + b * R * 0.12
            poly = poly.union(Point(*c).buffer(R * 0.125, 48))
    poly = poly.buffer(R * 0.09, 64).buffer(-R * 0.09, 64)   # 오목 모서리(날 등 → 경사면, 혹 뿌리)만 둥글게
    for k in range(z):
        th = math.pi / 2 - k * pitch
        e = np.array([math.cos(th), math.sin(th)])
        b = np.array([math.cos(th - math.pi / 2), math.sin(th - math.pi / 2)])
        r_tip = R * (0.93 if knob else 1.0)
        lines.append([(0.0, 0.0), tuple(e * r_tip)])                       # 끝날
        s0 = e * R * 0.17 + b * R * 0.14                                    # 마진 안쪽 끝
        far = s0 + e * R * 2
        seg = LineString([tuple(s0), tuple(far)]).intersection(poly)
        if not seg.is_empty:
            cs = list(seg.geoms[0].coords) if hasattr(seg, "geoms") else list(seg.coords)
            end = cs[-1] if not knob else tuple(s0 + e * (R * 0.93 - R * 0.17))
            lines.append([tuple(s0), end])                                  # 마진 선
        gd = np.array([math.cos(th - math.radians(68.4)), math.sin(th - math.radians(68.4))])
        seg = LineString([tuple(s0), tuple(s0 + gd * R * 2)]).intersection(poly)
        cs = list(seg.geoms[0].coords) if hasattr(seg, "geoms") else list(seg.coords)
        lines.append([(0.0, 0.0), tuple(s0), cs[-1]])                       # 갭 선(중심 → 마진 끝 → 날 등)
        if knob:                                                            # 혹 구분선
            p0 = e * R * 0.93
            seg = LineString([tuple(p0), tuple(p0 + b * R * 0.5)]).intersection(poly)
            cs = list(seg.geoms[0].coords) if hasattr(seg, "geoms") else list(seg.coords)
            lines.append([tuple(p0), cs[-1]])
    return list(poly.exterior.coords), lines


# ───────────────────────── 4. 그리기 ─────────────────────────
def draw(spec, sym=None, style="base", ax=None):
    ST.clear(); ST.update(STYLES[style])
    sym = sym or ST["sym"]
    INK = ST["ink"]  # noqa: N806
    sp = tg.parse_spec(spec); g = tg.derive(sp)
    if not g.get("rk"):
        raise tg.Impossible("단면원호 사양은 카탈로그 그림 미지원 — 기본(경사 단면)으로")
    lay = layout(g)
    Z, LAB, Ymax, poly, tips, blk = render_body(g, lay)
    img = shade(Z, LAB)
    lay.update(Z=Z, LAB=LAB, Ymax=Ymax)
    H = Ymax
    EV = 1.6                                              # 끝면도 확대(카탈로그처럼 정면도 지름보다 크게)
    R_ = lay["Dd"] / 2 * EV
    ex = -11.0 - R_                                       # 끝면도 중심
    extra = 7.0 if ST["legend"] else 0.0
    if ax is None:
        fig = plt.figure(figsize=(12.0, 4.4 * (H + 24 + extra) / (H + 24)), dpi=100)
        ax = fig.add_axes([0, 0, 1, 1])
    else:
        fig = ax.figure
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(ex - R_ - 3, 112); ax.set_ylim(-H - 15 - extra, H + 9)
    ax.imshow(img, extent=(-0.5 / PPU, 100 + 0.5 / PPU, -Ymax - 0.5 / PPU, Ymax + 0.5 / PPU), interpolation="antialiased", zorder=2)
    rd, r0 = lay["dd"] / 2, lay["Dd"] / 2
    # 테이퍼 끝 · 생크 끝 모따기 선
    if lay["x2"] > lay["Lcd"] + 1e-6:
        ax.plot([lay["x2"]] * 2, [-rd + 0.05, rd - 0.05], color=INK, lw=0.7, zorder=3)
    ax.plot([100 - lay["c"]] * 2, [-rd + 0.05, rd - 0.05], color=INK, lw=0.6, zorder=3)

    # 끝면도(왼쪽 = 날 끝에서 본 모양, 3각법) — 화면 x = zz, y = y
    epoly, elines = end_view(g, R_, g["z"])
    S = lambda p: (ex + p[0], p[1])                       # noqa: E731
    ev = {"poly": [S(p) for p in epoly], "lines": [[S(p) for p in ln_] for ln_ in elines]}
    lay["ev"] = ev
    ax.add_patch(MPoly(ev["poly"], closed=True, fc=ST["ev_fill"], ec=INK, lw=1.7, zorder=4))
    for ln_ in ev["lines"]:
        ax.plot([p[0] for p in ln_], [p[1] for p in ln_], color=INK, lw=1.0, zorder=5, solid_capstyle="round")
    # 치수(카탈로그식: 기호만)
    def arr(p, q_, both=True):
        st = ArrowStyle("<|-|>" if both else "-|>", head_length=7, head_width=1.7)
        ax.add_patch(FancyArrowPatch(p, q_, arrowstyle=st, mutation_scale=1, lw=0.6, color=ST["dim"], shrinkA=0, shrinkB=0, zorder=7))

    def ln(p, q_, lw=0.5):
        ax.plot([p[0], q_[0]], [p[1], q_[1]], color=ST["dim"], lw=lw, zorder=7)

    def tx(x, y, s, rot=0, ha="center", va="center", size=FS):
        ax.text(x, y, s, fontsize=size, rotation=rot, ha=ha, va=va, color=ST["dim"], zorder=8)

    xD = -4.5
    ln((lay["Rt"] * 0.6, r0), (xD - 1.5, r0)); ln((lay["Rt"] * 0.6, -r0), (xD - 1.5, -r0))
    arr((xD, -r0), (xD, r0)); tx(xD - 1.6, 0, "øD", rot=90, ha="right")
    xd = 104.0
    ln((100.0, rd), (xd + 1.5, rd)); ln((100.0, -rd), (xd + 1.5, -rd))
    arr((xd, -rd), (xd, rd)); tx(xd + 1.6, 0, "ød", rot=90, ha="left")
    tx(100.0, rd + 2.8, g["d_tol"], ha="right")   # 생크 공차 등급(사양 d6h5 → h5, 없으면 h6)
    L1s = r"L$_{1}$" if sym == "jj" else "Lc"
    yb = -H
    y1 = yb - 4.5
    ln((0, -r0), (0, yb - 13.5))
    ln((lay["Lcd"], -r0 + 0.2), (lay["Lcd"], y1 - 1.2))
    arr((0, y1), (lay["Lcd"], y1)); tx(lay["Lcd"] / 2, y1 + 0.4, L1s, va="bottom")
    yL = yb - 12.0
    if g["neck"]:
        y2 = yb - 8.2
        ln((lay["L2d"], -lay["DNd"] / 2), (lay["L2d"], y2 - 1.2))
        arr((0, y2), (lay["L2d"], y2)); tx(lay["L2d"] / 2 + 3, y2 + 0.4, r"L$_{2}$" if sym == "jj" else "L2", va="bottom")
        yL = yb - 12.5
        xn = lay["Lcd"] + 0.45 * (lay["L2d"] - lay["Lcd"])
        arr((xn, lay["DNd"] / 2 + 4.0), (xn, lay["DNd"] / 2), both=False)
        arr((xn, -lay["DNd"] / 2 - 2.5), (xn, -lay["DNd"] / 2), both=False)
        tx(xn, lay["DNd"] / 2 + 5.0, "øDN", va="bottom")
    ln((100.0, -rd), (100.0, yL - 1.2))
    arr((0, yL), (100.0, yL)); tx(50.0, yL + 0.4, "L", va="bottom")
    # R — 밑줄 왼끝에서 날 끝 모서리로
    if g["shape"] != "square":
        if g["shape"] == "ball":
            px, py = lay["Rt"] * (1 - math.cos(math.radians(50))), lay["Rt"] * math.sin(math.radians(50))
        else:
            a = math.radians(135); px = lay["Rt"] + lay["Rt"] * math.cos(a); py = r0 - lay["Rt"] + lay["Rt"] * math.sin(a)
        ux0, uy0 = px - 2.2, r0 + 4.2
        arr((ux0, uy0), (px, py), both=False)
        ln((ux0, uy0), (ux0 + 4.5, uy0))
        tx(ux0 + 2.3, uy0 + 0.3, "R", va="bottom")
    # 테이퍼각 — 테이퍼 선 연장 + 위 · 아래 화살표
    if lay["x2"] > lay["Lcd"] + 1e-6:
        th = math.radians(g["taper_deg"]); x2 = lay["x2"]
        ln((x2, rd), (x2 + 9.0, rd + 9.0 * math.tan(th)))
        xa = x2 + 6.5
        arr((xa, rd - 3.2), (xa, rd), both=False)
        arr((xa - 0.6, rd + 6.5 * math.tan(th) + 3.6), (xa, rd + 6.5 * math.tan(th)), both=False)
        tx(xa - 1.4, rd + 4.4, f"{g['taper_deg']:g}°", ha="right", va="bottom")
    if ST["center"]:                                      # 중심선(1점 쇄선)
        cl = dict(color=INK, lw=0.45, ls=(0, (10, 3, 2, 3)), zorder=6)
        ax.plot([-1.5, 101.5], [0, 0], **cl)
        ax.plot([ex - R_ - 1.5, ex + R_ + 1.5], [0, 0], **cl); ax.plot([ex, ex], [-R_ - 1.5, R_ + 1.5], **cl)
    if ST["legend"]:                                      # 기호 설명(신입 교육용)
        items = [("D", "날경"), ("d", "생크경"), ("Lc", "날장"), ("L", "전장")]
        if g["shape"] == "corner":
            items.append(("R", "코너 R"))
        if g["shape"] == "ball":
            items.append(("R", "볼 R (= D/2)"))
        if g["neck"]:
            items += [("L2", "유효장"), ("DN", "넥경")]
        if lay["x2"] > lay["Lcd"] + 1e-6:
            items.append(("°", "테이퍼 편측각"))
        items.append((g["d_tol"], "생크 공차 등급"))
        txt = "   ".join(f"{a} {b}" for a, b in items)
        ax.text(ex - R_, -H - 15 - extra + 1.2, "기호  " + txt, fontsize=FS * 0.78, ha="left", va="bottom", color=INK, zorder=8,
                fontfamily=KFONT)
    return fig, sp, g, lay


# ───────────────────────── 5. CADCraft 용 DXF(선 좌표) ─────────────────────────
def _runs(pts, keep):
    out, cur = [], []
    for p, k in zip(pts, keep):
        if k:
            cur.append(p)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def body_lines(lay):
    """깊이 버퍼에서 선 좌표를 뽑는다(그림 단위). 실루엣 · 랜드 경계(날 끝 · 뒤꿈치) · 경사면/홈 경계."""
    import contourpy
    from shapely.geometry import LineString
    Z, LAB, Ymax = lay["Z"], lay["LAB"], lay["Ymax"]
    M = ~np.isnan(Z)

    def contours(field, border):
        # 테두리를 한 칸 덧대 윤곽이 배열 끝에서 끊기지 않게(닫힌 선) — 좌표는 1 px 되돌림
        f = np.pad(field.astype(float), 1, constant_values=float(border))
        cg = contourpy.contour_generator(z=f, line_type=contourpy.LineType.Separate)
        return [a - 1.0 for a in cg.lines(0.5)]

    def to_xy(a):
        return np.c_[np.clip(a[:, 0], 0, Z.shape[1] - 1) / PPU, Ymax - a[:, 1] / PPU]

    def smooth(a, w=2):
        if len(a) < 2 * w + 3:
            return a
        ker = np.ones(2 * w + 1) / (2 * w + 1)
        pad = np.r_[np.repeat(a[:1], w, 0), a, np.repeat(a[-1:], w, 0)]
        b = np.c_[np.convolve(pad[:, 0], ker, "valid"), np.convolve(pad[:, 1], ker, "valid")]
        b[0], b[-1] = a[0], a[-1]
        return b

    def simp(a):
        ls = LineString(a).simplify(0.6 / PPU)
        return np.asarray(ls.coords)

    out = {"sil": [], "edge": []}
    for c in contours(M, False):                                   # 실루엣(닫힌 선)
        if len(c) > 20:
            out["sil"].append(simp(smooth(to_xy(c))))
    land = (LAB == 0) | ~M                                  # 바깥을 랜드로 쳐서 실루엣 겹침 제거
    for c in contours(land, True):
        xy = to_xy(c)
        if np.hypot(*(xy[-1] - xy[0])) + len(xy) / PPU < 0.5:
            continue
        out["edge"].append(simp(smooth(xy)))
    # 홈 ↔ 경사면 경계: 홈 영역 윤곽에서 랜드 옆(2 px 안) 점은 빼고 남은 구간만
    near_land = (LAB == 0)
    for _ in range(3):
        near_land = near_land | np.roll(near_land, 1, 0) | np.roll(near_land, -1, 0) | np.roll(near_land, 1, 1) | np.roll(near_land, -1, 1)
    near_land |= ~M
    for _ in range(2):
        near_land = near_land | np.roll(near_land, 1, 0) | np.roll(near_land, -1, 0) | np.roll(near_land, 1, 1) | np.roll(near_land, -1, 1)
    for c in contours(LAB == 1, False):
        rr = np.clip(np.round(c[:, 1]).astype(int), 0, Z.shape[0] - 1); cc = np.clip(np.round(c[:, 0]).astype(int), 0, Z.shape[1] - 1)
        keep = ~near_land[rr, cc]
        for run in _runs(list(c), keep):
            run = np.asarray(run)
            if len(run) > 0.8 * PPU:
                out["edge"].append(simp(smooth(to_xy(run))))
    return out


def export_dxf(path, g, lay, sym="jj", doc=None, off=(0.0, 0.0), sL=None):
    """path 가 None 이면 저장하지 않고 doc 에 그리기만(여러 공구를 한 도면에 — off = 이동량 mm)."""
    import ezdxf
    sL = sL or g["L"] / 100.0                               # 전장 = 실제 L(mm) 이 되게(지름 방향은 대표 비례 그대로)
    T = lambda p: (p[0] * sL + off[0], p[1] * sL + off[1])  # noqa: E731
    if doc is None:
        doc = ezdxf.new("R2010", setup=True)
        doc.units = ezdxf.units.MM
    for name, lw, color in (("외형선", 50, 7), ("날선", 25, 7), ("끝면도", 35, 7), ("치수", 18, 7), ("문자", 18, 7)):
        if name not in doc.layers:
            doc.layers.add(name, lineweight=lw, color=color)
    th = 2.4 * sL                                           # 글자 높이
    asz = 1.1 * sL
    if "CAT" in doc.dimstyles:
        return _export_body(doc, path, g, lay, sym, T, th, asz, sL)
    ds = doc.dimstyles.new("CAT")
    ds.dxf.dimtxt = th; ds.dxf.dimasz = asz; ds.dxf.dimexe = 0.8 * sL; ds.dxf.dimexo = 0.3 * sL
    ds.dxf.dimgap = 0.4 * sL; ds.dxf.dimtad = 1; ds.dxf.dimtih = 0; ds.dxf.dimtoh = 0; ds.dxf.dimdec = 2
    return _export_body(doc, path, g, lay, sym, T, th, asz, sL)


def _export_body(doc, path, g, lay, sym, T, th, asz, sL):
    import ezdxf
    m = doc.modelspace()
    BL = body_lines(lay)
    for a in BL["sil"]:
        m.add_lwpolyline([T(p) for p in a], close=True, dxfattribs={"layer": "외형선"})
    for a in BL["edge"]:
        m.add_lwpolyline([T(p) for p in a], dxfattribs={"layer": "날선"})
    rd, r0 = lay["dd"] / 2, lay["Dd"] / 2
    if lay["x2"] > lay["Lcd"] + 1e-6:
        m.add_line(T((lay["x2"], -rd)), T((lay["x2"], rd)), dxfattribs={"layer": "외형선"})
    m.add_line(T((100 - lay["c"], -rd + lay["c"] * 0)), T((100 - lay["c"], rd)), dxfattribs={"layer": "날선"})
    ev = lay["ev"]
    m.add_lwpolyline([T(p) for p in ev["poly"]], close=True, dxfattribs={"layer": "끝면도"})
    for ln_ in ev["lines"]:
        m.add_lwpolyline([T(p) for p in ln_], dxfattribs={"layer": "끝면도"})

    def dim(p1, p2, base, angle, text, loc=None):
        d_ = m.add_linear_dim(base=T(base), p1=T(p1), p2=T(p2), angle=angle, text=text, dimstyle="CAT",
                              location=T(loc) if loc else None, dxfattribs={"layer": "치수"})
        d_.render()

    def arrow(tip, frm):
        tip, frm = np.array(T(tip)), np.array(T(frm))
        u = (frm - tip) / np.linalg.norm(frm - tip); n = np.array([-u[1], u[0]])
        a, b = tip + u * asz + n * asz * 0.17, tip + u * asz - n * asz * 0.17
        m.add_solid([tuple(tip), tuple(a), tuple(b)], dxfattribs={"layer": "치수"})
        m.add_line(tuple(tip), tuple(frm), dxfattribs={"layer": "치수"})

    def text(x, y, s_, ha="center", rot=0):
        al = {"center": ezdxf.enums.TextEntityAlignment.BOTTOM_CENTER, "left": ezdxf.enums.TextEntityAlignment.BOTTOM_LEFT,
              "right": ezdxf.enums.TextEntityAlignment.BOTTOM_RIGHT}[ha]
        m.add_text(s_, height=th, rotation=rot, dxfattribs={"layer": "문자"}).set_placement(T((x, y)), align=al)

    H = lay["Ymax"]; yb = -H
    dim((0, -r0), (0, r0), (-4.5, 0), 90, "øD")
    dim((100, -rd), (100, rd), (104, 0), 90, "ød")
    text(100, rd + 1.8, g["d_tol"], ha="right")
    dim((0, -r0), (lay["Lcd"], -r0), (0, yb - 4.5), 0, "L1" if sym == "jj" else "Lc")
    yL = yb - 12.0
    if g["neck"]:
        dim((0, -r0), (lay["L2d"], -lay["DNd"] / 2), (0, yb - 8.2), 0, "L2",
            loc=((lay["Lcd"] + lay["L2d"]) / 2 + 1.5, yb - 8.2 + 1.6))       # L1 보조선과 안 겹치게 오른쪽으로
        yL = yb - 12.5
        xn = lay["Lcd"] + 0.45 * (lay["L2d"] - lay["Lcd"])
        arrow((xn, lay["DNd"] / 2), (xn, lay["DNd"] / 2 + 4.0)); arrow((xn, -lay["DNd"] / 2), (xn, -lay["DNd"] / 2 - 2.5))
        text(xn, lay["DNd"] / 2 + 4.6, "øDN")
    dim((0, -r0), (100, -rd), (0, yL), 0, "L")
    if g["shape"] != "square":
        if g["shape"] == "ball":
            px, py = lay["Rt"] * (1 - math.cos(math.radians(50))), lay["Rt"] * math.sin(math.radians(50))
        else:
            a = math.radians(135); px = lay["Rt"] + lay["Rt"] * math.cos(a); py = r0 - lay["Rt"] + lay["Rt"] * math.sin(a)
        ux0, uy0 = px - 2.2, r0 + 4.2
        arrow((px, py), (ux0, uy0)); m.add_line(T((ux0, uy0)), T((ux0 + 4.5, uy0)), dxfattribs={"layer": "치수"})
        text(ux0 + 2.3, uy0 + 0.4, "R")
    if lay["x2"] > lay["Lcd"] + 1e-6:
        tt = math.tan(math.radians(g["taper_deg"])); x2 = lay["x2"]
        m.add_line(T((x2, rd)), T((x2 + 9.0, rd + 9.0 * tt)), dxfattribs={"layer": "치수"})
        xa = x2 + 6.5
        arrow((xa, rd), (xa, rd - 3.2)); arrow((xa, rd + 6.5 * tt), (xa - 0.6, rd + 6.5 * tt + 3.6))
        text(xa - 1.4, rd + 4.4, f"{g['taper_deg']:g}°", ha="right")
    if path:
        doc.saveas(path)
    return len(BL["sil"]), len(BL["edge"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--out", required=True); ap.add_argument("--sym", default=None, help="jj = L1 · lc = Lc (없으면 스타일 기본)"); ap.add_argument("--dxf", action="store_true", help="CADCraft 용 선 좌표 DXF 도 함께")
    ap.add_argument("--style", default="base", choices=list(STYLES)); ap.add_argument("--stack", default=None, help="아래에 같이 그릴 두 번째 사양(카탈로그 2단)")
    ap.add_argument("--name", default=None, help="파일 이름(확장자 없이) — 주면 v 번호 대신 이 이름")
    a = ap.parse_args()
    sp = tg.parse_spec(a.spec); g = tg.derive(sp)
    stem = tg.names(sp, g)[0] + "_카탈로그JJ"
    v = 1
    while os.path.exists(os.path.join(a.out, f"{stem}_v{v}.png")):
        v += 1
    base = os.path.join(a.out, a.name if a.name else f"{stem}_v{v}")
    if a.name and os.path.exists(base + ".png"):
        raise SystemExit(f"이미 있음(덮어쓰지 않음): {base}.png")
    if a.stack:                                            # 2단: 위 = 첫 사양, 아래 = 두 번째 사양
        fig = plt.figure(figsize=(12.0, 8.6), dpi=100)
        ax1 = fig.add_axes([0, 0.5, 1, 0.5]); ax2 = fig.add_axes([0, 0, 1, 0.5])
        _, sp, g, lay = draw(a.spec, a.sym, a.style, ax=ax1)
        draw(a.stack, a.sym, a.style, ax=ax2)
        x0 = min(ax1.get_xlim()[0], ax2.get_xlim()[0])
        for ax_ in (ax1, ax2):
            ax_.set_xlim(x0, 112); ax_.set_anchor("W")
    else:
        fig, sp, g, lay = draw(a.spec, a.sym, a.style)
    fig.savefig(base + ".png", dpi=250, facecolor="white")
    fig.savefig(base + ".pdf", facecolor="white")
    msg = ""
    if a.dxf:
        ns, ne = export_dxf(base + ".dxf", g, lay, a.sym or ST["sym"])
        msg = f" | DXF 실루엣 {ns} · 날선 {ne}"
    print(base + ".png", "| 과장:", ", ".join(lay["exag"]) or "없음", msg)


if __name__ == "__main__":
    main()

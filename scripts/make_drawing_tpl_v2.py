# -*- coding: utf-8 -*-
"""도면 기본 틀 v2(하단 띠형) DXF 만들기 — 옛 공구용 v1 양식의 층 · 글꼴 · 치수 스타일을 그대로 쓰고 그림만 새로 그린다.
사용: python make_drawing_tpl_v2.py <v1 양식.dxf> <출력 v2 양식.dxf>   (2026-11-30, decisions 2026-11-30 (2))"""
import sys, os, ezdxf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drawing_frames as frames, tool_gen as T

src, dst = sys.argv[1], sys.argv[2]
doc = ezdxf.readfile(src)
m = doc.modelspace()
for e in list(m):
    m.delete_entity(e)
frames.frame_B(frames.P(m), dict(spec={}, notes=[]), False)
doc.saveas(dst)
base = os.path.splitext(dst)[0]
T.render(doc, base + ".png", base + ".pdf")
print("ok", dst, len(m))

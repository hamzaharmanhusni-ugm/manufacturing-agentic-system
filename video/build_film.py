"""Writes the HyperFrames project in video/film from naskah timings (video/audio/s*.json).

Run after tts.py:  python video/build_film.py   then   cd video/film && npx hyperframes check / render
Scene clock: each voiceover starts 0.2 s after its scene starts; word times come from ElevenLabs."""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILM = HERE / "film"
W = {n: json.loads((HERE / "audio" / f"s{n}.json").read_text(encoding="utf-8")) for n in range(1, 8)}
LEAD, PAD = 0.2, 0.6
DUR = {n: round(W[n]["duration"] + LEAD + PAD, 2) for n in range(1, 8)}
DUR[7] = round(W[7]["duration"] + LEAD + 2.6, 2)  # room for the title card
START, t = {}, 0.0
for n in range(1, 8):
    START[n], t = round(t, 2), t + DUR[n]
TOTAL = round(t, 2)


def at(n, i):
    """Scene-local time of word i in scene n."""
    return round(LEAD + W[n]["words"][i]["s"], 2)


FONTS = """
@font-face{font-family:"Fraunces";src:url("assets/fonts/Fraunces.ttf");font-weight:100 900;}
@font-face{font-family:"Archivo";src:url("assets/fonts/Archivo.ttf");font-weight:100 900;}
#root{position:absolute;inset:0;background:#0c2233;font-family:"Archivo",sans-serif;color:#fff;overflow:hidden;}
.vp{position:absolute;left:240px;top:64px;width:1440px;height:810px;border-radius:16px;overflow:hidden;
    background:#eef2f6;box-shadow:0 30px 80px rgba(0,0,0,.45),0 0 0 1px rgba(255,255,255,.08);}
.cam{position:absolute;left:0;top:0;width:1600px;height:950px;transform-origin:0 0;}
.cam img{position:absolute;left:0;top:0;width:1600px;height:950px;}
.ring{position:absolute;border:3px solid #0f766e;border-radius:10px;box-shadow:0 0 0 4px rgba(15,118,110,.18);opacity:0;}
.ring.red{border-color:#dc2626;box-shadow:0 0 0 4px rgba(220,38,38,.18);}
.chip{position:absolute;padding:12px 20px;border-radius:12px;background:#fff;color:#0c2233;font-size:28px;font-weight:600;
      box-shadow:0 12px 30px rgba(0,0,0,.3);opacity:0;}
.chip i{display:inline-block;width:14px;height:14px;border-radius:50%;background:#dc2626;margin-right:12px;font-style:normal;}
"""

CAM_JS = "const cam=c=>{const s=1440/c.w;return{x:-c.x*s,y:-c.y*s,scale:s};};"


def scene(sid, body, js, n):
    return f"""<template>
<style>{FONTS}</style>
<div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
{body}
</div>
<script>
{CAM_JS}
const tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{sid}"] = tl;
</script>
</template>
"""


def shot(prefix, img, rings=""):
    return f'<div class="vp" id="{prefix}-vp"><div class="cam" id="{prefix}-cam"><img src="assets/img/{img}" alt="">{rings}</div></div>'


def ring(rid, x, y, w, h, red=False):
    return f'<div class="ring{" red" if red else ""}" id="{rid}" style="left:{x - 8}px;top:{y - 8}px;width:{w + 16}px;height:{h + 16}px"></div>'


def moves(cid, steps):
    """steps: [(time, duration, crop)], first one is the opening frame."""
    out, prev = [], steps[0][2]
    out.append(f'tl.fromTo("#{cid}", cam({json.dumps(prev)}), {{...cam({json.dumps(prev)}), duration:0.01}}, 0);')
    for tm, d, c in steps[1:]:
        out.append(f'tl.fromTo("#{cid}", cam({json.dumps(prev)}), {{...cam({json.dumps(c)}), duration:{d}, ease:"power2.inOut"}}, {tm});')
        prev = c
    return "\n".join(out)


def char(cid, name, start, dur, left, top, height, rate=1.0):
    """Keyed character cutout (WebM with alpha). The wrapper moves; the video carries the timing."""
    return (f'<div id="{cid}" style="position:absolute;left:{left}px;top:{top}px;height:{height}px;opacity:0">'
            f'<video id="{cid}-v" class="clip" src="assets/char/char-{name}.webm" data-start="{start}" data-duration="{dur}" '
            f'data-playback-rate="{rate}" data-track-index="2" muted playsinline style="height:100%;display:block"></video></div>')


def enter(sel, tm, dx=80):
    return f'tl.fromTo("{sel}", {{opacity:0, x:{dx}}}, {{opacity:1, x:0, duration:0.5, ease:"power3.out"}}, {tm});'


def show(sel, tm, d=0.35):
    return f'tl.fromTo("{sel}", {{opacity:0, scale:1.06}}, {{opacity:1, scale:1, duration:{d}, ease:"power3.out"}}, {tm});'


def fade_in(sel):
    return f'tl.fromTo("{sel}", {{opacity:0, y:24}}, {{opacity:1, y:0, duration:0.5, ease:"power3.out"}}, 0);'


S = {}

# 1 Pembuka: the real map, then the critical plant
S["s1"] = scene("s1", shot("s1", "map.png", ring("s1-r", 700, 655, 36, 36, red=True)) +
                '<div class="chip" id="s1-chip" style="left:282px;top:104px"><i></i>PP C: stok habis dalam 1,2 hari</div>' +
                char("s1-c", "pusing", round(at(1, 13) - 0.2, 2), round(DUR[1] - at(1, 13) + 0.2, 2), 1160, 330, 540),
                "\n".join([
                           moves("s1-cam", [(0, 0, {"x": 380, "y": 400, "w": 840}),
                                            (0.2, 3.2, {"x": 420, "y": 420, "w": 755}),
                                            (at(1, 9) - 0.1, 1.1, {"x": 478, "y": 540, "w": 480})]),
                           show("#s1-r", at(1, 11)), show("#s1-chip", at(1, 11) + 0.2),
                           f'tl.to("#s1-vp",{{opacity:0.45,duration:0.4}},{round(at(1, 13) - 0.2, 2)});',
                           enter("#s1-c", round(at(1, 13) - 0.2, 2))]), 1)

# 2 Masalah: the old way, struck through
words2 = [("spreadsheet", at(2, 9)), ("telepon", at(2, 10)), ("perkiraan", at(2, 12))]
body2 = ['<div id="s2-p" style="position:absolute;left:200px;top:110px;width:640px;height:760px;border-radius:24px;background:#eef2f6;opacity:0"></div>',
         char("s2-c", "sibuk", 0.1, 5.85, 276, 150, 640, 0.85),
         '<div id="s2-q" style="position:absolute;left:960px;top:200px;font-size:40px;color:#b9cddb;opacity:0">Kapal mana berangkat ke mana?</div>']
js2 = ['tl.fromTo("#s2-p",{opacity:0,y:30},{opacity:1,y:0,duration:0.5,ease:"power3.out"},0);', enter("#s2-c", 0.1, -60),
       'tl.fromTo("#s2-q",{opacity:0,y:16},{opacity:1,y:0,duration:0.5,ease:"power3.out"},0.3);']
for i, (w, tm) in enumerate(words2):
    top = 320 + i * 150
    body2.append(f'<div id="s2-w{i}" style="position:absolute;left:960px;top:{top}px;opacity:0">'
                 f'<span style="position:relative;display:inline-block;font-family:Fraunces,serif;font-weight:600;font-size:120px;line-height:1.1">{w}'
                 f'<span id="s2-x{i}" style="position:absolute;left:-12px;right:-12px;top:54%;height:8px;background:#dc2626;border-radius:4px;transform-origin:0 50%"></span></span></div>')
    js2.append(f'tl.fromTo("#s2-w{i}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.35,ease:"power3.out"}},{tm});')
    js2.append(f'tl.fromTo("#s2-x{i}",{{scaleX:0}},{{scaleX:1,duration:0.3,ease:"power2.out"}},{round(DUR[2] - 0.9 + i * 0.12, 2)});')
S["s2"] = scene("s2", "\n".join(body2), "\n".join(js2), 2)

# 3 Sistem: one diagram that grows as it is named
ENT = [("MFG", "#60a5fa", "Produsen semen", "PostgreSQL · :8001", ["Stock Monitoring", "ML Forecasting", "Demand & Priority"], at(3, 6)),
       ("SHP", "#14b8a6", "Pelayaran", "MongoDB · :8002", ["Fleet Tracking", "Voyage Weather"], at(3, 8)),
       ("DST", "#f59e0b", "Distribusi", "SQLite · :8003", ["Distribution"], at(3, 9)),
       ("SUP", "#a78bfa", "Pemasok", "PostgreSQL · :8004", ["Procurement"], at(3, 11))]
t_agents = at(3, 12)
pill = lambda pid, txt: f'<div class="pill" id="{pid}"><b></b>{escape(txt)}</div>'
css3 = """<style>
.box{position:absolute;background:#12324a;border:1px solid #2a5878;border-radius:16px;padding:24px 26px;opacity:0;}
.box .tag{display:inline-block;font-size:24px;font-weight:700;padding:4px 10px;border-radius:6px;border:2px solid;}
.box h3{font-family:Fraunces,serif;font-weight:600;font-size:38px;margin:14px 0 4px;}
.box p{font-size:27px;color:#9fb8c9;margin:0 0 18px;}
.pill{display:flex;align-items:center;gap:10px;font-size:28px;color:#e8eef3;padding:9px 14px;margin-top:10px;border-radius:10px;
      background:rgba(255,255,255,.06);border:1px solid #2f5f7d;opacity:0;}
.pill b{width:10px;height:10px;border-radius:50%;background:#2dd4bf;}
.row{display:flex;gap:12px;} .row .pill{margin-top:0;}
</style>"""
body3 = [css3, '<svg width="1920" height="1080" style="position:absolute;left:0;top:0">']
js3 = [f'tl.fromTo("#s3-orch",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.5,ease:"power3.out"}},0.2);']
for i, (_, col, *_r) in enumerate(ENT):
    x = 140 + i * 420 + 190
    body3.append(f'<path id="s3-l{i}" d="M960 262 C960 370 {x} 340 {x} 450" stroke="#4b7a99" stroke-width="3" fill="none" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>')
body3.append('</svg>')
body3.append('<div class="box" id="s3-orch" style="left:560px;top:96px;width:800px">'
             '<span class="tag" style="color:#e8eef3;border-color:#e8eef3">GLB</span>'
             '<h3 style="display:inline-block;margin:0 0 0 16px;vertical-align:middle">Global Orchestrator</h3>'
             f'<div class="row" style="margin-top:18px">{pill("s3-g0", "Orchestrator")}{pill("s3-g1", "Dispatch Planner")}{pill("s3-g2", "Narrator")}</div></div>')
body3.append('<div id="s3-n" style="position:absolute;left:150px;top:110px;opacity:0"><div style="font-family:Fraunces,serif;font-weight:600;font-size:120px;line-height:1">10</div>'
             '<div style="font-size:30px;color:#b9cddb">agent</div></div>')
agent_ids = ["s3-g0", "s3-g1", "s3-g2"]
for i, (tag, col, name, db, agents, tm) in enumerate(ENT):
    pills = "".join(pill(f"s3-a{i}{k}", a) for k, a in enumerate(agents))
    body3.append(f'<div class="box" id="s3-b{i}" style="left:{140 + i * 420}px;top:450px;width:380px;height:370px">'
                 f'<span class="tag" style="color:{col};border-color:{col}">{tag}</span><h3>{name}</h3><p>{db}</p>{pills}</div>')
    agent_ids += [f"s3-a{i}{k}" for k in range(len(agents))]
    js3.append(f'tl.fromTo("#s3-l{i}",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.4,ease:"power2.out"}},{round(tm - 0.15, 2)});')
    js3.append(f'tl.fromTo("#s3-b{i}",{{opacity:0,y:24}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{tm});')
js3.append(f'tl.fromTo("#s3-n",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{t_agents});')
for k, a in enumerate(agent_ids):
    js3.append(f'tl.fromTo("#{a}",{{opacity:0,x:-10}},{{opacity:1,x:0,duration:0.25,ease:"power2.out"}},{round(t_agents + 0.15 + k * 0.12, 2)});')
S["s3"] = scene("s3", "\n".join(body3), "\n".join(js3), 3)

# 4 Jalur 1: sensor wakes agents, the map, then the alarm that already holds the answer
t_cut = at(4, 22) - 0.1
body4 = (shot("s4", "live.png", ring("s4-r", 912, 472, 38, 38, red=True)) +
         f'<div class="vp" id="s4b-vp" style="opacity:0"><div class="cam" id="s4b-cam"><img src="assets/img/control.png" alt="">'
         f'{ring("s4b-r", 349, 446, 1116, 54)}</div></div>')
js4 = "\n".join([fade_in("#s4-vp"),
                 moves("s4-cam", [(0, 0, {"x": 343, "y": 177, "w": 889}),
                                  (at(4, 13), 1.4, {"x": 343, "y": 230, "w": 620}),
                                  (at(4, 17), 1.4, {"x": 779, "y": 380, "w": 455})]),
                 show("#s4-r", at(4, 4)),
                 f'tl.fromTo("#s4b-vp",{{opacity:0}},{{opacity:1,duration:0.35,ease:"power2.out"}},{t_cut});',
                 moves("s4b-cam", [(0, 0, {"x": 343, "y": 300, "w": 1128}),
                                   (t_cut, 2.2, {"x": 343, "y": 410, "w": 780})]),
                 show("#s4b-r", at(4, 24)),
                 enter("#s4-c", round(at(4, 24) - 0.2, 2))])
body4 += char("s4-c", "ponsel", round(at(4, 24) - 0.2, 2), round(DUR[4] - at(4, 24) + 0.2, 2), 1340, 380, 700)
S["s4"] = scene("s4", body4, js4, 4)

# 5 Keputusan: plan, narrator, approval
body5 = shot("s5", "plan.png", ring("s5-r0", 352, 80, 1106, 112) + ring("s5-r1", 738, 427, 168, 30) + ring("s5-r2", 918, 427, 168, 30, red=True))
js5 = "\n".join([fade_in("#s5-vp"),
                 moves("s5-cam", [(0, 0, {"x": 343, "y": 20, "w": 1128}),
                                  (at(5, 10) - 0.1, 1.0, {"x": 330, "y": 225, "w": 420}),
                                  (at(5, 13) - 0.1, 1.0, {"x": 725, "y": 240, "w": 750})]),
                 show("#s5-r0", at(5, 5)),
                 f'tl.to("#s5-r0",{{opacity:0,duration:0.2}},{at(5, 10) - 0.2});',
                 show("#s5-r1", at(5, 14)), show("#s5-r2", at(5, 16)),
                 enter("#s5-c", round(at(5, 13) - 0.1, 2))])
body5 += char("s5-c", "meja", round(at(5, 13) - 0.1, 2), round(DUR[5] - at(5, 13) + 0.1, 2), 1300, 420, 460)
S["s5"] = scene("s5", body5, js5, 5)

# 6 Jalur 2: the chat
t6 = round(at(6, 5) - 0.15, 2)
body6 = (char("s6-c", "berpikir", 0.05, round(t6 + 0.4, 2), 480, 150, 720) +
         '<div id="s6-b" style="position:absolute;left:820px;top:300px;width:760px;padding:40px 48px;border-radius:28px;background:#fff;'
         'color:#0c2233;font-family:Fraunces,serif;font-weight:600;font-size:64px;line-height:1.2;opacity:0">'
         'Silo mana yang paling kritis?</div>' +
         shot("s6", "ask.png", ring("s6-r", 683, 533, 310, 22)).replace('class="vp"', 'class="vp" style="opacity:0"', 1))
js6 = "\n".join([enter("#s6-c", 0.05, -60),
                 'tl.fromTo("#s6-b",{opacity:0,y:20},{opacity:1,y:0,duration:0.45,ease:"power3.out"},0.35);',
                 f'tl.to(["#s6-c","#s6-b"],{{opacity:0,duration:0.3}},{t6});',
                 f'tl.fromTo("#s6-vp",{{opacity:0,y:24}},{{opacity:1,y:0,duration:0.45,ease:"power3.out"}},{t6});',
                 moves("s6-cam", [(0, 0, {"x": 600, "y": 160, "w": 900}),
                                  (t6, round(DUR[6] - t6 - 0.2, 2), {"x": 640, "y": 200, "w": 840})]),
                 show("#s6-r", at(6, 6))])
S["s6"] = scene("s6", body6, js6, 6)

# 7 Penutup: the principle, then the title card
lines = [("Kode memutuskan.", at(7, 0)), ("AI menjelaskan.", at(7, 2)), ("Manusia bertindak.", at(7, 4))]
body7 = []
js7 = []
for i, (txt, tm) in enumerate(lines):
    body7.append(f'<div id="s7-l{i}" style="position:absolute;left:0;right:0;top:{250 + i * 130}px;text-align:center;font-family:Fraunces,serif;font-weight:600;font-size:100px;opacity:0">{txt}</div>')
    js7.append(f'tl.fromTo("#s7-l{i}",{{opacity:0,y:26}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{tm});')
t_card = round(LEAD + W[7]["duration"] + 0.5, 2)
body7.append('<div id="s7-card" style="position:absolute;left:0;right:0;top:720px;text-align:center;opacity:0">'
             '<div style="width:80px;height:2px;background:#4b7a99;margin:0 auto 34px"></div>'
             '<div style="font-size:44px;font-weight:600">Manufacturing Agentic System</div>'
             '<div style="font-size:28px;color:#9fb8c9;margin-top:14px">Magister Kecerdasan Artifisial · Universitas Gadjah Mada · 2026</div></div>')
js7.append(f'tl.fromTo("#s7-card",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.6,ease:"power3.out"}},{t_card});')
S["s7"] = scene("s7", "\n".join(body7), "\n".join(js7), 7)

# Captions (scenes 2 and 7 already show their words on screen)
groups = []
for n in (1, 3, 4, 5, 6):
    cur = []
    for w in W[n]["words"]:
        cur.append(w)
        if w["w"][-1] in ",.?:" or len(cur) >= 6:
            groups.append((START[n] + LEAD + cur[0]["s"], START[n] + LEAD + cur[-1]["e"] + 0.25, " ".join(x["w"] for x in cur)))
            cur = []
    if cur:
        groups.append((START[n] + LEAD + cur[0]["s"], START[n] + LEAD + cur[-1]["e"] + 0.25, " ".join(x["w"] for x in cur)))
cap_body, cap_js = [], []
for i, (s, e, txt) in enumerate(groups):
    if i + 1 < len(groups):
        e = min(e, groups[i + 1][0] - 0.02)
    s, e = round(s, 2), round(e, 2)
    cap_body.append(f'<div class="cg" id="cg{i}">{escape(txt)}</div>')
    cap_js.append(f'tl.fromTo("#cg{i}",{{opacity:0,visibility:"visible"}},{{opacity:1,duration:0.12,ease:"power2.out"}},{s});'
                  f'tl.to("#cg{i}",{{opacity:0,duration:0.12,ease:"power2.in"}},{round(e - 0.12, 2)});'
                  f'tl.set("#cg{i}",{{opacity:0,visibility:"hidden"}},{e});')
(FILM / "compositions" / "captions.html").write_text(f"""<template>
<style>
@font-face{{font-family:"Archivo";src:url("assets/fonts/Archivo.ttf");font-weight:100 900;}}
#root{{position:absolute;inset:0;pointer-events:none;}}
.cg{{position:absolute;left:0;right:0;top:902px;text-align:center;font-family:"Archivo",sans-serif;font-size:40px;font-weight:500;
     color:#eef3f7;opacity:0;visibility:hidden;}}
</style>
<div id="root" data-composition-id="captions" data-width="1920" data-height="1080" data-layout-allow-caption-zone>
{chr(10).join(cap_body)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(cap_js)}
window.__timelines["captions"] = tl;
</script>
</template>
""", encoding="utf-8")

for sid, html in S.items():
    (FILM / "compositions" / f"{sid}.html").write_text(html, encoding="utf-8")

hosts = "\n".join(
    f'<div id="s{n}" data-composition-id="s{n}" data-composition-src="compositions/s{n}.html" data-start="{START[n]}" '
    f'data-duration="{DUR[n]}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>'
    for n in range(1, 8))
audio = "\n".join(
    f'<audio id="vo{n}" class="clip" src="assets/audio/s{n}.mp3" data-start="{round(START[n] + LEAD, 2)}" '
    f'data-duration="{W[n]["duration"]}" data-track-index="3" data-volume="1"></audio>'
    for n in range(1, 8))
# Music bed under the voice (0.13), sounds land one frame after their picture.
FX = {"sw1": (1.17, 2.6), "sw2": (0.705, 2.3), "sw3": (0.168, 0.45), "ui1": (0.016, 0.4), "ui2": (0.213, 0.4)}
cues = [(("sw1", "sw2", "sw3")[i % 3], START[n], 0.22) for i, n in enumerate(range(2, 8))]
pops = [(1, at(1, 11)), (4, at(4, 4)), (4, at(4, 24)), (5, at(5, 5)), (5, at(5, 14)), (5, at(5, 16)), (6, at(6, 6))]
cues += [(("ui1", "ui2")[i % 2], START[n] + tm, 0.35) for i, (n, tm) in enumerate(pops)]
audio += f'\n<audio id="bed" class="clip" src="assets/audio/music.mp3" data-start="0" data-duration="{TOTAL}" data-track-index="4" data-volume="0.13" data-fade-in="1" data-fade-out="2.5"></audio>'
for i, (f, tm, vol) in enumerate(cues):
    peak, dur = FX[f]
    audio += (f'\n<audio id="fx{i}" class="clip" src="assets/audio/{f}.mp3" data-start="{round(max(0, tm - peak + 0.033), 2)}" '
              f'data-duration="{dur}" data-track-index="5" data-volume="{vol}"></audio>')
(FILM / "index.html").write_text(f"""<!doctype html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box;}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:#0c2233;}}
#bg{{position:absolute;inset:0;background:#0c2233;}}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
<div id="bg"></div>
{hosts}
<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{TOTAL}"
     data-track-index="2" data-track-kind="captions" data-width="1920" data-height="1080" style="z-index:5"></div>
{audio}
</div>
<script>
window.__timelines["main"] = gsap.timeline({{ paused: true }});
</script>
</body>
</html>
""", encoding="utf-8")

# SRT next to the video
def ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
srt = []
k = 0
for n in range(1, 8):
    cur = []
    for w in W[n]["words"]:
        cur.append(w)
        if w["w"][-1] in ",.?:" or len(cur) >= 6:
            k += 1
            srt.append(f"{k}\n{ts(START[n] + LEAD + cur[0]['s'])} --> {ts(START[n] + LEAD + cur[-1]['e'] + 0.2)}\n{' '.join(x['w'] for x in cur)}\n")
            cur = []
    if cur:
        k += 1
        srt.append(f"{k}\n{ts(START[n] + LEAD + cur[0]['s'])} --> {ts(START[n] + LEAD + cur[-1]['e'] + 0.2)}\n{' '.join(x['w'] for x in cur)}\n")
(HERE / "video-pengantar.srt").write_text("\n".join(srt), encoding="utf-8")
print("total", TOTAL, "s;", len(groups), "caption groups;", START)

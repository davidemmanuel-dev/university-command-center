"""Draws the UniCommand 2.0 mockups (docs/design/unicommand-2.0/mockups) as HTML pages in this folder.
Run: python generate_mockups.py, then screenshot the .html files at 1440 px (laptop) and 390 px (phone).
All data in the pages is synthetic sample data."""
import re, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
logo=open(ROOT / 'server/accounts/static/accounts/brand/favicon.svg').read()
logo=re.sub(r'<title[^>]*>.*?</title>\s*','',logo).replace(' role="img" aria-labelledby="title"','').replace('<svg ','<svg class="logo" ',1)
TOK={'light':''':root{--bg:#F5F7F6;--surface:#FFFFFF;--raised:#F0F3F1;--ink:#101C18;--ink2:#3E4C47;--muted:#66756F;--line:#E2E8E5;--line2:#CCD6D1;
--brand:#0B4D3B;--brand-ink:#FFFFFF;--accent:#047857;--accent-soft:#E2F3EB;--progress:#10B981;--focus:#047857;
--danger:#B42318;--danger-soft:#FDECEA;--warn:#9A5B00;--warn-soft:#FDF1DC;--info:#1D4ED8;--info-soft:#E7EEFD;
--c1:#2563EB;--c2:#7C3AED;--c3:#0E9F8E;--c4:#D97706;--c5:#DB2777;--c6:#4D7C0F;--c7:#0E7490;--c8:#B45309;--shadow:0 1px 2px rgba(16,28,24,.05),0 1px 1px rgba(16,28,24,.03)}''',
'dark':''':root{--bg:#111111;--surface:#191919;--raised:#222222;--ink:#EDEDED;--ink2:#C9C9C9;--muted:#9B9B9B;--line:#2A2A2A;--line2:#383838;
--brand:#EDEDED;--brand-ink:#111111;--accent:#4CC38A;--accent-soft:rgba(76,195,138,.13);--progress:#3EAF7C;--focus:#4CC38A;
--danger:#F0716A;--danger-soft:rgba(240,113,106,.13);--warn:#E3A73F;--warn-soft:rgba(227,167,63,.13);--info:#7DA3F5;--info-soft:rgba(125,163,245,.13);
--c1:#6C95EE;--c2:#9C88E8;--c3:#45B3A4;--c4:#D7A245;--c5:#DC739F;--c6:#8FAE55;--c7:#55A9C4;--c8:#DB8A55;--shadow:none}
.side{background:#161616!important}
.next{background:#1C1F1D!important;border-color:#2C332F!important;color:var(--ink)!important;box-shadow:inset 3px 0 0 var(--accent)}
.next .lbl{color:var(--accent)!important}.next p{color:var(--ink2)!important}
.next .btn.p{background:#EDEDED!important;color:#111!important}.next .btn.s{color:var(--ink)!important;border-color:var(--line2)!important}
.next .then span{background:var(--raised)!important;color:var(--ink2)!important}
.av{background:#2E7D59!important}
.day.today{background:rgba(76,195,138,.07)!important}'''}
BASE='''*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font:14px/1.5 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
.logo{width:28px;height:28px;display:block}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
.ch{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid var(--line)}
.ch h2{font-size:14.5px;font-weight:650;letter-spacing:-.005em}.ch .m{font-size:12.5px;color:var(--muted)}.ch a{font-size:12.5px;color:var(--accent);font-weight:600}
.lbl{font-size:12px;color:var(--muted);font-weight:500}
.btn{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 13px;border-radius:8px;font-weight:600;font-size:13px;border:1px solid transparent;white-space:nowrap}
.btn.p{background:var(--brand);color:var(--brand-ink)}.btn.s{background:var(--surface);color:var(--ink);border-color:var(--line2)}.btn.g{color:var(--ink2)}
.kbd{font-size:11px;color:var(--muted);border:1px solid var(--line2);border-radius:5px;padding:0 5px}
.tag{display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:600;padding:2px 8px;border-radius:999px;white-space:nowrap}
.t-red{background:var(--danger-soft);color:var(--danger)}.t-warn{background:var(--warn-soft);color:var(--warn)}.t-ok{background:var(--accent-soft);color:var(--accent)}.t-info{background:var(--info-soft);color:var(--info)}.t-n{background:var(--raised);color:var(--muted)}
.cdot{display:inline-block;width:8px;height:8px;border-radius:3px;background:var(--c);flex:none}
.sample{position:fixed;right:14px;top:12px;font-size:11px;font-weight:600;color:var(--warn);background:var(--warn-soft);border-radius:999px;padding:3px 10px}
'''
def gauge(size,val=4.67,mx=5.0,first=4.5):
    r=size/2-12; cx=size/2; cy=size/2
    def pt(v,rr=r):
        a=math.pi*(1-v/mx); return cx+rr*math.cos(a), cy-rr*math.sin(a)
    x0,y0=pt(0);x1,y1=pt(mx);xv,yv=pt(val);fx,fy=pt(first,r+9);fx2,fy2=pt(first,r-9)
    return f'''<svg viewBox="0 0 {size} {size/2+8}" width="{size}" height="{size/2+8}" aria-hidden="true">
<path d="M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}" fill="none" stroke="var(--raised)" stroke-width="12" stroke-linecap="round"/>
<path d="M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {xv:.1f} {yv:.1f}" fill="none" stroke="var(--progress)" stroke-width="12" stroke-linecap="round"/>
<line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx2:.1f}" y2="{fy2:.1f}" stroke="var(--ink)" stroke-width="2"/></svg>'''
def spark(w,h,vals=(4.56,4.70,4.74),lo=4.0,hi=5.0):
    xs=[6+i*(w-12)/(len(vals)-1) for i in range(len(vals))]; ys=[4+(hi-v)/(hi-lo)*(h-8) for v in vals]
    d='M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in zip(xs,ys)); fl=4+(hi-4.5)/(hi-lo)*(h-8)
    return f'''<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true"><line x1="0" x2="{w}" y1="{fl:.1f}" y2="{fl:.1f}" stroke="var(--line2)" stroke-dasharray="3 4"/>
<path d="{d}" fill="none" stroke="var(--progress)" stroke-width="2.5" stroke-linejoin="round"/>{''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="var(--surface)" stroke="var(--progress)" stroke-width="2"/>' for x,y in zip(xs,ys))}</svg>'''
NAV=[('Home',True),('Results',False),('Courses',False),('Planner',False),('Study',False)]
def sidebar(active='Home'):
    items=''.join(f'<a class="{"on" if n==active else ""}"><span class="ni"></span>{n}{"<span class=k>G "+n[0]+"</span>" if False else ""}</a>' for n,_ in NAV)
    return f'''<aside class="side"><div class="brand">{logo}<b>UniCommand</b></div>
<button class="search"><span>Search notes, courses…</span><span class="kbd">Ctrl K</span></button>
<nav>{items}</nav>
<p class="grp">Courses this semester</p>
<nav class="courses"><a><span class="cdot" style="--c:var(--c1)"></span>CSC 201</a><a><span class="cdot" style="--c:var(--c2)"></span>MTH 202</a><a><span class="cdot" style="--c:var(--c3)"></span>CSC 205</a><a><span class="cdot" style="--c:var(--c4)"></span>GST 211</a><a><span class="cdot" style="--c:var(--c5)"></span>STA 201</a></nav>
<div class="foot"><a class="pro">UniCommand Pro <span class="tag t-ok">Soon</span></a><div class="me"><span class="av">T</span><div><b>Tolu A.</b><small>200 Level · CSC</small></div><span class="gear">⚙</span></div></div></aside>'''
SHELL='''.app{display:grid;grid-template-columns:240px minmax(0,1fr);min-height:100vh}
.side{background:var(--surface);border-right:1px solid var(--line);padding:16px 12px;display:flex;flex-direction:column;gap:6px;position:relative}
.brand{display:flex;gap:9px;align-items:center;padding:4px 8px 10px}.brand b{font-size:15.5px;font-weight:750}
.search{display:flex;justify-content:space-between;align-items:center;height:34px;border-radius:8px;border:1px solid var(--line);background:var(--raised);padding:0 10px;color:var(--muted);font:inherit;font-size:12.5px;margin-bottom:8px}
.side nav{display:grid;gap:1px}.side nav a{display:flex;align-items:center;gap:10px;height:34px;padding:0 10px;border-radius:8px;color:var(--ink2);font-weight:550;font-size:13.5px}
.side nav a.on{background:var(--accent-soft);color:var(--ink);font-weight:650}
.ni{width:16px;height:16px;border-radius:5px;border:1.7px solid currentColor;opacity:.7}.side nav a.on .ni{opacity:1;border-color:var(--accent)}
.grp{font-size:11.5px;color:var(--muted);font-weight:600;padding:14px 10px 4px}
.courses a{height:30px!important;font-size:13px!important}
.foot{margin-top:auto;display:grid;gap:8px}.pro{display:flex;justify-content:space-between;align-items:center;padding:9px 10px;border-radius:8px;border:1px dashed var(--line2);font-weight:600;font-size:13px}
.me{display:flex;gap:10px;align-items:center;padding:8px 6px;border-top:1px solid var(--line)}
.av{width:30px;height:30px;border-radius:50%;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:700;font-size:12.5px}
.me b{display:block;font-size:13px}.me small{font-size:11.5px;color:var(--muted)}.gear{margin-left:auto;color:var(--muted)}
main{padding:22px 30px 34px;display:grid;gap:16px;align-content:start;max-width:1260px}
.pagehead{display:flex;justify-content:space-between;align-items:flex-end;gap:16px}
.pagehead h1{font-size:24px;font-weight:700;letter-spacing:-.02em;line-height:1.2}.pagehead p{color:var(--muted);font-size:13.5px;margin-top:2px}
.pagehead .acts{display:flex;gap:8px}
'''
def dashboard(theme):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{TOK[theme]}{BASE}{SHELL}
.top{{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:16px}}
.next{{padding:20px 22px;display:flex;flex-direction:column;gap:10px;background:var(--brand);border-color:var(--brand);color:#fff}}
.next .lbl{{color:#A7DCC6}}.next h2{{font-size:21px;font-weight:700;letter-spacing:-.015em;line-height:1.3}}
.next p{{color:#CFEADF;font-size:13.5px}}.next .btn.p{{background:#fff;color:#0B4D3B}}.next .btn.s{{background:transparent;color:#fff;border-color:rgba(255,255,255,.35)}}
.then{{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}}.then span{{font-size:12.5px;background:rgba(255,255,255,.1);border-radius:7px;padding:5px 9px;color:#E1F3EA}}
.perf{{padding:16px 18px;display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 16px;align-items:center}}
.gw{{position:relative;width:170px}}.gw .v{{position:absolute;left:0;right:0;top:44px;text-align:center}}.gw .v b{{display:block;font-size:34px;font-weight:750;letter-spacing:-.03em;line-height:1}}.gw .v small{{font-size:11.5px;color:var(--muted)}}
.perf .std b{{font-size:15px}}.perf .std p{{font-size:12.5px;color:var(--muted);margin-top:2px}}
.perf .need{{grid-column:1/-1;margin-top:8px;padding:9px 12px;border-radius:9px;background:var(--accent-soft);color:var(--accent);font-size:12.5px}}
.mid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr);gap:16px}}
.list{{list-style:none}}.list li{{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 18px;border-top:1px solid var(--line)}}.list li:first-child{{border-top:0}}
.list b{{display:block;font-size:13.5px;font-weight:600}}.list small{{font-size:12px;color:var(--muted)}}.list time{{font-size:12.5px;font-weight:650;color:var(--ink2);width:42px}}
.bar{{width:3px;align-self:stretch;border-radius:2px;background:var(--c)}}
.prog{{padding:16px 18px;display:grid;gap:12px}}.pr{{display:grid;gap:5px}}.pr div{{display:flex;justify-content:space-between;font-size:12.5px}}.pr div b{{font-weight:600}}
.track{{height:7px;border-radius:999px;background:var(--raised);overflow:hidden}}.track i{{display:block;height:100%;border-radius:999px;background:var(--c,var(--progress))}}
.week{{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:1px;background:var(--line)}}
.day{{background:var(--surface);padding:10px 10px 12px;min-height:118px;display:flex;flex-direction:column;gap:5px}}
.day p{{font-size:12px;color:var(--muted)}}.day p b{{color:var(--ink);font-weight:650}}.day.today{{background:var(--accent-soft)}}.day.today p b{{color:var(--accent)}}
.ev{{font-size:11.5px;line-height:1.3;padding:5px 7px;border-radius:6px;background:var(--raised);border-left:3px solid var(--c);color:var(--ink2)}}.ev b{{display:block;color:var(--ink);font-weight:600}}
.ev.due{{background:transparent;border:1px dashed var(--c);border-left:3px solid var(--c)}}.ev.late{{background:var(--danger-soft);border-left-color:var(--danger)}}
.tools{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;padding:14px 18px}}
.tool{{display:flex;gap:10px;align-items:center;padding:11px 12px;border-radius:10px;border:1px solid var(--line)}}.tool i{{width:30px;height:30px;border-radius:8px;background:var(--accent-soft);color:var(--accent);display:grid;place-items:center;font-style:normal;font-weight:750;font-size:13px}}
.tool b{{display:block;font-size:13px}}.tool small{{font-size:11.5px;color:var(--muted)}}
</style></head><body><div class="app">{sidebar()}
<main><div class="pagehead"><div><h1>Good morning, Tolu</h1><p>Wednesday 16 December · Second semester, week 9 · Exams in 23 days</p></div>
<div class="acts"><a class="btn s">+ Course</a><a class="btn p">+ Assignment</a></div></div>
<div class="top">
<section class="card next"><p class="lbl">YOUR NEXT STEP</p><h2>Submit Lab report 3 for CSC 201. It was due on Monday.</h2>
<p>Late work often still counts. Mark it done once you hand it in, and your progress updates everywhere.</p>
<div style="display:flex;gap:8px"><a class="btn p">Mark as done</a><a class="btn s">Open assignment</a><a class="btn s" style="border:0;color:#CFEADF">Snooze until tonight</a></div>
<div class="then"><span>Then · Problem set 5, MTH 202 · due tomorrow</span><span>Then · Revise binary trees (study plan)</span></div></section>
<section class="card"><div class="ch"><h2>Academic standing</h2><a>Results →</a></div>
<div class="perf"><div class="gw">{gauge(170)}<div class="v"><b>4.67</b><small>CGPA / 5.00</small></div></div>
<div class="std"><span class="tag t-ok">First Class</span><p style="margin-top:8px"><b style="color:var(--ink)">+0.17</b> above the 4.50 line</p><div style="margin-top:8px;display:flex;align-items:center;gap:8px">{spark(110,34)}<small class="lbl">3 semesters</small></div></div>
<p class="need"><b>Keep a semester GPA of 3.92+</b> across this semester's 14 units to stay First Class.</p></div></section>
</div>
<div class="mid">
<section class="card"><div class="ch"><h2>Today</h2><span class="m">2 classes</span></div><ul class="list">
<li><span class="bar" style="--c:var(--c1)"></span><div><b>CSC 201 · Lecture</b><small>08:00–10:00 · LT2</small></div><span class="tag t-ok">Now</span></li>
<li><span class="bar" style="--c:var(--c2)"></span><div><b>MTH 202 · Tutorial</b><small>14:00–15:00 · Room B12</small></div><span class="tag t-n">In 5 h</span></li>
<li><span class="bar" style="--c:var(--accent)"></span><div><b>Study: binary trees</b><small>Evening · CSC 201 plan</small></div><span class="tag t-n">Planned</span></li></ul></section>
<section class="card"><div class="ch"><h2>Upcoming assignments</h2><a>All →</a></div><ul class="list">
<li><span class="bar" style="--c:var(--danger)"></span><div><b>Lab report 3</b><small>CSC 201 · was due Mon 14</small></div><span class="tag t-red">2 days late</span></li>
<li><span class="bar" style="--c:var(--c2)"></span><div><b>Problem set 5</b><small>MTH 202 · Thu 17 · High priority</small></div><span class="tag t-warn">Tomorrow</span></li>
<li><span class="bar" style="--c:var(--c4)"></span><div><b>Reading summary</b><small>GST 211 · Sat 19</small></div><span class="tag t-n">3 days</span></li></ul></section>
<section class="card"><div class="ch"><h2>Study progress</h2><a>Study plans →</a></div><div class="prog">
<div class="pr"><div><b>Exam revision plan</b><span>9 / 21 topics</span></div><div class="track"><i style="width:43%"></i></div></div>
<div class="pr" style="--c:var(--c1)"><div><b><span class="cdot" style="--c:var(--c1)"></span> CSC 201</b><span>5 / 8</span></div><div class="track"><i style="width:62%"></i></div></div>
<div class="pr" style="--c:var(--c2)"><div><b><span class="cdot" style="--c:var(--c2)"></span> MTH 202</b><span>3 / 7</span></div><div class="track"><i style="width:43%"></i></div></div>
<div class="pr" style="--c:var(--c3)"><div><b><span class="cdot" style="--c:var(--c3)"></span> CSC 205</b><span>1 / 6</span></div><div class="track"><i style="width:17%"></i></div></div></div></section>
</div>
<section class="card"><div class="ch"><h2>This week</h2><span class="m"><span class="tag t-red">1 late</span> <span class="tag t-warn">2 due</span> <span class="tag t-n">6 classes</span></span></div>
<div class="week">
<div class="day"><p><b>Mon</b> 14</p><div class="ev" style="--c:var(--c1)"><b>CSC 201</b>08:00 Lecture</div></div>
<div class="day"><p><b>Tue</b> 15</p><div class="ev" style="--c:var(--c2)"><b>MTH 202</b>14:00 Tutorial</div><div class="ev late" style="--c:var(--danger)"><b>Lab report 3</b>Overdue</div></div>
<div class="day today"><p><b>Wed</b> 16 · Today</p><div class="ev" style="--c:var(--c1)"><b>CSC 201</b>08:00 Lecture</div><div class="ev" style="--c:var(--c2)"><b>MTH 202</b>14:00 Tutorial</div></div>
<div class="day"><p><b>Thu</b> 17</p><div class="ev due" style="--c:var(--c2)"><b>Problem set 5</b>Due 23:59</div></div>
<div class="day"><p><b>Fri</b> 18</p><div class="ev" style="--c:var(--c3)"><b>CSC 205</b>10:00 Lecture</div></div>
<div class="day"><p><b>Sat</b> 19</p><div class="ev due" style="--c:var(--c4)"><b>Reading summary</b>Due 12:00</div></div>
<div class="day"><p><b>Sun</b> 20</p></div></div></section>
<section class="card"><div class="ch"><h2>Study centre</h2><span class="m">6 of 10 AI requests left today</span></div><div class="tools">
<div class="tool"><i>Q</i><div><b>Quiz</b><small>5–20 questions, Easy to Exam</small></div></div>
<div class="tool"><i>F</i><div><b>Flashcards</b><small>From your notes</small></div></div>
<div class="tool"><i>S</i><div><b>Summary</b><small>Key points, no outside facts</small></div></div>
<div class="tool"><i>M</i><div><b>Mistake bank</b><small>14 questions to retry</small></div></div></div></section>
</main></div><span class="sample">Sample data</span></body></html>'''
def results(theme):
    rows=[('CSC 201','Data Structures','c1',3,'A',5),('MTH 201','Calculus II','c2',3,'A',5),('CSC 203','Discrete Structures','c3',3,'B',4),
          ('STA 201','Probability','c5',3,'A',5),('GST 201','Nigerian Peoples & Culture','c4',2,'A',5),('CSC 207','Computer Architecture','c6',3,'A',5),('PHY 201','Electricity','c7',2,'B',4)]
    tu=sum(r[3] for r in rows); tp=sum(r[3]*r[5] for r in rows); gpa=tp/tu
    trs=''.join(f'<tr><td><span class="cdot" style="--c:var(--{c})"></span> <b>{code}</b></td><td>{t}</td><td class="r">{u}</td><td class="c"><span class="gr g{g}">{g}</span></td><td class="r">{p}</td><td class="r">{u*p}</td></tr>' for code,t,c,u,g,p in rows)
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{TOK[theme]}{BASE}{SHELL}
.tabs{{display:flex;gap:4px;border-bottom:1px solid var(--line)}}.tabs a{{padding:9px 12px;font-weight:600;font-size:13.5px;color:var(--muted);border-bottom:2px solid transparent;margin-bottom:-1px}}.tabs a.on{{color:var(--ink);border-bottom-color:var(--accent)}}
.grid{{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:16px;align-items:start}}
.slip{{overflow:hidden}}.sh{{display:flex;justify-content:space-between;align-items:flex-start;padding:18px 20px;border-bottom:2px solid var(--ink)}}
.sh h2{{font-family:"Bitstream Charter",Georgia,serif;font-size:21px;font-weight:700}}.sh p{{font-size:12.5px;color:var(--muted)}}
.semsel{{display:flex;gap:6px;padding:12px 20px;border-bottom:1px solid var(--line)}}.semsel a{{font-size:12.5px;font-weight:600;padding:5px 10px;border-radius:999px;border:1px solid var(--line2);color:var(--ink2)}}.semsel a.on{{background:var(--ink);color:var(--surface);border-color:var(--ink)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th{{font-size:11.5px;color:var(--muted);font-weight:600;text-align:left;padding:9px 20px;border-bottom:1px solid var(--line)}}td{{padding:9px 20px;border-bottom:1px solid var(--line)}}
.r{{text-align:right}}.c{{text-align:center}}
.gr{{display:inline-grid;place-items:center;width:26px;height:22px;border-radius:6px;font-weight:700;font-size:12px}}.gA{{background:var(--accent-soft);color:var(--accent)}}.gB{{background:var(--info-soft);color:var(--info)}}
tfoot td{{font-weight:700;border-bottom:0;background:var(--raised)}}
.tot{{display:grid;grid-template-columns:repeat(3,1fr) auto;gap:16px;align-items:center;padding:16px 20px}}
.tot div small{{display:block;font-size:11.5px;color:var(--muted)}}.tot div b{{font-size:26px;font-weight:750;letter-spacing:-.02em}}
.stamp{{transform:rotate(-7deg);border:2.5px solid var(--info);outline:1px solid var(--info);outline-offset:3px;color:var(--info);padding:6px 12px 5px;text-align:center;border-radius:4px}}.stamp b{{display:block;font-size:15px;font-weight:800;letter-spacing:.06em}}.stamp i{{font-style:normal;font-size:9px;font-weight:700;letter-spacing:.14em}}
.side2{{display:grid;gap:16px}}
.hist{{padding:14px 18px}}
.wi{{padding:14px 18px;display:grid;gap:10px}}.wi .row{{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;font-size:13px}}
.seg{{display:flex;border:1px solid var(--line2);border-radius:8px;overflow:hidden}}.seg span{{width:28px;text-align:center;font-weight:650;font-size:12px;padding:4px 0;color:var(--muted)}}.seg span.on{{background:var(--accent);color:var(--surface)}}
.res{{padding:12px 14px;border-radius:10px;background:var(--accent-soft);color:var(--accent);font-size:13px}}.res b{{font-size:20px}}
.scale{{padding:12px 18px;font-size:12.5px;color:var(--muted);display:flex;justify-content:space-between;align-items:center}}
</style></head><body><div class="app">{sidebar('Results')}
<main><div class="pagehead"><div><h1>Results</h1><p>Your saved grades only. Predictions are kept separate and never change your record.</p></div>
<div class="acts"><a class="btn s">Grading scale: 5‑point ▾</a><a class="btn p">↓ Download statement</a></div></div>
<nav class="tabs"><a class="on">Statement of result</a><a>CGPA calculator</a><a>What-if simulator</a><a>Target planner</a><a>History</a></nav>
<div class="grid"><section class="card slip"><div class="sh"><div><h2>Statement of result</h2><p>Tolu A. · Computer Science · 200 Level</p></div><div class="stamp"><b>FIRST CLASS</b><i>ON CURRENT RESULTS</i></div></div>
<div class="semsel"><a>100 L · 1st</a><a>100 L · 2nd</a><a class="on">200 L · 1st</a><a>200 L · 2nd (in progress)</a></div>
<table><thead><tr><th>Code</th><th>Course title</th><th class="r">Units</th><th class="c">Grade</th><th class="r">Points</th><th class="r">Unit × points</th></tr></thead><tbody>{trs}</tbody>
<tfoot><tr><td colspan="2">Semester total</td><td class="r">{tu}</td><td></td><td></td><td class="r">{tp}</td></tr></tfoot></table>
<div class="tot"><div><small>Semester GPA</small><b>{gpa:.2f}</b></div><div><small>CGPA (3 semesters)</small><b style="color:var(--accent)">4.67</b></div><div><small>Total units</small><b>57</b></div><a class="btn s">+ Add course</a></div></section>
<div class="side2"><section class="card"><div class="ch"><h2>GPA history</h2><span class="m">First Class line 4.50</span></div><div class="hist">{spark(330,110)}<div style="display:flex;justify-content:space-between;font-size:11.5px;color:var(--muted);margin-top:4px"><span>100 L 1st · 4.56</span><span>100 L 2nd · 4.70</span><span>200 L 1st · {gpa:.2f}</span></div></div></section>
<section class="card"><div class="ch"><h2>What if… (this semester)</h2><a>Full simulator →</a></div><div class="wi">
<div class="row"><span><span class="cdot" style="--c:var(--c1)"></span> CSC 202 · 3 u</span><span class="seg"><span class="on">A</span><span>B</span><span>C</span><span>D</span></span></div>
<div class="row"><span><span class="cdot" style="--c:var(--c2)"></span> MTH 202 · 3 u</span><span class="seg"><span>A</span><span class="on">B</span><span>C</span><span>D</span></span></div>
<div class="row"><span><span class="cdot" style="--c:var(--c3)"></span> CSC 205 · 3 u</span><span class="seg"><span>A</span><span class="on">B</span><span>C</span><span>D</span></span></div>
<div class="res">New CGPA would be <b>4.62</b>, still First Class. <br><small>Nothing is saved.</small></div></div></section>
<p class="card scale"><span>5‑point scale · A 5, B 4, C 3, D 2, E 1, F 0 · class bands set by you</span><a class="btn g">Edit</a></p></div></div>
</main></div><span class="sample">Sample data</span></body></html>'''
def phone(theme):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{TOK[theme]}{BASE}
body{{width:390px}}.top{{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:var(--surface);border-bottom:1px solid var(--line)}}.top .b{{display:flex;gap:8px;align-items:center;font-weight:750;font-size:15px}}
.av{{width:30px;height:30px;border-radius:50%;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:700;font-size:12px}}
main{{padding:14px 12px 100px;display:grid;gap:12px}}h1{{font-size:21px;font-weight:700;letter-spacing:-.02em;padding:0 4px}}.sub{{font-size:12.5px;color:var(--muted);padding:0 4px;margin-top:-8px}}
.next{{background:var(--brand);border-color:var(--brand);color:#fff;padding:16px;display:grid;gap:8px}}.next .lbl{{color:#A7DCC6}}.next h2{{font-size:17px;line-height:1.3;font-weight:700}}.next .btn{{justify-content:center;height:38px}}.next .btn.p{{background:#fff;color:#0B4D3B}}
.perf{{display:grid;grid-template-columns:auto 1fr;gap:12px;align-items:center;padding:14px 16px}}.gw{{position:relative;width:130px}}.gw .v{{position:absolute;left:0;right:0;top:32px;text-align:center}}.gw b{{display:block;font-size:26px;font-weight:750;letter-spacing:-.03em;line-height:1}}.gw small{{font-size:10.5px;color:var(--muted)}}
.list{{list-style:none}}.list li{{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 16px;border-top:1px solid var(--line)}}.list li:first-child{{border-top:0}}.list b{{display:block;font-size:13.5px;font-weight:600}}.list small{{font-size:12px;color:var(--muted)}}
.bar{{width:3px;height:30px;border-radius:2px;background:var(--c)}}
.wk{{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;padding:10px 12px}}.wk div{{text-align:center;padding:6px 0;border-radius:8px;font-size:11px;color:var(--muted)}}.wk div b{{display:block;color:var(--ink);font-size:12.5px}}.wk .t{{background:var(--accent-soft)}}.wk .t b{{color:var(--accent)}}
.wk i{{display:flex;justify-content:center;gap:2px;margin-top:4px;height:6px}}.wk i span{{width:5px;height:5px;border-radius:50%;background:var(--c)}}
.tabs{{position:fixed;left:0;right:0;bottom:0;background:var(--surface);border-top:1px solid var(--line);display:grid;grid-template-columns:repeat(5,1fr);padding:6px 6px 16px}}
.tabs a{{text-align:center;font-size:11px;font-weight:600;color:var(--muted);padding:6px 0}}.tabs a i{{display:block;margin:0 auto 3px;width:20px;height:20px;border-radius:6px;border:1.8px solid currentColor}}.tabs a.on{{color:var(--accent)}}
</style></head><body><div class="top"><span class="b">{logo}UniCommand</span><span class="av">T</span></div>
<main><h1>Good morning, Tolu</h1><p class="sub">Wed 16 Dec · Exams in 23 days</p>
<section class="card next"><p class="lbl">YOUR NEXT STEP</p><h2>Submit Lab report 3 (CSC 201). It was due Monday.</h2><a class="btn p">Mark as done</a></section>
<section class="card"><div class="perf"><div class="gw">{gauge(130)}<div class="v"><b>4.67</b><small>CGPA / 5.00</small></div></div><div><span class="tag t-ok">First Class</span><p style="font-size:12.5px;color:var(--muted);margin-top:6px">Keep <b style="color:var(--ink)">3.92+</b> this semester to stay there.</p></div></div></section>
<section class="card"><div class="ch"><h2>This week</h2><span class="m">1 late · 2 due</span></div>
<div class="wk"><div><b>M</b>14<i><span style="--c:var(--c1)"></span></i></div><div><b>T</b>15<i><span style="--c:var(--c2)"></span><span style="--c:var(--danger)"></span></i></div><div class="t"><b>W</b>16<i><span style="--c:var(--c1)"></span><span style="--c:var(--c2)"></span></i></div><div><b>T</b>17<i><span style="--c:var(--c2)"></span></i></div><div><b>F</b>18<i><span style="--c:var(--c3)"></span></i></div><div><b>S</b>19<i><span style="--c:var(--c4)"></span></i></div><div><b>S</b>20<i></i></div></div>
<ul class="list"><li><span class="bar" style="--c:var(--c1)"></span><div><b>CSC 201 · Lecture</b><small>08:00 · LT2</small></div><span class="tag t-ok">Now</span></li>
<li><span class="bar" style="--c:var(--danger)"></span><div><b>Lab report 3</b><small>CSC 201</small></div><span class="tag t-red">Late</span></li>
<li><span class="bar" style="--c:var(--c2)"></span><div><b>Problem set 5</b><small>MTH 202</small></div><span class="tag t-warn">Tomorrow</span></li></ul></section>
</main><nav class="tabs"><a class="on"><i></i>Home</a><a><i></i>Results</a><a><i></i>Courses</a><a><i></i>Planner</a><a><i></i>Study</a></nav><span class="sample" style="top:60px">Sample data</span></body></html>'''
import os
os.chdir(Path(__file__).resolve().parent)
for th in ('light','dark'):
    open(f'dash_{th}.html','w').write(dashboard(th)); open(f'phone_{th}.html','w').write(phone(th))
open('results_light.html','w').write(results('light'))

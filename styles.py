"""House style: 4:5 Facebook-feed frame, navy-black, red highlight, amber numbers, Anton headlines, Inter body."""
from .core import CFG

W, H = 1080, 1350
RED, AMB, BG = '#e11d2a', '#fbbf24', '#050811'
VY, VH = 300, 608  # video band in single-clip scenes

CARD = f"""*{{margin:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;overflow:hidden;font-family:Inter;color:#fff;background:{BG}}}
.card{{position:absolute;inset:0;background:{BG};padding:120px 84px;display:flex;flex-direction:column;justify-content:center}}
.card:after{{content:'';position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 45%,rgba(0,0,0,.75) 100%);pointer-events:none}}
.k{{font:800 26px Inter;letter-spacing:.2em;text-transform:uppercase;color:{AMB};margin-bottom:30px}}
.t{{font:400 132px Anton;line-height:1.1;text-transform:uppercase}}
.t.m{{font-size:96px}} .t.s{{font-size:76px}} .t.xs{{font-size:60px}}
.hl{{background:{RED};padding:0 14px;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
.t .hl,.cta .hl{{background:linear-gradient(transparent 14%,{RED} 14%,{RED} 97%,transparent 97%)}}
.am{{color:{AMB}}} .rd{{color:{RED}}} .gy{{color:#64748b}}
.q{{font:700 54px Inter;line-height:1.25}} .q .hl{{padding:0 8px}} .q.s{{font-size:42px}}
.by{{font:700 28px Inter;color:#cbd5e1;margin-top:28px}}
.src{{position:absolute;left:84px;right:84px;bottom:64px;font:600 19px 'DejaVu Sans Mono';color:#94a3b8;letter-spacing:.02em;line-height:1.45;z-index:2}}
.bug{{position:absolute;left:84px;top:64px;font:800 22px Inter;letter-spacing:.22em;color:#fff;z-index:2}}
.bug i{{display:inline-block;width:16px;height:16px;background:{RED};margin-right:12px}}
.num{{font:400 190px Anton;line-height:1;color:{AMB}}}
.row{{display:flex;align-items:baseline;gap:22px}}
.lbl{{font:700 30px Inter;color:#e2e8f0;line-height:1.3}}
.cta{{font:400 104px Anton;line-height:1.14;text-transform:uppercase}}
.ph{{font:800 64px Inter;color:{AMB};margin-top:34px}} .em{{font:700 38px Inter;color:#fff;margin-top:8px}}
.qr{{display:flex;gap:34px;align-items:center;margin-top:46px}}
.qr img{{width:250px;height:250px;background:#fff;padding:12px}}
.qr .l{{font:800 30px Inter}} .qr .u{{font:500 20px Inter;color:#94a3b8;margin-top:8px}}
@keyframes up{{from{{transform:translateY(40px);opacity:0}}to{{transform:none;opacity:1}}}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes growx{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes slam{{0%{{transform:scale(1.6);opacity:0}}60%{{transform:scale(.96);opacity:1}}100%{{transform:scale(1)}}}}
@keyframes mark{{from{{background-size:0% 100%}}to{{background-size:100% 100%}}}}
.a{{animation:up .45s cubic-bezier(.2,.8,.2,1) both}} .f{{animation:fade .5s ease both}} .s{{animation:slam .35s cubic-bezier(.2,.8,.2,1) both}}
.chart{{position:relative;height:520px;margin-top:26px;border-left:2px solid #334155;border-bottom:2px solid #334155}}
.chart.sm{{height:380px}}
.bar{{position:absolute;bottom:0;background:{AMB};transform-origin:bottom;animation:grow .55s cubic-bezier(.2,.8,.2,1) both}}
.bar.g{{background:#475569}} .bar.r{{background:{RED}}}
.bv{{position:absolute;font:800 22px Inter;color:#fff;text-align:center;width:90px;margin-left:-45px;animation:fade .3s both}}
.bx{{position:absolute;bottom:-34px;font:600 16px 'DejaVu Sans Mono';color:#94a3b8;width:70px;margin-left:-35px;text-align:center}}
.calc{{font:600 46px 'DejaVu Sans Mono';line-height:1.55;color:#e2e8f0}} .calc .op{{color:#94a3b8}} .calc .r{{color:{AMB};font-weight:700}}
.gr{{display:grid;grid-template-columns:300px 1fr;align-items:center;margin:0 0 13px;font:600 19px Inter;color:#cbd5e1}}
.gt{{position:relative;height:26px;background:#0f172a}} .gb{{position:absolute;top:0;bottom:0;background:{AMB};transform-origin:left;animation:growx .5s ease both}}
.gb.r{{background:{RED}}} .gb.g{{background:#475569}}
.sec{{font:800 26px 'DejaVu Sans Mono';color:{AMB};letter-spacing:.06em}}
.doc{{background:#f5f1e8;color:#1d1d1d;padding:44px 48px;font:400 33px 'Crimson Text',Georgia,serif;line-height:1.45;box-shadow:0 30px 80px rgba(0,0,0,.6)}}
.doc .hd{{font:800 20px Inter;letter-spacing:.14em;color:#7a6a48;text-transform:uppercase;margin-bottom:18px}}
.doc .y{{background:linear-gradient(#ffd84d,#ffd84d) no-repeat;background-size:0% 100%;animation:mark .7s ease both}}
.tl{{border-left:4px solid #334155;padding-left:30px;margin-top:10px}} .ev{{margin:0 0 26px}}
.ev .d{{font:800 24px 'DejaVu Sans Mono';color:{AMB}}} .ev .x{{font:700 36px Inter;line-height:1.25;margin-top:4px}}
"""

OV = f"""*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;background:transparent;font-family:Inter;color:#fff}}
.top{{position:absolute;left:0;right:0;top:0;height:{VY}px;display:flex;flex-direction:column;justify-content:flex-end;padding:0 64px 26px}}
.tag{{font:400 70px Anton;text-transform:uppercase;line-height:1}} .tag .hl{{background:{RED};padding:0 12px}}
.np{{position:absolute;left:64px;top:{VY + VH - 40}px;display:flex;flex-direction:column;align-items:flex-start}}
.np .n{{background:{RED};font:800 30px Inter;letter-spacing:.06em;text-transform:uppercase;padding:10px 18px}}
.np .d{{background:#0b0f19;font:600 22px Inter;color:#cbd5e1;padding:8px 18px}}
.src{{position:absolute;left:64px;right:64px;bottom:44px;font:600 17px 'DejaVu Sans Mono';color:#94a3b8}}
.bug{{position:absolute;left:64px;top:52px;font:800 20px Inter;letter-spacing:.22em}} .bug i{{display:inline-block;width:14px;height:14px;background:{RED};margin-right:10px}}
.kc{{position:absolute;left:64px;right:64px;font:800 44px Inter;line-height:1.3;text-shadow:0 2px 10px #000}}
.kc.v{{font-size:34px;background:rgba(5,8,17,.86);padding:12px 18px;left:40px;right:150px;text-shadow:none}}
.kc span{{color:rgba(255,255,255,.38)}} .kc span.d{{color:#fff}} .kc span.c{{color:{AMB}}}
.kc span.h.d,.kc span.h.c{{background:{RED};color:#fff;box-decoration-break:clone}}
.vsl{{position:absolute;left:0;font:800 24px Inter;letter-spacing:.08em;text-transform:uppercase;padding:8px 16px;background:{RED}}}
.vsd{{position:absolute;left:0;font:600 19px Inter;color:#cbd5e1;padding:6px 16px;background:#0b0f19}}
.head{{position:absolute;left:64px;right:64px;top:90px;font:400 54px Anton;text-transform:uppercase;text-align:center}}
.head .hl{{background:{RED};padding:0 10px}}
.vsx{{position:absolute;right:30px;transform:translateY(-50%);font:400 64px Anton;background:{BG};border:3px solid {RED};padding:0 20px}}
"""

def bug():
    return f'<div class="bug"><i></i>{CFG["brand"]}</div>'

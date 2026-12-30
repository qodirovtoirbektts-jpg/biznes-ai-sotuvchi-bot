"""Oflayn test: internet va Telegram'siz brauzerda ishlaydigan bitta HTML fayl."""
import json
from html import escape

from bot.quiz import latex

_TEMPLATE = """<!DOCTYPE html>
<html lang="uz"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ — AI Quiz Bot</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#111827;--mute:#6b7280;--line:#e5e7eb;--brand:#4f46e5;--ok:#16a34a;--bad:#dc2626}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
.wrap{max-width:720px;margin:0 auto;padding:20px 16px 60px}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}
h1{font-size:20px;margin:0}.brand{color:var(--brand);font-weight:700;font-size:13px;letter-spacing:.04em}
.bar{height:8px;background:var(--line);border-radius:99px;overflow:hidden;margin:6px 0 18px}.bar i{display:block;height:100%;background:var(--brand);width:0;transition:width .3s}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.num{color:var(--mute);font-size:14px;margin-bottom:6px}.q{font-size:18px;font-weight:600;margin:0 0 16px;white-space:pre-wrap}
button.opt{display:block;width:100%;text-align:left;font:inherit;padding:12px 14px;margin:8px 0;border:1.5px solid var(--line);border-radius:12px;background:#fff;cursor:pointer;color:inherit}
button.opt:hover{border-color:var(--brand)}button.opt.ok{border-color:var(--ok);background:#f0fdf4}button.opt.bad{border-color:var(--bad);background:#fef2f2}
button.opt:disabled{cursor:default}.ex{margin-top:12px;padding:12px;border-radius:12px;background:#eef2ff;color:#3730a3;display:none}
.row{display:flex;gap:10px;margin-top:16px}.btn{flex:1;font:inherit;font-weight:600;padding:12px;border:0;border-radius:12px;background:var(--brand);color:#fff;cursor:pointer}
.btn.sec{background:#e0e7ff;color:#3730a3}.score{font-size:40px;font-weight:800;margin:8px 0}.mute{color:var(--mute)}
</style></head><body><div class="wrap">
<header><div><div class="brand">AI QUIZ BOT</div><h1>__TITLE__</h1></div><div class="mute" id="cnt"></div></header>
<div class="bar"><i id="bar"></i></div><div id="app"></div></div>
<script>
const DATA=__DATA__;let order=[],i=0,right=0,wrong=[];
const $=s=>document.querySelector(s);
function shuffle(a){for(let k=a.length-1;k>0;k--){const j=Math.floor(Math.random()*(k+1));[a[k],a[j]]=[a[j],a[k]]}return a}
function start(list){order=shuffle(list.slice());i=0;right=0;wrong=[];show()}
function show(){const n=order.length;$('#bar').style.width=(100*i/n)+'%';$('#cnt').textContent=Math.min(i+1,n)+' / '+n;
 if(i>=n)return finish();const q=DATA[order[i]];const opts=shuffle(q.o.map((t,k)=>({t,k})));
 const app=$('#app');app.innerHTML='';const c=document.createElement('div');c.className='card';
 c.innerHTML='<div class="num">Savol '+(i+1)+'</div>';const h=document.createElement('p');h.className='q';h.textContent=q.q;c.appendChild(h);
 opts.forEach(o=>{const b=document.createElement('button');b.className='opt';b.textContent=o.t;b.onclick=()=>pick(c,b,o.k,q);b.dataset.k=o.k;c.appendChild(b)});
 const ex=document.createElement('div');ex.className='ex';if(q.e){ex.textContent='💡 '+q.e}c.appendChild(ex);app.appendChild(c)}
function pick(c,b,k,q){c.querySelectorAll('button.opt').forEach(x=>{x.disabled=true;if(+x.dataset.k===q.a)x.classList.add('ok')});
 if(k===q.a)right++;else{b.classList.add('bad');wrong.push(order[i])}
 const ex=c.querySelector('.ex');if(q.e)ex.style.display='block';
 const r=document.createElement('div');r.className='row';const nb=document.createElement('button');nb.className='btn';nb.textContent='Keyingi savol →';
 nb.onclick=()=>{i++;show()};r.appendChild(nb);c.appendChild(r);nb.focus()}
function finish(){const n=order.length,p=Math.round(100*right/n);$('#bar').style.width='100%';
 const g=p>=86?'aʼlo (5)':p>=71?'yaxshi (4)':p>=56?'qoniqarli (3)':'qoniqarsiz (2)';
 $('#app').innerHTML='<div class="card"><div class="mute">Natija</div><div class="score">'+right+' / '+n+' · '+p+'%</div><div>🎓 Baho: <b>'+g+'</b></div><div class="row"><button class="btn" id="again">🔄 Qayta yechish</button>'+(wrong.length?'<button class="btn sec" id="wr">🔁 Xatolar ('+wrong.length+')</button>':'')+'</div></div>';
 $('#again').onclick=()=>start(DATA.map((_,k)=>k));const w=wrong.slice();if(w.length)$('#wr').onclick=()=>start(w)}
start(DATA.map((_,k)=>k));
</script></body></html>
"""


def build_html(title: str, questions: list) -> bytes:
    data = [
        {"q": latex.plain(q["q"]), "o": [latex.plain(o) for o in q["o"]], "a": q["a"], "e": q.get("e", "")}
        for q in questions if q.get("a", -1) >= 0
    ]
    raw = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = _TEMPLATE.replace("__TITLE__", escape(title)).replace("__DATA__", raw)
    return html.encode("utf-8")

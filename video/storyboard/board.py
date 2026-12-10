import json, sys
TPL = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Storyboard</title><style>
@font-face{font-family:Serif;src:url("fonts/instrument-serif-400.ttf")}
@font-face{font-family:Brand;src:url("fonts/inter-tight-500.ttf");font-weight:400}
@font-face{font-family:Brand;src:url("fonts/inter-tight-600.ttf");font-weight:600 700}
*{box-sizing:border-box}html,body{margin:0;background:#14130F;color:#F6F2EA;font-family:Brand,system-ui,sans-serif}
.board{width:1920px;padding:40px 30px}h1{margin:0 0 6px;font:400 52px Serif;letter-spacing:-.5px}h1 span{color:#C9A57A}
.sub{font-size:18px;color:#cfc7b8;margin-bottom:26px;max-width:1750px;line-height:1.45}
.grid{display:grid;grid-template-columns:repeat(4,450px);gap:30px 26px}
.frame{position:relative;width:450px;height:253px;border-radius:10px;overflow:hidden;background:#F6F2EA}
.frame img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.num{position:absolute;left:10px;top:10px;width:40px;height:40px;border-radius:50%;background:#14130F;color:#F6F2EA;font-weight:700;font-size:20px;display:flex;align-items:center;justify-content:center;z-index:2}
.t{font-size:13px;color:#9c9384;margin-top:10px}.b{font-size:19px;font-weight:600;margin:2px 0 4px}
.vo{margin-top:6px;font-size:14.5px;color:#9FC2A8}.d{font-size:14.5px;color:#cfc7b8;line-height:1.45}
.mv{margin-top:7px;font-size:13.5px;color:#E3C27E;line-height:1.4}.tr{margin-top:7px;font-size:13.5px;color:#E59A7A;line-height:1.4}
</style></head><body><div class="board"><h1>__TITLE__</h1><div class="sub">__SUB__</div><div class="grid" id="g"></div></div>
<script>const S=__DATA__;
document.getElementById('g').innerHTML=S.map(([t,img,b,vo,d,mv,tr],i)=>`<div><div class="frame"><div class="num">${i+1}</div>${img?`<img src="${img}">`:''}</div><div class="t">${t}</div><div class="b">${b}</div>${vo?`<div class="vo">“${vo}”</div>`:''}<div class="d">${d}</div>${mv?`<div class="mv">${mv}</div>`:''}<div class="tr">→ ${tr}</div></div>`).join('');</script></body></html>'''
def write(path, title, sub, data):
    open(path,'w').write(TPL.replace('__TITLE__',title).replace('__SUB__',sub).replace('__DATA__',json.dumps(data)))

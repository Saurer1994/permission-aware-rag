"""Add a loading overlay to the existing Semantic Intelligence Studio UI.
Run from the repository root: python add_loading_indicator.py
"""
from pathlib import Path

path = Path('app/static/portfolio.html')
if not path.is_file():
    raise SystemExit('Datei app/static/portfolio.html nicht gefunden. Im Repository-Hauptordner starten.')
html = path.read_text(encoding='utf-8')
if 'id="globalLoading"' in html:
    raise SystemExit('Loading-Indikator ist bereits installiert; keine Änderung.')
if '<script>' not in html or '</style>' not in html or '<body>' not in html:
    raise SystemExit('Unerwartete HTML-Struktur. Datei wurde nicht verändert.')
css = '''
/* Accessible loading indicator for all API requests */
#globalLoading{position:fixed;inset:0;z-index:9999;background:rgba(13,28,50,.35);display:flex;align-items:center;justify-content:center;padding:16px}
#globalLoading[hidden]{display:none}
#globalLoading .loadingBox{background:#fff;color:#17243a;border-radius:14px;padding:22px 28px;display:flex;align-items:center;gap:15px;box-shadow:0 14px 45px #0003;font-weight:650}
#globalLoading .spinner{width:30px;height:30px;border:4px solid #c9d8f4;border-top-color:#2563eb;border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){#globalLoading .spinner{animation:none;border-top-color:#2563eb}}
'''
body = '''<div id="globalLoading" hidden role="status" aria-live="polite" aria-label="Bitte warten"><div class="loadingBox"><span class="spinner" aria-hidden="true"></span><span>Bitte warten, Daten werden geladen …</span></div></div>
'''
js = '''<script>
/* Track all application fetch calls, including login, permissions, uploads and search.
   A small delay avoids flashing for fast requests. Counter handles parallel calls. */
(()=>{
  const originalFetch = window.fetch.bind(window);
  const overlay = document.getElementById('globalLoading');
  let pending = 0;
  let timer = null;
  function start(){
    pending++;
    if(pending === 1){
      clearTimeout(timer);
      timer = setTimeout(()=>{if(pending>0)overlay.hidden=false;},180);
    }
  }
  function stop(){
    pending=Math.max(0,pending-1);
    if(pending===0){clearTimeout(timer);overlay.hidden=true;}
  }
  window.fetch = async function(...args){
    start();
    try{return await originalFetch(...args);}
    finally{stop();}
  };
})();
</script>
'''
html = html.replace('</style>', css + '</style>', 1)
html = html.replace('<body>', '<body>\n' + body + js, 1)
path.write_text(html, encoding='utf-8')
print('Loading-Indikator in app/static/portfolio.html eingebaut.')

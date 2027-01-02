import re
import os
hier=os.path.dirname(os.path.abspath(__file__))
h=open(os.path.join(hier,"app.html")).read()
def rep(a,b):
    global h
    assert a in h,a; h=h.replace(a,b,1)
h=re.sub(r'<meta name="claude:search"[^>]*>\n','''<meta name="robots" content="noindex">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Skibüechli">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#f3f3f5" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1014" media="(prefers-color-scheme: dark)">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
''',h)
rep('<main>','''<style>
#login{position:fixed;top:0;left:0;right:0;height:100vh;height:100dvh;z-index:10;background:var(--bg);display:grid;place-content:center;gap:12px;padding:24px;grid-template-columns:min(360px,100%);text-align:center}
#login img{width:120px;border-radius:28px;margin:auto}
#login input{width:100%;background:var(--card);border:0;border-radius:99px;padding:14px 18px}
#logout{color:var(--bad)}
#exportMsg{text-align:center}
#about{text-align:center;font-size:13px}
</style>
<form id="login" hidden>
<img src="icon-192.png" alt=""><h1>Skibüechli</h1>
<input id="email" type="email" placeholder="E-Mail" autocomplete="username" required>
<input id="pw" type="password" placeholder="Passwort" autocomplete="current-password" required>
<button class="big" style="background:var(--acc);color:var(--on)">Anmelden</button>
<div class="bad" id="loginMsg" role="alert"></div>
</form>
<main>''')
rep('<!--export-row-->','<button type="button" class="cell row-nav" id="export"><span class="badge" style="background:oklch(0.55 0.17 300)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/></svg></span><span class="grow">Export</span></button>')
rep('<!--logout-->','<div class="mut" id="exportMsg" role="status"></div><div class="mut" id="about"></div><div class="mut credit">Wetterdaten: <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a></div><button type="button" class="big" id="logout">Abmelden</button>')
rep('<script>\nconst AREAS','<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0" crossorigin="anonymous"></script>\n<script src="config.js"></script>\n<script>\nconst AREAS')
a=h.index("window.claude?.hot?.snapshot"); z=h.rindex("</script>")
h=h[:a]+'''// Datenbank: Supabase
const listeners={};
let sb=null;
const fail=t=>{$("status").textContent=t};
// Ohne Empfang: letzter Stand und noch nicht gesendete Änderungen bleiben auf dem Gerät
const load=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
const store=(k,v)=>localStorage.setItem(k,JSON.stringify(v));
let cache=load("sk-data"),queue=load("sk-queue")||[],chain=Promise.resolve();
const key=t=>t==="passes"?"season":"id";
const limit=(p,ms=8000)=>Promise.race([p,new Promise((_,no)=>setTimeout(()=>no(new Error("Zeit abgelaufen")),ms))]);
function emit(){
 if(!cache)return;
 for(const t in listeners){
  let rows=cache[t]||[];
  for(const op of queue)if(op.t===t){rows=rows.filter(r=>r[key(t)]!==op.id);if(op.row)rows=rows.concat(op.row)}
  listeners[t]({docs:rows.map(r=>({id:r[key(t)],data:()=>r}))});
 }
 const n=queue.length;fail(n?`${n} ${n===1?"Änderung wartet":"Änderungen warten"} auf Empfang und ${n===1?"wird":"werden"} automatisch gesendet.`:"");
}
// Sendet der Reihe nach. Ergebnis: vom Server abgelehnte Änderungen
function flush(){
 return chain=chain.catch(()=>{}).then(async()=>{
  const refused=[];
  for(const op of [...queue]){
   let res;
   try{res=await limit((op.row?sb.from(op.t).upsert(op.row):sb.from(op.t).delete().eq(key(op.t),op.id)).select())}catch(e){break}
   if(res.error&&(!res.status||res.status>=500))break;
   if(res.error||(op.row&&!res.data.length)){refused.push(op);continue}
   queue=queue.filter(o=>o.n!==op.n);store("sk-queue",queue);
   if(cache){cache[op.t]=cache[op.t].filter(r=>r[key(op.t)]!==op.id);if(op.row)cache[op.t].push(op.row);store("sk-data",cache)}
  }
  return refused;
 });
}
async function change(t,id,row){
 const op={n:Date.now()+Math.random(),t,id,row};
 queue.push(op);store("sk-queue",queue);
 const refused=await flush();
 if(refused.some(o=>o.n===op.n)){queue=queue.filter(o=>o.n!==op.n);store("sk-queue",queue);emit();throw new Error("abgelehnt")}
 emit();
}
// Zeile über "Abmelden": Stand der App und letzter Abgleich mit Supabase
function about(){
 const t=load("sk-sync"),d=t&&new Date(t);
 const when=d?(d.toDateString()===new Date().toDateString()?"":d.toLocaleDateString("de-CH",{day:"2-digit",month:"2-digit",year:"numeric"})+" ")+d.toLocaleTimeString("de-CH",{hour:"2-digit",minute:"2-digit"}):"noch nie";
 $("about").textContent=`Version __VERSION__ · Zuletzt abgeglichen ${when}`;
}
async function refresh(){
 await flush();
 try{
  const next={};
  for(const t in listeners){const {data,error}=await limit(sb.from(t).select("*"));if(error)throw error;next[t]=data}
  cache=next;store("sk-data",cache);store("sk-sync",Date.now());about();emit();
 }catch(e){if(cache)emit();else fail("Daten konnten nicht geladen werden. Internet prüfen.")}
}
const passRow=(season,d)=>({season,mami:d.mami||0,daedi:d.daedi||0,nina:d.nina||0,rates:d.rates||null});
const uuid=()=>crypto.randomUUID?crypto.randomUUID():"10000000-1000-4000-8000-100000000000".replace(/[018]/g,c=>(c^crypto.getRandomValues(new Uint8Array(1))[0]&15>>c/4).toString(16));
const adapter={
 collection:t=>({add:d=>{const id=uuid();return change(t,id,{...d,id})},onSnapshot:f=>{listeners[t]=f}}),
 doc:path=>{const [t,id]=path.split("/");return{
  set:d=>change(t,id,t==="passes"?passRow(id,d):{...d,id}),
  delete:()=>change(t,id,null)}}
};
async function start(){
 $("login").hidden=true;db=adapter;
 db.collection("visits").onSnapshot(q=>{loaded=true;$("save").disabled=busy;
  visits=q.docs.map(d=>({...d.data(),id:d.id})).filter(v=>AREAS[v.area]).map(v=>({...v,people:v.people.filter(k=>PEOPLE[k])}));render()});
 db.collection("passes").onSnapshot(q=>{passes={};q.docs.forEach(d=>passes[d.id]=d.data());for(const k in stat)stat[k].inp.disabled=false;for(const r of rateInputs)r.i.disabled=false;$("newSeason").disabled=false;$("delSeason").disabled=false;render()});
 emit();
 await refresh();
}
$("login").onsubmit=async e=>{
 e.preventDefault();$("loginMsg").textContent="";
 const {error}=await sb.auth.signInWithPassword({email:$("email").value,password:$("pw").value});
 if(error)$("loginMsg").textContent="Anmeldung fehlgeschlagen.";else{$("pw").value="";start()}
};
$("logout").onclick=async()=>{
 if(queue.length&&!confirm("Es gibt noch nicht gesendete Änderungen. Sie gehen beim Abmelden verloren. Trotzdem abmelden?"))return;
 localStorage.removeItem("sk-data");localStorage.removeItem("sk-queue");localStorage.removeItem("sk-sync");
 await sb.auth.signOut({scope:"local"});location.reload()};
addEventListener("online",()=>{if(db)refresh()});
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&db)refresh()});
if("serviceWorker" in navigator)navigator.serviceWorker.register("sw.js");
about();
(async()=>{
 if(!window.supabase||!window.CONFIG){fail("App konnte nicht laden. Internet prüfen.");return}
 if(CONFIG.url.includes("DEIN-PROJEKT")){fail("Bitte zuerst config.js ausfüllen.");return}
 sb=window.supabase.createClient(CONFIG.url,CONFIG.key);
 // Mit gespeichertem Stand sofort starten, auch ohne Empfang
 if(cache)start();
 let session=null,offline=false;
 try{const r=await limit(sb.auth.getSession(),cache?15000:8000);session=r.data.session;offline=!!r.error}catch(e){offline=true}
 if(session){if(!db)start()}
 else if(!offline||!cache){fail("");$("login").hidden=false}
})();
'''+h[z:]
rep('<main>','<div id="ptr" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/></svg></div>\n<main>')
rep('#logout{','html,body{overscroll-behavior-y:contain}\n#ptr{position:fixed;z-index:5;left:50%;top:env(safe-area-inset-top);width:40px;height:40px;margin-left:-20px;border-radius:50%;display:grid;place-content:center;background:var(--float);box-shadow:inset 0 1px 0 var(--hi),var(--shadow);border:1px solid var(--line);color:var(--acc);opacity:0;pointer-events:none;transform:translateY(-50px)}\n#ptr svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.25;stroke-linecap:round;stroke-linejoin:round}\n#ptr.load svg{animation:spin .8s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}\n#logout{')
i=h.rindex("</script>")
h=h[:i]+"""
// Datensicherung: alle Skitage aller Saisons als CSV für Excel (Schweiz: Semikolon, UTF-8 mit BOM)
$("export").onclick=async()=>{
 $("exportMsg").textContent="";
 if(!visits.length){$("exportMsg").textContent="Noch keine Ausflüge erfasst.";return}
 const ids=Object.keys(PEOPLE);
 const rows=[["Saison","Datum","Skigebiet",...ids.map(k=>PEOPLE[k].n+" (Fr.)"),"Total (Fr.)"]];
 for(const v of [...visits].sort((a,b)=>a.date.localeCompare(b.date)))
  rows.push([label(seasonOf(v.date)),v.date.split("-").reverse().join("."),AREAS[v.area].n,...ids.map(k=>v.people.includes(k)?cost(v,k):""),v.people.reduce((s,k)=>s+cost(v,k),0)]);
 const file=new File(["\\ufeff"+rows.map(r=>r.join(";")).join("\\r\\n")],`Skibuechli ${today()}.csv`,{type:"text/csv"});
 // iPhone: Teilen-Menü (In Dateien sichern, Mail ...), sonst normaler Download
 if(navigator.canShare?.({files:[file]})){try{await navigator.share({files:[file]});return}catch(e){if(e.name==="AbortError")return}}
 const a=document.createElement("a");a.href=URL.createObjectURL(file);a.download=file.name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
};

// Ziehen zum Aktualisieren
let y0=null,x0=0,pull=0;
const ptr=$("ptr");
const drawPtr=d=>{ptr.style.opacity=Math.min(1,d/70);ptr.style.transform=`translateY(${d?Math.min(d,90)-40:-50}px)`;ptr.firstChild.style.transform=`rotate(${d*3}deg)`};
addEventListener("touchstart",e=>{y0=e.touches.length===1&&scrollY<=0&&$("login").hidden?e.touches[0].clientY:null;x0=e.touches[0].clientX;pull=0},{passive:true});
addEventListener("touchmove",e=>{if(y0===null)return;const dy=e.touches[0].clientY-y0,dx=Math.abs(e.touches[0].clientX-x0);pull=dy>dx&&scrollY<=0?dy/2:0;drawPtr(pull)},{passive:true});
addEventListener("touchend",()=>{if(y0!==null&&pull>=70){ptr.classList.add("load");ptr.firstChild.style.transform="";sessionStorage.setItem("tab",tab);location.reload()}else drawPtr(0);y0=null});
addEventListener("touchcancel",()=>{y0=null;drawPtr(0)});
if(sessionStorage.getItem("tab")){show(sessionStorage.getItem("tab"));sessionStorage.removeItem("tab")}
"""+h[i:]
from datetime import datetime
from zoneinfo import ZoneInfo
h=h.replace("__VERSION__",datetime.now(ZoneInfo("Europe/Zurich")).strftime("%d.%m.%Y %H:%M"))
open(os.path.join(hier,"..","index.html"),"w").write(h)

"""Prüft Erfassen, Löschen und Offline-Betrieb mit einer nachgebauten Datenbank.
Lokal: pip install playwright && playwright install chromium && python quelle/tests/test_app.py"""
import functools, http.server, os, re, subprocess, sys, threading
from playwright.sync_api import sync_playwright, expect

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Die hochgeladene index.html muss zu quelle/app.html passen
def ohne_version(t):
    return re.sub(r"Version \d\d\.\d\d\.\d{4} \d\d:\d\d", "Version", t)
index = os.path.join(WURZEL, "index.html")
alt = open(index, encoding="utf-8").read()
subprocess.run([sys.executable, os.path.join(WURZEL, "quelle", "build.py")], check=True)
neu = open(index, encoding="utf-8").read()
open(index, "w", encoding="utf-8").write(alt)
assert ohne_version(alt) == ohne_version(neu), "index.html ist nicht aus quelle/app.html gebaut"

class Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Leise, directory=WURZEL))
threading.Thread(target=server.serve_forever, daemon=True).start()

# Nachgebaute Datenbank im localStorage; localStorage.off simuliert fehlenden Empfang
STUB = """
const get=()=>JSON.parse(localStorage.srv||'{"visits":[],"passes":[{"season":"2026-27","mami":807,"daedi":807,"nina":410}]}');
window.supabase={createClient:()=>({auth:{getSession:async()=>localStorage.off?{data:{session:null},error:{message:"fetch"}}:{data:{session:1}},signInWithPassword:async()=>({}),signOut:async()=>{}},
from:t=>{let op="s",d,id;const q={select(){return q},upsert(x){op="p";d=x;return q},delete(){op="d";return q},eq(_,v){id=v;return q},
then(ok,no){const T=get();let data=[d];if(localStorage.off)return Promise.resolve({data:null,error:{message:"Failed to fetch"},status:0}).then(ok,no);
const k=t==="passes"?"season":"id";if(op==="s")data=T[t];if(op==="p")T[t]=T[t].filter(r=>r[k]!==d[k]).concat(d);if(op==="d")T[t]=T[t].filter(r=>r[k]!==id);
localStorage.srv=JSON.stringify(T);return Promise.resolve({data,status:200}).then(ok,no)}};return q}})};
"""
JS = {"content_type": "text/javascript", "headers": {"Access-Control-Allow-Origin": "*"}}

with sync_playwright() as p:
    seite = p.chromium.launch().new_context(viewport={"width": 390, "height": 844}, service_workers="block").new_page()
    fehler = []
    seite.on("pageerror", lambda e: fehler.append(str(e)))
    seite.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(body=STUB, **JS))
    seite.route("**/config.js", lambda r: r.fulfill(body='window.CONFIG={url:"x",key:"y"}', **JS))
    seite.clock.set_fixed_time("2026-12-29T12:00:00")
    def wetter(r):
        tage = ["2026-12-20T12:00", "2026-12-27T12:00"]
        r.fulfill(json={"hourly": {"time": tage, "temperature_2m": [-4.2, 1.0], "weather_code": [0, 73]}}, headers={"Access-Control-Allow-Origin": "*"})
    seite.route("https://*.open-meteo.com/**", wetter)
    server_tage = lambda: seite.evaluate("JSON.parse(localStorage.srv||'{\"visits\":[]}').visits.length")

    def oeffnen():
        seite.goto(f"http://127.0.0.1:{server.server_port}/")
        expect(seite.locator("#save")).to_be_enabled()

    def erfassen(gebiet, datum):
        seite.click("[data-tab=add]")
        seite.fill("#date", datum)
        seite.check(f"input[value={gebiet}]")
        seite.click("#save")

    oeffnen()
    expect(seite.locator("#areas .drift:not([hidden])").first).to_have_css("display", "block")
    expect(seite.locator("html.summer")).to_have_count(0)
    erfassen("holzegg", "2026-12-20")
    expect(seite.locator("#msg")).to_have_text("Gespeichert")
    assert server_tage() == 1
    print("Erfassen: ok")
    if os.environ.get("BILD"):
        seite.wait_for_timeout(900); seite.screenshot(path="/tmp/schnee.png")
    expect(seite.locator(".snowfall")).to_have_count(0)
    print("Schnee: ok")

    seite.evaluate("localStorage.off=1")
    erfassen("brunni", "2026-12-27")
    expect(seite.locator("#status")).to_contain_text("wartet auf Empfang")
    oeffnen()
    seite.click("[data-tab=list]")
    expect(seite.locator("#list li")).to_have_count(2)
    assert server_tage() == 1
    seite.evaluate("delete localStorage.off;dispatchEvent(new Event('online'))")
    expect(seite.locator("#status")).to_have_text("")
    assert server_tage() == 2
    print("Offline: ok")

    expect(seite.locator("#list .wx").first).to_contain_text("1°")
    expect(seite.locator("#list .wx").last).to_contain_text("−4°")
    print("Wetter: ok")

    # Balken der Bilanz: je ein Tag Holzegg und Brunni, Hoch-Ybrig ohne Anteil
    expect(seite.locator("nav [data-tab]")).to_have_count(4)
    seite.click("[data-tab=pass]")
    expect(seite.locator("main.ghost")).to_have_count(0)
    expect(seite.locator("#pctSnow circle")).to_have_count(26)
    expect(seite.locator("#pctSnow")).to_have_css("display", "inline")
    # Gondelbild nach Sonnenstand: Zeiten in UTC, im Winter früher dunkel als im Sommer
    zeiten = ["2026-12-21T06:00Z", "2026-12-21T07:10Z", "2026-12-21T11:00Z", "2026-12-21T15:35Z", "2026-12-21T17:00Z",
              "2027-07-01T02:00Z", "2027-07-01T03:40Z", "2027-07-01T17:00Z", "2027-07-01T19:20Z", "2027-07-01T21:00Z"]
    stand = seite.evaluate("l=>l.map(t=>tageszeit(Date.parse(t))||'nacht').join()", zeiten)
    assert stand == "nacht,morgen,tag,abend,nacht,nacht,morgen,tag,abend,nacht", stand
    expect(seite.locator("#pct")).to_have_attribute("data-zeit", "tag")
    expect(seite.locator("#pct .nacht:visible")).to_have_count(0)
    print("Tageszeit im Gondelbild: ok")
    expect(seite.locator("#stats .bar").first).to_have_attribute("aria-label", "Holzegg 1, Brunni-Haggenegg 1, Hoch-Ybrig 0")
    expect(seite.locator("#stats .mut").first).to_have_text("2 Skitage")
    expect(seite.locator("#stats .parts").first.locator("i:visible")).to_have_count(2)
    expect(seite.locator("#areaKey")).to_have_text("Holzegg1×Brunni-Haggenegg1×Hoch-Ybrig0×")
    print("Skigebiete in der Bilanz: ok")
    # Liste einer Person zeigt deren Betrag, ohne Filter den der Familie
    seite.click("[data-tab=list]")
    expect(seite.locator("main.ghost")).to_have_count(0)
    familie = seite.evaluate("visits.map(v=>chf(v.people.reduce((s,k)=>s+cost(v,k),0))).sort()")
    assert sorted(seite.locator("#list .sum").all_text_contents()) == familie
    seite.click("[data-tab=pass]")
    seite.locator("#stats .group").first.click()
    expect(seite.locator("main.ghost")).to_have_count(0)
    expect(seite.locator("#only")).to_be_visible()
    mami = seite.evaluate("visits.filter(v=>v.people.includes('mami')).map(v=>chf(cost(v,'mami'))).sort()")
    assert sorted(seite.locator("#list .sum").all_text_contents()) == mami and mami != familie, (mami, familie)
    seite.click("#only")
    expect(seite.locator("main.ghost")).to_have_count(0)
    # Beim Bearbeiten steht im Knopf ein Häkchen statt des Plus
    seite.locator("#list [aria-label=Bearbeiten]").first.evaluate("b=>b.click()")
    expect(seite.locator("#save.edit")).to_have_count(1)
    seite.click("#cancel")
    expect(seite.locator("#save.edit")).to_have_count(0)
    expect(seite.locator("main.ghost")).to_have_count(0)
    print("Betrag pro Person und Häkchen: ok")

    seite.locator("#list .swipe").first.evaluate("e=>e.scrollTo(999,0)")
    seite.locator("#list [aria-label=Löschen]").first.click()
    seite.locator("#list button", has_text="schen?").click()
    expect(seite.locator("#list li")).to_have_count(1)
    assert server_tage() == 1
    print("Löschen: ok")

    seite.evaluate("""const d=JSON.parse(localStorage.srv);d.passes.push({season:'2025-26',mami:1,daedi:1,nina:1});
        for(const [date,area] of [['2026-12-07','ybrig'],['2026-12-05','holzegg'],['2026-12-06','ybrig']])d.visits.push({id:date,date,area,people:['mami']});localStorage.srv=JSON.stringify(d)""")
    oeffnen()
    # Gebiete in der Reihenfolge der Skitage, nicht nach Gebiet zusammengefasst
    seite.click("[data-tab=pass]")
    teile = seite.locator("#stats .parts").first.locator("i").evaluate_all("l=>l.map(i=>i.dataset.area+i.style.flexGrow)")
    assert teile == ["holzegg49", "ybrig124", "holzegg49"], teile
    print("Reihenfolge der Gebiete: ok")
    expect(seite.locator("header select")).to_have_count(0)
    seite.click("[data-tab=set]")
    seite.click("[data-go=season]")
    expect(seite.locator("main.ghost")).to_have_count(0)
    seite.locator("#seasonList button", has_text="2025/26").click()
    expect(seite.locator("#seasonList [aria-pressed=true]")).to_have_text("2025/26")
    if os.environ.get("BILD"):
        seite.wait_for_timeout(1800); seite.screenshot(path="/tmp/saisons.png")
    seite.click("[data-tab=list]")
    expect(seite.locator("main.ghost")).to_have_count(0)
    expect(seite.locator("#seasonHint")).to_have_text("Saison 2025/26")
    expect(seite.locator("#priceSeason")).to_have_text("Preise für die Saison 2025/26")
    if os.environ.get("BILD"):
        seite.wait_for_timeout(800); seite.screenshot(path="/tmp/hinweis.png")
    print("Saisonwahl: ok")

    # Sommer: Mai bis Oktober zählt mit Sommerpreis zur Karte vom Winter davor, aber nicht als Skitag
    seite.clock.set_fixed_time("2027-10-31T12:00:00")
    oeffnen()
    expect(seite.locator("#areas .tile:visible")).to_have_count(2)
    expect(seite.locator("#areaHead")).to_have_text("Bergbahn")
    erfassen("holzegg", "2027-10-31")
    expect(seite.locator("#msg")).to_have_text("Gespeichert")
    seite.click("[data-tab=pass]")
    expect(seite.locator("#stats .mut").first).to_have_text("4 Skitage\n1 Wandertag", use_inner_text=True)
    expect(seite.locator("#stats .total").first).to_have_text("242 Fr.")
    # Kein Schnee im Sommer und mittags keine Nacht, dazu der Sommerhintergrund
    expect(seite.locator("html.summer")).to_have_count(1)
    expect(seite.locator("#pct .nacht:visible")).to_have_count(0)
    expect(seite.locator("#pctSnow").first).to_have_css("display", "none")
    expect(seite.locator("#areas .snow").first).to_have_css("display", "none")
    expect(seite.locator("#areas .drift").first).to_have_css("display", "none")
    expect(seite.locator("#stats .goal strong").first).to_contain_text("Wandertage")
    # Ohne Sommerbild erscheint das Winterbild
    if not os.path.exists(os.path.join(WURZEL, "avatar-sommer-mami.jpg")):
        expect(seite.locator("#stats .av").first).to_have_attribute("src", "avatar-winter-mami.jpg")
    # Wandertag als eigenes, gestreiftes Stück
    expect(seite.locator("#stats .parts").first.locator("i.so")).to_have_count(1)
    seite.click("[data-tab=list]")
    expect(seite.locator("#list .sunny")).to_have_count(1)
    expect(seite.locator("#list .sum").first).to_have_text("50 Fr.")
    seite.click("[data-tab=set]"); seite.click("[data-go=prices]"); seite.click("[data-price=day]")
    expect(seite.locator("#ratesSo input").first).to_have_value("20")
    seite.locator("#ratesSo input").first.fill("22"); seite.keyboard.press("Tab")
    seite.click("[data-tab=list]")
    expect(seite.locator("#list .sum").first).to_have_text("54 Fr.")
    expect(seite.locator("main.ghost")).to_have_count(0)
    # Wechsel auf ein Winterdatum: Brunni-Haggenegg ist zurück, ab November gilt die neue Saison
    seite.click("[data-tab=add]"); seite.fill("#date", "2027-11-01")
    expect(seite.locator("#areas .tile:visible")).to_have_count(3)
    seite.check("input[value=brunni]"); seite.fill("#date", "2027-10-30")
    expect(seite.locator("input[value=brunni]")).not_to_be_checked()
    assert seite.evaluate("[seasonOf('2027-10-31'),seasonOf('2027-11-01'),isSo('2027-04-30'),isSo('2027-05-01')].join()") == "2026-27,2027-28,false,true"
    print("Sommer: ok")

    for tab in ["pass", "set", "add"]:
        seite.click(f"[data-tab={tab}]")
    assert not fehler, fehler
    print("Keine Skriptfehler")
server.shutdown()

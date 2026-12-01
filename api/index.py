import json,time,datetime,urllib.parse
from http.server import BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor
import bet
def fetch_matches():
    ch=bet.call("/service-api/LineFeed/GetChampsZip?sport=1&lng=en&country=64&partner=159&gr=412")["Value"]
    ids=[c["LI"] for c in ch if c.get("GC",0)>0]
    def one(i):
        for _ in range(2):
            try: return bet.call(f"/service-api/LineFeed/Get1x2_Zip?champs={i}&count=500&lng=en&mode=4&country=64&partner=159&getEmpty=true&gr=412").get("Value") or []
            except Exception: pass
        return []
    out={}
    with ThreadPoolExecutor(16) as ex:
        for v in ex.map(one,ids):
            for e in v: out[e["I"]]={"id":e["I"],"home":e.get("O1E") or e.get("O1"),"away":e.get("O2E") or e.get("O2"),"league":e.get("LE") or e.get("L"),"ts":e["S"]}
    return out
def make(rows):
    slip=[{"home":r["home"],"away":r["away"],"date":r.get("date"),"market":r["market"],**({"line":r["line"]} if r.get("line") is not None else {})} for r in rows if r.get("market") not in(None,"?","")]
    picks,log=bet.run(slip)
    res={"log":[list(map(str,l)) for l in log],"code":None,"loaded":[]}
    if picks:
        c,back=bet.make_code(picks);res["code"]=c;res["loaded"]=[list(map(str,b)) for b in back]
    return res
class handler(BaseHTTPRequestHandler):
    def _send(self,code,obj):
        b=json.dumps(obj).encode();self.send_response(code);self.send_header("content-type","application/json");self.send_header("cache-control","no-store");self.end_headers();self.wfile.write(b)
    def do_GET(self):
        u=urllib.parse.urlparse(self.path);q=urllib.parse.parse_qs(u.query).get("q",[""])[0].lower()
        try:
            cur=fetch_matches()
            L=sorted([m for m in cur.values() if not q or q in (m["home"] or "").lower() or q in (m["away"] or "").lower() or q in (m["league"] or "").lower()],key=lambda m:m["ts"])
            for m in L: m["when"]=datetime.datetime.utcfromtimestamp(m["ts"]+7200).strftime("%Y-%m-%d %H:%M")
            self._send(200,{"count":len(L),"removed":[],"matches":L[:1500],"note":"times are Cairo (UTC+2)"})
        except Exception as e: self._send(500,{"error":str(e)[:200]})
    def do_POST(self):
        try:
            n=int(self.headers.get("content-length",0));rows=json.loads(self.rfile.read(n))
            self._send(200,make(rows))
        except Exception as e: self._send(500,{"error":str(e)[:200]})

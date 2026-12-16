"""The one-file HTML page: search, filter, sort, click a card for details."""
import html
import json
import re

from journal import row_key

ATTRIBUTION = "This product uses the TMDB API but is not endorsed or certified by TMDB."


def records(tables, state):
    out = []
    for kind, table in tables.items():
        for row in table.rows:
            rating = row.get("My rating", "")
            imdb = re.search(r"\d+(?:\.\d+)?", row.get("IMDb", ""))
            poster = state["titles"].get(row_key(row), {}).get("poster", "")
            out.append({
                "kind": kind,
                "title": row.get("Title", ""),
                "local": row.get("Local title", ""),
                "year": row.get("Year", ""),
                "date": row.get("Date", ""),
                "added": row.get("Added", ""),
                "platform": row.get("Platform", ""),
                "collection": row.get("Collection", ""),
                "rating": float(rating) if re.fullmatch(r"\d+(\.\d+)?", rating) else None,
                "imdb": float(imdb.group()) if imdb else None,
                "poster": poster if poster.startswith("https://") else "",
                "details": [[c, row[c]] for c in ("Watched", "Watchlist", "Rewatched", "Note") if row.get(c)],
            })
    return out


def render(tables, state, title="Watch Journal"):
    data = json.dumps(records(tables, state), ensure_ascii=False).replace("</", "<\\/")
    foot = "Built from the Markdown tables."
    if "tmdb" in state["sources"]:
        foot += " Posters and title data: TMDB. " + ATTRIBUTION
    return (TEMPLATE.replace("__TITLE__", html.escape(title)).replace("__FOOT__", foot)
            .replace("__DATA__", data))


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#1D0C15;--card:#1F3026;--olive:#77732C;--sage:#8F8E66;--rose:#A3787B;--ink:#C7B3A3}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.45 Georgia,serif}
.page{max-width:1180px;margin:0 auto;padding:36px 20px 60px}
h1{text-align:center;margin:0 0 6px;font-size:clamp(28px,5vw,44px);letter-spacing:.03em}
.sum{text-align:center;color:var(--sage)}
.bar{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:22px 0 26px}
.bar>*{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--sage);border-radius:3px;padding:7px 12px}
.bar input{min-width:220px}
.bar button{cursor:pointer}
.bar button.on{background:var(--rose);color:var(--bg);border-color:var(--rose)}
:focus-visible{outline:2px solid var(--rose);outline-offset:2px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:16px 14px;align-items:start}
.card{background:var(--card);border:1px solid var(--sage);border-radius:70px 70px 4px 4px/40px 40px 4px 4px;padding:7px 7px 10px;cursor:pointer}
.card:hover{border-color:var(--rose)}
.poster{display:block;width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:64px 64px 2px 2px/36px 36px 2px 2px;background:var(--bg)}
div.poster{display:flex;align-items:center;justify-content:center;text-align:center;padding:14px;color:var(--sage);border:1px solid var(--olive)}
.card h2{font-size:15px;line-height:1.3;margin:9px 0 1px;text-align:center;overflow-wrap:anywhere}
.local{text-align:center;color:var(--rose);font-size:14px}
.scores{display:flex;justify-content:center;gap:20px;margin-top:7px;text-align:center}
.scores span{display:block;font-size:11px;color:var(--sage);text-transform:uppercase;letter-spacing:.07em}
.more{display:none;margin-top:12px;padding-top:9px;border-top:1px solid var(--olive);font-size:14px;overflow-wrap:anywhere}
.card.open .more{display:block}
.more i{color:var(--sage);font-style:normal}
.empty{text-align:center;color:var(--sage);padding:40px;grid-column:1/-1}
footer{text-align:center;margin-top:36px;color:var(--sage);font-size:14px}
</style></head><body><div class="page">
<h1>__TITLE__</h1><div class="sum" id="sum"></div>
<div class="bar">
<input id="find" type="search" placeholder="Search title or note" aria-label="Search">
<button data-kind="all" class="on">All</button><button data-kind="film">Films</button><button data-kind="series">Series</button>
<select id="sort" aria-label="Sort"><option value="date">Newest first</option><option value="rating">My rating</option><option value="imdb">IMDb rating</option><option value="title">Title A to Z</option></select>
<select id="collection" aria-label="Collection"><option value="">All collections</option></select>
</div>
<div class="grid" id="grid"></div>
<footer>__FOOT__</footer>
</div>
<script>
const DATA=__DATA__;
let kind="all";
const $=s=>document.querySelector(s);
const esc=t=>String(t??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
[...new Set(DATA.map(r=>r.collection).filter(Boolean))].sort().forEach(c=>{const o=document.createElement("option");o.value=c;o.textContent=c;$("#collection").appendChild(o)});
function draw(){
 const q=$("#find").value.toLowerCase(),col=$("#collection").value,sort=$("#sort").value;
 const num=x=>x==null?-1:x;
 const list=DATA.filter(r=>(kind==="all"||r.kind===kind)&&(!col||r.collection===col)&&(!q||[r.title,r.local,...r.details.map(d=>d[1])].join(" ").toLowerCase().includes(q)));
 list.sort((a,b)=>sort==="rating"?num(b.rating)-num(a.rating):sort==="imdb"?num(b.imdb)-num(a.imdb):sort==="title"?a.title.localeCompare(b.title):(b.date||b.added).localeCompare(a.date||a.added));
 const rated=DATA.filter(r=>r.rating!=null);
 $("#sum").textContent=DATA.length+" titles: "+DATA.filter(r=>r.kind==="film").length+" films, "+DATA.filter(r=>r.kind==="series").length+" series"+(rated.length?" · my average "+(rated.reduce((s,r)=>s+r.rating,0)/rated.length).toFixed(1):"");
 $("#grid").innerHTML=list.length?list.map(r=>`<article class="card" tabindex="0" role="button" aria-expanded="false">
  ${r.poster?`<img class="poster" loading="lazy" src="${esc(r.poster)}" alt="Poster of ${esc(r.title)}">`:`<div class="poster">${esc(r.title)}</div>`}
  <h2>${esc(r.title)}</h2><div class="local">${[r.local,r.year].filter(Boolean).map(esc).join(" · ")}</div>
  <div class="scores"><div><b>${r.rating??"-"}</b><span>Mine</span></div><div><b>${r.imdb??"-"}</b><span>IMDb</span></div></div>
  <div class="more">${[["Type",r.kind],["Platform",r.platform],["Collection",r.collection],["Watched on",r.date||"unknown"],["Added",r.added],...r.details].filter(x=>x[1]).map(x=>`<div><i>${esc(x[0])}:</i> ${esc(x[1])}</div>`).join("")}</div>
 </article>`).join(""):'<div class="empty">Nothing matches.</div>';
}
document.addEventListener("click",e=>{
 const card=e.target.closest(".card");
 if(card){card.setAttribute("aria-expanded",card.classList.toggle("open"))}
 const b=e.target.closest("button[data-kind]");
 if(b){kind=b.dataset.kind;document.querySelectorAll("button[data-kind]").forEach(x=>x.classList.toggle("on",x===b));draw()}
});
document.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.classList.contains("card")){e.preventDefault();e.target.click()}});
["#find","#sort","#collection"].forEach(s=>$(s).addEventListener("input",draw));
draw();
</script></body></html>
"""

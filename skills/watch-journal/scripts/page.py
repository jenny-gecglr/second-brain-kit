"""The one-file HTML page: search, filter by type, genre and collection, sort, group by collection,
click a card for details."""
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
            info = state["titles"].get(row_key(row), {})
            poster = info.get("poster", "")
            tt = str(info.get("imdb") or "")
            out.append({
                "kind": kind,
                "title": row.get("Title", ""),
                "local": row.get("Local title", ""),
                "year": row.get("Year", ""),
                "date": row.get("Date", ""),
                "added": row.get("Added", ""),
                "platform": row.get("Platform", ""),
                "collection": row.get("Collection", ""),
                "genres": [g.strip() for g in row.get("Genre", "").split(",") if g.strip()],
                "rating": float(rating) if re.fullmatch(r"\d+(\.\d+)?", rating) else None,
                "imdb": float(imdb.group()) if imdb else None,
                "poster": poster if poster.startswith("https://") else "",
                "tt": tt if re.fullmatch(r"tt\d+", tt) else "",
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
.bar{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:12px 0 26px;padding:10px 0;position:sticky;top:0;z-index:5;background:var(--bg)}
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
.more .link{display:block;margin-top:10px;padding:5px 6px;text-align:center;font-size:13px;text-decoration:none;color:var(--ink);border:1px solid var(--rose);border-radius:3px}
.more .link:hover{background:var(--rose);color:var(--bg)}
html{scrollbar-color:var(--olive) var(--bg)}
.share{position:absolute;top:12px;right:12px;text-align:right;max-width:240px}@media(max-width:600px){.share{position:static;text-align:center;max-width:none;margin-top:10px}}
.share button{font:inherit;font-size:15px;color:var(--ink);background:var(--card);border:1px solid var(--rose);border-radius:3px;padding:4px 16px;cursor:pointer}
.share span{display:block;color:var(--sage);font-size:14px;margin-top:4px}
.found{text-align:center;color:var(--sage);margin:-10px 0 16px}
.chips{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:-12px 0 24px}
.chips button{font:14px/1.2 Georgia,serif;color:var(--ink);background:var(--card);border:1px solid var(--olive);border-radius:3px;padding:6px 11px;cursor:pointer}
.chips button:hover{border-color:var(--rose)}
.chips button.on{background:var(--rose);border-color:var(--rose);color:var(--bg)}
.chips small{opacity:.75}
.chips:not(.all) button:nth-child(n+9):not(#more):not(.on){display:none}
.sets{display:flex;flex-wrap:wrap;gap:18px;justify-content:center;align-items:stretch}
.set{max-width:100%;min-width:300px;background:var(--card);border:1px solid var(--olive);border-radius:6px;padding:14px 16px}
.set .grid{display:flex;flex-wrap:wrap;gap:16px 14px;padding:4px 2px;justify-content:center;align-items:flex-start}
.set .card{flex:0 0 118px;background:none;border:0;outline:0;padding:0;border-radius:0}
.set .card h2{font-size:12px;margin-top:7px}
.set .local{font-size:13px}
.set .scores{display:none}
.set h3{margin:0 0 12px;padding-bottom:8px;border-bottom:1px solid var(--olive);font-size:18px;font-weight:normal;text-align:center}
.set h3 small{display:block;color:var(--sage);font:13px Georgia,serif;margin-top:4px}
.empty{text-align:center;color:var(--sage);padding:40px;grid-column:1/-1}
footer{text-align:center;margin-top:36px;color:var(--sage);font-size:14px}
@media(max-width:600px){.page{padding:24px 12px 40px}.grid{grid-template-columns:repeat(2,1fr)}.bar{gap:4px}.bar input,.bar input[list]{width:100%}.bar>*{padding:6px 8px;font-size:15px}.set{min-width:0;width:100%}.set .card{flex-basis:96px}}
</style></head><body><div class="page">
<h1>__TITLE__</h1><div class="sum" id="sum"></div>
<div class="share"><button id="share">Share</button> <span id="shared" role="status"></span></div>
<div class="bar">
<input id="find" type="search" placeholder="Search…" aria-label="Search">
<button data-kind="all" class="on">All</button><button data-kind="film">Films</button><button data-kind="series">Series</button><button data-kind="sets">By collection</button>
<select id="sort" aria-label="Sort"><option value="newest">Newest release</option><option value="oldest">Oldest release</option><option value="rating">My rating</option><option value="imdb">IMDb rating</option><option value="title">Title A to Z</option></select>
</div>
<div class="chips" id="chips"></div>
<div class="found" id="found" aria-live="polite"></div>
<div id="out"></div>
<footer>__FOOT__</footer>
</div>
<script>
const DATA=__DATA__;
let kind="all",genre="";
const $=s=>document.querySelector(s);
const esc=t=>String(t??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const count=list=>{const m=new Map();list.forEach(x=>m.set(x,(m.get(x)||0)+1));return [...m].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))};
const genres=count(DATA.flatMap(r=>r.genres)),collections=count(DATA.map(r=>r.collection).filter(Boolean)).filter(c=>c[1]>1);
// a series needs two titles: one film alone is not a collection view entry
const series=new Set(collections.map(c=>c[0]));
$("#chips").innerHTML=genres.map(([g,n])=>`<button data-genre="${esc(g)}" aria-pressed="false">${esc(g)} <small>${n}</small></button>`).join("")+(genres.length>8?`<button id="more" aria-expanded="false">More</button>`:"");
const card=r=>`<article class="card" tabindex="0" role="button" aria-expanded="false">
  ${r.poster?`<img class="poster" loading="lazy" src="${esc(r.poster)}" alt="Poster of ${esc(r.title)}">`:`<div class="poster">${esc(r.title)}</div>`}
  <h2>${esc(r.title)}</h2><div class="local">${[r.local,r.year].filter(Boolean).map(esc).join(" · ")}</div>
  <div class="scores"><div class="mine"><b>${r.rating??"-"}</b><span>Mine</span></div><div><b>${r.imdb??"-"}</b><span>IMDb</span></div></div>
  <div class="more">${[["Type",r.kind],["Genre",r.genres.join(", ")],["Platform",r.platform],["Collection",r.collection],["Watched on",r.date||"unknown"],["Added",r.added],...r.details].filter(x=>x[1]).map(x=>`<div><i>${esc(x[0])}:</i> ${esc(x[1])}</div>`).join("")}${r.tt?`<a class="link" href="https://www.imdb.com/title/${r.tt}/" target="_blank" rel="noopener">Open on IMDb ↗</a>`:""}</div>
 </article>`;
function draw(){
 const group=kind==="sets"; // the fourth view: collections
 const q=$("#find").value.trim().toLowerCase(),sort=$("#sort").value;
 const num=x=>x==null?-1:x;
 document.querySelectorAll("#chips button").forEach(b=>{b.classList.toggle("on",b.dataset.genre===genre);b.setAttribute("aria-pressed",b.dataset.genre===genre)});
 const shown=DATA.filter(r=>(kind==="all"||group||r.kind===kind)
  &&(!genre||r.genres.includes(genre))
  &&(!group||series.has(r.collection)));
 const hit=r=>[r.title,r.local,r.collection,...r.genres,...r.details.map(d=>d[1])].join(" ").toLowerCase().includes(q);
 // a title found by the search brings the rest of its collection with it
 const sets=new Set(q?shown.filter(hit).map(r=>r.collection).filter(Boolean):[]);
 const list=q?shown.filter(r=>hit(r)||sets.has(r.collection)):shown;
 list.sort((a,b)=>sort==="rating"?num(b.rating)-num(a.rating):sort==="imdb"?num(b.imdb)-num(a.imdb):sort==="title"?a.title.localeCompare(b.title):sort==="newest"?(b.year||"0").localeCompare(a.year||"0"):(a.year||"9999").localeCompare(b.year||"9999"));
 // a search shows the titles that match by name first, then the rest of their collections
 const named=r=>[r.title,r.local].join(" ").toLowerCase().includes(q);
 if(q)list.sort((a,b)=>named(b)-named(a));
 const rated=DATA.filter(r=>r.rating!=null);
 $("#sum").textContent=DATA.length+" titles: "+DATA.filter(r=>r.kind==="film").length+" films, "+DATA.filter(r=>r.kind==="series").length+" series"+(collections.length?" · "+collections.length+" collection"+(collections.length>1?"s":""):"")+(rated.length?" · my average "+(rated.reduce((s,r)=>s+r.rating,0)/rated.length).toFixed(1):"");
 const by=[genre,q&&`"${$("#find").value.trim()}"`].filter(Boolean).join(" · ");
 $("#found").textContent=by||kind!=="all"?(by?by+": ":"")+list.length+" result"+(list.length===1?"":"s"):"";
 $("#out").className=group&&list.length?"sets":"";
 if(!list.length){$("#out").innerHTML='<div class="grid"><div class="empty">Nothing matches.</div></div>';return}
 if(!group){$("#out").innerHTML=`<div class="grid">${list.map(card).join("")}</div>`;return}
 const groups=new Map();
 list.forEach(r=>{if(!groups.has(r.collection))groups.set(r.collection,[]);groups.get(r.collection).push(r)});
 // a collection is shown in release order, oldest first
 $("#out").innerHTML=[...groups].sort((a,b)=>sort==="title"?a[0].localeCompare(b[0]):0).map(([name,items])=>{
  items.sort((a,b)=>(a.year||"9999").localeCompare(b.year||"9999")||a.title.localeCompare(b.title));
  const years=items.map(r=>r.year).filter(Boolean);
  const span=years.length?" · "+years[0]+(years[years.length-1]!==years[0]?"–"+years[years.length-1]:""):"";
  return `<section class="set"><h3>${esc(name)}<small>${items.length} title${items.length>1?"s":""}${span}</small></h3><div class="grid">${items.map(card).join("")}</div></section>`;
 }).join("");
}
document.addEventListener("click",e=>{
 const c=e.target.closest(".card");
 if(c&&!e.target.closest("a")){c.setAttribute("aria-expanded",c.classList.toggle("open"))}
 const b=e.target.closest("button[data-kind]");
 if(b){kind=b.dataset.kind;
  // "All" clears every filter; the chosen sort order stays
  if(kind==="all"){genre="";$("#find").value=""}
  document.querySelectorAll("button[data-kind]").forEach(x=>x.classList.toggle("on",x===b));draw()}
 const more=e.target.closest("#more");
 if(more){const open=$("#chips").classList.toggle("all");more.textContent=open?"Less":"More";more.setAttribute("aria-expanded",open)}
 const chip=e.target.closest("button[data-genre]");
 if(chip){genre=genre===chip.dataset.genre?"":chip.dataset.genre;draw()}
});
// on the web: share the link. As a file on your computer: save a copy you can send.
$("#share").addEventListener("click",async()=>{
 const say=t=>$("#shared").textContent=t;
 if(location.protocol.startsWith("http")){
  try{if(navigator.share){await navigator.share({title:document.title,url:location.href});return}
   await navigator.clipboard.writeText(location.href);say("Link copied.")}catch(e){if(e.name!=="AbortError")say("Copy the address from the address bar.")}
  return}
 const a=document.createElement("a");
 a.href=URL.createObjectURL(new Blob(["<!doctype html>\n"+document.documentElement.outerHTML],{type:"text/html"}));
 a.download="watch-journal.html";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
 say("A copy was saved to your downloads. Send that file. Your notes and ratings are in it.");
});
document.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.classList.contains("card")){e.preventDefault();e.target.click()}});
["#find","#sort"].forEach(s=>$(s).addEventListener("input",draw));
draw();
</script></body></html>
"""

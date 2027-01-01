// Shared Streamlit component and portable viewer. Only WDK supplies measurements.
const glyphs = {
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  layers: 'm12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  search: 'M18 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 5 6',
  code: 'm7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
  check: 'm5 12 4 4L19 6',
  alert: 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v6m0 3v.2',
  info: 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5m0-9v.2',
  table: 'M3 4h18v16H3zM3 9h18M3 14h18M9 9v11',
  report: 'M6 3h9l4 4v14H5V3zM14 3v5h5M9 12h6m-6 4h6',
  audit: 'M3 10a9 9 0 1 1 2 8M3 4v6h6m3-3v5l3 2',
  chart: 'M5 20v-7m7 7V4m7 16V9',
  archive: 'M3 4h18v4H3zM5 8v12h14V8M10 12h4',
  edit: 'm4 15 12-12 5 5-12 12-6 1zM13 6l5 5',
  reset: 'M4 10a8 8 0 1 1 1 6M4 4v6h6'
};
const icon = name => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="${glyphs[name]}"/></svg>`;
const esc = x => String(x ?? "—").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
const number = (v, digits=2) => v == null ? "—" : Number(v).toLocaleString("en-US", {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});
const measurement = v => v.quantity == null || v.quantity === "" ? "Missing" :
  `${Number(v.quantity).toLocaleString("en-US",{maximumFractionDigits:8})} ${esc(v.unit)}`;
const title = s => s[0].toUpperCase()+s.slice(1).replaceAll("_"," ");
const described = (row, mode) => row[mode].material || row.stream || (row.suggestion ? "Unresolved" : "Unclassified");
const baseURL = "https://github.com/AMSANJEEV28/WasteDataKit";
const names = {trips:"Trip register", confirmed:"Trip register", villages:"Village register"};
const sizes = {trips:10, confirmed:10, villages:12};
const shortIssues = {
  "WDK-009":"Check quantity", "WDK-012":"Check spelling", "WDK-026":"Invalid date",
  "WDK-070":"Possible duplicate", "WDK-069":"Matching records", "WDK-068":"Repeated ID",
  "WDK-019":"Household count", "WDK-022":"Coverage", "WDK-056":"Invalid latitude",
  "WDK-059":"Check coordinates", "WDK-065":"Same location", "ANOMALY":"High reading",
  "MISSING":"Missing value"
};
const badge = row => {
  const issue = row.issues[0];
  if (!issue) return `<span class="tag pass">${icon("check")}No flag</span>`;
  const n = row.issues.length;
  return `<span class="tag ${esc(issue.severity)}">${icon("alert")}${esc(shortIssues[issue.rule_id] || issue.message)}${n>1 ? " +"+(n-1):""}</span>`;
};
const btn = (id,label,css="",attr="") =>
  `<button type="button" data-action="${id}" class="${css}" ${attr}>${label}</button>`;
const pct = n => Math.max(0,Math.min(100,Number(n)));
const scores = q => Object.entries(q.after.dimensions).filter(([,v]) => v!=null);

function header(d, data) {
  const logo = data.portable ? '<img width="36" height="36" src="logo.svg" alt="">' : data.logo;
  return `<header><div class="inner banner">
    <div class="brand">${logo}WasteDataKit</div>
    <span class="chip">Sample data</span>
    <a class="source" href="${baseURL}" target="_blank" rel="noopener noreferrer">${icon("code")}GitHub</a>
  </div></header>
  <div class="inner headline">
    <div><h1>Collection records</h1>
    <p>Explore fictional records. Select a row to compare the original and cleaned values.</p></div>
    <div class="tools">
      <label class="pick">${icon("layers")}
        <select aria-label="Sample dataset" id="sample">
          <option value="trips" ${d.sample!=="villages"?"selected":""}>Trip register</option>
          <option value="villages" ${d.sample==="villages"?"selected":""}>Village register</option>
        </select>
      </label>
      ${btn("export",icon("download")+"Export","primary")}
    </div>
  </div>`;
}

function overview(d){
  const q=d.quality, a=q.after, s=d.summary;
  const delta = a.score-q.before.score;
  return `<section class="summary" aria-label="Run summary">
    <div class="score">
      <div class="ring"><svg viewBox="0 0 104 104" aria-hidden="true">
        <circle cx="52" cy="52" r="46"/>
        <circle cx="52" cy="52" r="46" pathLength="100" stroke-dasharray="${pct(a.score)} 100"/>
        </svg><b>${number(a.score,1)}</b><span>/ 100</span>
      </div>
      <div><h2>Quality score</h2>
      <p>${number(q.before.score,1)} before cleaning</p>
      <span class="difference">${delta>0?"+":""}${number(delta,1)} points</span></div>
    </div>
    <div class="counts">
      ${btn("all",`<span>Records kept</span><b>${s.rows}</b><small>of ${s.original_rows} rows</small>`,"metric")}
      ${btn("review",`<span>For review</span><b>${s.flagged}</b><small>${s.issues} findings</small>`,"metric amber")}
      ${btn("quality",`<span>Coverage</span><b>${number(a.weight_coverage_pct,0)}%</b><small>of score weight</small>`,"metric")}
    </div>
  </section>`;
}

function quality(d){
  const a=d.quality.after, b=d.quality.before;
  const chart=scores(d.quality).map(([k,v])=>{
    const old=b.dimensions[k];
    const [passes,total]=a.counts[k];
    return `<div class="dimension">
      <div><b>${esc(title(k))}</b><small>${passes} of ${total} after cleaning</small></div>
      <div class="bands">
        <div><span><i style="width:${pct(old)}%"></i></span>${number(old,1)}</div>
        <div><span><i style="width:${pct(v)}%"></i></span>${number(v,1)}</div>
      </div>
    </div>`;
  }).join("");
  const skipped = a.unavailable.map(title).join(", ");
  return `<div class="wide"><h2>Measured quality</h2>
    <p>Dimension scores out of 100 for ${d.summary.rows} fictional records. Higher scores mean more of the evaluated checks passed.</p>
    <div class="legend"><span>Before</span><span>After</span></div>
    ${chart}
    <div class="note"><b>What does ${number(a.weight_coverage_pct,0)}% coverage mean?</b>
    <p>${a.applicable.length} of ${Object.keys(a.dimensions).length} dimensions could be measured. Their original weights cover ${number(a.weight_coverage_pct,0)}% of the full score. WasteDataKit scales those weights to sum to one.</p>
    ${skipped ? `<p>Unavailable · ${esc(skipped)}</p>`:""}
    <p>The score measures data quality under these checks. Even a high score can leave errors unresolved. ${d.summary.flagged} records still need review.</p></div>
    ${btn("review","See flagged records","primary")}
    </div>`;
}

function detail(row,d){
  if(!row) return "";
  const a=row.raw,b=row.clean;
  const changes=[
    ["Quantity",measurement(a),measurement(b)],
    ["Material",esc(a.material),esc(described(row,"clean"))],
    ["Village",esc(a.village),esc(b.village)],
    ["Date",esc(a.date),esc(b.date)]
  ];
  const evidence = row.issues.map(issue=>{
    let message=issue.message, hint=issue.recommendation;
    if(issue.rule_id==="WDK-070" && d.sample!=="villages") {
      message="Two records for this trip have the same material and weight.";
      hint="Both entries stay in the table. Check the trip sheet before treating them as a duplicate.";
    } else if(issue.rule_id==="ANOMALY" && d.configured_threshold!=null){
      message=`This quantity exceeds the ${number(d.configured_threshold,0)} kg example limit.`;
      hint="The group is too small for a reliable statistical comparison. Verify the unit and the weigh slip.";
    } else if(issue.rule_id==="MISSING" && issue.column==="waste_quantity") {
      message="The quantity is missing.";
      hint="The cell stays empty. A missing reading is different from a recorded zero.";
    } else if(issue.rule_id==="WDK-012" && row.suggestion){
      message=`Possible match for “${a.material}” · ${row.suggestion}.`;
      hint="Check the original material label before accepting this suggestion.";
    }
    return `<div class="finding ${esc(issue.severity)}"><span>${icon("alert")}${esc(issue.rule_id)} · ${esc(title(issue.severity))}</span>
      <b>${esc(message)}</b><p>${esc(hint)}</p></div>`;
  }).join("");
  const trial = row.id==="006" && d.sample!=="villages";
  const other = Object.entries(row.context).map(([k,v])=>`<span>${esc(title(k))}</span><b>${esc(v)}</b>`).join("");
  const events = row.changes.map(t=>`<li><b>${esc(title(t.field))}</b>
    <span>${esc(t.reason)}</span><code>${esc(t.before)} → ${esc(t.after)}</code></li>`).join("");
  return `<aside id="inspector" tabindex="-1">
    <div class="aside-top"><div><small>RECORD DETAILS</small><h2>${esc(row.id)}</h2></div>
      <span class="trip">Trip ${esc(row.trip)}</span>
    </div>
    <div class="comparison"><span>Field</span><span>Original</span><span>Cleaned</span>
    ${changes.map(([key,old,now])=>`<span>${key}</span><div>${old}</div><strong class="${old!==now?"changed":""}">${now}</strong>`).join("")}</div>
    ${row.stream?`<p class="muted">${esc(row.stream)} is a waste stream. The material is unresolved.</p>`:""}
    ${other?`<div class="context">${other}</div>`:""}
    ${evidence || `<p class="clean">${icon("check")}No open findings for this record.</p>`}
    ${trial?`<div class="simulation">
    ${d.sample==="confirmed"?`<p>The fictional collection slip confirmed Plastic. The original spelling is preserved.</p>${btn("undo",icon("reset")+"Undo sample correction","outline")}`:
    `<p>Try the example where a second slip confirms Plastic.</p>${btn("confirm",icon("check")+"Confirm Plastic","primary")}`}
    </div>`:""}
    <details><summary>${icon("audit")}Selected field history (${row.changes.length})</summary>
    ${events?`<ul>${events}</ul>`:"<p>No changes to the displayed fields.</p>"}
    <small>${esc(row.uid)} · The ZIP includes the audit log.</small></details>
    ${btn("back","Back to table","outline back")}
  </aside>`;
}

function records(d,s){
  const full = d.rows.filter(row => s.tab==="all" || row.issues.length);
  const rows = full.filter(row=>{
    const match=!s.filter || row.issues.some(i=>i.rule_id===s.filter);
    return match && [row.id,row.trip,...Object.values(row.raw),...Object.values(row.clean),row.suggestion,...row.issues.map(x=>x.rule_id)]
      .join(" ").toLowerCase().includes(s.search.trim().toLowerCase());
  });
  const perPage=sizes[d.sample], nPages=Math.max(1,Math.ceil(rows.length/perPage));
  s.page=Math.min(nPages-1,Math.max(s.page,0));
  const start=s.page*perPage;
  const slice=rows.slice(start,start+perPage);
  const active=slice.find(r=>r.uid===s.active) || slice[0];
  if(active) s.active=active.uid;
  const body=slice.map(row=>{
    const v=row[s.mode];
    return `<tr data-row="${row.uid}" class="${active===row?"selected":""}">
      <td>${btn("row",esc(row.id),"id",`data-uid="${row.uid}" aria-label="Inspect record ${esc(row.id)}, ${row.uid}" aria-pressed="${active===row}"`)}
      <small>${esc(v.village)}</small></td>
      <td>${esc(described(row,s.mode))}<small>${esc(v.date)}</small></td>
      <td class="measure">${measurement(v)}</td><td>${badge(row)}</td></tr>`;
  }).join("");
  return `<div class="split"><section class="table-card">
  <div class="line">
    <h2>${s.tab==="review"?"Flagged records":"Record explorer"}</h2>
    <div class="switch">${["raw","clean"].map((mode,i)=>btn(mode,["Original","Cleaned"][i],"",`aria-pressed="${s.mode===mode}"`)).join("")}</div>
  </div>
  <div class="filters">
    <label class="search">${icon("search")}<input type="search" id="search" maxlength="80" autocomplete="off" aria-label="Search sample records" placeholder="Search records" value="${esc(s.search)}"></label>
    <label class="pick">
      <select id="filter" aria-label="Filter by finding">
        <option value="">All findings</option>
        ${[...new Set(full.flatMap(r=>r.issues.map(i=>i.rule_id)))].sort().map(k=>
          `<option value="${esc(k)}" ${k===s.filter?"selected":""}>${esc(shortIssues[k]||k)}</option>`).join("")}
      </select>
    </label>
  </div>
  <table aria-label="${s.mode==="clean"?"Cleaned":"Original"} records">
  <thead><tr><th>ID / Village</th><th>Material / Date</th><th>Quantity</th><th>Status</th></tr></thead>
  <tbody>${body}</tbody></table>
  ${!rows.length?`<div class="empty"><p>No records match those filters.</p>${btn("clear","Clear filters","outline")}</div>`:""}
  <div class="pagination"><span aria-live="polite">${rows.length?`${start+1}–${start+slice.length} of ${rows.length} records`:"0 records"}</span>
    ${nPages>1?btn("prev","Previous","outline",s.page?"":"disabled")+btn("next","Next","outline",s.page===nPages-1?"disabled":""):""}
  </div></section>
  ${detail(active,d)}</div>`;
}

const downloads = [
  ["cleaned.csv","Cleaned records","All retained rows with original identifiers and standardised fields.","table"],
  ["report.pdf","Quality report","A4 report with charts, limitations and run information.","report"],
  ["results.zip","Reproducibility bundle","Tables, reports, settings, redacted audit log and manifest.","archive"],
  ["findings.csv","Open findings","Issues, severity, review status and recommended checks.","alert"],
  ["source.csv","Original register","Fictional records before cleaning, formatted for spreadsheets.","layers"]
];
function exportPanel(d){
  return `<div class="wide"><h2>Download results</h2>
    <p>${names[d.sample]} · ${d.summary.rows} fictional rows. ${d.sample==="confirmed"?"Includes the sample correction for record 006.":""}</p>
    ${downloads.map(([file,label,desc,glyph])=>{
      const link=d.files?.[file];
      if(!link) return `<p>${label} unavailable. See the bundle manifest.</p>`;
      const details=`${icon(glyph)}<span><b>${label}</b><small>${desc}</small></span><em>${file.split(".")[1].toUpperCase()} ${icon("download")}</em>`;
      return link.path ?
      `<a class="download" href="${esc(link.path)}" download>${details}</a>` :
      btn("download",details,"download",`data-name="${file}"`);
    }).join("")}
    <details><summary>Run information</summary>
    <p>WasteDataKit ${esc(d.version)}</p>
    <small>Run ID</small><code>${esc(d.run)}</code>
    <small>Input SHA-256</small><code>${esc(d.fingerprint)}</code></details></div>`;
}

function save(d,name){
  const file=d.files?.[name];
  if(!file?.content) return;
  const bytes=Uint8Array.from(atob(file.content),c=>c.charCodeAt(0));
  const a=document.createElement("a");
  const url=URL.createObjectURL(new Blob([bytes],{type:file.type}));
  a.href=url;
  a.download=d.sample+"-"+name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}

function fresh(tab="all",active="WDK-000002") {
  return {tab,active,mode:"clean",search:"",page:0,filter:""};
}

export default function render(component) {
  const {parentElement, data, setStateValue}=component;
  const root=parentElement.querySelector("#study");
  if(!root || !data?.view) return;
  const d=data.view, small=d.sample!=="villages", confirmed=d.sample==="confirmed";
  let s=root.demoState || fresh();
  if(s.sample!==d.sample) {
    s=fresh("all",confirmed?"WDK-000006":"WDK-000002");
    s.sample=d.sample;
  }
  root.demoState=s;
  if(data.task==="export") s.tab="export";
  function request(sample,task){
    const action=sample+"/"+task;
    root.setAttribute("aria-busy","true");
    root.innerHTML='<p role="status" class="loader">'+(task==="export"?"Preparing your files…":"Checking the sample…")+'</p>';
    setStateValue("request",action);
  }
  function show(){
    root.removeAttribute("aria-busy");
    const menu = [["all","Records",d.summary.rows],["review","For review",d.summary.flagged],["quality","Quality",null]];
    const panel=s.tab==="export"?exportPanel(d):s.tab==="quality"?quality(d):records(d,s);
    root.innerHTML=header(d,data)+`<main class="inner">
      ${overview(d)}
      <nav aria-label="Workspace views">${menu.map(([id,name,n])=>
        btn(id,name+(n===null?"":`<span>${n}</span>`),"",`aria-pressed="${s.tab===id}"`)).join("")}
      ${s.tab==="export"?'<span class="exporting">Downloads</span>':""}
      </nav>
      ${small && ["all","review"].includes(s.tab)?
        `<div class="tip">${icon(confirmed?"check":"edit")}<span>${confirmed?"Record 006 now reads Plastic. The original is preserved.":"Record 006 says “Plstic”. See how a confirmed label changes the results."}</span>
        ${btn(confirmed?"undo":"try",confirmed?"Undo correction":"Try a correction","text-button")}</div>`:""}
      <div id="panel">${panel}</div>
      <footer><span>WasteDataKit ${esc(d.version)} · A. M. Sanjeev</span>
      <span>${data.portable?"Precomputed sample runs":"Server-processed samples"} · Fictional records only · No uploads</span>
      <a href="${baseURL}/blob/main/docs/web.md" rel="noopener noreferrer" target="_blank">User guide</a></footer>
      </main>`;
  }
  function updateTable(){
    root.querySelector("#panel").innerHTML=records(d,s);
  }
  function focusDetail(){
    const el=root.querySelector("#inspector");
    if(!el) return;
    el.focus({preventScroll:true});
    if(el.getBoundingClientRect().top>window.innerHeight*0.55 || el.getBoundingClientRect().top<0 || root.offsetWidth<900)
      el.scrollIntoView({block:"start"});
  }
  root.onchange=e=>{
    if(e.target.id==="sample"){
      request(e.target.value,"view");
    }else if(e.target.id==="filter"){
      s.filter=e.target.value;
      s.page=0;
      updateTable();
      root.querySelector("#filter").focus({preventScroll:true});
    }
  };
  root.oninput=e=>{
    if(e.target.id!=="search" || e.isComposing) return;
    const input=e.target;
    s.search=input.value;
    s.page=0;
    // Preserve the input element to keep the software keyboard and selection.
    const tmpl=document.createElement("template");
    tmpl.innerHTML=records(d,s);
    const old=root.querySelector(".table-card");
    old.querySelectorAll("table,.empty,.pagination").forEach(el=>el.remove());
    const updated=tmpl.content.querySelector(".table-card");
    old.append(...updated.querySelectorAll("table,.empty,.pagination"));
    root.querySelector("#inspector")?.remove();
    const aside=tmpl.content.querySelector("#inspector");
    if(aside) root.querySelector(".split").append(aside);
  };
  root.onclick=e=>{
    const button=e.target.closest("[data-action]"), row=e.target.closest("[data-row]");
    if(!button && !row) return;
    const action=button?.dataset.action || "row";
    if (action==="download") return save(d,button.dataset.name);
    if (action==="confirm" || action==="undo") {
      request(action==="confirm"?"confirmed":"trips","view");
      return;
    }
    if(action==="try"){
      Object.assign(s,fresh("all","WDK-000006"));
      show();
      focusDetail();
      return;
    }
    if(action==="export" && !d.files) {
      request(d.sample,"export");
      return;
    }
    if(["quality","review","all","export"].includes(action)) {
      s.tab=action;
      s.filter=s.search="";
      s.page=0;
      show();
      if(root.offsetWidth<900) root.querySelector("nav").scrollIntoView({block:"start"});
      return;
    }
    if(action==="back"){
      root.querySelector(".table-card").scrollIntoView({block:"start"});
      root.querySelector(".selected button")?.focus({preventScroll:true});
      return;
    }
    if(action==="row") {
      s.active=row.dataset.row;
      updateTable();
      focusDetail();
      return;
    }
    if(action==="prev"||action==="next") s.page+=action==="next"?1:-1;
    else if(action==="clear") {s.filter=s.search="";s.page=0;}
    else if(action==="raw"||action==="clean") s.mode=action;
    updateTable();
    if(action==="prev"||action==="next") root.querySelector(".table-card").scrollIntoView({block:"start"});
    root.querySelector(`[data-action="${action}"]`)?.focus({preventScroll:true});
  };
  show();
}

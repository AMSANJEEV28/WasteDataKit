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
  copy:'M9 8h11v13H9zM15 8V3H4v13h5',
  scale:'M6 7h12l3 14H3L6 7zm3 0V5a3 3 0 1 1 6 0v2m-5 6h4',
  date:'M3 6h18v15H3zM7 3v5m10-5v5M3 11h18m-12 3 5 4m0-4-5 4',
  pin:'M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13Zm3-13a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
  house:'M2 11 12 3l10 8m-17-2v12h14V9M10 21v-7h4v7',
  filter:'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zm6 10h4v4h-4z',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3m0 3v.2',
  close:'M6 6l12 12M18 6 6 18',
  down:'m6 9 6 6 6-6',
  list:'M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1',
  clipboard:'M8 5H4v16h16V5h-4M8 3h8v4H8zm0 11 3 3 5-6',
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

const baseURL = "https://github.com/AMSANJEEV28/WasteDataKit";
const examples = {trips:"Waste pickups", confirmed:"Waste pickups", villages:"Village records"};
const button = (action, label, css="", attr="") =>
  `<button type="button" data-action="${action}" class="${css}" ${attr}>${label}</button>`;
const isExample = (row, d) => d.sample!=="villages" && row.id==="006";
const pagesize = 12;
const issueTypes = {
  "WDK-009":["Negative weight","scale","coral"],
  "WDK-012":["Check the spelling","edit","purple"],
  "WDK-026":["Check the date","date","coral"],
  "WDK-070":["Same trip twice?","copy","amber"],
  "WDK-069":["Identical entries","copy","amber"],
  "WDK-068":["Repeated ID","copy","amber"],
  "WDK-019":["Household count","house","coral"],
  "WDK-022":["Household total","house","coral"],
  "WDK-056":["Invalid latitude","pin","coral"],
  "WDK-059":["Check the location","pin","blue"],
  "WDK-065":["Same location","pin","blue"],
  ANOMALY:["Unusual weight","scale","amber"],
  MISSING:["Missing weight","scale","blue"]
};
const issueType = code => issueTypes[code] || ["Needs a check","alert","amber"];
const idLabel = row => `Record ${esc(row.id)}`;
const chip = (glyph,tone) => `<span class="tile ${tone}">${icon(glyph)}</span>`;

function header(d, data) {
  const logo = data.portable ? '<img width="36" height="36" src="logo.svg" alt="">' : data.logo;
  const landscape = data.portable ? '<img src="collection.svg" alt="">' : data.scene;
  const villages = d.sample==="villages";
  const {flagged,rows}=d.summary;
  return `<header><div class="inner bar">
    <div class="brand">${logo}WasteDataKit</div><span class="demo">Demo</span>
    ${button("help",icon("help")+"<span>How it works</span>","help",'aria-label="How it works" aria-haspopup="dialog"')}
    ${button("export",icon("download")+"Download","primary")}
  </div></header>
  <section class="inner hero">
    <div class="scene" aria-hidden="true">${landscape}</div>
    <div class="hero-text">
      <label class="choose dataset">${icon("layers")}
        <select aria-label="Choose a sample" id="sample">
          <option value="trips" ${!villages?"selected":""}>Waste pickups</option>
          <option value="villages" ${villages?"selected":""}>Village records</option>
        </select>
      </label>
      <h1><strong>${flagged} of ${rows}</strong> records <span>need checking</span></h1>
      <p>Sample data only.<span> Choose a record to see what we found.</span></p>
    </div>
  </section>`;
}

function guide() {
  return `<dialog aria-labelledby="help-title">
    <div class="dialog-title"><h2 id="help-title">How it works</h2>
    ${button("close",icon("close"),"icon-only",'aria-label="Close help"')}</div>
    <p>WasteDataKit checks waste collection records for problems like missing weights, typos and repeated trips.</p>
    <div class="hint">${chip("edit","purple")}<div><b>Try a spelling fix</b>
    <p>In Waste pickups, open record 006 and tap “Fix spelling”. You can undo the fix.</p></div></div>
    <div class="hint">${chip("list","green")}<div><b>See what changed</b>
    <p>In All records, switch between Before and After to compare the values.</p></div></div>
    <div class="hint">${chip("download","blue")}<div><b>Keep a copy</b>
    <p>Download a report or spreadsheet. It includes every record in the sample.</p></div></div>
    <p class="privacy">To check your own files, <a href="${baseURL}/blob/main/docs/installation.md" target="_blank" rel="noopener noreferrer">install WasteDataKit on your computer</a>.</p>
    ${button("close","Got it","primary")}</dialog>`;
}

function scoreView(d) {
  const {before,after}=d.quality;
  const labels = {
    completeness:["Filled in","values recorded"],
    validity:["Valid values","checks passed"],
    standardisation:["Consistent formats","values in the expected format"],
    consistency:["Fields that agree","checks passed"],
    uniqueness:["Unique records","distinct records"],
    geospatial_validity:["Location checks","checks passed"]
  };
  const display = k => labels[k] || [title(k),"checks passed"];
  const bars=after.applicable.map(key=>{
    const [n,total]=after.counts[key], [name,unit]=display(key);
    return `<div class="dimension">
      <div><b>${esc(name)}</b><small>${number(n,0)} of ${number(total,0)} ${unit}</small></div>
      <div class="bands">${[before,after].map((m,i)=>{
        const value=m.dimensions[key];
        return `<div><span class="sr">${i?"After":"Before"}</span><span class="track"><i style="width:${Math.max(0,Math.min(100,value))}%"></i></span>${number(value,1)}</div>`;
      }).join("")}</div>
    </div>`;
  }).join("");
  const delta=after.score-before.score;
  return `<section class="wide"><h2>Data quality score</h2>
    <p>We check individual values, like dates and weights. A high score can still leave records to check.</p>
    <div class="score">
     <div>Before cleaning<b>${number(before.score,1)} <small>/ 100</small></b></div>
     <div>After cleaning<b>${number(after.score,1)} <small>/ 100</small></b></div>
     <span>${delta>0?"+":""}${number(delta,1)} points</span>
    </div>
    <div class="legend"><span>Before</span><span>After</span></div>${bars}
    <details><summary>How is the score calculated?</summary>
    <p>Each type of check counts for a different share of the score. We used ${after.applicable.length} of ${Object.keys(after.dimensions).length} types.
    They account for ${number(after.weight_coverage_pct,0)}% of the planned score. We scaled their shares to add up to 100%.</p>
    ${after.unavailable.length?`<p>There wasn’t enough information to score these areas.</p><ul>${after.unavailable.map(k=>`<li>${esc(display(k)[0])}</li>`).join("")}</ul>`:""}
    <p>These figures describe the checks we could run. Check the original slips to confirm what really happened.</p>
    </details>${button("review",icon("clipboard")+"See records to check","primary")}
  </section>`;
}

// Translate the rules exercised by the two fixed samples. Unknown rules keep their
// original messages and the exported evidence always contains the library wording.
function explain(issue, row, d) {
  const a = row.raw;
  switch(issue.rule_id) {
    case "WDK-070":
      return d.sample==="villages" ?
        "These entries look alike after cleaning. Check the trip sheets before counting them twice." :
        `The two weights match. Check the slip for trip ${esc(row.trip)} before counting this load twice. We kept both entries.`;
    case "WDK-069":
      return "Another entry matches this one exactly. Check the original sheet before removing either entry.";
    case "WDK-068":
      return `More than one record uses ID ${esc(row.id)}. Check whether each trip has its own number.`;
    case "ANOMALY":
      return d.configured_threshold!=null ?
        `This is above the ${number(d.configured_threshold,0)} kg limit for this example. Check whether the scale used grams or kilograms. A large load can be real.` : esc(issue.message);
    case "WDK-012":
      return isExample(row,d) ?
        "The slip says “Plastic”. Fix the spelling in this copy?" :
        "Check the spelling on the original slip. We left this name unchanged.";
    case "WDK-009":
      return "Waste cannot weigh less than zero. Check the minus sign on the collection slip. We’ve left the number as written.";
    case "MISSING":
      return "No weight was recorded. We left it blank because a missing weight doesn’t mean zero.";
    case "WDK-026":
      return `“${esc(a.date)}” isn’t a calendar date. Check the day and month on the original sheet. We left the date as written.`;
    case "WDK-019":
      return "More households received collection than were registered. Check whether the team also visited unregistered homes.";
    case "WDK-022":
      return "The share of households served is outside 0–100%. Check that both counts refer to the same area and dates.";
    case "WDK-056":
      return "Latitude must fall between −90 and 90 degrees. Check the recorded location.";
    case "WDK-059":
      return "Latitude and longitude may be the wrong way round. Check the GPS reading. We kept the location as entered.";
    case "WDK-065":
      return "Another record has this location. It may be a return visit. Check the trip number and date.";
    default:
      return esc(issue.message)+" "+esc(issue.recommendation);
  }
}

function comparison(row) {
  const a=row.raw, b=row.clean;
  const values = [
    ["Weight",measurement(a),measurement(b)],
    ["Material",esc(a.material),esc(b.material || (row.stream ? "Not specified" : "Unconfirmed"))],
    ["Village",esc(a.village),esc(b.village)],
    ["Date",esc(a.date),esc(b.date)]
  ];
  const context=Object.entries(row.context).map(([k,v])=>`<dt>${esc(title(k))}</dt><dd>${esc(v)}</dd>`).join("");
  return `<table aria-label="Before and after cleaning">
    <thead><tr><th>Field</th><th>Before</th><th>After</th></tr></thead>
    <tbody>${values.map(([key,old,now])=>`<tr><th scope="row">${key}</th><td>${old}</td><td class="${old!==now?"changed":""}">${now}</td></tr>`).join("")}</tbody>
    </table>
    ${row.stream?`<p>“${esc(row.stream)}” describes a group of waste. The exact material is unknown.</p>`:""}
    ${context?`<dl>${context}</dl>`:""}`;
}

function history(row) {
  const names={waste_category_standardized:"Material",waste_category:"Material",waste_quantity:"Weight",quantity_unit:"Unit",collection_date:"Date",village_name:"Village"};
  const reasons={text:"Tidied the text",unit_conversion:"Read the weight in kilograms",dates:"Used year, month, day",category_mapping:"Matched a known material name",review:"Spelling confirmed in this example"};
  const events=row.changes.map(t=>`<li><b>${esc(names[t.field] || title(t.field))}</b>
    <span>${esc(reasons[t.operation] || t.reason)}</span><code>${esc(t.before)} → ${esc(t.after)}</code></li>`).join("");
  return `<details><summary>History and rules</summary>
    ${events?`<ul class="events">${events}</ul>`:"<p>No changes to the fields shown.</p>"}
    ${row.issues.map(i=>`<p>${esc(i.rule_id)} · ${esc(title(i.severity))} · ${esc(i.message)}</p>`).join("")}
    <small>Row ${esc(row.uid)} · Trip ${esc(row.trip)}</small></details>`;
}


function pair(left, value, right, other, sign="→") {
  return `<div class="pair">
    <div><small>${left}</small><b>${value}</b></div>
    <i aria-hidden="true">${sign}</i>
    <div><small>${right}</small><b>${other}</b></div>
  </div>`;
}

function evidence(row,d) {
  const code=row.issues[0]?.rule_id;
  if (code==="WDK-012" && row.suggestion)
    return pair("Written",esc(row.raw.material),"Suggested",esc(row.suggestion));
  if (isExample(row,d) && d.sample==="confirmed")
    return pair("Written",esc(row.raw.material),"Fixed",esc(row.clean.material));
  if (code==="WDK-070" && d.sample!=="villages") {
    const match=d.rows.find(r=>r.uid!==row.uid && r.trip===row.trip && r.clean.quantity===row.clean.quantity);
    if(match) return pair(idLabel(row),measurement(row.raw),idLabel(match),measurement(match.raw),"=");
  }
  return "";
}

function detail(row,d,review,more) {
  const example=isExample(row,d);
  const fixed=example && d.sample==="confirmed";
  const lead=evidence(row,d);
  const messages=row.issues.map((issue,i)=>`<div class="finding">
     ${i>0?`<b>${esc(issueType(issue.rule_id)[0])}</b>`:""}
     <p>${explain(issue,row,d)}</p></div>`).join("");
  const action = example ? (fixed ?
    button("undo",icon("reset")+"Undo fix","outline") :
    button("confirm",icon("check")+"Fix spelling","primary")) : "";
  const good = fixed ? "Spelling fixed. The original entry is safe." : "No issues found in these checks.";
  return `<aside id="inspector" aria-label="Details for record ${esc(row.id)}" tabindex="-1">
    <div class="detail-title">
      <div><small>${idLabel(row)} · ${esc(row.clean.village)}</small>
      <h2>${fixed?"Spelling fixed":row.issues.length?esc(issueType(row.issues[0].rule_id)[0]):"Record details"}</h2></div>
      <span>${icon("layers")}${esc(row.trip)}</span>
    </div>
    ${review?lead:comparison(row)}
    ${messages || `<p class="clear">${icon("check")}${good}</p>`}
    ${review && !lead?comparison(row):""}
    <div class="actions">${action}
      ${more?button("advance","Next record","outline"):""}
    </div>
    ${review && lead?`<details><summary>See full record</summary>${comparison(row)}</details>`:""}
    ${history(row)}
  </aside>`;
}

function entry(row,d,s) {
  const v=row[s.mode], review=s.tab==="review", selected=s.active===row.uid;
  const [reason,glyph,tone]=row.issues.length ? issueType(row.issues[0].rule_id) : ["No issues","check","green"];
  const material=v.material || row.stream || row.raw.material || "Unknown";
  const extra=row.issues.length>1 ? `<span class="extra"> +${row.issues.length-1}</span>` : "";
  const title=review ? esc(reason) : esc(material);
  const sub=review?`${idLabel(row)} · ${esc(row.clean.village)}`:`${idLabel(row)} · ${esc(v.village)} · ${esc(v.date)}`;
  const note=review?(row.raw.quantity==null?"":measurement(row.raw)):`<b>${measurement(v)}</b><small>${esc(reason)}</small>`;
  return button("row",`${chip(glyph,tone)}<span class="entry-text"><b>${title}${extra}</b>
    <small>${sub}</small></span><span class="trailing">${note}</span>${icon("down")}`,
    `entry ${selected?"selected":""}`,`data-uid="${esc(row.uid)}" aria-expanded="${selected}"`);
}

function showMatchFirst(row,filter) {
  if(!filter || row.issues[0]?.rule_id===filter) return row;
  return {...row,issues:row.issues.filter(i=>i.rule_id===filter)
    .concat(row.issues.filter(i=>i.rule_id!==filter))};
}

function listed(d,s) {
  const term=s.search.trim().toLowerCase();
  const rows=d.rows.filter(row=>{
    if(s.tab==="review" && !row.issues.length) return false;
    if(s.filter && !row.issues.some(i=>i.rule_id===s.filter)) return false;
    if(!term) return true;
    return [row.id,row.trip,...Object.values(row.raw),...Object.values(row.clean),
      row.suggestion,...row.issues.flatMap(i=>[i.rule_id,issueType(i.rule_id)[0]])]
      .join(" ").toLowerCase().includes(term);
  });
  // The only correction supported by this example comes first in the review list.
  // Leave source order, row IDs and downloads unchanged.
  if(s.tab==="review" && d.sample==="trips") {
    const i=rows.findIndex(row=>isExample(row,d));
    if(i>0) rows.unshift(...rows.splice(i,1));
  }
  return rows;
}

function results(d,s) {
  const review=s.tab==="review", rows=listed(d,s);
  const pages=Math.max(1,Math.ceil(rows.length/pagesize));
  s.page=Math.min(pages-1,Math.max(s.page,0));
  const start=s.page*pagesize, slice=rows.slice(start,start+pagesize).map(row=>showMatchFirst(row,s.filter));
  const current=s.active===null ? null : slice.find(r=>r.uid===s.active) || slice[0];
  if(current) s.active=current.uid;
  const position=slice.indexOf(current)+start;
  const pager=pages>1 ? button("prev","Previous","outline",s.page?"":"disabled")+
    button("next","Next","outline",s.page===pages-1?"disabled":""):"";
  const count=rows.length?`${start+1}–${start+slice.length} of ${rows.length}`:"0 records";
  const empty=`<div class="empty"><h2>No matches</h2><p>Try a different name or clear your filters.</p>
    ${button("clear","Clear filters","outline")}</div>`;
  return `<div class="results ${review?"review":"all"} ${!rows.length?"no-results":""}">
    <section class="stack" aria-label="${review?"Records to check":"All records"}">
    ${rows.length?slice.map(r=>entry(r,d,s)).join(""):empty}
    <div class="pagination"><span aria-live="polite">${count}</span>${pager}</div>
    </section>
    ${current?detail(current,d,review,position<rows.length-1):""}
  </div>`;
}

function filters(d,s) {
  const full=d.rows.flatMap(row=>row.issues.map(i=>i.rule_id));
  const options=[...new Set(full)].sort((a,b)=>issueType(a)[0].localeCompare(issueType(b)[0]));
  return `<div class="filters">
    <label class="search">${icon("search")}<input type="search" id="search" maxlength="80" autocomplete="off" aria-label="Search records" placeholder="Search" value="${esc(s.search)}"></label>
    <label class="choose">
      <select id="filter" aria-label="Filter by issue"><option value="">All issues</option>
      ${options.map(k=>`<option value="${esc(k)}" ${k===s.filter?"selected":""}>${esc(issueType(k)[0])}</option>`).join("")}
      </select>
    </label>

  </div>`;
}

function records(d,s) {
  const review=s.tab==="review";
  return `${s.filters?filters(d,s):""}
    ${review && d.sample==="confirmed"?`<div class="success" role="status">${icon("check")}
    <div><b>Spelling fixed</b><p>Record 006 now says Plastic.</p></div>
    ${button("undo",icon("reset")+"Undo fix","plain")}</div>`:""}
    ${review?"":`<div class="options"><span>Show values</span>
      <div class="switch">${["raw","clean"].map((mode,i)=>button(mode,["Before","After"][i],"",`aria-pressed="${s.mode===mode}"`)).join("")}</div>
    </div>`}
    ${results(d,s)}`;
}

const downloads=[
  ["report.pdf","Summary report","Read the results and charts.","report"],
  ["cleaned.csv","Cleaned records","Open the cleaned data in a spreadsheet.","table"],
  ["findings.csv","Issues to check","See each issue and what to check.","alert"],
  ["source.csv","Original records","See the entries before cleaning.","layers"],
  ["results.zip","Full results","Get the report, tables, settings and change history.","archive"]
];
function exportPanel(d) {
  return `<section class="wide"><h2>Download results</h2>
    <p>${examples[d.sample]} · All ${d.summary.rows} sample records. ${d.sample==="confirmed"?"Includes the spelling fix for record 006.":""}</p>
    ${downloads.map(([file,label,desc,glyph])=>{
      const link=d.files?.[file];
      if(!link?.path) return `<p>${label} unavailable.</p>`;
      const ext=file.split(".")[1].toUpperCase();
      return `<a class="download" href="${esc(link.path)}" download>${chip(glyph,"green")}<span><b>${label}</b>
        <small>${desc}</small></span><em>${ext} ${icon("download")}</em></a>`;
    }).join("")}
    <details><summary>About these files</summary>
    <p>WasteDataKit ${esc(d.version)}</p>
    <small>Run ID</small><code>${esc(d.run)}</code>
    <small>Input SHA-256</small><code>${esc(d.fingerprint)}</code></details></section>`;
}

function fresh(tab="review") {
  return {tab,active:"",mode:"clean",search:"",page:0,filter:"",filters:false};
}

// Use one inspector. On narrow screens the open record and its controls stay
// together, even after a search, page change or rotation.
function placeDetail(root) {
  const inspector=root.querySelector("#inspector"), entry=root.querySelector(".selected");
  if(!inspector || !entry) return;
  const mobile=root.clientWidth<820;
  if(mobile && entry.nextElementSibling!==inspector) entry.after(inspector);
  if(!mobile && inspector.parentElement!==root.querySelector(".results"))
    root.querySelector(".results").append(inspector);
}

export default function render(component) {
  const {parentElement,data,setStateValue}=component;
  const root=parentElement.querySelector("#study");
  if(!root || !data?.view) return;
  const d=data.view;
  let s=root.demoState || fresh();
  const changed=s.sample && s.sample!==d.sample;
  if(s.sample!==d.sample) {
    const keepRecord=changed && [s.sample,d.sample].every(name=>name!=="villages") && s.tab==="all";
    s=fresh(keepRecord?"all":"review");
    if(keepRecord) s.active=d.rows.find(row=>isExample(row,d))?.uid;
    s.sample=d.sample;
  }
  root.demoState=s;
  if(!root.demoObserver && typeof ResizeObserver!=="undefined"){
    root.demoObserver=new ResizeObserver(()=>placeDetail(root));
    root.demoObserver.observe(root);
  }
  if(data.task==="export") s.tab="export";

  function request(sample,task){
    if(root.hasAttribute("aria-busy")) return;
    const action=sample+"/"+task;
    if(task==="view"){
      root.setAttribute("aria-busy","true");
      root.innerHTML='<p role="status" class="loader">Checking the sample…</p>';
    }
    if(data.portable) setStateValue("request",action);
    else component.setTriggerValue("request",action);
  }

  function show() {
    root.removeAttribute("aria-busy");
    const tabs=[["review","To check","clipboard"],["all","All records","list"],["score","Score","chart"]];
    const browsing=["review","all"].includes(s.tab);
    const panel=browsing?records(d,s):s.tab==="score"?scoreView(d):exportPanel(d);
    root.innerHTML=header(d,data)+`<main class="inner">
      <nav aria-label="Views">
        ${tabs.map(([id,name,glyph])=>button(id,icon(glyph)+name,"tab",`aria-pressed="${s.tab===id}"`)).join("")}
        ${browsing?button("filters",icon(s.filters?"close":"search")+'<span>'+(s.filters?"Close filters":"Search and filter")+'</span>',"filter-toggle",`aria-label="Search and filter" aria-expanded="${s.filters}"`):""}
      </nav>
      <div id="panel">${panel}</div>
      <footer><span>WasteDataKit ${esc(d.version)} · A. M. Sanjeev</span>
      <span>${data.portable?"Saved examples":"Sample data"} · No uploads</span>
      ${button("top","Back to top","plain top")}
      <a href="${baseURL}/blob/main/docs/web.md" rel="noopener noreferrer" target="_blank">Guide</a>
      <a href="${baseURL}" target="_blank" rel="noopener noreferrer">${icon("code")}GitHub</a></footer>
      </main>${guide()}`;
    placeDetail(root);
  }

  function updateList() {
    root.querySelector(".results").outerHTML=results(d,s);
    placeDetail(root);
  }
  function focus(selector,scroll=false) {
    const element=root.querySelector(selector);
    if(!element) return;
    element.focus({preventScroll:true});
    if(scroll) element.scrollIntoView({block:"start"});
  }
  function choose(uid) {
    s.active=uid;
    updateList();
    const mobile=root.clientWidth<820;
    const el=root.querySelector(".selected");
    const outside=el && (el.getBoundingClientRect().top<70 || el.getBoundingClientRect().bottom>window.innerHeight-40);
    focus(".selected",mobile || outside);
    if(!mobile) {
      const box=root.querySelector("#inspector")?.getBoundingClientRect();
      if(box && box.top>window.innerHeight*.6) root.querySelector(".results").scrollIntoView({block:"start"});
    }
  }

  root.oninput=e=>{
    if(e.target.id!=="search" || e.isComposing) return;
    s.search=e.target.value;
    s.page=0;
    s.active="";
    // Only replace the list. The search field and phone keyboard stay in place.
    updateList();
  };
  root.onchange=e=>{
    if(e.target.id==="sample") request(e.target.value,"view");
    if(e.target.id==="filter"){
      s.filter=e.target.value;
      s.page=0;
      s.active="";
      show();
      focus("#filter");
    }
  };
  root.onclick=e=>{
    const b=e.target.closest("[data-action]");
    if(!b || b.disabled) return;
    const action=b.dataset.action;
    if(action==="top") {
      root.querySelector("header").scrollIntoView({block:"start"});
      focus("#sample");
      return;
    }
    if(action==="help") return root.querySelector("dialog").showModal();
    if(action==="close") return root.querySelector("dialog").close();
    if(action==="confirm" || action==="undo")
      return request(action==="confirm"?"confirmed":"trips","view");
    if(action==="export" && !data.portable) return request(d.sample,"export");
    if(["score","review","all","export"].includes(action)){
      Object.assign(s,fresh(action));
      show();
      focus(`[data-action="${action}"]`,root.querySelector("nav").getBoundingClientRect().top<64);
      return;
    }
    if(action==="filters" || action==="clear"){
      s.filters=action==="clear" || !s.filters;
      s.filter=s.search="";
      s.page=0;
      s.active="";
      show();
      focus(s.filters?"#search":'[data-action="filters"]');
      return;
    }
    if(action==="row") {
      if(s.active===b.dataset.uid && root.clientWidth<820){
        s.active=null;
        updateList();
        focus(`[data-uid="${b.dataset.uid}"]`);
      } else choose(b.dataset.uid);
      return;
    }
    if(action==="advance"){
      const rows=listed(d,s), i=rows.findIndex(row=>row.uid===s.active)+1;
      if(i && i<rows.length){
        s.page=Math.floor(i/pagesize);
        choose(rows[i].uid);
      }
      return;
    }
    if(action==="prev" || action==="next"){
      s.page+=action==="next"?1:-1;
      s.active="";
      updateList();
      focus(".selected",true);
    }
    if(action==="raw" || action==="clean"){
      s.mode=action;
      show();
      focus(`[data-action="${action}"]`);
    }
  };
  show();
  if(changed) focus(s.tab==="all"?".selected":"#sample");
}

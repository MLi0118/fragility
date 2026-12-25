"""Render local, self-contained, searchable tables without a server."""
import csv,json
from harvest import OUT

def main():
    pages={}
    for table in ('policies','inventory','pairwise','repetition','ordered_retries','core','controls_core','complete_core','controls_switch','specific','stratified','oracle'):
        with (OUT/(table+'.csv')).open() as f:
            columns,*rows=csv.reader(f)
        pages[table]=[columns,rows]
    source="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lean | Offline diagnostic tables</title>
<style>
body{margin:2.5vw;color:#142b3b;font:15px/1.45 system-ui;background:#f8f9fa}h1{font-size:24px;margin-bottom:6px}
#filter{display:flex;gap:10px;flex-wrap:wrap;align-items:end}select,input{display:block;max-width:300px;padding:7px;border:1px solid #98b3b8;border-radius:5px;background:white;font:inherit}
#wrap{overflow:auto;max-height:65vh;background:white;border:1px solid #c8d6de}table{border-collapse:separate;border-spacing:0;width:100%;font:14px/1.5 system-ui;font-variant-numeric:tabular-nums}th,td{padding:6px 10px;white-space:nowrap;text-align:right;border-bottom:1px solid #e3e9ee}th{position:sticky;top:0;background:#204156;color:white;cursor:pointer}td:first-child,th:first-child{text-align:left;position:sticky;left:0}td:first-child{background:#eef4f8}th:first-child{z-index:2}tr:hover td{background:#e2f6ea}p{max-width:90em}a{color:#156477}
</style>
<h1>Lean proof selection · offline results</h1>
<div id="filter"><label>Table<select id="table"></select></label></div>
<p id="notes"></p><div id="wrap"><table><thead id="head"></thead><tbody id="body"></tbody></table></div>
<p id="foot"></p><p>Click a column to sort. Rates, similarities, differences and intervals use fractions unless marked pp. An em dash means unavailable. Counts can be fractional because selection and tie breaking are averaged. Costs include unsuccessful problems. See <a href="REPORT.md">methods and interpretation</a>.</p>
<script>
const data=DATA;
const el=id=>document.getElementById(id);
const hints={
policies:'B is the maximum number of verifier submissions. Deltas are relative to random. The passM ceiling spends up to M calls. The proxy uses text and termination only.',
inventory:'M_frequency maps pool size to problem count. Views marked True reuse data from earlier rows. Both covers miniF2F validation and Lean Workbook.',
pairwise:'Difference equals policy minus reference. Positive favors the policy.',
repetition:'Earlier uses any prior failed attempt. Permuted averages opportunities across random orderings. FF and FP use all unordered pairs.',
ordered_retries:'A hit matches any earlier failed draw. Compiler_only retains solved and failed statuses.',
core:'FP minus FF within each problem. Negative means winning attempts were farther from failures. M = 2 cannot identify this comparison.',
complete_core:'Only solved and completed failed draws. This is an outcome-conditioned sensitivity analysis.',
controls_core:'Source holds candidate model and prompt fixed. Gate uses the actual triggering failure. Both_eos additionally requires the full text proxy score.',
controls_switch:'At B = 2, choose a random first attempt and then switch model or prompt source after a failure.',
specific:'EOS ranks terminated attempts first. Switch policies all change model after a random first failure.',
stratified:'Model switching by dataset, and matched-source comparisons on the same eligible problems.',
oracle:'Oracle takes a success whenever possible and minimizes cost within ties. Replays include both orders. Total measures archived time in seconds.'};
const choices=el('table');
for(const name of Object.keys(data)) choices.add(new Option(name,name));
let cols,records,filters,query,idx,dir;
function init(){
 const name=choices.value;
 [cols,records]=data[name];idx=-1;dir=1;
 el('notes').textContent=hints[name];
 while(el('filter').childElementCount>1)el('filter').lastChild.remove();
 filters=[];
 for(const k of ['corpus','scope','B','split','metric','reference','condition','filter','cost','comparison']){
  const i=cols.indexOf(k);if(i<0)continue;
  const box=document.createElement('label');box.textContent=k;
  const s=document.createElement('select');s.add(new Option('Any',''));
  for(const v of new Set(records.map(r=>r[i])))if(v)s.add(new Option(v,v));
  if(k==='corpus'&&name!=='inventory')s.value=Array.from(s.options).some(o=>o.value==='3B.restart')?'3B.restart':'';
  if(k==='scope')s.value='all';
  if(k==='B')s.value='2';
  box.append(s);el('filter').append(box);filters.push([i,s]);s.onchange=render;
 }
 query=document.createElement('input');query.placeholder='Filter rows';query.oninput=render;el('filter').append(query);
 el('head').replaceChildren();const tr=el('head').insertRow();
 cols.forEach((c,i)=>{const h=document.createElement('th');h.textContent=c;h.onclick=()=>{dir=idx===i?-dir:1;idx=i;render()};tr.append(h)});
 render();
}
function render(){
 const rows=records.filter(r=>filters.every(([i,s])=>!s.value||r[i]===s.value)&&r.join(' ').toLowerCase().includes(query.value.toLowerCase()));
 if(idx>=0)rows.sort((a,b)=>dir*(isFinite(a[idx])&&isFinite(b[idx])?a[idx]-b[idx]:a[idx].localeCompare(b[idx])));
 el('body').replaceChildren();
 for(const r of rows.slice(0,500)){
  const tr=el('body').insertRow();
  for(const v of r){const td=tr.insertCell();td.title=v;td.textContent=!v?'—':isFinite(v)?Math.abs(+v)<1e-10?'0':Number((+v).toPrecision(5)).toString():v}
 }
 el('foot').textContent=(rows.length>500?'Showing first 500 of ':'')+rows.length+' matching rows. '+(!rows.length?'Try a different budget, metric or pool. ':'');
 el('wrap').scrollTop=0;
}
choices.onchange=init;init();
</script></html>"""
    (OUT/'tables.html').write_text(source.replace('DATA',json.dumps(pages,separators=(',',':')).replace('</','<\\/')))
if __name__=='__main__':main()

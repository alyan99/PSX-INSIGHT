"use client";
import {useEffect,useState, type FormEvent} from "react";

import {Analysis,pct,type Signals,type Filing,type News} from "./analysis";
import {PriceHistory,ScenarioTable,type Point,type Scenarios} from "./scenarios";
type Order={gross:string;brokerage:string;fixed:string;other:string;total:string};
type Candidate={rank:number;minimum_shares:number;source:string;history:Point[];scenarios:Scenarios;day:string;symbol:string;name:string;price:string;minimum_cost:string;max_shares:number;
  maximum_order:Order;minimum_order:Order;remaining:string;signals:Signals;sector:string|null;fundamentals:Filing[];news:News[]};
type Result={method?:string;session_day?:string;eligible_count:number;shared_sectors:{sector:string;symbols:string[]}[];unknown_sectors:string[];timeframe:string;index:string;as_of:string;reason:string|null;required_sessions?:number;candidates:Candidate[]};
const horizons=["1 week","1 month","3 months","6 months","1 year"];
const charges=[["brokerage_pct","Brokerage (%)","0.15"],["minimum_brokerage","Minimum brokerage (PKR)","5.00"],
  ["fixed_charge","Fixed charge (PKR)","0.00"],["other_pct","Other charges (%)","0.00"]];
const format=(value:string)=>Number(value).toLocaleString("en-PK",{minimumFractionDigits:2,maximumFractionDigits:2});

function PeriodEstimate({scenarios,timeframe}:{scenarios:Scenarios;timeframe:string}){
  const base=scenarios.cases.find(item=>item.label==="Base");
  return <span className="period-estimate">{timeframe} historical estimate: {base ? "PKR "+format(base.exit_price)+" per share" : "Insufficient price history"}</span>;
}

function Breakdown({order}:{order:Order}){
  return <dl>{([["Share value",order.gross],["Brokerage",order.brokerage],["Fixed charge",order.fixed],
    ["Other charges",order.other],["Total",order.total]]).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{format(value)}</dd></div>)}</dl>;
}

export default function ScreenForm({quick=false}:{quick?:boolean}){
  const [custom,setCustom]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [result,setResult]=useState<Result|null>(null);
  const [detailSymbol,setDetailSymbol]=useState("");
  useEffect(()=>{
    const sync=()=>setDetailSymbol(location.hash.startsWith("#company-") ? location.hash.slice(9) : "");
    sync();
    window.addEventListener("hashchange",sync);
    return ()=>window.removeEventListener("hashchange",sync);
  },[]);
  const detail=result?.candidates.find(c=>c.symbol===detailSymbol);
  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    const payload={budget:form.get("budget"),minimum_shares:Number(form.get("minimum_shares") ?? 1),
      timeframe:form.get("timeframe"),risk:form.get("risk") ?? "Any",shariah_only:form.has("shariah"),
      ...(custom ? {fees:Object.fromEntries(charges.map(([name])=>[name,form.get(name)]))} : {})};
    if (location.hash.startsWith("#company-")) history.replaceState(null,"",location.pathname);
    setDetailSymbol("");
    setBusy(true);setResult(null);setError("");
    try{
      const res=await fetch("/api/recommendations",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      const data=await res.json();
      if(!res.ok) throw new Error(data.message ?? "Screening unavailable.");
      setResult(data);
    }catch(e){setError(e instanceof Error ? e.message : "Screening unavailable.");}
    finally{setBusy(false);}
  }
  return <><form aria-busy={busy} hidden={!!detail} className="screen-form" method="post" onSubmit={submit} onChange={()=>{setResult(null);setError("");}}>
    <fieldset disabled={busy}><legend>{quick?"Screen your budget":"Investment preferences"}</legend>
      <div className="fields">
      <label>Budget (PKR)<input type="number" name="budget" required min="0.01" max="1000000000" step="0.01" placeholder="10,000" defaultValue={quick?"10000":undefined}/></label>
      {!quick && <label>Minimum whole shares<input type="number" name="minimum_shares" min="1" max="10000000" step="1" defaultValue="1" required/></label>}
      <label>Timeframe<select name="timeframe" defaultValue="1 month">{horizons.map(h=><option key={h}>{h}</option>)}</select></label>
      {!quick && <label>Risk preference<select name="risk">{["Any","Low","Medium","High"].map(r=><option key={r}>{r}</option>)}</select></label>}</div>
      {!quick && <><label><input type="checkbox" name="shariah"/> Verified Shariah-compliant companies only</label>
      <p>Risk filters match the estimated category exactly. The timeframe selects the historical lookback. Shariah-only requires verified compliance.</p>
      <h2>Transaction fees</h2><p>Illustrative estimate per order: 0.15% brokerage with a PKR 5 minimum. Fixed and other charges default to zero. Scenarios apply the same schedule to the sale.</p>
      <label><input type="checkbox" checked={custom} onChange={e=>setCustom(e.target.checked)}/> Customize fees</label>
      {custom && <div className="fields">{charges.map(([name,label,value])=><label key={name}>{label}<input name={name} type="number" required min="0" max={name.endsWith("pct")?"10":"1000000"} step={name.endsWith("pct")?"0.0001":"0.01"} defaultValue={value}/></label>)}</div>}
      </>}
      {quick && <p>One share minimum · standard fees</p>}
      <button type="submit">{busy?"Checking…":"Find affordable companies"}</button>
    </fieldset></form>
    {busy && <p role="status">Checking eligible companies…</p>}
    {error && <p role="alert">{error}</p>}
    {result && <section id="results">{detail && <><a href="#results">Back to all alternatives</a><h2>{detail.name} · {detail.symbol}</h2></>}<h2 hidden={!!detail} role="status">{result.reason && !result.candidates.length && !result.reason.startsWith("Minimum order exceeds budget") ? "No verified matches for this screen" : `${result.candidates.length} affordable ${result.candidates.length===1 ? "alternative" : "alternatives"}`}</h2>
    <p>{result.index} · Research session {result.session_day ?? result.as_of.slice(0,10)} · {result.timeframe}</p>
    {result.reason ? <p>{result.reason}{result.reason.includes("Insufficient") ? ". Required daily observations: "+result.required_sessions : ""}</p> : <><p>Showing {result.candidates.length} of {result.eligible_count} eligible companies by trailing return. Each alternative uses the full budget. Ties use symbol order.</p>
    {result.shared_sectors.map(g=><p className="sector-note" key={g.sector}><strong>Shared sector: {g.sector}.</strong> {g.symbols.join(", ")} may respond similarly to regulation, commodity prices or economic conditions.</p>)}
    {result.unknown_sectors.length>0 && <p>Unknown sector: {result.unknown_sectors.join(", ")}.</p>}
    {(detail ? [detail] : result.candidates).map(c=><details open={detail ? true : undefined} className="alternative" key={(detail ? "detail-" : "card-")+c.symbol}><summary><strong>#{c.rank} {c.symbol} · {c.name}</strong> · PKR {format(c.price)} per share (close {c.day}) · {c.sector ?? "Unknown sector"} · {pct(c.signals.historical_return)} historical return · {c.signals.risk} risk · up to {c.max_shares.toLocaleString()} shares<PeriodEstimate scenarios={c.scenarios} timeframe={result.timeframe}/></summary>
    {!detail && <a href={"#company-"+c.symbol}>Open company detail</a>}
    <p>Rank {c.rank} by {result.timeframe} historical return ({pct(c.signals.historical_return)}). The requested {c.minimum_shares} shares cost PKR {format(c.minimum_cost)} including fees and fit your budget.</p>
    <p>Closing price PKR {format(c.price)} · trading date {c.day} · {c.source}</p>
    <PriceHistory history={c.history} symbol={c.symbol}/>
    <ScenarioTable data={c.scenarios} shares={c.max_shares}/>
    <p>The base estimate applies the median historical return over the selected timeframe to the closing price.</p>
    <p>Calibrated probability and validated forecast unavailable. Dividend and announcement coverage unavailable.</p><Analysis s={c.signals} sector={c.sector} filings={c.fundamentals} news={c.news}/><h3>Requested minimum</h3><Breakdown order={c.minimum_order}/>
    <h3>Maximum purchase</h3><Breakdown order={c.maximum_order}/><p>Cash remaining {format(c.remaining)}</p><small>Ranking: {result.method} · Scenarios: historical-deciles-v1</small></details>)}</>}</section>}
  </>;
}

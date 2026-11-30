"use client";
import {useState} from "react";
import {useRouter} from "next/navigation";
import {PriceHistory,tradingDate,type Point} from "./screen/scenarios";

export type ClosingData={mode:string;companies:{symbol:string;name:string}[];symbol:string;history:Point[]};

export function ClosingChart({data}:{data:ClosingData|null}){
  const [sessions,setSessions]=useState(21);
  const router=useRouter();
  const points=data?.history.slice(-sessions)??[];
  const last=points.at(-1);
  return <section className="market-panel"><h2>Closing prices</h2>
    {!data?<p>Price history is unavailable.</p>:<>
      <div className="chart-controls"><label>Company <select value={data.symbol} onChange={e=>router.replace("/?symbol="+encodeURIComponent(e.target.value),{scroll:false})}>
        {data.companies.map(c=><option key={c.symbol} value={c.symbol}>{c.symbol} · {c.name}</option>)}</select></label>
        <label>Chart range <select value={sessions} onChange={e=>setSessions(Number(e.target.value))}><option value={21}>1 month</option><option value={63}>3 months</option></select></label></div>
      {last?<><p className="market-price">PKR {Number(last.close).toLocaleString("en-PK",{minimumFractionDigits:2,maximumFractionDigits:2})}</p>
      <p>Latest stored close · {tradingDate(last.day)}</p><PriceHistory key={data.symbol+"-"+sessions+"-"+last.day} history={points} symbol={data.symbol}/></>:<p>No stored closes for this company.</p>}
    </>}
  </section>;
}

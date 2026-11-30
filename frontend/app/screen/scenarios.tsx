import {useState} from "react";

const dateOptions = {day:"numeric",month:"short",timeZone:"UTC"} as const;
const axisDate = new Intl.DateTimeFormat("en-GB",dateOptions);
const fullDate = new Intl.DateTimeFormat("en-GB",{...dateOptions,year:"numeric"});
export function tradingDate(day:string, compact=false){
  return (compact ? axisDate : fullDate).format(new Date(day+"T00:00:00Z"));
}

export type Point = {day:string; close:string};
export type Scenarios = {windows:number;cases:{label:string;exit_price:string;exit_fees:string;profit_loss:string;net_return:string}[]};
const cash=(value:string)=>Number(value).toLocaleString("en-PK",{minimumFractionDigits:2,maximumFractionDigits:2});

export function PriceHistory({history,symbol}:{history:Point[];symbol:string}){
  const [selected,setSelected]=useState(history.length-1);
  const prices=history.map(p=>Number(p.close));
  const low=Math.min(...prices),high=Math.max(...prices);
  const left=78, right=392, top=30, bottom=147;
  const floor=high===low?Math.max(0,low-0.02):low;
  const ceiling=high===low?high+0.02:high;
  const x=(i:number)=>history.length===1?(left+right)/2:left+(right-left)*i/(history.length-1);
  const y=(value:number)=>bottom-(bottom-top)*(value-floor)/(ceiling-floor);
  const ticks=Array.from(new Set(Array.from({length:5},(_,i)=>Number((floor+(ceiling-floor)*i/4).toFixed(2)))));
  const dates=Array.from(new Set([0,Math.floor((history.length-1)/2),history.length-1]));
  function inspect(event:React.PointerEvent<SVGSVGElement>){
    const svg=event.currentTarget;
    const matrix=svg.getScreenCTM();
    if(!matrix)return;
    const local=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
    const index=Math.round((local.x-left)/(right-left)*(history.length-1));
    setSelected(Math.max(0,Math.min(history.length-1,index)));
  }
  const reading=tradingDate(history[selected].day)+" · PKR "+cash(history[selected].close);
  return <figure className="history">
    <figcaption><strong>Daily closing price</strong> · {tradingDate(history[0].day)} to {tradingDate(history[history.length-1].day)}</figcaption>
    <svg viewBox="0 0 400 174" role="img" onPointerDown={inspect} onPointerMove={inspect}
      aria-label={symbol+" daily closes, range PKR "+cash(String(low))+" to "+cash(String(high))}>
      <g fill="currentColor" fontSize="11">
        <text x={left-7} y="15" textAnchor="end">PKR</text>
        {ticks.map(v=><g key={v}><line x1={left} x2={right} y1={y(v)} y2={y(v)} stroke="currentColor" opacity=".25"/>
          <text x={left-7} y={y(v)} dominantBaseline="middle" textAnchor="end">{cash(String(v))}</text></g>)}
        {dates.map(i=><text key={i} x={x(i)} y="168" textAnchor={i===0?"start":i===history.length-1?"end":"middle"}>{tradingDate(history[i].day,true)}</text>)}
      </g>
      <polyline fill="none" stroke="currentColor" strokeWidth="2" points={prices.map((v,i)=>x(i)+","+y(v)).join(" ")}/>
      <line x1={x(selected)} x2={x(selected)} y1={top} y2={bottom} stroke="currentColor" strokeDasharray="3 3" opacity=".65"/>
      <circle cx={x(selected)} cy={y(prices[selected])} r="4" fill="currentColor"/>
      <text x={right} y="15" textAnchor="end" fill="currentColor" fontSize="12">{reading}</text>
    </svg>
    <label>Inspect trading date <input type="range" min="0" max={history.length-1} value={selected} aria-valuetext={reading} onChange={e=>setSelected(Number(e.target.value))}/></label>
    <output>Selected close · {reading}</output>
  </figure>;
}

export function ScenarioTable({data,shares}:{data:Scenarios;shares:number}){
  return <div className="scenario"><h3>Hypothetical sale of {shares.toLocaleString()} shares</h3>
    {data.cases.length ? <><p>Based on {data.windows} overlapping historical windows. Downside, base and upside use the 10th, 50th and 90th percentiles. Losses can exceed the downside example.</p>
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Fee-adjusted sale scenarios"><table><caption>Entry and exit fees included · PKR</caption><thead><tr>
    <th>Case</th><th>Exit price</th><th>Exit fees</th><th>Profit / loss</th><th>Net return</th>
    </tr></thead><tbody>{data.cases.map(c=><tr key={c.label}><th scope="row">{c.label}</th>
    <td>{cash(c.exit_price)}</td><td>{cash(c.exit_fees)}</td><td>{cash(c.profit_loss)}</td><td>{(100*Number(c.net_return)).toFixed(2)}%</td>
    </tr>)}</tbody></table></div></> : <p>Too few historical windows for scenarios.</p>}
  </div>;
}

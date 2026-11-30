import {useEffect,useRef,useState} from "react";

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
  const [zoom,setZoom]=useState(1);
  const viewport=useRef<HTMLDivElement>(null);
  const dayMs=86400000;
  const first=Date.parse(history[0].day);
  const offsets=history.map(point=>(Date.parse(point.day)-first)/dayMs);
  const dayCount=offsets[offsets.length-1]+1;
  const step=[44,60,90,130][zoom];
  const left=78, right=left+step*(dayCount-1), top=30, bottom=147;
  const width=right+38;
  const floor=high===low?Math.max(0,low-0.02):low;
  const ceiling=high===low?high+0.02:high;
  const x=(i:number)=>left+step*offsets[i];
  const selectedX=x(selected);
  useEffect(()=>{
    const el=viewport.current;
    if(!el)return;
    if(selectedX<el.scrollLeft+20 || selectedX>el.scrollLeft+el.clientWidth-20){
      el.scrollLeft=selectedX-el.clientWidth/2;
    }
  },[selectedX]);
  const y=(value:number)=>bottom-(bottom-top)*(value-floor)/(ceiling-floor);
  const ticks=Array.from(new Set(Array.from({length:5},(_,i)=>Number((floor+(ceiling-floor)*i/4).toFixed(2)))));
  const dates=Array.from({length:dayCount},(_,i)=>new Date(first+i*dayMs).toISOString().slice(0,10));
  function inspect(event:React.PointerEvent<SVGSVGElement>){
    const svg=event.currentTarget;
    const matrix=svg.getScreenCTM();
    if(!matrix)return;
    const local=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
    const offset=Math.round((local.x-left)/step);
    const index=offsets.indexOf(offset);
    if(index>=0)setSelected(index);
  }
  const reading=tradingDate(history[selected].day)+" · PKR "+cash(history[selected].close);
  return <figure className="history">
    <figcaption><strong>Daily closing price</strong> · {tradingDate(history[0].day)} to {tradingDate(history[history.length-1].day)}</figcaption>
    <div className="chart-zoom"><button type="button" disabled={zoom===0} onClick={()=>setZoom(zoom-1)}>Zoom out</button>
      <button type="button" disabled={zoom===3} onClick={()=>setZoom(zoom+1)}>Zoom in</button></div>
    <div className="daily-plot" ref={viewport} role="region" aria-label="Scrollable daily price chart" tabIndex={0}>
    <svg style={{width,height:174}} viewBox={`0 0 ${width} 174`} role="img" onPointerDown={inspect} onPointerMove={inspect}
      aria-label={symbol+" daily closes, range PKR "+cash(String(low))+" to "+cash(String(high))}>
      <g fill="currentColor" fontSize="11">
        <text x={left-7} y="15" textAnchor="end">PKR</text>
        {ticks.map(v=><g key={v}><line x1={left} x2={right} y1={y(v)} y2={y(v)} stroke="currentColor" opacity=".25"/>
          <text x={left-7} y={y(v)} dominantBaseline="middle" textAnchor="end">{cash(String(v))}</text></g>)}
        {dates.map((day,i)=><text key={day} x={left+i*step} y="168" textAnchor="middle">{tradingDate(day,true)}</text>)}
      </g>
      <path fill="none" stroke="currentColor" strokeWidth="2" d={prices.map((v,i)=>(i===0 || offsets[i]-offsets[i-1]>1?"M":"L")+x(i)+" "+y(v)).join(" ")}/>
      {prices.map((v,i)=><circle key={history[i].day} cx={x(i)} cy={y(v)} r="2.5" fill="currentColor"/>)}
      <line x1={x(selected)} x2={x(selected)} y1={top} y2={bottom} stroke="currentColor" strokeDasharray="3 3" opacity=".65"/>
      <circle cx={x(selected)} cy={y(prices[selected])} r="4" fill="currentColor"/>
      <text x={Math.max(155,Math.min(width-5,selectedX+65))} y="15" textAnchor="end" fill="currentColor" fontSize="12">{reading}</text>
    </svg></div>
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

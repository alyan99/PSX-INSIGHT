import {useState} from "react";

export type Point = {day:string; close:string};
export type Scenarios = {windows:number;cases:{label:string;exit_price:string;exit_fees:string;profit_loss:string;net_return:string}[]};
const cash=(value:string)=>Number(value).toLocaleString("en-PK",{minimumFractionDigits:2,maximumFractionDigits:2});

export function PriceHistory({history,symbol}:{history:Point[];symbol:string}){
  const [selected,setSelected]=useState(history.length-1);
  const prices=history.map(p=>Number(p.close));
  const low=Math.min(...prices),high=Math.max(...prices);
  const x=(i:number)=>4+392*i/Math.max(1,prices.length-1);
  const y=(v:number)=>high===low?50:94-88*(v-low)/(high-low);
  return <figure className="history">
    <figcaption><strong>Daily closing price</strong> · {history[0].day} to {history.at(-1)?.day}</figcaption>
    <svg viewBox="0 0 400 100" role="img" aria-label={symbol+" daily closes, range PKR "+cash(String(low))+" to "+cash(String(high))}>
      <polyline fill="none" stroke="currentColor" strokeWidth="2" points={prices.map((v,i)=>x(i)+","+y(v)).join(" ")}/>
      <circle cx={x(selected)} cy={y(prices[selected])} r="4" fill="currentColor"/>
    </svg>
    <label>Inspect trading date <input type="range" min="0" max={history.length-1} value={selected} onChange={e=>setSelected(Number(e.target.value))}/></label>
    <output>{history[selected].day} · PKR {cash(history[selected].close)}</output>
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

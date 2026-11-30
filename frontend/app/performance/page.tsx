

export const dynamic="force-dynamic";
type Metric=string|number|null;
type Period={decision:string;entry:string;exit:string;symbol:string|null;status:string;selected_realized_rank:number|null;rank_sample:number};
type Report={mode:string;simulation:null|{periods:Period[];basis?:string;fingerprint:string;net_return:Metric;index_return?:Metric;max_period_end_drawdown:Metric;final_cash:Metric};
  versions:{version:string;horizon:string;decision:string;sample:number;mae:Metric;direction:Metric;baseline_mae:Metric;counts:Record<string,number>;news:string;forecasts:{symbol:string;target:string;status:string}[]}[]};
const pct=(n:Metric|undefined)=>n==null?"Unavailable":(Number(n)*100).toFixed(2)+"%";

export default async function Performance(){
  const mode=process.env.DATA_MODE??"demo";
  const response=await fetch(new URL("/api/research/performance",process.env.API_ORIGIN??"http://127.0.0.1:8000"),{cache:"no-store",signal:AbortSignal.timeout(15000)}).catch(()=>null);
  const report:Report|null=response?.ok?await response.json():null;
  const verified=report?.mode===mode?report:null;
  const sim=verified?.simulation;
  return <article>
    <h1>Strategy performance</h1>
    {!verified?<p>Performance report unavailable.</p>:<>
    <section><h2>Weekly momentum backtest</h2>{!sim?<p>No historical simulation has been generated.</p>:<>
    <p className="notice">Research sessions {sim.periods[0]?.decision ?? "Unavailable"} to {sim.periods.at(-1)?.exit ?? "Unavailable"}</p><p>{sim.basis??"Prices and membership come from the fictional weekday market."}</p>
    <p>Starting cash PKR 10,000. Whole-share trades use the next session opening price and fifth session closing price, with brokerage on both orders. Execution assumes no slippage.</p>
    <dl>{[["Decision periods",sim.periods.length],["Ending cash (PKR)",sim.final_cash??"Unavailable"],["Strategy return after fees",pct(sim.net_return)],["KSE-100 buy-and-hold return",pct(sim.index_return)],["Cash benchmark","0%"],["Maximum period-end drawdown",pct(sim.max_period_end_drawdown)]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    <details><summary>Weekly trades and realized ranks</summary><p>Rank 1 means the highest subsequent opening-to-closing return among companies with usable outcomes.</p>
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Weekly trade history"><table><caption>Weekly trades by decision date</caption><thead><tr><th>Decision</th><th>Company</th><th>Entry / exit</th><th>Execution</th><th>Realized rank</th></tr></thead><tbody>{sim.periods.map(p=><tr key={p.decision}><td>{p.decision}</td><td>{p.symbol??"None"}</td><td>{p.entry} / {p.exit}</td><td>{p.status}</td><td>{p.selected_realized_rank??"Unavailable"} of {p.rank_sample}</td></tr>)}</tbody></table></div></details></>}</section>
    <section><h2>Issued forecasts</h2><p>Only timely forecasts with completed targets and verified closes contribute to accuracy. Error measures gross close-to-close returns. Probability calibration and measured news contribution are unavailable.</p>
    {!verified.versions.length&&<p>No model versions or forecasts issued in this environment.</p>}
    {verified.versions.map(v=><details key={v.version}><summary>{v.horizon} · {v.version.slice(0,12)} · {v.decision}</summary>
    <p>Issued {v.forecasts.length} · Pending {v.counts.Pending??0} · Scored {v.sample}</p>
    <p>Mean absolute error {pct(v.mae)} · Zero-return baseline error {pct(v.baseline_mae)} · Directional accuracy {pct(v.direction)}</p><p>{v.news}</p>
    {v.forecasts.map((f,i)=><p key={i}>{f.symbol} · {f.target} · {f.status}</p>)}</details>)}</section></>}</article>;
}

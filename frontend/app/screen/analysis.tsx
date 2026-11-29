export type Signals = {
  sessions:number; observations:number; sma:number; ema:number; rsi14:number;
  macd:number; macd_signal:number; macd_histogram:number; momentum:number;
  historical_return:number; roc_pct:number; annual_volatility:number;
  downside_volatility:number; max_drawdown:number; average_daily_turnover:number;
  volume_change:number|null; risk:string;
};
export type Filing = {metric:string;period_end:string;published_at:string;revision:number;
  source:string;currency:string;unit:string;value:string};
export type News = {publisher:string;title:string;url:string;updated_at:string};

const number=(x:number)=>x.toLocaleString("en-PK",{maximumFractionDigits:3});
export const pct=(x:number)=>number(100*x)+"%";

export function Analysis({s,sector,filings,news}:{s:Signals;sector:string|null;filings:Filing[];news:News[]}){
  const metrics=[
    ["Historical return",pct(s.historical_return)],["Momentum (PKR)",number(s.momentum)],
    ["SMA / EMA (PKR)",number(s.sma)+" / "+number(s.ema)],["RSI (14)",number(s.rsi14)],
    ["MACD / signal / histogram",[s.macd,s.macd_signal,s.macd_histogram].map(number).join(" / ")],
    ["Annualized volatility",pct(s.annual_volatility)],["Annualized downside deviation",pct(s.downside_volatility)],
    ["Maximum drawdown",pct(s.max_drawdown)],["Average daily turnover (PKR)",number(s.average_daily_turnover)],
    ["Volume vs. preceding average",s.volume_change===null?"Unavailable":pct(s.volume_change)]
  ];
  return <section><h3>Historical evidence</h3>
    <p>{s.sessions} sessions · {s.observations} daily observations · Sector: {sector ?? "Unknown"}</p>
    <p>{s.risk} risk under the demo thresholds for volatility, drawdown and turnover. Even a Low rating carries risk.</p>
    <dl>{metrics.map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <h3>Filing evidence</h3>{filings.length ? filings.map(f=><p key={f.metric}>
      Fictional {f.metric}: {f.currency} {number(Number(f.value))} {f.unit}. Period ended {f.period_end};
      published {f.published_at.slice(0,10)} · revision {f.revision} · {f.source}.
    </p>) : <p>No verified filing available at the analysis date.</p>}
    <h3>News</h3>{news.length ? news.map(n=><p key={n.url}><a href={n.url}>{n.title}</a> · {n.publisher} · {n.updated_at.slice(0,10)}</p>)
      : <p>No news provider approved.</p>}
  </section>;
}


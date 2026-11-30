import Link from "next/link";
import {probe} from "../lib/health";
import ScreenForm from "./screen/screen-form";
import {ClosingChart,type ClosingData} from "./closing-chart";

export const dynamic="force-dynamic";

async function closes(symbol?:string):Promise<ClosingData|null>{
  const url=new URL("/api/data/closes",process.env.API_ORIGIN??"http://127.0.0.1:8000");
  if(symbol) url.searchParams.set("symbol",symbol);
  try{
    const response=await fetch(url,{cache:"no-store",signal:AbortSignal.timeout(4500)});
    const data=response.ok?await response.json():null;
    return data?.mode===(process.env.DATA_MODE??"demo")?data:null;
  }catch{return null;}
}

export default async function Dashboard({searchParams}:{searchParams:Promise<{symbol?:string}>}){
  const {symbol}=await searchParams;
  const [data,live,ready]=await Promise.all([closes(symbol),probe("live"),probe("ready")]);
  return <article className="home"><h1>Market workspace</h1>
    <div className="work-grid"><ScreenForm quick/><ClosingChart data={data}/></div>
    <div className="home-links"><Link href="/screen">All screening filters</Link><Link href="/performance">Strategy performance</Link><Link href="/inventory">Data inventory</Link></div>
    <section><h2>Service health</h2><dl>
      <div><dt>Research API</dt><dd>{live?"Online":"Unavailable"}</dd></div>
      <div><dt>Research database</dt><dd>{ready?"Ready":"Unavailable"}</dd></div>
    </dl><form action="/"><button type="submit">Refresh status</button></form></section>
  </article>;
}

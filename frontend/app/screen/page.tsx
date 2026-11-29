import Link from "next/link";
import ScreenForm from "./screen-form";
export default function Page(){
  const demo=process.env.DATA_MODE!=="private";
  return <main><header>PSX Investment Insights</header><article>
    <Link href="/">Research workspace</Link>
    <h1>Affordability screen</h1>
    <p className="notice">{demo ? "Demo Data — Not Real Market Prices." : "Private research database"}</p>
    <p>{demo ? "Explore fictional prices for 27 March 2026. " : ""}Each company is a separate use of your full budget.</p>
    <ScreenForm/>
  </article></main>;
}
export const dynamic="force-dynamic";

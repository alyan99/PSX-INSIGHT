import Link from "next/link";
export const dynamic = "force-dynamic";
async function inventory() {
  try {
    const response = await fetch(new URL("/api/data/status",process.env.API_ORIGIN ?? "http://127.0.0.1:8000"), {cache:"no-store", signal:AbortSignal.timeout(4500)});
    const data = response.ok ? await response.json() : null;
    return data?.mode === (process.env.DATA_MODE ?? "demo") ? data : null;
  } catch {return null;}
}
export default async function Inventory() {
  const data = await inventory();
  return <main><header>PSX Investment Insights</header><article>
    <Link href="/">Research workspace</Link><h1>Data inventory</h1>
    {data ? <><p className="notice">{data.mode==="demo" ? "Demo Data — Not Real Market Prices." : "Private research database"}</p>
    <section><h2>Daily observations</h2><dl>
    <div><dt>Source</dt><dd>{data.provider}</dd></div>
    <div><dt>Companies</dt><dd>{data.companies}</dd></div>
    <div><dt>Price bars</dt><dd>{data.bars}</dd></div>
    <div><dt>Trading dates</dt><dd>{data.first_day ?? "Unavailable"} — {data.last_day ?? "Unavailable"}</dd></div>
    <div><dt>Last import</dt><dd>{data.last_attempt?.outcome ?? "No imports"}</dd></div>
    <div><dt>News</dt><dd>{data.news}</dd></div></dl></section></> : <p>Inventory unavailable. Check the API and database connection.</p>}
  </article></main>;
}

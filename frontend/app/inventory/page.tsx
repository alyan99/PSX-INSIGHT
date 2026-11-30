
export const dynamic = "force-dynamic";
async function inventory() {
  try {
    const response = await fetch(new URL("/api/data/status",process.env.API_ORIGIN ?? "http://127.0.0.1:8000"), {cache:"no-store", signal:AbortSignal.timeout(4500)});
    if (!response.ok) {
      console.error("Inventory API returned HTTP", response.status);
      return null;
    }
    const data = await response.json();
    return data?.mode === (process.env.DATA_MODE ?? "demo") ? data : null;
  } catch (error) {
    console.error("Inventory request failed", error instanceof Error ? error.name : "UnknownError");
    return null;
  }
}
export default async function Inventory({searchParams}:{searchParams:Promise<{quote?:string}>}) {
  const data = await inventory();
  const requested = data?.mode==="private" && (await searchParams).quote==="OGDC";
  const quote = requested ? await fetch(new URL("/api/data/quote/OGDC",process.env.API_ORIGIN),{cache:"no-store",signal:AbortSignal.timeout(15000)}).then(r=>r.ok?r.json():null).catch(()=>null) : null;
  return <article>
    <h1>Data inventory</h1>
    {data ? <>
    {data.mode==="private" && <section><h2>Latest OGDC quote</h2><a href="/inventory?quote=OGDC">Fetch latest quote</a>
    {requested && <p>{quote ? `PKR ${quote.price} · ${new Date(quote.timestamp).toLocaleString("en-GB",{timeZone:"Asia/Karachi"})} Pakistan time · ${quote.market_state}` : "Provider quote unavailable."}</p>}</section>}
    <section><h2>Daily observations</h2><dl>
    <div><dt>Source</dt><dd>{data.provider}</dd></div>
    <div><dt>Companies</dt><dd>{data.companies}</dd></div>
    <div><dt>Price bars</dt><dd>{data.bars}</dd></div>
    <div><dt>Trading dates</dt><dd>{data.first_day ?? "Unavailable"} — {data.last_day ?? "Unavailable"}</dd></div>
    <div><dt>Latest stored session</dt><dd>{data.last_day ?? "No sessions imported"}</dd></div>
    <div><dt>Last import finished (Pakistan time)</dt><dd>{data.last_attempt?.finished_at ? new Date(data.last_attempt.finished_at).toLocaleString("en-GB",{timeZone:"Asia/Karachi"}) : "Unavailable"}</dd></div>
    <div><dt>Last import</dt><dd>{data.last_attempt?.outcome ?? "No imports"}</dd></div>
    <div><dt>News</dt><dd>{data.news}</dd></div></dl></section></> : <p>Inventory unavailable. Check the API and database connection.</p>}
  </article>;
}

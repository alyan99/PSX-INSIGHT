import Link from "next/link";
import { probe } from "../lib/health";
export const dynamic = "force-dynamic";
export default async function Dashboard() {
  const [live, ready] = await Promise.all([probe("live"), probe("ready")]);
  return <main>
    <header>PSX Investment Insights</header>
    <article>
      <p className="notice">{process.env.DATA_MODE === "private" ? "Private research database" : "Demo Data — Not Real Market Prices."}</p>
      <h1>Research workspace</h1>
      <p><Link href="/screen">Screen affordable companies</Link></p>
      <p><Link href="/performance">View strategy performance</Link></p>
      <p><Link href="/inventory">View data inventory</Link></p>
      <section><h2>Service health</h2><dl>
        <div><dt>Research API</dt><dd>{live ? "Online" : "Unavailable"}</dd></div>
        <div><dt>Research database</dt><dd>{ready ? "Ready" : "Unavailable"}</dd></div>
      </dl><form action="/" method="get"><button type="submit">Refresh status</button></form></section>
    </article>
  </main>;
}

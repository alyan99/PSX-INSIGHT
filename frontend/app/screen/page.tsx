import ScreenForm from "./screen-form";
export default function Page(){
  const demo=process.env.DATA_MODE!=="private";
  return <article>

    <h1>Affordability screen</h1>

    <p>{demo ? "Explore fictional prices for 27 March 2026. " : ""}Each company is a separate use of your full budget.</p>
    <ScreenForm/>
  </article>;
}
export const dynamic="force-dynamic";

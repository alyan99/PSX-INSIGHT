export async function forwardScreen(request: Request, endpoint: "candidates" | "recommendations") {
  try {
    const upstream = await fetch(new URL("/api/"+endpoint, process.env.API_ORIGIN ?? "http://127.0.0.1:8000"), {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify(await request.json()), cache:"no-store", signal:AbortSignal.timeout(8000),
    });
    if (!upstream.ok) return Response.json({message: upstream.status===422 ? "Check your inputs and fee limits." : "Candidate data unavailable."},{status:upstream.status});
    const data=await upstream.json();
    if (data.mode !== (process.env.DATA_MODE ?? "demo")) throw new Error("Environment mismatch");
    return Response.json(data,{headers:{"Cache-Control":"no-store"}});
  } catch {
    return Response.json({message:"Screening is unavailable. Try again after checking the API connection."},{status:503});
  }
}

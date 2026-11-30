export async function forwardScreen(request: Request, endpoint: "candidates" | "recommendations") {
  try {
    const reader = request.body?.getReader();
    if (!reader) return Response.json({message:"Missing input."},{status:400});
    let size=0;
    const decoder=new TextDecoder();
    let body="";
    try {
      for (;;) {
        const {value,done}=await reader.read();
        if(done) break;
        size+=value.byteLength;
        if(size>16384){
          await reader.cancel();
          return Response.json({message:"Request too large."},{status:413});
        }
        body+=decoder.decode(value,{stream:true});
      }
      body+=decoder.decode();
    } finally { reader.releaseLock(); }
    const upstream = await fetch(new URL("/api/"+endpoint, process.env.API_ORIGIN ?? "http://127.0.0.1:8000"), {
      method: "POST", headers: {"Content-Type":"application/json"},
      body, cache:"no-store", signal:AbortSignal.timeout(8000),
    });
    if (!upstream.ok) return Response.json({message: upstream.status===422 ? "Check your inputs and fee limits." : "Candidate data unavailable."},{status:upstream.status});
    const data=await upstream.json();
    if (data.mode !== (process.env.DATA_MODE ?? "demo")) throw new Error("Environment mismatch");
    return Response.json(data,{headers:{"Cache-Control":"no-store"}});
  } catch {
    return Response.json({message:"Screening is unavailable. Try again after checking the API connection."},{status:503});
  }
}

"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {useEffect,useRef} from "react";

const routes=[["/","Workspace"],["/screen","Screener"],["/inventory","Inventory"],["/performance","Performance"]];
export function Toolbar({privateMode}:{privateMode:boolean}){
  const path=usePathname();
  const theme=useRef<HTMLSelectElement>(null);
  useEffect(()=>{
    try {
      const saved=localStorage.getItem("psx-theme");
      if(theme.current && (saved==="dark" || saved==="light")){
        theme.current.value=saved;
        document.documentElement.dataset.theme=saved;
      }
    } catch { /* System appearance remains available without storage. */ }
  },[]);
  return <header className="masthead"><a className="skip" href="#content">Skip to content</a>
    <div className="brand">PSX Investment Insights</div>
    <label className="theme">Theme <select ref={theme} defaultValue="system" onChange={e=>{
      const value=e.currentTarget.value;
      document.documentElement.dataset.theme=value;
      try {localStorage.setItem("psx-theme",value);} catch { /* Apply for this visit. */ }
    }}><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
    <nav aria-label="Workspace">{routes.map(([href,label])=><Link key={href} href={href} aria-current={path===href?"page":undefined}>{label}</Link>)}</nav>
    <span className="environment">{privateMode?"Private research database":"Demo Data — Not Real Market Prices."}</span>
  </header>;
}

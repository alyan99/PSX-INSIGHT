import type { ReactNode } from "react";
import {Toolbar} from "./toolbar";
import "./globals.css";
export const dynamic="force-dynamic";
export const metadata = { title: "PSX Investment Insights" };
export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body><Toolbar privateMode={process.env.DATA_MODE==="private"}/><main id="content" tabIndex={-1}>{children}</main></body></html>;
}

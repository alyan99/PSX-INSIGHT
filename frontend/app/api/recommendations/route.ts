import {forwardScreen} from "../../../lib/screen-api";
export function POST(request: Request) { return forwardScreen(request,"recommendations"); }


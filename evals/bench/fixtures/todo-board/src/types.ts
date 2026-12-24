import type { IncomingMessage, ServerResponse } from "node:http";
import type { Store } from "./db.ts";

export interface User {
  id: number;
  name: string;
  displayName: string;
  role: "member" | "admin";
  taskLimit: number;
}

export interface Context {
  store: Store;
  req: IncomingMessage;
  res: ServerResponse;
  user: User;
  params: number[];
}

export type Handler = (context: Context) => unknown;

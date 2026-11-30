// Wire types shared with the FastAPI backend.
// JSON keys are snake_case so the Python side can use them as-is.
// The full contract is documented in ../../api/README.md.

export interface DemoUser {
  user_id: string;
  display_name: string;
}

/** Summary from POST /api/bots/<id>/admin/ingest (Trip Buddy: rag.ingest_pending_tips()). */
export interface IngestResult {
  status: string;
  /** Rows embedded in this run (the field Trip Buddy's backend returns). */
  indexed?: number;
  batches?: number;
  [key: string]: unknown;
}

export interface DetailRow {
  label: string;
  value: string;
}

/** Graph paused and wants a yes/no on a concrete plan (e.g. "book this stay"). */
export interface ApprovalInterrupt {
  id: string;
  kind: "approval";
  title: string;
  summary?: string;
  details: DetailRow[];
  total?: string;
  /** Opaque data the backend binds the approval to. The UI only displays it. */
  payload?: unknown;
}

export interface InputField {
  name: string;
  label: string;
  type: "text" | "select";
  options?: string[];
  placeholder?: string;
}

/** Graph paused and wants missing information (e.g. onboarding preferences). */
export interface InputInterrupt {
  id: string;
  kind: "input";
  title: string;
  prompt?: string;
  fields: InputField[];
  allow_skip: boolean;
}

export type Interrupt = ApprovalInterrupt | InputInterrupt;

/** What the user decided, sent back to resume the paused graph. */
export type ResumeValue =
  | { action: "approve" }
  | { action: "reject"; feedback: string }
  | { action: "submit"; values: Record<string, string> }
  | { action: "skip" };

/** One Server-Sent Event from /chat or /resume (the `data:` line, parsed). */
export type ChatEvent =
  | { type: "token"; text: string }
  | { type: "tool"; name: string; status: "start" | "end"; detail?: string }
  | { type: "interrupt"; interrupt: Interrupt }
  | { type: "done" }
  | { type: "error"; message: string };

export interface ChatRequest {
  botId: string;
  userId: string;
  threadId: string;
  message: string;
}

export interface ResumeRequest {
  botId: string;
  userId: string;
  threadId: string;
  interruptId: string;
  resume: ResumeValue;
}

export interface BotApi {
  listUsers(): Promise<DemoUser[]>;
  triggerIngest(botId: string, adminKey: string): Promise<IngestResult>;
  chat(req: ChatRequest, signal: AbortSignal): AsyncGenerator<ChatEvent>;
  resume(req: ResumeRequest, signal: AbortSignal): AsyncGenerator<ChatEvent>;
}

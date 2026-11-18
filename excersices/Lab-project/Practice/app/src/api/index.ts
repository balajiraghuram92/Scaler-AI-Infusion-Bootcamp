import { httpApi } from "./httpClient";
import { mockApi } from "./mockClient";
import type { BotApi } from "./types";

export const usingMock = import.meta.env.VITE_USE_MOCK === "true";

export const api: BotApi = usingMock ? mockApi : httpApi;

export * from "./types";

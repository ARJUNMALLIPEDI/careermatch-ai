import type { ApiErrorPayload } from "@/types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

/**
 * Thrown for any non-2xx response. Carries the parsed backend error
 * payload (`{error, message, details}` from app/core/exceptions.py)
 * when the response body could be parsed as JSON, so callers can show
 * the backend's actual message instead of a generic "request failed".
 */
export class ApiError extends Error {
  readonly status: number;
  readonly payload: ApiErrorPayload | null;

  constructor(status: number, payload: ApiErrorPayload | null, fallbackMessage: string) {
    super(payload?.message ?? fallbackMessage);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

async function parseErrorBody(response: Response): Promise<ApiErrorPayload | null> {
  try {
    return (await response.json()) as ApiErrorPayload;
  } catch {
    return null;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await parseErrorBody(response);
    throw new ApiError(response.status, payload, `Request failed with status ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

interface RequestOptions {
  query?: Record<string, string | number | boolean | undefined>;
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = new URL(`${BASE_URL}${path}`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

export const api = {
  get<T>(path: string, options?: RequestOptions): Promise<T> {
    return fetch(buildUrl(path, options?.query)).then((res) => handleResponse<T>(res));
  },

  post<T>(path: string, body?: unknown): Promise<T> {
    return fetch(buildUrl(path), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }).then((res) => handleResponse<T>(res));
  },

  patch<T>(path: string, body: unknown): Promise<T> {
    return fetch(buildUrl(path), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((res) => handleResponse<T>(res));
  },

  delete<T>(path: string): Promise<T> {
    return fetch(buildUrl(path), { method: "DELETE" }).then((res) => handleResponse<T>(res));
  },

  postForm<T>(path: string, form: FormData): Promise<T> {
    // No Content-Type header here: the browser sets the multipart
    // boundary automatically. Setting it manually is a classic bug that
    // breaks the upload silently.
    return fetch(buildUrl(path), { method: "POST", body: form }).then((res) =>
      handleResponse<T>(res)
    );
  },
};

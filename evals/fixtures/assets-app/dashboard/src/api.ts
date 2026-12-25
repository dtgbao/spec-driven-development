// The only module that knows the routes of the server.

export type Status = "uploading" | "processing" | "ready" | "failed";
export type Asset = {
  id: string;
  name: string;
  kind: "image" | "video";
  status: Status;
  reason: string | null;
  created_at: number;
};
export type Page = { assets: Asset[]; next: number | null };
export type Link = { url: string; expires_in: number };

export type Api = {
  list(before: number | null): Promise<Page>;
  startUpload(file: File, uploadId: string): Promise<{ asset: Asset; upload_url: string | null }>;
  sendFile(url: string, file: File): Promise<void>;
  finishUpload(id: string): Promise<Asset>;
  link(id: string, use: "view" | "download"): Promise<Link>;
  remove(id: string): Promise<void>;
};

/** The server refused the request. The message is for the member. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

/** The server or the storage gave no answer. The same request can work later. */
export class NetworkError extends Error {
  constructor() {
    super("No connection. Try again.");
  }
}

async function send(url: string, init: RequestInit = {}): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new NetworkError();
  }
}

async function call(path: string, method = "GET", body?: unknown): Promise<Response> {
  const response = await send(path, {
    method,
    body: body === undefined ? undefined : JSON.stringify(body),
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
  });
  if (response.ok) return response;
  const { error } = await response.json().catch(() => ({ error: null }));
  throw new ApiError(response.status, error?.code ?? "unknown", error?.message ?? "Something went wrong. Try again.");
}

export const realApi: Api = {
  list: async (before) => (await call(`/api/assets${before === null ? "" : `?before=${before}`}`)).json(),
  startUpload: async (file, uploadId) =>
    (await call("/api/assets", "POST", { upload_id: uploadId, name: file.name, size: file.size })).json(),
  sendFile: async (url, file) => {
    // The link goes to the storage, not to our server. A Blob with no type sends no Content-Type header.
    const response = await send(url, { method: "PUT", body: new Blob([file]) });
    if (!response.ok) throw new NetworkError();
  },
  finishUpload: async (id) => (await call(`/api/assets/${id}/uploaded`, "POST")).json(),
  link: async (id, use) => (await call(`/api/assets/${id}/${use}`)).json(),
  remove: async (id) => void (await call(`/api/assets/${id}`, "DELETE")),
};

import { QueryClient, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
export type User = {
  id: string;
  name: string;
  email: string;
  ocr: boolean;
  summarize: boolean;
  admin: boolean;
};
export type DocumentRow = {
  id: string;
  name: string;
  status: string;
  created_at: string;
  category: string | null;
  pages: number;
  ext: string;
  size: number;
  seconds: number;
  error: string | null;
};
export type Source = {
  document_id: string;
  name: string;
  page: number;
  excerpt: string;
  number: number;
  score: number;
  chunk_id: string;
};
export function useProcessed() {
  return useQuery({
    queryKey: ["processed"],
    queryFn: async ({ signal }) => {
      const items: DocumentRow[] = [];
      for (let page = 1; ; page++) {
        const batch = await api<{ total: number; items: DocumentRow[] }>(
          "/documents?status=Completed&size=100&page=" + page,
          "GET",
          undefined,
          signal,
        );
        items.push(...batch.items);
        if (items.length >= batch.total || !batch.items.length)
          return { items };
      }
    },
  });
}
export const categories = [
  "Invoice",
  "Receipt",
  "Resume",
  "Contract",
  "Research paper",
  "Business report",
  "Employee policy",
  "Other",
];
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 800 } },
});
let token = "";
let refreshing: Promise<boolean> | null = null;
export function session(access: string) {
  token = access;
  cache.clear();
}
async function refresh() {
  if (!refreshing)
    refreshing = fetch("/api/v1/auth/refresh", { method: "POST" })
      .then(async (r) => {
        token = r.ok ? (await r.json()).access_token : "";
        return !!token;
      })
      .finally(() => (refreshing = null));
  return refreshing;
}
export async function request(
  path: string,
  method = "GET",
  data?: unknown,
  signal?: AbortSignal,
  again = true,
): Promise<Response> {
  const form = data instanceof FormData;
  const response = await fetch("/api/v1" + path, {
    method,
    signal,
    headers: {
      ...(form || !data ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: form ? data : data ? JSON.stringify(data) : undefined,
  });
  if (
    response.status === 401 &&
    again &&
    !["/auth/login", "/auth/logout", "/auth/password"].includes(path)
  ) {
    if (await refresh()) return request(path, method, data, signal, false);
    if (location.pathname.startsWith("/app")) location.assign("/login");
  }
  if (!response.ok)
    throw Error(
      (await response.json().catch(() => ({}))).detail || "Service unavailable",
    );
  return response;
}
export async function api<T = any>(
  path: string,
  method = "GET",
  data?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  return (await request(path, method, data, signal)).json();
}
export function useData<T = any>(path: string, interval?: number) {
  return useQuery<T>({
    queryKey: [path],
    queryFn: ({ signal }) => api<T>(path, "GET", undefined, signal),
    enabled: !!path,
    refetchInterval: interval,
  });
}
export function notify(e: unknown) {
  toast.error(e instanceof Error ? e.message : "Please try again");
}
export async function action(
  path: string,
  method: string,
  data?: unknown,
  message = "Saved",
) {
  const result = await api(path, method, data);
  await cache.invalidateQueries();
  toast.success(message);
  return result;
}
export async function download(path: string, name: string) {
  const url = URL.createObjectURL(await (await request(path)).blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
export const date = (v: string) =>
  new Date(v + "Z").toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
export const bytes = (n: number) =>
  n < 1024
    ? n + " B"
    : n < 1048576
      ? (n / 1024).toFixed(1) + " KB"
      : (n / 1048576).toFixed(1) + " MB";
export const percent = (v: number) => (100 * v).toFixed(1) + "%";

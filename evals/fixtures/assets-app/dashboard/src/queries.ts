// The request cache owns all data of the server. No component keeps a copy.
import { QueryClient, useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { type Api, ApiError, type Asset, NetworkError } from "./api";

const ASSETS = ["assets"];
const POLL = 2000; // ms, only while an asset is in process
const UPLOAD_ATTEMPTS = 3;

export const newClient = () =>
  new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });

export const isSignedOut = (error: unknown) => error instanceof ApiError && error.status === 401;

export function useAssets(api: Api) {
  return useInfiniteQuery({
    queryKey: ASSETS,
    queryFn: ({ pageParam }) => api.list(pageParam),
    initialPageParam: null as number | null,
    getNextPageParam: (page) => page.next,
    refetchInterval: ({ state }) =>
      state.data?.pages.some((p) => p.assets.some((a) => a.status === "processing")) ? POLL : false,
  });
}

/** Send one file. A new attempt uses the same upload id, so it makes no second asset. */
async function upload(api: Api, file: File, wait: number): Promise<Asset> {
  const uploadId = crypto.randomUUID();
  for (let attempt = 1; ; attempt++) {
    try {
      const { asset, upload_url } = await api.startUpload(file, uploadId);
      if (upload_url === null) return asset;
      await api.sendFile(upload_url, file);
      return await api.finishUpload(asset.id);
    } catch (error) {
      if (!(error instanceof NetworkError) || attempt === UPLOAD_ATTEMPTS) throw error;
      await new Promise((resolve) => setTimeout(resolve, wait));
    }
  }
}

export function useUpload(api: Api, wait = 2000) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => upload(api, file, wait),
    onSettled: () => client.invalidateQueries({ queryKey: ASSETS }),
  });
}

export function useRemove(api: Api) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (asset: Asset) => api.remove(asset.id),
    onSettled: () => client.invalidateQueries({ queryKey: ASSETS }),
  });
}

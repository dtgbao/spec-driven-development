import { useRef, useState } from "react";
import type { Api, Asset } from "./api";
import { AssetList } from "./AssetList";
import { isSignedOut, useAssets, useRemove, useUpload } from "./queries";
import { UploadButton } from "./UploadButton";
import { Viewer } from "./Viewer";

export type AppProps = {
  api: Api;
  confirm: (text: string) => boolean;
  navigate: (url: string) => void;
  retryWait?: number; // ms between two attempts of an upload
};

export function App({ api, confirm, navigate, retryWait }: AppProps) {
  const list = useAssets(api);
  const upload = useUpload(api, retryWait);
  const remove = useRemove(api);
  const [viewed, setViewed] = useState<string | null>(null);
  const [problem, setProblem] = useState<Error | null>(null);
  const title = useRef<HTMLHeadingElement>(null);

  const assets = list.data?.pages.flatMap((page) => page.assets) ?? [];
  const open = assets.find((asset) => asset.id === viewed);

  if ([list.error, upload.error, remove.error, problem].some(isSignedOut)) {
    return (
      <main>
        <h1>Your session ended</h1>
        <p>
          <a href="/sign-in">Sign in again</a>
        </p>
      </main>
    );
  }

  function close() {
    if (viewed) document.getElementById(`view-${viewed}`)?.focus();
    setViewed(null);
  }

  function onPick(file: File) {
    setProblem(null);
    upload.mutate(file, { onError: (e) => setProblem(new Error(`${file.name}: ${e.message}`, { cause: e })) });
  }

  async function onDownload(asset: Asset) {
    setProblem(null);
    try {
      navigate((await api.link(asset.id, "download")).url);
    } catch (e) {
      setProblem(e as Error);
    }
  }

  function onDelete(asset: Asset) {
    if (!confirm(`Delete "${asset.name}"? You cannot get it back.`)) return;
    setProblem(null);
    remove.mutate(asset, {
      onError: setProblem,
      onSuccess: () => title.current?.focus(), // the row and its focus are gone
    });
  }

  return (
    <main>
      <header>
        <h1 ref={title} tabIndex={-1}>
          Assets
        </h1>
        <UploadButton sending={upload.isPending ? upload.variables.name : null} onPick={onPick} />
      </header>
      {problem && (
        <p role="alert" className="problem">
          {problem.message}
        </p>
      )}
      {open && (
        <Viewer
          key={open.id}
          asset={open}
          api={api}
          onClose={close}
          onError={(e) => {
            setProblem(e);
            close();
          }}
        />
      )}
      {list.isPending && <p>Loading your assets…</p>}
      {list.isError && (
        <p role="alert" className="problem">
          Your assets did not load.{" "}
          <button type="button" onClick={() => void list.refetch()}>
            Try again
          </button>
        </p>
      )}
      {list.isSuccess && assets.length === 0 && <p>You have no assets. Upload an image or a video.</p>}
      {assets.length > 0 && (
        <AssetList assets={assets} onView={(a) => setViewed(a.id)} onDownload={(a) => void onDownload(a)} onDelete={onDelete} />
      )}
      {list.hasNextPage && (
        <button type="button" disabled={list.isFetchingNextPage} onClick={() => void list.fetchNextPage()}>
          Show more
        </button>
      )}
    </main>
  );
}

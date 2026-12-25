import { useEffect, useRef, useState } from "react";
import type { Api, Asset } from "./api";

type Props = { asset: Asset; api: Api; onClose: () => void; onError: (error: Error) => void };

/** Shows the processed copy. It asks for a new link when the link ends, and a video continues at the same position. */
export function Viewer({ asset, api, onClose, onError }: Props) {
  const [url, setUrl] = useState<string | null>(null);
  const video = useRef<HTMLVideoElement>(null);
  const position = useRef(0);
  const failed = useRef(onError);
  failed.current = onError;

  useEffect(() => {
    let open = true;
    let timer: ReturnType<typeof setTimeout>;
    const load = async () => {
      try {
        const link = await api.link(asset.id, "view");
        if (!open) return;
        position.current = video.current?.currentTime ?? 0;
        setUrl(link.url);
        timer = setTimeout(load, link.expires_in * 1000);
      } catch (error) {
        if (open) failed.current(error as Error);
      }
    };
    void load();
    return () => {
      open = false;
      clearTimeout(timer);
    };
  }, [api, asset.id]);

  return (
    <section className="viewer" aria-label={`View of ${asset.name}`} onKeyDown={(e) => e.key === "Escape" && onClose()}>
      <header>
        <h2>{asset.name}</h2>
        <button type="button" autoFocus onClick={onClose}>
          Close
        </button>
      </header>
      {url === null && <p>Loading…</p>}
      {url !== null && asset.kind === "image" && <img src={url} alt={asset.name} />}
      {url !== null && asset.kind === "video" && (
        <video
          ref={video}
          src={url}
          controls
          aria-label={asset.name}
          onLoadedMetadata={(e) => (e.currentTarget.currentTime = position.current)}
        />
      )}
    </section>
  );
}

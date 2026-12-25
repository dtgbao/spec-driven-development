import type { Asset } from "./api";

type Actions = {
  onView: (asset: Asset) => void;
  onDownload: (asset: Asset) => void;
  onDelete: (asset: Asset) => void;
};

const LABEL = { uploading: "Uploading", processing: "Processing", ready: "Ready", failed: "Failed" };

export function AssetList({ assets, ...actions }: { assets: Asset[] } & Actions) {
  return (
    <ul className="assets" aria-label="Assets">
      {assets.map((asset) => (
        <AssetRow key={asset.id} asset={asset} {...actions} />
      ))}
    </ul>
  );
}

function AssetRow({ asset, onView, onDownload, onDelete }: { asset: Asset } & Actions) {
  const button = (label: string, act: (asset: Asset) => void) => (
    <button type="button" id={`${label.toLowerCase()}-${asset.id}`} aria-label={`${label} ${asset.name}`} onClick={() => act(asset)}>
      {label}
    </button>
  );
  return (
    <li>
      <span className="name" title={asset.name}>
        {asset.name}
      </span>
      <span className={`status ${asset.status}`} role="status">
        {LABEL[asset.status]}
        {asset.reason && `: ${asset.reason}`}
      </span>
      <span className="actions">
        {asset.status === "ready" && button("View", onView)}
        {asset.status === "ready" && button("Download", onDownload)}
        {button("Delete", onDelete)}
      </span>
    </li>
  );
}

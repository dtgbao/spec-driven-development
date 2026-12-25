import { useRef } from "react";

type Props = { sending: string | null; onPick: (file: File) => void };

export function UploadButton({ sending, onPick }: Props) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <input
        ref={input}
        type="file"
        accept=".jpg,.jpeg,.png,.webp,.mp4,.mov"
        aria-label="File to upload"
        hidden
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = ""; // the same file can be selected again
          if (file) onPick(file);
        }}
      />
      <button type="button" className="primary" disabled={sending !== null} onClick={() => input.current?.click()}>
        {sending === null ? "Upload" : `Uploading ${sending}…`}
      </button>
    </>
  );
}

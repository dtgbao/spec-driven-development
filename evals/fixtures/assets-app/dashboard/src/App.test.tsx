import { QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import { App } from "./App";
import { type Api, ApiError, type Asset, NetworkError } from "./api";
import { newClient } from "./queries";

const asset = (id: string, change: Partial<Asset> = {}): Asset => ({
  id,
  name: `${id}.png`,
  kind: "image",
  status: "ready",
  reason: null,
  created_at: 1,
  ...change,
});
const page = (...assets: Asset[]) => ({ assets, next: null });
const file = (name = "cat.png") => new File(["12345"], name);

function show(change: Partial<Api> = {}, confirm = () => true) {
  const api = {
    list: vi.fn(async () => page()),
    startUpload: vi.fn(async () => ({ asset: asset("new", { status: "uploading" }), upload_url: "https://bucket/put" })),
    sendFile: vi.fn(async () => {}),
    finishUpload: vi.fn(async () => asset("new", { status: "processing" })),
    link: vi.fn(async (id: string) => ({ url: `https://bucket/${id}`, expires_in: 900 })),
    remove: vi.fn(async () => {}),
    ...change,
  } satisfies Api;
  const navigate = vi.fn();
  render(
    <QueryClientProvider client={newClient()}>
      <App api={api} confirm={confirm} navigate={navigate} retryWait={0} />
    </QueryClientProvider>,
  );
  return { api, navigate, user: userEvent.setup() };
}

const pick = (user: ReturnType<typeof userEvent.setup>, f = file()) => user.upload(screen.getByLabelText("File to upload"), f);

afterEach(() => void vi.useRealTimers());

test("the list shows a loading and an empty view", async () => {
  show();
  expect(screen.getByText("Loading your assets…")).toBeInTheDocument();
  expect(await screen.findByText(/You have no assets/)).toBeInTheDocument();
});

test("a list that did not load can be loaded again", async () => {
  const list = vi.fn().mockRejectedValueOnce(new NetworkError()).mockResolvedValue(page(asset("a")));
  const { user } = show({ list });
  await user.click(await screen.findByRole("button", { name: "Try again" }));
  expect(await screen.findByText("a.png")).toBeInTheDocument();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("each status has its text and its actions", async () => {
  show({
    list: async () =>
      page(
        asset("a"),
        asset("b", { status: "processing" }),
        asset("c", { status: "failed", reason: "The file is damaged." }),
        asset("d", { status: "uploading" }),
      ),
  });
  const rows = await screen.findAllByRole("listitem");
  expect(rows.map((row) => within(row).getByRole("status").textContent)).toEqual([
    "Ready",
    "Processing",
    "Failed: The file is damaged.",
    "Uploading",
  ]);
  expect(rows.map((row) => within(row).getAllByRole("button").length)).toEqual([3, 1, 1, 1]);
});

test("the list has pages", async () => {
  const list = vi.fn(async (before: number | null) =>
    before === null ? { assets: [asset("a")], next: 7 } : { assets: [asset("b")], next: null },
  );
  const { user } = show({ list });
  await user.click(await screen.findByRole("button", { name: "Show more" }));
  expect(await screen.findByText("b.png")).toBeInTheDocument();
  expect(list).toHaveBeenLastCalledWith(7);
  expect(screen.getByText("a.png")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Show more" })).toBeNull();
});

test("the status changes without a reload, and then the polling stops", async () => {
  vi.useFakeTimers();
  const list = vi.fn().mockResolvedValueOnce(page(asset("a", { status: "processing" }))).mockResolvedValue(page(asset("a")));
  show({ list });
  await act(() => vi.advanceTimersByTimeAsync(100));
  expect(screen.getByRole("status")).toHaveTextContent("Processing");
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(screen.getByRole("status")).toHaveTextContent("Ready");
  await act(() => vi.advanceTimersByTimeAsync(20_000));
  expect(list).toHaveBeenCalledTimes(2);
});

test("an upload sends the file to the storage and tells the server", async () => {
  const { api, user } = show();
  await pick(user);
  await waitFor(() => expect(api.finishUpload).toHaveBeenCalledWith("new"));
  expect(api.sendFile).toHaveBeenCalledWith("https://bucket/put", expect.any(File));
  expect(api.list).toHaveBeenCalledTimes(2);
});

test("after a network failure, the same upload is sent again", async () => {
  const sendFile = vi.fn().mockRejectedValueOnce(new NetworkError()).mockResolvedValue(undefined);
  const ids: string[] = [];
  const startUpload = async (_: File, uploadId: string) => {
    ids.push(uploadId);
    return { asset: asset("new", { status: "uploading" }), upload_url: "https://bucket/put" };
  };
  const { api, user } = show({ sendFile, startUpload });
  await pick(user);
  await waitFor(() => expect(api.finishUpload).toHaveBeenCalledTimes(1));
  expect(ids).toHaveLength(2);
  expect(ids[0]).toBe(ids[1]);
});

test("an upload that is complete already is not sent again", async () => {
  const { api, user } = show({
    startUpload: async () => ({ asset: asset("new", { status: "processing" }), upload_url: null }),
  });
  await pick(user);
  await waitFor(() => expect(api.list).toHaveBeenCalledTimes(2));
  expect(api.sendFile).not.toHaveBeenCalled();
});

test("a refused file shows its name and the reason", async () => {
  const startUpload = vi.fn().mockRejectedValue(new ApiError(400, "too_large", "The image is larger than 20 MB."));
  const { user } = show({ startUpload });
  await pick(user);
  expect(await screen.findByRole("alert")).toHaveTextContent("cat.png: The image is larger than 20 MB.");
  expect(startUpload).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("button", { name: "Upload" })).toBeEnabled();
});

test("the viewer works with the keyboard, and gives the focus back", async () => {
  const { user } = show({ list: async () => page(asset("a")) });
  (await screen.findByRole("button", { name: "View a.png" })).focus();
  await user.keyboard("{Enter}");
  expect(await screen.findByRole("img")).toHaveAttribute("src", "https://bucket/a");
  expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("img")).toBeNull();
  expect(screen.getByRole("button", { name: "View a.png" })).toHaveFocus();
});

test("the viewer asks for a new link when the link ends", async () => {
  vi.useFakeTimers();
  const { api } = show({ list: async () => page(asset("a", { kind: "video" })) });
  await act(() => vi.advanceTimersByTimeAsync(100));
  act(() => screen.getByRole("button", { name: "View a.png" }).click());
  await act(() => vi.advanceTimersByTimeAsync(899_000));
  expect(api.link).toHaveBeenCalledTimes(1);
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(api.link).toHaveBeenCalledTimes(2);
});

test("a download opens the link", async () => {
  const { api, navigate, user } = show({ list: async () => page(asset("a")) });
  await user.click(await screen.findByRole("button", { name: "Download a.png" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("https://bucket/a"));
  expect(api.link).toHaveBeenCalledWith("a", "download");
});

test("a delete asks first, and then loads the list again", async () => {
  const list = vi.fn().mockResolvedValueOnce(page(asset("a"))).mockResolvedValue(page());
  const { api, user } = show({ list });
  await user.click(await screen.findByRole("button", { name: "Delete a.png" }));
  expect(await screen.findByText(/You have no assets/)).toBeInTheDocument();
  expect(api.remove).toHaveBeenCalledWith("a");
  expect(screen.getByRole("heading", { name: "Assets" })).toHaveFocus();
});

test("a delete without a yes does nothing", async () => {
  const { api, user } = show({ list: async () => page(asset("a")) }, () => false);
  await user.click(await screen.findByRole("button", { name: "Delete a.png" }));
  expect(api.remove).not.toHaveBeenCalled();
});

test("a delete that fails keeps the asset and shows the reason", async () => {
  const remove = vi.fn().mockRejectedValue(new ApiError(503, "storage_down", "The storage does not answer. Try again later."));
  const { user } = show({ list: async () => page(asset("a")), remove });
  await user.click(await screen.findByRole("button", { name: "Delete a.png" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("The storage does not answer.");
  expect(screen.getByText("a.png")).toBeInTheDocument();
});

test.each(["list", "startUpload", "link", "remove"] as const)("an ended session in %s asks for a new sign-in", async (name) => {
  const ended = vi.fn().mockRejectedValue(new ApiError(401, "not_signed_in", "Sign in to continue."));
  const { user } = show({ list: async () => page(asset("a")), [name]: ended });
  if (name === "startUpload") await pick(user);
  if (name === "link") await user.click(await screen.findByRole("button", { name: "Download a.png" }));
  if (name === "remove") await user.click(await screen.findByRole("button", { name: "Delete a.png" }));
  expect(await screen.findByRole("link", { name: "Sign in again" })).toHaveAttribute("href", "/sign-in");
});

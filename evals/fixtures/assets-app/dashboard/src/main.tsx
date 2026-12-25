import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { realApi } from "./api";
import { newClient } from "./queries";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={newClient()}>
      <App api={realApi} confirm={(text) => window.confirm(text)} navigate={(url) => window.location.assign(url)} />
    </QueryClientProvider>
  </StrictMode>,
);

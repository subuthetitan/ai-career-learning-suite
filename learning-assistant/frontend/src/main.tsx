import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "@fontsource-variable/figtree";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/jetbrains-mono";
import "reactflow/dist/style.css";
import "./index.css";
import App from "./App";
import { AppProvider } from "./store";
import { preloadScenes } from "./components/Scenes";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode><BrowserRouter><AppProvider><App /></AppProvider></BrowserRouter></React.StrictMode>
);

if (typeof requestIdleCallback !== "undefined") requestIdleCallback(() => preloadScenes()); else setTimeout(preloadScenes, 800);

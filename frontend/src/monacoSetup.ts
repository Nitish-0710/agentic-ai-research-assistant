import { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import editorWorker from "monaco-editor/editor/editor.worker?worker";
import jsonWorker from "monaco-editor/language/json/json.worker?worker";

// Use the editor bundled with the app; the default downloads it from a CDN,
// which fails without internet.
self.MonacoEnvironment = {
  getWorker: (_id: string, label: string) =>
    label === "json" ? new jsonWorker() : new editorWorker(),
};
loader.config({ monaco });

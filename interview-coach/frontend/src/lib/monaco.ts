// Self-hosted Monaco: no CDN. Import this module once before rendering <Editor/>.
import * as monaco from 'monaco-editor'
import { loader } from '@monaco-editor/react'
import editorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'

;(self as any).MonacoEnvironment = { getWorker: () => new editorWorker() }
loader.config({ monaco })
export { monaco }
// exposed so end-to-end tests can set editor content
if (typeof window !== 'undefined') (window as any).monaco = monaco

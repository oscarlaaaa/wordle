/// <reference types="vite/client" />

// Settings read from the environment when the frontend is built or served (see the README)
interface ImportMetaEnv {
  // Where the backend is served, without a trailing slash, e.g. https://api.example.com
  readonly VITE_API_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

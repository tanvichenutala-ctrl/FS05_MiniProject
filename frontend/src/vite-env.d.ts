/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly BASE_URL: string;
  readonly MODE: string;
  readonly DEV: boolean;
  readonly PROD: boolean;
  readonly SSR: boolean;
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_TRAINING_OWNER_ID?: string;
  readonly VITE_DEMO_LOADING_DELAY_MS?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
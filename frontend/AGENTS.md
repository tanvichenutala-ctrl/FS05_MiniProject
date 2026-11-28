# Frontend guidance

- Keep API calls in `src/api/client.ts` and keep TypeScript API types aligned with backend schemas.
- The UI may display SLA dates and counts; authorization and overdue calculations remain server-owned.
- Use accessible labels, semantic status text, keyboard-visible focus, and stable React keys.
- Do not store passwords or bearer tokens in source, `.env`, screenshots, or committed browser storage. Keep demo auth state in memory for this training UI.
- Add or update Vitest tests for visible behavior and Playwright coverage for the full ticket flow.
- Run `npm test` and `npm run build` from this folder after frontend changes.

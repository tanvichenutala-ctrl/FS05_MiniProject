# Prompt for a regular ChatGPT chat

You can attach this ZIP to ChatGPT for a code review. A regular ChatGPT chat can inspect the uploaded files and suggest edits, but it cannot run commands on your computer. Run `npm test`, `npm run build`, the API, and Lighthouse locally, then share any output or errors for help.

```text
Review the attached FS03 React + Vite + TypeScript frontend and its README against the Seanergy FS03 Day 11 requirements below.

Company evaluation targets:
- Day 11 pass: lab rubric average at least 3.5/5, no rubric criterion below 3/5, and knowledge check at least 80%.
- Lab rubric: feature completeness; API integration and error handling; form validation; accessibility with Lighthouse accessibility score at least 90; code organisation. Lab pass average at least 3.5/5.
- React check: use props and state, render arrays with stable keys, and avoid direct DOM manipulation.
- API check: show loading, empty and error states, including when the API is down.
- AI UI review: identify at least three concrete accessibility or maintainability improvements, and explain why each matters.

Inspect the source files and report:
1. Whether the list filters, create form, validation, details, comments, status update, loading, empty and error states are implemented.
2. Whether the API routes match the FS02 backend contract described in README and whether CORS is needed.
3. Any accessibility, typing, React state/effect, test, or organisation issues you can verify from the uploaded source.
4. Small, exact proposed fixes. Do not rewrite the whole app, claim that you ran tests or Lighthouse, or invent results. I will run commands locally.
5. A manual checklist for browser testing and screenshot evidence.

Use synthetic examples only. Never ask for credentials or real customer details. Do not answer a scored LMS quiz on my behalf; quiz me after I attempt it.
```

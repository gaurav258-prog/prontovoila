# 0004: No AI at runtime in Phase 1

**Status:** Decided 8 Dec 2026 (Gaurav: "yes, I agree")

**Sources:** 0001-gate0-decisions.md (D4 Claude backend-only, D6 universal forms, D7 translation files); 0003-backend-design.md; project rule: no paid AI-API calls in development.

## Context

The current app calls Claude from the browser for form field detection, tax briefing parsing, tax screen translation and tax narrative. The browser calls expose the API key, and development must not spend on paid AI calls.

## Decision

1. Phase 1 has no AI calls at runtime. Nothing in the build, tests or staging calls Claude. The test suite never calls Anthropic, live or recorded; tests of our own endpoints run against real PostgreSQL as usual.
2. Form handling:
   - Fillable PDFs: field names are read directly from the PDF, no AI.
   - Flat (non-fillable) PDFs: the user places each field by clicking the rendered preview (manual fallback, D2).
3. Tax briefing: structured questions (dropdowns and number inputs), replacing free-text parsing.
4. Tax screen translation: fixed translation files per language (D7), no runtime translation.
5. Tax narrative: template text filled from the deterministic calculation. Numbers never come from AI.
6. Claude is added later as an optional service behind a feature switch, only once it is funded and tested. It is called only from the backend, never the browser.

## How it is checked

- Test: no outbound request to api.anthropic.com occurs in any test or in the Phase 1 build.
- Test: a fillable PDF lists its fields with no AI call.
- Test: a flat PDF can be filled by manual placement.
- Test: every tax screen renders in each supported language from the translation files.
- Test: the tax narrative contains the calculated figures and no figure outside the calculation.

## Known limits

- Flat PDFs need manual field placement, so users of non-fillable forms do more work than with AI detection.
- Structured tax questions may cover fewer situations than free text.

## Open points

- None for Phase 1. The switch to add Claude later is a future decision, with its own record.

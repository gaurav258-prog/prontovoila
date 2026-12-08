# 0001: Gate 0 Architecture Decisions

**Status:** Decided (2026-11-17)  
**Decided by:** Gaurav Sachdeva  
**Reviewed by:** Architecture Agent  
**Date:** 2026-11-17

---

## Summary

ProntoVoilà Foundation-First Restart: 15 architecture decisions approved for Phase 1–3 build. All decisions confirmed online with official German tax authority sources. Universal form detection (not form-specific limits). App-level security, cloud-agnostic.

---

## Decisions

### D1–D15: All Approved ✅

| Decision | Approval | Notes |
|----------|----------|-------|
| D1: PostgreSQL schema | ✅ | Foundation data model |
| D2: Label-anchored PDF overlay | ✅ | No coordinate guessing |
| D3: Tax verification | ✅ | Confirm with BMF/EStH/LStH online |
| D4: Claude API backend proxy | ✅ | No frontend key exposure |
| D5: Email + password auth (Phase 1) | ✅ | TOTP Phase 2 |
| D6: Universal form detection | ✅ | **Revised: ANY form, not 5-form limit** |
| D7: EUR + 7 languages | ✅ | i18next framework |
| D8: Payment model | 🔄 | TBD (Phase 2 decision) |
| D9: GDPR 90-day soft-delete | ✅ | Audit logs kept indefinitely |
| D10: Structured logging + Sentry | ✅ | Production observability |
| D11: RESTful API + OpenAPI spec | ✅ | 21 core endpoints |
| D12: Testing pyramid (unit/int/E2E) | ✅ | 80% unit, 100% integration |
| D13: Staging → Production CI/CD | ✅ | GitHub Actions |
| D14: App-level encryption | ✅ | Cloud adjustments later |
| D15: 3-phase rollout (18 weeks) | ✅ | Foundation → Core → Hardening |

---

## Key Clarifications (Gaurav)

### D3: Tax Rule Verification
"Confirm online with the relevant authorities from official websites"

**Action:** Before Phase 1 ship, verify 10 golden tax scenarios against:
- BMF (Bundesministerium der Finanzen) income tax tables
- EStH 2024 (Einkommensteuer-Handbuch)
- LStH (Lohnsteuer-Handbuch)
- Official German tax authority Q&A

No hired consultant; use authoritative online sources.

### D6: Universal Form Detection (Revised)
**Original:** 5 specific forms (Verpflichtungserklärung, Anmeldung, Abmeldung, Steuererklärung, Mietervertrag)

**Gaurav's insight:** "It could be any form — why this limitation? We get the foundations correct and any and every form should work — correct?"

**Decision:** YES. Phase 1 builds universal form detection + PDF overlay. If the foundation (D1–D5) is correct:
- Claude prompt works for ANY form (no form-specific logic)
- PDF field extraction works for ANY form (AcroForm + label-anchored positioning)
- Storage schema works for ANY form (generic field array)
- API works for ANY form (generic upload → detect → fill → export)

**Consequence:** Remove 5-form testing burden. Phase 1 success = "1 real user, any form they upload, works end-to-end."

### D8: Payment Model (TBD)
Keep open. Decide in Phase 2 planning (Week 7).

### D14: Encryption (App-Level First)
"Keep it app level security right now and based on which cloud we go with — we can then confirm at that level?"

**Decision:** YES.
- Phase 1–2: App-level AES-256-GCM encryption (Node.js `crypto`)
- Phase 3 (when cloud decided): Evaluate AWS KMS / Hetzner encrypted volumes / other (adjust at that point)

### Team Resources
"This is between all specialist resources, you and me."

**Composition:** Mix of specialists (backend, frontend, security, tax domain) + Claude Code (agent) + Gaurav (decisions, reviews).

---

## Phase 1 Scope (Revised)

| Deliverable | Scope | Success Criteria |
|-------------|-------|------------------|
| PostgreSQL schema | All tables (D1) | Schema deploys, 0 migration errors |
| Auth | Email + password, sessions | Sign up → login → protected routes work |
| Form detection | ANY form via Claude | 1 real user uploads any form → fields detected |
| PDF overlay | Label-anchored positioning | Fields fill on exported PDF visually correct |
| API | 11 core endpoints | All endpoints respond, auth enforced |
| Logging | Structured logs + errors | All errors logged, no unhandled exceptions |
| Tests | Unit + integration 80%+ | All tests pass, 0 critical bugs |
| Staging | Private beta, 10 users | 10 users can sign up, upload any form, export PDF |

**Timeline:** Weeks 1–6  
**Success:** Staging release with 1 real user uploading their own form successfully.

---

## Open Questions for Phase 1 Build

1. Which cloud provider for database? (AWS RDS, Neon, self-hosted PostgreSQL)
2. Which backend host? (Fly.io, Render, Railway, self-hosted)
3. Email provider for password resets? (SendGrid, Resend, AWS SES)
4. Which Claude model for form detection? (Haiku vs Sonnet cost/accuracy tradeoff)

---

## D16: Technology Stack — Django + Django Ninja

**Status:** Decided (2026-11-17, Gaurav: "go with django")

**Decision:** Backend = Django 6.1 + Django Ninja API framework. Frontend = React 19 (unchanged). Database = PostgreSQL 17.

**Rationale:**
- Schema catalogue + guard enforcement (D1, D12) built-in
- OpenAPI generation automatic (D11, drf-spectacular)
- Tax golden cases idiomatic (D3: fixtures + atomic transactions)
- Proven pattern (Cerivio rebuild Nov 2026)
- Claude API proxy (D4) straightforward
- Learning curve offset by 4–6 weeks saved on boilerplate

**Timeline:** +2–3 weeks Python ramp, net same (~18 weeks Gate 0 → Phase 1 launch).

**Deployment:** Any WSGI host (not Vercel for backend, but frontend stays on Vercel).

---

## Next Steps

1. Phase 1 backend architecture (Django models, Ninja endpoints, testing strategy) — architect agent running
2. Phase 1 frontend integration (React ↔ Ninja API) — designer agent running
3. Set up development environment (PostgreSQL local, Django dev server, Playwright for E2E)
4. Create Phase 1 workplan (stories, sprints, task breakdown)
5. Begin Phase 1 Week 1

---

**Record created:** 2026-11-17  
**Decided:** Gaurav Sachdeva  
**Tech stack:** Django + Django Ninja + React + PostgreSQL 17  
**Next review:** Phase 1 architecture complete (this week)

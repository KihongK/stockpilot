# Open Questions — StockPilot Plans

Cross-plan tracker of unresolved decisions and clarifications. Append, don't overwrite.

## Phase 2 Entry — 2026-04-12

- [ ] Should brokerage report embedding (Qdrant RAG) be part of Phase 2 acceptance, or deferred to Phase 5 AI Reports? — Impacts pipeline scope and seed time. Plan currently defers; confirm.
- [ ] Real-time KIS WebSocket price streaming: confirmed deferred to Phase 3? — Plan leaves `PriceCollector.start_realtime_stream` unimplemented.
- [x] ~~`seed-prices` default window: 90-day for all vs 365-day for top-50 vs 365-day for all?~~ **RESOLVED (iter 2)** — plan §4 A4 documents 90d default + 365d for top-50; guarantees ≥ 30 trading days per D2 for normally-active symbols while keeping seed time tractable.
- [ ] Sentiment analysis on news articles (`run_sentiment_analysis` + vLLM): Phase 2 polish or Phase 7? — Plan defers to Phase 7 since no demo flow requires sentiment rendering.
- [ ] Phase 2 row-count minimums (D1–D5) are spec-derived (KOSPI200+KOSDAQ150, top-50 financials, top-30 news, top-10 reports). Confirm these are PASS thresholds vs aspirational targets.
- [x] ~~Auth gate on `useStocks` list: backend endpoint is currently public (no `get_current_user`), but Demo Flow 3.3 requires no network calls when unauthenticated.~~ **RESOLVED (iter 2, HB2)** — plan step A2.5 mandates server-side `get_current_user` on all `/stocks/*` endpoints; client retains `enabled: !!accessToken` gate. No public search use-case in Phase 2 scope.
- [ ] Does `make seed-all` also need a CI-friendly `--dry-run` flag for Phase 8 deployment rehearsal? — Out of Phase 2 scope per plan; confirm deferral.
- [ ] Brokerage scraping `_resolve_stock_id` exact-match policy on `name_ko`: do we want fuzzy matching (e.g., Levenshtein) for issuer-name variants, or is NULL + retry-on-rerun sufficient? — Plan picks NULL + retry; revisit if D5 threshold fails during seed dry-run.

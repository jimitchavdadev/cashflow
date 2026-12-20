# Technical Decisions — CashFlow: Business Liquidity Intelligence (F03)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# Architecture Decisions — CashFlow

## ADR-001: Prophet Baseline + Deterministic AR/AP Overlay
- **Context**: SMB liquidity depends on both recurring historical seasonality and known upcoming invoice due dates.
- **Decision**: Forecast recurring baseline cash flow with Prophet (with a Pandas rolling-mean fallback for sparse histories), then overlay exact scheduled AR/AP due dates shifted by what-if delay/deferral parameters.

## ADR-002: Nuxt 3 Composition API + SVG Scenario Chart
- **Context**: Interactive what-if sliders require instant reactive chart updates without heavy charting bundle overhead.
- **Decision**: Build a typed Nuxt 3 SPA with a reactive SVG multi-series polyline chart (`optimistic`, `base`, `stress`, plus buffer line).

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.

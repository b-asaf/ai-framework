# DEC-062 — Xray is configured per project and run by the gatekeeper

**Date:** 2026-12-29
**Status:** accepted

## Context
The code reviewer was told to run `jf audit`, which Rule 12 forbids, and no server or watch was named. A developer could not get a scan.

## Options considered
- Detect `jf` or environment variables and scan when found.
- Scan only when the project names a url and watches (chosen).

## Decision
`scripts/xray-scan.py` reads `xray` from `.ai-framework.json`. Any empty field waives the scan. A configured scan that cannot run fails the gate. The gatekeeper owns it.

## Reasoning
1. Explicit configuration replaces guessing.
2. Trade-off: a violation is found late, after review and QA.
3. Cheaper way: the developer runs `jf audit` by hand, which gets skipped.
4. Watches decide what blocks, in place of the CVSS 8 threshold.

## Consequences
Not yet verified against a real JFrog server; the result format is read from its documentation.

---
name: xray-scanning
description: JFrog Xray dependency scan. The gatekeeper runs it through scripts/xray-scan.py when a PR changes dependencies and the project configured url and watches; otherwise it is waived.
---

# JFrog Xray Scanning

## Quick reference

- **Who:** the gatekeeper only. Never run `jf` yourself; the script is the one exception to Rule 12.
- **Run:** `python "$HOME/.config/opencode/scripts/xray-scan.py" --repo <repo>`
- **Configured by the developer** in the repo's or project's `.ai-framework.json` (DEC-066). Never fill these in yourself:

```json
"xray": { "url": "https://artifactory.<company>.co.il/", "watches": ["<watch name>"] }
```

The developer also runs `jf c add` once per machine for that url. The token never goes into a file of the project or a chat.

## Result

| `STATUS` | Meaning | Gate |
|---|---|---|
| `WAIVED` | a field is missing or empty | passes; report `Xray: waived (not configured)` |
| `PASS` | no watch violation | passes |
| `VIOLATIONS` | the watches matched | fails for a package this PR adds or changes, or one it brings in; list the others without blocking |
| `ERROR` | configured, but the scan did not run | fails; give the developer the reason. Never treat it as waived |

## When a violation blocks

Propose one, as a separate `chore:` PR under `third-party-policy`: upgrade to a fixed version, replace the package, remove it, or ask the developer to decide. Do not accept a risk for them.

# 3Shamrocks Studio — SH✡MER (shomer)
> Claude working rules for this repo. All 3S permanent session rules apply on top of these.

## Project
- **Product**: SH✡MER — civic guardian safety PWA
- **Repo**: `shomer` on GitHub (3ShamrocksStudio org)
- **Git attribution**: always `git config user.email noreply@anthropic.com && git config user.name Claude`

## Permanent rules (never override)
1. **Nothing goes public without Dave's explicit green light. Deployed = staging only.**
2. **Tag `NEEDS YOUR EYES` on anything requiring Dave's review/approval.**
3. **Never send Dave to do dev/tech/console tasks — Claude executes everything technical.**
4. **CRITICAL: Never rebuild or redesign existing UI unless explicitly asked. Minimal change only.**
5. **MANDATORY QA GATE**: before reporting any task complete — syntax-validate, verify deployed state, map every request line to shipped change, report PASS/FAIL evidence.
6. **Never call a staged product "launched" or "live".**
7. **go ahead e2e autonomous proceed** = confirmed authorisation to run to completion without check-ins.
8. **IP: everything we make is protected.** Every page, file, doc, sheet, design, asset, logo and concept carries "© <year> 3Shamrocks Studio (Dave Markovich). All rights reserved." (visible where there is a footer, `<meta name="copyright">` on every HTML page, LICENSE in every repo). Products may have their own brand, but the IP stays with 3Shamrocks Studio. Client-supplied logos, photos and content stay their owner's and are credited as such. (Dave, 30 Nov 2026)
9. **Design: 3SDS only, never Claude/house defaults.** No eyebrow labels over headings, no slogan triads ("No X. No Y. No Z."), no fragment headlines, no single accented headline word, no numbered step rows, no big-number stat blocks, no identical card grids, no pills/badges everywhere, no middle-dot meta strings, no fade-up on every section. Build each layout from a real object in the brand's world and use the client's own words for headings. Full list: the 3s-brand-world skill. (Dave, 30 Nov 2026)
10. **Accessibility: every feature works for blind and deaf users** (IS 5568 / WCAG 2.1 AA, Dave, 14 Dec 2026). Follow `ACCESSIBILITY.md` before shipping any feature or screen.

## Data & privacy policy (Dave, 2026-10-28 — never override)
1. Collect/store ONLY general, relevant, useful information and statistics that help paid users (municipalities) understand and improve crime rates in their territory, and understand use of the system.
2. Never cross a privacy, safety or legal red line; never risk, endanger or expose a user. Always legal, respectful to free users, useful to paid users.
- In practice: the public dashboard feed carries no account id, name, phone or precise location (~1 km for live presence, ~10 km for daily markers); rows expire (sessions 2 days, everything else 90 days); reports are anonymous unless the user opts in; nothing marks a specific person (incl. the founder) on the public map.
- Any new data field or new reader of user data must be checked against this policy and the published privacy policy BEFORE shipping.

## Multi-agent execution rules

### Verifier gate (mandatory)
Before reporting ANY finding or completed fix:
- Spawn an independent verifier Agent (separate context, no memory of the producing pass)
- Verifier re-reads relevant files from disk and checks the specific claim
- Only report PASS if verifier independently confirms
- Disagreement → fix discrepancy first, never report until both passes agree

### 3S Guard (before every push)
- Run `node tools/3s-guard.js` before pushing; it blocks known regressions (app CSP, broken scripts, menu anchor, stale SW cache, native gate, copyright meta, unit tests). Install the hook once per clone: `node tools/3s-guard.js --install`.
- Every new incident becomes a new rule in tools/3s-guard.js.

### Fix loop cap
- Same bug survives 2 consecutive fix attempts with no measurable progress → STOP
- Report what was tried, what failed, current code state
- No 3rd attempt without Dave's input

### Scan vs patch model routing
- **Read-only scans**: focused subagent, minimal scope
- **Patch/edit passes**: minimum-line change, verify diff before committing
- **Planning pass**: always before any file is touched

### Commit discipline
- One commit per logical change, imperative message under 72 chars
- `Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>`
- `Claude-Session: https://claude.ai/code/session_014tNuHNxs6LXCKPMHdXM6gG`

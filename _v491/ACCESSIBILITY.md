# SH✡MER accessibility rule

© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.

Every SH✡MER feature must work for people who can't see and people who can't hear (Dave, 14 Dec 2026). Israeli law requires it too: IS 5568, which follows WCAG 2.0 AA. We build to WCAG 2.1 AA.

## Checklist for every new or changed feature

**Blind and low-vision users (TalkBack)**
1. Every button, switch and icon has a name. Use visible text, or `aria-label` with the Hebrew text and an entry in the `AL` dictionary of the accessibility layer at the end of `shomer.html`, so the name follows the language (he, en, ar).
2. Custom controls carry a role and state: switches `role="switch"` with `aria-checked`, option groups `role="radiogroup"` / `role="radio"` with `aria-checked`, toggles `aria-pressed`. The layer mirrors `.on` and `.sel` for `.tog`, `.dms-iv`, `.chip` and `role="tab"`; new kinds need the same.
3. A new sheet uses `op()` / `cl()` and a `.sh-ttl` title, so the layer can make it reachable, move focus to the title and return it after closing. A new overlay gets `role="dialog"` or `role="alertdialog"` with a label.
4. Anything that changes on its own (a countdown, a status, an incoming alert) is announced: a live region, or `window.a11ySay(text,'assertive')` for urgent alerts. Never announce every second.
5. Text and icons meet contrast: 4.5:1 for text, 3:1 for icons, field borders and focus rings. Use the colour tokens (`--tx2`, `--tx3`, `--bf`, `--amb`); never use colour alone to show a choice.
6. Text must still fit at 200% system font size. Never set `user-scalable=no` or `maximum-scale` (the guard checks this).
7. Map pins and pictures carry a name (`alt` or `title` on markers).

**Deaf and hard-of-hearing users**
1. Every sound has a visible and a felt partner: text on screen and vibration. Spoken lines go through `helpSay()`, which also shows them; a new voice feature does the same.
2. Alarms and alerts never rely on sound alone: they flash (calmly when reduced motion is on) and vibrate.
3. Nothing needs a voice call or speech to complete: offer a typed option (the fake call already has one).

**Users who read slowly, shake, or cannot press (Dave, 22 Dec 2026)**
1. Teach a physical action with one action per line, a picture, and a spoken version. No sentence over about 12 words, no "not this but that".
2. A practice must be passable, must say what to change after a missed try, and must be reachable again from Settings. "Later" never means never.
3. Anything started by motion also has a way with a tap, and can be switched off (WCAG 2.5.4). Ask what is easy to do, never what condition someone has, and never store a reason.
4. No card may cover an SOS countdown or its Cancel, and no help or limit may make a real SOS slower (no forced press-and-hold).

**Everyone**
1. Respect reduced motion: no flashing faster than 3 times a second, and no animation when the setting is on.
2. Keep the accessibility statement (`accessibility.html`, he/en/ar) up to date when a feature adds or removes access, and update its date.

## Native app (Android)
The lock-screen SOS countdown and alarm notifications are native. They need a `contentDescription` on every control, a live region on the countdown, and texts in all three languages (`LockSos.t`). Test with TalkBack on before every Play build.

## How to test
TalkBack on: every control reads a name and state, focus lands inside each sheet and dialog. Font size at largest: nothing is cut off. Sound off: every alert still shows and vibrates. Reduced motion on: no flashing.

# Restaurant Voice Agent — v1 prototype (text simulation)

## What this is
A first working version of the Chinese restaurant phone voice agent Shanmuka
approved on Dec 3, 2026. It runs as a text conversation for now, so the
ordering logic can be tested without a phone line, Twilio account, or any
real money.

Core pieces, as explained to him on the call:
1. Speech-to-text (STT) — hears the caller. In this prototype, typed text
   stands in for STT.
2. Text-to-speech (TTS) — speaks the reply. In this prototype, replies are
   printed text; the same reply strings feed TTS in the phone version.
3. Menu + order brain (`agent.py`) — the only part that is restaurant-specific.
   It only ever answers from `menu.json`, never invents a dish or a price.

## The flow it handles (his example, verbatim)
- Caller: "What soups do you have?"
  Agent lists 5 soups: Tom Yum, Hot and Sour, Chicken, Chicken Noodle, Wonton.
- Caller picks one, e.g. Hot & Sour → agent asks size: pint / quart.
- Caller picks quart → agent adds it, then asks about a main course.
- Main course: noodles / rice options, e.g. Chicken Fried Rice (menu #39
  "Roast Pork or Chicken Fried Rice", quart $10.75). No add-ons are priced
  on the real menu — egg is its own dish (Egg Fried Rice #45).
- Agent gives a recommendation when asked ("what do you recommend?").
- Agent confirms the full order and the bill total, and handles pickup time
  ("I'll be there in 30 minutes").

## Also handled
- "What is your phone number?" / "How do I get there?" — answers from
  `menu.json` restaurant block (phone/address from public listings — see above).
- "That's all / that's it" — reads back the order, states the total, asks
  for pickup time, then closes with a confirmation.
- Unknown dish — says it is not on the menu and offers the closest options,
  instead of inventing a price.

## ✅ Real menu — Main Moon (Dec 4, 2026)
`menu.json` now holds the REAL Main Moon menu: **216 items in 15 sections**,
transcribed from the scanned menu (`MainMoon_Menu_0_bnmk.pdf`). Sizes are
**Pint / Quart** (a few appetizers Small / Large); many dishes are quart-only.
The old sample menu is kept as `menu-sample-backup.json`. Details, test order
and gaps: `MAIN-MOON-REBUILD.md`.

## ⚠️ Still confirm before ANY live use
1. **Phone (860) 651-4937 and address 773 Hopmeadow St, Simsbury, CT 06070
   are from public web listings, NOT from the scanned menu pages** — the scan
   has no header with them. Confirm with the restaurant.
2. No add-on prices (e.g. extra egg) and no drinks appear on the menu.
3. Pickup rules: how far ahead, opening hours, tax rate if any (none shown).

## How to test it (no phone needed)
```
cd ~/workspace/restaurant-voice-agent
python3 agent.py            # interactive: type as the caller
python3 test_agent.py       # automated: runs the full example order
```
Expected test order: quart Hot & Sour Soup ($7.15) + quart Chicken Fried
Rice ($10.75) = **$17.90** before tax.

## How it will be built for real phones (next step, on his word)
1. Swap the typed input for STT and the printed reply for TTS — same
   `agent.py` brain, same reply strings.
2. Connect a phone number via Twilio (or similar): call comes in → audio
   streamed to STT → brain → TTS reply → caller hears it.
3. Test exactly as he asked: Muse calls in as a guest, Shanmuka listens in,
   each step checked together, before anyone else hears it. No live number
   is published until he approves that test.

## Files
- `menu.json` — menu, prices, restaurant details (SAMPLE data)
- `agent.py` — order brain + interactive chat loop
- `test_agent.py` — automated test of the example order
# ai-assistant
# ai-assistant
# ai-assistant

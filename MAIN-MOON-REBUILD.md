# Main Moon rebuild — real menu (Dec 4, 2026)

## Restaurant
- **Name:** Main Moon Chinese Restaurant
- **Phone:** (860) 651-4937
- **Address:** 773 Hopmeadow St, Simsbury, CT 06070
- **Hours (web listing, mainmoonrest.com):** Sun–Thu 11:00 AM–9:00 PM, Fri–Sat 11:00 AM–10:00 PM
- ⚠️ Phone, address and hours are **NOT printed on the scanned menu pages** — the
  scan covers only the inside of the menu (2 pages). They were taken from public
  listings (mainmoonrest.com, mainmoontogo.com, restaurantji.com, Westminster
  School area-restaurant list — all agree). **Confirm with the restaurant before
  any live phone use.**

## What was read
- Source: `~/workspace/user/files/MainMoon_Menu_0_bnmk.pdf` (2 pages, image-only
  scan, no text layer). Each page was rendered to images and read tile by tile.
- **216 items across 15 sections:**
  Appetizers 26 · Soup 10 · Chow Mein / Chop Suey / Egg Foo Young 7 ·
  Fried Rice 8 · Side Order 7 · Noodles 10 · Pork 8 · Poultry 25 · Beef 18 ·
  Seafood 17 · Vegetable 15 · Diet Meals (D1–D11) 11 · Chef's Specialties
  (S1–S15) 15 · Dinner Combination Specials (C1–C35) 35 · Pad Thai 4.
- Every item keeps its menu number (`num`) in `menu.json`; spicy dishes
  (chili mark on the menu) carry `"spicy": true`.
- **Sizes are Pint / Quart**, not small/medium/large. Many dishes are
  quart-only (single price shown under the Quart column, e.g. most Poultry
  dishes from #73 on, all Vegetable dishes, Mei Fun #53–56). A few
  appetizers are Small / Large (Bar-B-Q Spare Ribs, Bar-B-Q Boneless Ribs,
  Sesame / Hunan / Ginger Wonton). The agent now asks "pint or quart" and
  accepts "large" as quart / "small" as pint, and adds quart-only dishes
  without asking a size.

## Test order (automated, `test_agent.py` — ALL TESTS PASSED)
- Caller: soups → **Hot & Sour Soup, quart — $7.15** (#26, pint $3.85)
- Caller: **Chicken Fried Rice, quart — $10.75**
  (menu item #39 "Roast Pork or Chicken Fried Rice", pint $6.75)
- **Verified total: $7.15 + $10.75 = $17.90** (hand-checked)
- Pickup in 30 minutes confirmed. Phone and address answers also tested,
  plus a quart-only dish (Kung Po Chicken #76, quart $13.25) and a pint
  soup (Wonton Soup #23, pint $3.55).

## Changes made
- `menu.json` — replaced with the real Main Moon menu (same per-item schema:
  `name` + `price` or `pint`/`quart` or `small`/`large`); old sample menu
  kept as `menu-sample-backup.json`.
- `agent.py` — pint/quart sizes with small/large aliases; smarter dish
  matching (word scoring, so "chicken fried rice" finds "Roast Pork or
  Chicken Fried Rice"; longest-name exact match, so "Wonton and Egg Drop
  Soup" no longer lands on plain Egg Drop Soup); quart-only dishes added
  directly; recommendations updated to real dishes (Hot & Sour Soup,
  Chicken Fried Rice, Kung Po Chicken — note the menu spells it "Kung Po",
  not "Kung Pao"); long category lists capped at 8 names + "and more".
- `test_agent.py` — rewritten for the real-menu order above.

## Unreadable / missing from the scan — nothing unreadable
- All 216 items and prices were legible. **Nothing on the menu was
  unreadable.**
- **Missing (not on the scanned pages at all):** restaurant name header,
  phone number, address, opening hours, delivery minimum / delivery area,
  tax rate. The scan is only the inside spread; the cover was not scanned.
- **No add-ons on the menu:** there is no "add egg $1.50" or any other
  add-on price anywhere — the v1 sample flow's egg add-on is gone. Egg is
  its own dish (Egg Fried Rice #45, pint $6.25 / quart $10.25).
- **No drinks section** on the scan (no soda, tea, water listed).
- One judgement call: Mei Fun / Ho Fun #53–56 and similar rows show a
  single price aligned under the Quart column — recorded as quart-only.
- Still needed before any live phone use: confirm phone/address/hours with
  the restaurant, plus pickup rules and the tax rate (none shown on the menu).

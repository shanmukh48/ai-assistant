"""Main Moon restaurant voice agent — text prototype with the REAL menu.

The ordering brain. Same reply strings will feed TTS in the phone version;
typed input here stands in for speech-to-text.
Only ever answers from menu.json — never invents a dish or a price.

Menu: Main Moon Chinese Restaurant, 773 Hopmeadow St, Simsbury, CT 06070,
(860) 651-4937 — 216 items transcribed from the scanned menu, Dec 4 2026.
Sizes on the real menu are Pint / Quart (a few appetizers are Small / Large);
many dishes are quart-only. There are no add-on prices on the menu.
"""
import difflib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

# Category order for menu listing and for breaking ties when two dishes
# share a name (plain dish beats the dinner-combination version of it).
CATEGORIES = ("soups", "starters", "rice", "noodles", "chow_mein", "pork",
              "poultry", "beef", "seafood", "vegetable", "diet_meals",
              "chefs_specialties", "dinner_combos", "pad_thai", "sides_drinks")

SIZE_LABELS = {"pint": "pint", "quart": "quart", "small": "small",
               "medium": "medium", "large": "large"}
# What a caller may say when the menu uses the other size word.
SIZE_ALIASES = {"large": "quart", "small": "pint",
                "quart": "large", "pint": "small"}

STOPWORDS = set("""the and with for a an of or in on to please want like order get one
add would could can have some any i ill go take give me us that this it is
as at by""".split())


def load_menu():
    with open(os.path.join(HERE, "menu.json")) as f:
        return json.load(f)


def money(n):
    return f"${n:.2f}"


def pick_choice(name, said):
    """If a menu name offers a choice ('A or B ...'), return the name with
    only the side the caller picked. Otherwise return None (use the name).

    Covers the two shapes on the real menu:
      'Roast Pork or Chicken Fried Rice' -> 'Chicken Fried Rice' /
                                             'Roast Pork Fried Rice'
      'Lo Mein (Pork or Chicken)'        -> 'Chicken Lo Mein' / 'Pork Lo Mein'
      'Pork, Chicken or Shrimp Lo Mein'  -> 'Chicken Lo Mein', etc.
      'Hunan Beef or Chicken'            -> 'Hunan Chicken' / 'Hunan Beef'
    The caller must name the protein; a bare 'fried rice' or 'lo mein'
    keeps the full menu name, which is the honest answer then.
    """
    t = " ".join(said.lower().replace("&", " and ").split())

    def contains(phrase):
        return " ".join(phrase.lower().replace("&", " and ").split()) in t

    # Shape 1: 'Base (A or B)' — the choice sits in parentheses.
    m = re.search(r"^(.*?)\s*\(([^)]* or [^)]*)\)", name)
    if m:
        base = m.group(1).strip()
        options = [o.strip() for o in m.group(2).split(" or ")]
        said_words = set(content_words(t))
        picked = [o for o in options
                  if set(content_words(o)) and set(content_words(o)) <= said_words]
        if len(picked) == 1:
            # 'Chow Mein / Chop Suey': use the half the caller named.
            halves = [h.strip() for h in base.split("/")]
            named = [h for h in halves if contains(h)]
            use_base = named[0] if named else halves[0]
            rest = " ".join(p for p in re.findall(r"\([^)]*\)", name)
                            if " or " not in p)
            variant = f"{picked[0]} {use_base}"
            return f"{variant} {rest}".strip() if rest else variant
        return None

    # Shape 2: 'A or B <tail>' — the choice is inline. Parentheticals
    # ('(with White Rice)', '(Dinner Combination ...)') are stripped for
    # the analysis and put back on the chosen name for display.
    core = re.sub(r"\s*\([^)]*\)", "", name).strip()
    parens = " ".join(re.findall(r"\([^)]*\)", name))
    m = re.match(r"^(.+?) or (.+)$", core)
    if not m:
        return None
    left, right = m.group(1), m.group(2)
    right_words = right.split()
    variant = None
    if len(right_words) >= 2:
        tail = " ".join(right_words[1:])
        options = ([o.strip() for o in re.split(r",\s*", left)]
                   + [right_words[0]])
        if contains(right):
            variant = right
        else:
            for opt in options:
                if contains(f"{opt} {tail}"):
                    variant = f"{opt} {tail}"
                    break
            if not variant:
                for opt in options:
                    if contains(f"{opt} {tail.split()[0]}"):
                        variant = f"{opt} {tail}"
                        break
    else:
        # Single-word right side: 'Hunan Beef or Chicken' — the head
        # ('Hunan') is shared, the last word of the left is the other pick.
        head = " ".join(left.split()[:-1])
        if contains(f"{head} {right}"):
            variant = f"{head} {right}"
        elif contains(left):
            variant = left
    if not variant:
        return None
    return f"{variant} {parens}".strip() if parens else variant


def content_words(text):
    """Significant words of a dish/caller phrase: letters only, len >= 2,
    stopwords dropped. Parentheticals are dropped too — except a choice
    like '(Pork or Chicken)', whose words are real menu options and must
    stay matchable, so 'Chicken Lo Mein' finds the plain lo mein instead
    of the dinner combination."""
    def _strip(m):
        return m.group(0) if " or " in m.group(0) else " "
    text = re.sub(r"\([^)]*\)", _strip, text.lower())
    words = re.split(r"[^a-z]+", text)
    return [w for w in words if len(w) >= 2 and w not in STOPWORDS]


class Agent:
    def __init__(self, menu):
        self.menu = menu
        # Vocabulary the caller is expected to use: every significant word
        # in a dish name, plus the size words. Used to forgive typos and
        # speech-to-text slips before any matching runs (see correct_typos).
        self.vocab = set()
        for _, it in self.all_items():
            self.vocab.update(content_words(it["name"]))
        self.vocab.update({"pint", "quart", "small", "large", "medium"})
        self.order = []  # each: {"item": str, "size": str|None, "addons": [...], "price": float}
        self.pending = None  # item dict awaiting a size choice
        self.pending_display = None  # chosen side of an 'A or B' dish, if any
        self.pending_addon_item = None  # item awaiting an add-on answer
        self.awaiting_fulfillment = False  # pickup-or-delivery choice
        self.awaiting_delivery = False  # delivery address
        self.awaiting_pickup = False  # pickup time

    def correct_typos(self, text):
        """Forgive a misspelled dish word ('chichken' -> 'chicken').

        A word the caller typed that is not a menu word is replaced by its
        closest menu word when they share a first letter and are close
        enough (difflib ratio >= 0.8). Short words and words with no close
        match are left alone, so ordinary speech is never rewritten.
        Without this, 'chichken fried rice' shared only 'fried rice' with
        every fried-rice dish, and the tie-break picked Beef Fried Rice.
        """
        def fix(m):
            w = m.group(0)
            if len(w) < 3 or w in self.vocab:
                return w
            cands = [v for v in self.vocab if v[0] == w[0]]
            close = difflib.get_close_matches(w, cands, n=1, cutoff=0.8)
            return close[0] if close else w
        return re.sub(r"[a-z]+", fix, text)
        self.menu = menu
        self.order = []  # each: {"item": str, "size": str|None, "addons": [...], "price": float}
        self.pending = None  # item dict awaiting a size choice
        self.pending_display = None  # chosen side of an 'A or B' dish, if any
        self.pending_addon_item = None  # item awaiting an add-on answer
        self.awaiting_fulfillment = False  # pickup-or-delivery choice
        self.awaiting_delivery = False  # delivery address
        self.awaiting_pickup = False  # pickup time

    # --- menu lookups -------------------------------------------------
    def all_items(self):
        items = []
        for cat in CATEGORIES:
            for it in self.menu.get(cat, []):
                items.append((cat, it))
        return items

    def find_item(self, text):
        """Best menu match for what the caller said.

        Exact name substring wins. Otherwise score every dish by how many of
        the caller's content words appear in the dish name (parentheticals
        stripped), so 'chicken fried rice' finds 'Roast Pork or Chicken
        Fried Rice'. Ties go to the dish with the fewest words in its name,
        then to menu order. Needs at least 2 shared words.
        """
        t = text.lower()
        norm = lambda s: " ".join(s.replace("&", " and ").split())
        exact = [(cat, it) for cat, it in self.all_items()
                 if norm(it["name"].lower()) in norm(t)]
        if exact:
            # longest name wins: "wonton and egg drop soup" beats "egg drop soup"
            return max(exact, key=lambda ci: len(ci[1]["name"]))
        caller_words = set(content_words(t))
        best, best_score, best_len = None, 0, 10 ** 9
        for cat, it in self.all_items():
            name_words = content_words(it["name"])
            score = len(caller_words & set(name_words))
            if score >= 2 and (score > best_score or
                               (score == best_score and len(name_words) < best_len)):
                best, best_score, best_len = (cat, it), score, len(name_words)
        return best

    def sizes(self, item):
        return [s for s in ("pint", "quart", "small", "large", "medium")
                if s in item]

    def size_question(self, item, display=None):
        name = display or item["name"]
        ss = self.sizes(item)
        opts = " or ".join(f"a {SIZE_LABELS[s]}" for s in ss)
        prices = ", ".join(f"{SIZE_LABELS[s]} is {money(item[s])}" for s in ss)
        return (f"{name} — would you like {opts}? "
                f"{prices.capitalize()}.")

    def resolve_size(self, item, said):
        """Map what the caller said to a size this dish actually has."""
        if said in item:
            return said
        alias = SIZE_ALIASES.get(said)
        if alias and alias in item:
            return alias
        return None

    # --- replies ------------------------------------------------------
    def greeting(self):
        name = self.menu["restaurant"]["name"]
        return (f"Hello, thank you for calling {name}. "
                "Would you like to hear our soups, appetizers, noodles, "
                "fried rice, or chicken, beef, pork, and seafood dishes?")

    def list_soups(self):
        regular = [s["name"] for s in self.menu["soups"] if "pint" in s]
        for_two = [s["name"] for s in self.menu["soups"] if "pint" not in s]
        return ("We have " + ", ".join(regular[:-1]) + ", and " + regular[-1] +
                ". We also have soups for two, like " +
                ", ".join(for_two[:2]) + ". Which soup would you like?")

    def list_category(self, cat, label):
        names = [i["name"] for i in self.menu[cat]]
        shown = names[:8]
        suffix = ", and more" if len(names) > 8 else ""
        return (f"For {label}, we have " + ", ".join(shown) + suffix +
                ". Which one would you like?")

    def total(self):
        return sum(i["price"] for i in self.order)

    def order_summary(self):
        lines = []
        for i in self.order:
            desc = i["item"]
            if i.get("size"):
                desc += f" ({i['size']})"
            if i.get("addons"):
                desc += " with " + ", ".join(i["addons"])
            lines.append(f"- {desc}: {money(i['price'])}")
        lines.append(f"Your total is {money(self.total())}.")
        return "\n".join(lines)

    def reply(self, text):
        t = text.strip().lower()
        if not t:
            return "Sorry, I didn't catch that. Could you say it again?"
        # Forgive typos / speech slips first, so every check below — dish
        # matching, the 'A or B' choice, sizes — sees the intended words.
        t = self.correct_typos(t)

        # pickup-or-delivery choice, right after the order is placed
        if self.awaiting_fulfillment:
            if "deliver" in t:
                self.awaiting_fulfillment = False
                self.awaiting_delivery = True
                return "Great, delivery it is. What is your delivery address?"
            if "pick" in t:
                self.awaiting_fulfillment = False
                self.awaiting_pickup = True
                return ("Great, pickup it is. When would you like to pick it up? "
                        "For example, in 30 minutes, or at 6:30.")
            return "Would you like pickup or delivery?"

        # delivery address, after delivery was chosen
        if self.awaiting_delivery:
            self.awaiting_delivery = False
            return (f"Perfect, we will deliver your order to {text.strip()}. "
                    f"Your total is {money(self.total())}. Thank you!")

        # pickup time, after pickup was chosen
        if self.awaiting_pickup:
            m = re.search(r"(\d+\s*(?:minutes?|mins?|hours?|hrs?))", t)
            clock = re.search(r"(\d{1,2}:\d{2}\s*(?:am|pm)?)", t)
            if m:
                when = "in " + m.group(1)
            elif "half an hour" in t:
                when = "in 30 minutes"
            elif clock:
                when = "at " + clock.group(1)
            else:
                # A bare yes/please/ok is not a time — ask again instead of
                # echoing the caller's words back as the pickup time.
                return ("What time would you like to pick it up? "
                        "For example, in 30 minutes, or at 6:30.")
            self.awaiting_pickup = False
            return (f"Perfect, we will have your order ready for pickup {when}. "
                    f"Your total is {money(self.total())}. Thank you, see you soon!")

        # phone / directions
        if "phone number" in t or "your number" in t or "call you" in t:
            return f"Our phone number is {self.menu['restaurant']['phone']}."
        if "direction" in t or "where are you" in t or "address" in t or "how do i get" in t:
            return f"We are located at {self.menu['restaurant']['address']}."

        # recommendation
        if "recommend" in t or "what is good" in t or "what's good" in t or "suggest" in t:
            return ("Our most popular dishes are Hot & Sour Soup, Chicken Fried Rice, "
                    "and Kung Po Chicken. Would you like one of those?")

        # size answer for a pending item
        if self.pending:
            item = self.pending
            display = self.pending_display or item["name"]
            for said in ("pint", "quart", "small", "medium", "large"):
                if re.search(rf"\b{said}\b", t):
                    size = self.resolve_size(item, said)
                    if not size:
                        return ("Sorry, that size is not available for "
                                f"{display}. " + self.size_question(item, display))
                    self.pending = None
                    self.pending_display = None
                    price = item[size]
                    self.order.append({"item": display, "menu_name": item["name"],
                                       "size": size, "addons": [], "price": price})
                    if "addons" in item:
                        self.pending_addon_item = self.order[-1]
                        adds = ", ".join(a["name"] for a in item["addons"])
                        return (f"Got it, a {size} {display} for {money(price)}. "
                                f"Would you like to add {adds}?")
                    return (f"Got it, a {size} {display} for {money(price)}. "
                            "Would you like anything else, or are you done with your order?")
            return ("We have " + " or ".join(self.sizes(item)) +
                    ". Which size would you like?")

        # add-on answer (no add-ons are priced on the real menu, so this
        # branch only fires if a future menu adds them)
        if self.pending_addon_item:
            entry = self.pending_addon_item
            self.pending_addon_item = None
            item = next(i for _, i in self.all_items()
                        if i["name"] == entry.get("menu_name", entry["item"]))
            for addon in item.get("addons", []):
                if addon["name"] in t:
                    entry["addons"].append(addon["name"])
                    entry["price"] += addon["price"]
                    return (f"Added {addon['name']} for {money(addon['price'])}. "
                            f"Your {entry['item']} is now {money(entry['price'])}. "
                            "Would you like anything else, or are you done with your order?")
            if "no" in t or "that's it" in t or "nothing" in t:
                return "No problem. Would you like anything else, or are you done with your order?"
            return "Would you like anything else, or are you done with your order?"

        # named dish (checked before generic category lists, so
        # "Hot and Sour Soup" picks the dish instead of re-listing soups)
        found = self.find_item(t)
        if found:
            cat, item = found
            # If the menu line offers a choice ('Roast Pork or Chicken
            # Fried Rice') and the caller picked one side, confirm and
            # charge only that side — never the whole 'A or B' name.
            display = pick_choice(item["name"], t) or item["name"]
            ss = self.sizes(item)
            if len(ss) > 1:
                self.pending = item
                self.pending_display = display
                return self.size_question(item, display)
            if len(ss) == 1:
                size = ss[0]
                self.order.append({"item": display, "menu_name": item["name"],
                                   "size": size, "addons": [], "price": item[size]})
                return (f"Added {display} — it comes as a {size} "
                        f"for {money(item[size])}. Would you like anything else, "
                        "or are you done with your order?")
            self.order.append({"item": display, "menu_name": item["name"],
                               "size": None, "addons": [], "price": item["price"]})
            return (f"Added {display} for {money(item['price'])}. "
                    "Would you like anything else, or are you done with your order?")

        # menu browsing
        if "soup" in t:
            return self.list_soups()
        if "appetizer" in t or "starter" in t:
            return self.list_category("starters", "appetizers")
        if "pad thai" in t:
            return self.list_category("pad_thai", "Pad Thai")
        if "chow mein" in t or "chop suey" in t or "egg foo" in t:
            return self.list_category("chow_mein", "chow mein and egg foo young")
        if "noodle" in t or "lo mein" in t or "mei fun" in t or "ho fun" in t:
            return self.list_category("noodles", "noodles")
        if "rice" in t or "fried rice" in t:
            return self.list_category("rice", "fried rice")
        if "chicken" in t:
            return self.list_category("poultry", "chicken dishes")
        if "beef" in t:
            return self.list_category("beef", "beef dishes")
        if "pork" in t:
            return self.list_category("pork", "pork dishes")
        if "shrimp" in t or "seafood" in t or "scallop" in t:
            return self.list_category("seafood", "seafood")
        if "vegetable" in t or "tofu" in t or "broccoli" in t:
            return self.list_category("vegetable", "vegetable dishes")
        if "diet" in t or "steamed" in t:
            return self.list_category("diet_meals", "diet meals")
        if "chef" in t or "special" in t:
            return self.list_category("chefs_specialties", "chef's specialties")
        if "combo" in t or "combination" in t:
            return self.list_category("dinner_combos", "dinner combinations")
        if "menu" in t or "what do you have" in t:
            return ("We serve soups, appetizers, noodles, fried rice, chow mein, "
                    "and chicken, beef, pork, seafood, and vegetable dishes. "
                    "Would you like to start with a soup?")

        # finish order — the moment the caller says they are done, the
        # order is placed: show the summary, then ask pickup or delivery.
        if ("that" in t and ("all" in t or "it" in t)) or "done" in t or "finish" in t or "checkout" in t:
            if not self.order:
                return "You haven't ordered anything yet. What would you like?"
            self.awaiting_fulfillment = True
            return ("Here is your order:\n" + self.order_summary() +
                    "\nWould you like pickup or delivery?")

        return ("Sorry, I don't have that on our menu. We have soups, noodles, "
                "fried rice, appetizers, and chicken, beef, pork, seafood, and "
                "vegetable dishes — would you like to hear the soups?")


def main():
    agent = Agent(load_menu())
    print("AGENT:", agent.greeting())
    print("(Type as the caller. Type 'quit' to stop.)")
    while True:
        try:
            text = input("CALLER: ")
        except EOFError:
            break
        if text.strip().lower() in ("quit", "exit"):
            break
        print("AGENT:", agent.reply(text))


if __name__ == "__main__":
    main()

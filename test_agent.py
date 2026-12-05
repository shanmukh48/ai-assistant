"""Automated test: Main Moon real-menu order, end to end.

Caller: asks soups -> Hot & Sour Soup, quart -> Chicken Fried Rice,
quart (said as "large") -> finishes -> pickup in 30 minutes.
Expected total: 7.15 + 10.75 = $17.90
Real menu prices: Hot & Sour Soup pint $3.85 / quart $7.15 (#26);
Roast Pork or Chicken Fried Rice pint $6.75 / quart $10.75 (#39).

Also checks: phone/address answers, a quart-only dish (Kung Po Chicken,
#76, quart $13.25 - added without asking a size), and a pint soup
(Wonton Soup, #23, pint $3.55).
"""
import sys
sys.path.insert(0, ".")
from agent import Agent, load_menu


def check(agent, caller_text, must_contain, must_not_contain=()):
    reply = agent.reply(caller_text)
    print(f"CALLER: {caller_text}\nAGENT: {reply}\n")
    for frag in must_contain:
        assert frag in reply, f"FAIL: expected {frag!r} in reply to {caller_text!r}: {reply!r}"
    for frag in must_not_contain:
        assert frag not in reply, f"FAIL: did NOT expect {frag!r} in reply to {caller_text!r}: {reply!r}"
    return reply


def run():
    a = Agent(load_menu())
    check(a, "What soups do you have?", ["Hot & Sour Soup", "Wonton Soup"])
    check(a, "Hot and Sour Soup", ["pint or a quart", "$3.85", "$7.15"])
    check(a, "quart", ["quart Hot & Sour Soup", "$7.15"])
    check(a, "Chicken Fried Rice", ["Chicken Fried Rice", "pint or a quart",
                                     "$6.75", "$10.75"], ["Roast Pork"])
    check(a, "large", ["quart Chicken Fried Rice", "$10.75"], ["Roast Pork"])
    check(a, "that's all", ["Hot & Sour Soup (quart)",
                            "Chicken Fried Rice (quart)",
                            "Your total is $17.90",
                            "pickup or delivery"], ["Roast Pork"])
    # New flow: caller picks pickup, then a bare "Yes plz" is NOT a time —
    # the agent must ask again instead of echoing it back as the time.
    check(a, "pickup", ["When would you like to pick it up"])
    check(a, "Yes Plz", ["What time would you like to pick it up"])
    check(a, "I'll be there in 30 minutes", ["ready for pickup in 30 minutes", "$17.90"])
    assert abs(a.total() - 17.90) < 0.01, f"total was {a.total()}"

    b = Agent(load_menu())
    check(b, "What is your phone number?", ["(860) 651-4937"])
    check(b, "Where are you located?", ["773 Hopmeadow St, Simsbury, CT 06070"])
    check(b, "Kung Po Chicken", ["comes as a quart", "$13.25"])
    assert abs(b.total() - 13.25) < 0.01, f"total was {b.total()}"

    c = Agent(load_menu())
    check(c, "Wonton Soup", ["pint or a quart", "$3.55", "$6.25"])
    check(c, "pint", ["pint Wonton Soup", "$3.55"])
    assert abs(c.total() - 3.55) < 0.01, f"total was {c.total()}"

    # Bug fix (Dec 5, 2026): 'A or B' menu lines must confirm only the side
    # the caller picked — 'Chicken Fried Rice' must never come back as
    # 'Roast Pork or Chicken Fried Rice', in the question or the order.
    d = Agent(load_menu())
    check(d, "Roast Pork Fried Rice", ["Roast Pork Fried Rice",
                                       "pint or a quart", "$6.75", "$10.75"],
          ["Chicken Fried Rice"])
    check(d, "quart", ["quart Roast Pork Fried Rice", "$10.75"],
          ["Chicken Fried Rice"])
    assert abs(d.total() - 10.75) < 0.01, f"total was {d.total()}"

    e = Agent(load_menu())
    check(e, "Chicken Lo Mein", ["Chicken Lo Mein", "pint or a quart",
                                 "$7.25", "$11.25"], ["(Pork or Chicken)"])
    check(e, "pint", ["pint Chicken Lo Mein", "$7.25"])
    check(e, "Pork Lo Mein", ["Pork Lo Mein", "pint or a quart"],
          ["(Pork or Chicken)"])
    check(e, "quart", ["quart Pork Lo Mein", "$11.25"])
    assert abs(e.total() - (7.25 + 11.25)) < 0.01, f"total was {e.total()}"

    # Plain dishes are untouched by the choice fix.
    f = Agent(load_menu())
    check(f, "Shrimp Fried Rice", ["Shrimp Fried Rice", "$6.95", "$10.95"])
    check(f, "quart", ["quart Shrimp Fried Rice", "$10.95"])
    assert abs(f.total() - 10.95) < 0.01, f"total was {f.total()}"

    # Bug fix (Dec 5, 2026, second one): a typo must not send the caller
    # to the wrong dish. The user typed "chichken fried rice" live and the
    # agent answered Beef Fried Rice — "chichken" matched nothing, so every
    # fried-rice dish tied on "fried rice" and the tie-break picked Beef.
    # Now the typo is forgiven before matching, so it hears Chicken.
    g = Agent(load_menu())
    check(g, "I will go with chichken fried rice",
          ["Chicken Fried Rice", "pint or a quart", "$6.75", "$10.75"],
          ["Beef Fried Rice", "Roast Pork"])
    check(g, "quart", ["quart Chicken Fried Rice", "$10.75"],
          ["Beef Fried Rice", "Roast Pork"])
    assert abs(g.total() - 10.75) < 0.01, f"total was {g.total()}"

    h = Agent(load_menu())
    check(h, "chiken fried rice",
          ["Chicken Fried Rice", "$6.75", "$10.75"], ["Beef Fried Rice"])
    check(h, "quart", ["quart Chicken Fried Rice", "$10.75"])

    # And a correctly spelled Beef Fried Rice still lands on beef.
    i = Agent(load_menu())
    check(i, "Beef Fried Rice", ["Beef Fried Rice", "$6.95", "$10.95"],
          ["Chicken Fried Rice"])
    check(i, "quart", ["quart Beef Fried Rice", "$10.95"])

    print("ALL TESTS PASSED — main order total $17.90 "
          "(Hot & Sour Soup quart $7.15 + Chicken Fried Rice quart $10.75)")


if __name__ == "__main__":
    run()

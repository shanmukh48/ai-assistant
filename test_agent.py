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


def check(agent, caller_text, must_contain):
    reply = agent.reply(caller_text)
    print(f"CALLER: {caller_text}\nAGENT: {reply}\n")
    for frag in must_contain:
        assert frag in reply, f"FAIL: expected {frag!r} in reply to {caller_text!r}: {reply!r}"
    return reply


def run():
    a = Agent(load_menu())
    check(a, "What soups do you have?", ["Hot & Sour Soup", "Wonton Soup"])
    check(a, "Hot and Sour Soup", ["pint or a quart", "$3.85", "$7.15"])
    check(a, "quart", ["quart Hot & Sour Soup", "$7.15"])
    check(a, "Chicken Fried Rice", ["pint or a quart", "$6.75", "$10.75"])
    check(a, "large", ["quart Roast Pork or Chicken Fried Rice", "$10.75"])
    check(a, "that's all", ["Hot & Sour Soup (quart)",
                            "Roast Pork or Chicken Fried Rice (quart)",
                            "Your total is $17.90",
                            "pickup or delivery"])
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

    print("ALL TESTS PASSED — main order total $17.90 "
          "(Hot & Sour Soup quart $7.15 + Chicken Fried Rice quart $10.75)")


if __name__ == "__main__":
    run()

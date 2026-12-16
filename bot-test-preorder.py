"""PREORDER ALIGNMENT 2026-12-16 (paketa "Bëji 10 11 12 2", pika 2).

Oferta e flamuruar nuk është KURRË lead/best në përgjigjet e botit:
preorder, used, vitrinë, suspicious, is_unverified_variant, is_usa,
is_no_box, price_from, storage_unconfirmed — njësoj si sajti
(build.py comparable_offers + canonical_best).

Usage: python3 bot-test-preorder.py [products.json]
Default: ~/workspace/cmimradar-site/data/products.json (të dhënat e sotme).
Exit 0 = all pass, 1 = any fail. Offline, pa token, pa mesazhe live.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("TG_BOT_TOKEN", "test-dummy")
os.environ.setdefault("BOT_KEY", "test-dummy")
import radar_logic as R  # noqa: E402
import bot_worker as B  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ((" | " + detail) if detail else ""))
    if not cond:
        FAILS.append(name)


def offer(price, store="dyqan", **kw):
    o = {"price": price, "store": store, "store_name": store.title(),
         "url": "https://example.al/" + store, "in_stock": True}
    o.update(kw)
    return o


def group(title, offers, **kw):
    g = {"key": "k" * 16, "title": title, "offers": offers}
    g.update(kw)
    return g


# ---------------------------------------------------------- sintetike: çdo flamur
CLEAN = offer(100000, "clean")
for flag, kw in [
        ("used", {"is_used": True}),
        ("vitrine", {"is_vitrine": True}),
        ("suspicious", {"suspicious": True}),
        ("unverified_variant", {"is_unverified_variant": True}),
        ("usa", {"is_usa": True}),
        ("no_box", {"is_no_box": True}),
        ("price_from", {"price_from": True}),
        ("storage_unconfirmed", {"storage_unconfirmed": True})]:
    g = group("Telefon Test 256 GB", [offer(50000, "flagged", **kw), CLEAN])
    lead = R.cheapest_valid(g)
    check("flag %s: lead është oferta e pastër" % flag,
          lead is not None and lead["price"] == 100000,
          "lead=%s" % (lead and lead["price"]))
    check("flag %s: offer_flag e emërton" % flag,
          R.offer_flag(g["offers"][0], g, R.group_median(g)) == flag)

# vetëm e flamuruar -> asnjë lead, por flagged_cheapest e kthen për etiketë
g = group("Telefon Test 256 GB", [offer(50000, "flagged", is_used=True)])
check("vetëm used: cheapest_valid None", R.cheapest_valid(g) is None)
fo, flag = R.flagged_cheapest(g)
check("vetëm used: flagged_cheapest e etiketuar",
      fo is not None and fo["price"] == 50000 and flag == "used")

# ---------------------------------------------------------- preorder (grup)
for title, kw in [("Samsung Galaxy S26 Ultra — 256 GB", {"preorder": True}),
                  ("Samsung Galaxy S26 Ultra — 256 GB", {}),      # fallback titulli
                  ("Apple iPhone 18 Pro Max — 256 GB", {}),
                  ("Samsung Galaxy Z Fold8 Ultra — 512 GB", {})]:
    g = group(title, [offer(74129, "celular", in_stock=None),
                      offer(79000, "boost")], **kw)
    check("preorder %s: asnjë lead" % title[:32],
          R.cheapest_valid(g) is None and R.cheapest_in_stock(g) is None
          and R.comparable_offers(g) == [])
    fo, flag = R.flagged_cheapest(g)
    check("preorder %s: çmimi i listuar i etiketuar" % title[:32],
          fo is not None and fo["price"] == 74129 and flag == "preorder")

# aksesor që përmend modelin preorder NUK është preorder
g = group("Kase për Samsung Galaxy S26 Ultra", [offer(1500, "gjirafa")])
check("aksesor S26 Ultra: lead normal",
      R.cheapest_valid(g) is not None and R.cheapest_valid(g)["price"] == 1500)

# grup i përdorur (condition) -> asnjë lead
g = group("Monitor Eizo 27", [offer(11500, "german")], condition="used")
check("used group: asnjë lead", R.cheapest_valid(g) is None)

# scanner best i flamuruar / preorder -> mos beso
g = group("Samsung Galaxy S26 Ultra — 256 GB",
          [offer(74129, "celular", in_stock=None)],
          preorder=True, best=offer(74129, "celular"), best_in_stock=None)
check("scanner best preorder: hidhet", R.scanner_cheapest(g) == (None, None))
g = group("Telefon Test 256 GB",
          [offer(50000, "flagged", is_vitrine=True), CLEAN],
          best=offer(50000, "flagged"), best_in_stock=offer(100000, "clean"))
best, bis = R.scanner_cheapest(g)
check("scanner best vitrinë: bie te best_in_stock i pastër",
      best is not None and best["price"] == 100000
      and bis is not None and bis["price"] == 100000)

# merge: preorder trashëgohet nga çdo përbërës
m, _ = R.merge_groups([
    group("Samsung Galaxy S26 Ultra — 256 GB", [offer(79000, "boost")]),
    dict(group("Samsung Galaxy S26 Ultra — 256 GB",
               [offer(74129, "celular", in_stock=None)]), preorder=True)])
check("merge: preorder i trashëguar, asnjë lead",
      len(m) == 1 and m[0].get("preorder") and R.cheapest_valid(m[0]) is None)

# ---------------------------------------------------------- format_product
g = group("Samsung Galaxy S26 Ultra — 256 GB",
          [offer(74129, "celular", in_stock=None), offer(79000, "boost")],
          preorder=True)
txt = B.format_product(g, g["key"])
print("--- format_product preorder ---\n" + txt + "\n-------------------------------")
check("format preorder: etiketa Paraporosi", "Paraporosi" in txt)
check("format preorder: kurrë 'Më i liri'", "Më i liri" not in txt)
check("format preorder: pa verdikt", "BLI TANI" not in txt and "PRIT" not in txt)
check("format preorder: çmimi i listuar i dukshëm", "74.129" in txt)

g = group("Telefon Test 256 GB", [offer(50000, "flagged", is_used=True), CLEAN])
txt = B.format_product(g, g["key"])
check("format i përzier: lead i pastër 'Më i liri 100.000'",
      "100.000" in txt and "Më i liri" in txt and "50.000" not in txt)

# ---------------------------------------------------------- të dhënat reale të sotme
prod_path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/cmimradar-site/data/products.json")
prods = json.load(open(prod_path, encoding="utf-8"))
merged, _ = R.merge_groups(prods["groups"])
print("groups: %d date: %s" % (len(merged), prods.get("date")))

leaks = []
for g in merged:
    c = R.cheapest_valid(g)
    if not c:
        continue
    if R.offer_flag(c, g, R.group_median(g)):
        leaks.append((g["title"][:50], c["price"], R.offer_flag(c, g, R.group_median(g))))
check("real: asnjë lead i flamuruar në gjithë katalogun", not leaks,
      "leaks=%s" % leaks[:5])

for q in ["s26 ultra", "iphone 18 pro", "z fold8 ultra"]:
    res = R.answer_ai(merged, q + " me i liri", prods.get("aliases"))
    check("real AI '%s me i liri': asnjë pick preorder/aksesor, përgjigje paraporosi" % q,
          not res["picks"] and res.get("flagged")
          and res["flagged"]["flag"] == "preorder",
          "picks=%s flagged=%s" % (
              [(p["group"]["title"][:35], p["offer"]["price"]) for p in res["picks"]],
              res.get("flagged") and (res["flagged"]["group"]["title"][:35],
                                      res["flagged"]["offer"]["price"],
                                      res["flagged"]["flag"])))
    ranked = R.search_ranked(merged, q, prods.get("aliases"), limit=3)
    print("  search '%s' -> %s" % (q, [
        (g["title"][:40], c["price"],
         "LEAD" if R.cheapest_valid(g) else "FLAGGED-ONLY")
        for g, c in ranked]))

# regresion: lead-et normale mbeten (iPhone 17 s'është preorder)
res = R.answer_ai(merged, "iphone 17 me i liri", prods.get("aliases"))
check("real AI 'iphone 17 me i liri': ka pick të pastër",
      bool(res["picks"]) and not R.offer_flag(
          res["picks"][0]["offer"], res["picks"][0]["group"],
          R.group_median(res["picks"][0]["group"])),
      "pick=%s" % [(p["group"]["title"][:35], p["offer"]["price"])
                   for p in res["picks"][:1]])

print("\n%d FAIL" % len(FAILS) if FAILS else "\nALL PASS")
sys.exit(1 if FAILS else 0)

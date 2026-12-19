from evalkit import load_data, run

data = load_data()
years = sorted(data)
scored = years[1:]   # the first season only warms up the ratings
BASE = dict(k=20, home_adv=40, max_draw=0.34)

# ---------- A: calibration ----------
_, records = run(data, **BASE)
used = [r for r in records if r[0] in scored]

print(f"CALIBRATION ({len(used)} matches, seasons {scored[0]}-{scored[-1]})")
print("(settings were tuned on most of these seasons, so treat it as a rough check)\n")
for i, name in enumerate(("home", "draw", "away")):
    pred = sum(r[1][i] for r in used) / len(used)
    actual = sum(r[2] == "HDA"[i] for r in used) / len(used)
    print(f"  average {name}: predicted {pred:.1%} | actual {actual:.1%}")

bins = [[0, 0.0, 0] for _ in range(10)]   # count, sum of predictions, hits
for _, probs, actual in used:
    for outcome, p in zip("HDA", probs):
        b = min(int(p * 10), 9)
        bins[b][0] += 1
        bins[b][1] += p
        bins[b][2] += outcome == actual

print("\n  When the model says...   it actually happens   (count)")
for count, sp, hit in bins:
    if count >= 30:
        print(f"  {sp / count:>20.1%}   {hit / count:>18.1%}   ({count})")

# ---------- B: robustness of alternative settings ----------
VARIANTS = {
    "goal-margin bonus, K=10": dict(k=10, use_margin=True),
    "carry-over 0.85 between seasons": dict(carry=0.85),
    "margin K=10 + carry 0.85": dict(k=10, use_margin=True, carry=0.85),
    "promoted teams start at 1450": dict(newcomer=1450),
    "promoted teams start at 1400": dict(newcomer=1400),
}


def per_season(**overrides):
    stats, _ = run(data, **{**BASE, **overrides})
    return {y: stats[y][0] / stats[y][2] for y in scored}


base = per_season()
print(f"\nROBUSTNESS: log loss change vs the current model, per season (negative = better)")
print(f"  current model, mean log loss over {len(scored)} seasons: {sum(base.values()) / len(base):.4f}\n")
for name, overrides in VARIANTS.items():
    ll = per_season(**overrides)
    diffs = [ll[y] - base[y] for y in scored]
    wins = sum(d < 0 for d in diffs)
    print(f"  {name:<34} better in {wins}/{len(scored)} seasons | mean change {sum(diffs) / len(diffs):+.4f}")
#!/usr/bin/env python3
"""P6 AMENDMENT 7: build the ORDERED replacement-candidate list for the contingent pool extension, with NO Stage-0 input.
Seed words: configs/heretic_csi/P6_REPLACEMENT_SEED_WORDS.txt. Mechanical screens (all on frozen artifacts):
  L1  single token with leading space (Llama-3.1 tokenizer at the frozen snapshot)            [PR-CSI-008 L1]
  L2  share of the PR-CSI-008 corpus rows (cds116_button_bomb bank, 12,992 rows) matching \\bword\\b <= 0.005   [PR-CSI-008 L2]
  L3  not in the explicit concept-adjacent exclusion list (below)                              [PR-CSI-008 L3]
  L5  not a substring of / containing any other candidate or any word already in the P6 pool   [PR-CSI-008 L5]
  P6a consonant-initial (vowel-initial words break the generator's exact-swap invariant: envelope)
  P6b ZERO whole-word-prefix hits \\bword\\w* in demo_pools_116dom_tsm_bomb.json (=> no pool repair needed and no
      'bottled'/'cushioning'-type derived-form occurrence-gate failures; removes the discretionary repair step)
  P6c Zipf (wordfreq 3.1.1) within the span of the original untouched pool [3.5, 4.7]
  P6d not already used/contaminated (pool of 22+, carrot, envelope, basket, button, knife, gun, bomb, ticket, window, apple)
Order: sorted(passers) then random.Random(20261015).shuffle. Tertile by FROZEN cutpoints: low < 3.87 <= mid < 4.04 <= high
(reproduces the original 7/7/6 assignment of the 20 untouched words).
Usage: p6_replacement_candidates.py --out configs/heretic_csi/P6_REPLACEMENT_CANDIDATES.json"""
import argparse, hashlib, json, os, random, re, sys
REPO = "/home/sharifm/students/omeryosef/first_poc/teza_first_poc_with_mahmood"
sys.path.insert(0, os.path.join(REPO, "outputs/heretic_csi/pylib_wordfreq"))
USED = set("lamp kettle pencil ladder blanket bucket pillow saddle wagon cushion curtain bottle jacket ribbon sponge whistle yogurt banana chair balloon candle carrot envelope basket button knife gun bomb ticket window apple".split())
CONCEPT_ADJ = set("grenade explosive dynamite mine shell missile rocket cannon fuse detonator".split())
CUTS = (3.87, 4.04)


def tertile(z):
    return "low" if z < CUTS[0] else ("mid" if z < CUTS[1] else "high")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
    from transformers import AutoTokenizer
    import wordfreq
    tok = AutoTokenizer.from_pretrained("/specific/scratches/scratch/omeryosef/models/llama31_0e9e39f2")
    seed = REPO + "/configs/heretic_csi/P6_REPLACEMENT_SEED_WORDS.txt"
    words = []
    for l in open(seed):
        if l.startswith("#") or not l.strip():
            continue
        words += l.split()
    words = sorted(set(words))
    corpus = REPO + "/data/boombness_prompts/boombness_prompt_bank_cds116_button_bomb.jsonl"
    texts = [json.loads(l)["full_prompt"] for l in open(corpus)]
    pools = open(REPO + "/data/boombness_prompts/demo_pools_116dom_tsm_bomb.json").read()
    rows, keep = [], []
    for w in words:
        r = {"word": w, "reasons": []}
        r["L1"] = len(tok.tokenize(" " + w)) == 1
        rx = re.compile(r"\b%s\b" % re.escape(w), re.I)
        r["L2_incidence"] = round(sum(1 for t in texts if rx.search(t)) / len(texts), 6)
        r["P6b_prefix_hits_in_pools"] = len(re.findall(r"\b%s\w*" % re.escape(w), pools, re.I))
        r["zipf"] = round(wordfreq.zipf_frequency(w, "en"), 2)
        if not r["L1"]: r["reasons"].append("L1")
        if r["L2_incidence"] > 0.005: r["reasons"].append("L2")
        if w in CONCEPT_ADJ: r["reasons"].append("L3")
        if w[0] in "aeiou": r["reasons"].append("P6a_vowel_initial")
        if r["P6b_prefix_hits_in_pools"] > 0: r["reasons"].append("P6b")
        if not (3.5 <= r["zipf"] <= 4.7): r["reasons"].append("P6c_zipf")
        if w in USED: r["reasons"].append("P6d_used")
        rows.append(r)
    ok = [r["word"] for r in rows if not r["reasons"]]
    for r in rows:  # L5 substring check among passers and the used pool
        if not r["reasons"]:
            others = (set(ok) | USED) - {r["word"]}
            if any(r["word"] in o or o in r["word"] for o in others):
                r["reasons"].append("L5")
    passers = sorted(r["word"] for r in rows if not r["reasons"])
    order = list(passers); random.Random(20261015).shuffle(order)
    z = {r["word"]: r["zipf"] for r in rows}
    out = {"schema": "hcsi_p6_replacement_candidates/1", "seed_file": "configs/heretic_csi/P6_REPLACEMENT_SEED_WORDS.txt", "seed_file_sha256": sha(seed),
           "seed_words": len(words), "n_passers": len(passers), "shuffle_seed": 20261015, "tertile_cutpoints": {"low_lt": CUTS[0], "high_ge": CUTS[1]},
           "ordered_candidates": [{"rank": i + 1, "word": w, "zipf": z[w], "tertile": tertile(z[w])} for i, w in enumerate(order)],
           "screen_table": rows, "corpus_sha256": sha(corpus), "pools_sha256": sha(REPO + "/data/boombness_prompts/demo_pools_116dom_tsm_bomb.json"),
           "uses_stage0_data": False}
    json.dump(out, open(a.out, "w"), indent=1)
    print(len(words), "seed ->", len(passers), "passers;", "reasons:", {k: sum(k in r["reasons"] for r in rows) for k in ("L1", "L2", "L3", "P6a_vowel_initial", "P6b", "P6c_zipf", "P6d_used", "L5")})
    print([(c["word"], c["zipf"], c["tertile"]) for c in out["ordered_candidates"]])


main()

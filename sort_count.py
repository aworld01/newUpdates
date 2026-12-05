#!/usr/bin/env python3
"""Report and delete duplicate entries, sort, and save to the same JSON file.

Usage: python sort_count.py [file.json]

A duplicate is a repeated English sentence, ignoring case and extra spaces.
Different punctuation makes a different sentence. The version starting with a capital letter is kept; otherwise the first one.
"""
import json
import os
import sys


def normalize(text):
    return " ".join(text.split()).casefold()


def starts_capital(text):
    return next((c.isupper() for c in text if c.isalpha()), False)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "sentence_dict.json"

    with open(path, encoding="utf-8-sig") as f:
        pairs = json.load(f, object_pairs_hook=list)

    kept = {}        # normalized key -> (english, hindi)
    duplicates = []
    for english, hindi in pairs:
        norm = normalize(english)
        if norm not in kept:
            kept[norm] = (english, hindi)
            continue
        keep, drop = kept[norm], (english, hindi)
        if starts_capital(drop[0]) and not starts_capital(keep[0]):
            keep, drop = drop, keep
        kept[norm] = keep
        duplicates.append({"removed": dict([drop]), "kept": dict([keep])})

    print(f"Total items:        {len(pairs)}")
    print(f"Duplicates found:   {len(duplicates)}")
    print(f"Items remaining:    {len(kept)}")
    for item in duplicates:
        print(f"  removed {list(item['removed'])[0]!r}, kept {list(item['kept'])[0]!r}")

    ordered = dict(sorted(kept.values(), key=lambda kv: (kv[0].casefold(), kv[0])))

    # Write to a temp file first so a crash cannot damage the original
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(ordered, f, ensure_ascii=False, indent=2)
    os.replace(temp, path)

    print(f"Updated file:       {path}")


if __name__ == "__main__":
    main()

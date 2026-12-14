import json, re, glob, os

UNTRANSLATED_FILENAME = 'untranslated.txt'
SKIP_TXT = {'unpaired.txt', UNTRANSLATED_FILENAME}
DEVANAGARI_RE = re.compile(r'[ऀ-ॿ]')

# Remove old outputs from a previous run
for old in glob.glob("hindi_*.txt"):
    os.remove(old)


def find_inputs():
    """English-only .txt files. A .txt containing Hindi is a dictionary file
    for step1, not text to translate."""
    files = []
    for f in sorted(glob.glob("*.txt")):
        if f in SKIP_TXT:
            continue
        with open(f, 'r', encoding='utf-8') as fh:
            if not DEVANAGARI_RE.search(fh.read()):
                files.append(f)
    return files


input_files = find_inputs()
if not input_files:
    raise FileNotFoundError("No input English .txt file found!")

db = glob.glob("*.json")[0]

TRAILING_PUNCT_RE = re.compile(r'[.!?,;:…।॥]+\s*$')

# Source terminal punctuation -> Hindi terminal punctuation
PUNCT_MAP = {
    '.': '।',
}


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    return re.sub(r'\s+', ' ', text).strip()


def strip_trailing_punct(text: str) -> str:
    return TRAILING_PUNCT_RE.sub('', text).rstrip()


def get_trailing_punct(text: str) -> str:
    m = TRAILING_PUNCT_RE.search(text)
    return m.group(0).strip() if m else ''


def map_trailing_punct(p: str) -> str:
    return PUNCT_MAP.get(p, p)


def build_regex(key: str):
    words = re.findall(r'\w+', key.lower())
    if not words:
        return None
    # Allow any non-word character (space, comma, apostrophe, hyphen, etc.)
    # between words.
    return re.compile(
        r'\b' + r'[^\w]*'.join(re.escape(w) for w in words) + r'\b',
        re.IGNORECASE,
    )


def translate_txt(txt_filename, json_filename, output_filename):
    with open(json_filename, 'r', encoding='utf-8') as f:
        trans_dict = json.load(f)

    sorted_keys = sorted(trans_dict.keys(), key=len, reverse=True)

    norm_dict = {}
    for k in sorted_keys:
        nk = normalize_text(k)
        if nk and nk not in norm_dict:
            norm_dict[nk] = trans_dict[k]

    patterns, seen = [], set()
    for k in sorted_keys:
        pat = build_regex(k)
        if pat is None or pat.pattern in seen:
            continue
        seen.add(pat.pattern)
        patterns.append((pat, strip_trailing_punct(trans_dict[k])))

    with open(txt_filename, 'r', encoding='utf-8') as f:
        content = f.read()

    untranslated_sentences, translated_sentences = [], []

    def translate_sentence(combined):
        translated_text = combined
        matched = False

        # (a) whole-sentence match
        norm_sentence = normalize_text(combined)
        if norm_sentence in norm_dict:
            body     = strip_trailing_punct(norm_dict[norm_sentence])
            trailing = map_trailing_punct(get_trailing_punct(combined))
            translated_text = body + trailing
            matched = True
        else:
            # (b) partial replacement (phrase inside a longer sentence)
            for pat, repl in patterns:
                new_text, n = pat.subn(repl, translated_text)
                if n:
                    translated_text, matched = new_text, True

        (translated_sentences if matched else untranslated_sentences).append(
            translated_text if matched else combined
        )
        return translated_text

    # Keep the input layout: each line stays a line (blank lines preserved),
    # and the sentences inside a line stay together, separated by a space.
    out_lines = []
    for line in content.splitlines():
        flat = re.sub(r'\s+', ' ', line).strip()
        if not flat:
            out_lines.append('')
            continue
        parts = [s for s in re.split(r'(?<=[.?!])\s+', flat) if s]
        out_lines.append(' '.join(translate_sentence(p) for p in parts))

    with open(output_filename, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out_lines) + '\n')

    seen, unique = set(), []
    for s in untranslated_sentences:
        if s not in seen:
            seen.add(s); unique.append(s)

    if unique:
        # Append to the existing file, skipping sentences already listed in it
        existing, prefix = set(), ''
        if os.path.exists(UNTRANSLATED_FILENAME):
            with open(UNTRANSLATED_FILENAME, 'r', encoding='utf-8') as f:
                old_text = f.read()
            existing = {l.strip() for l in old_text.splitlines() if l.strip()}
            if old_text.strip():
                prefix = '\n' if old_text.endswith('\n') else '\n\n'
        new_items = [s for s in unique if s not in existing]
        if new_items:
            with open(UNTRANSLATED_FILENAME, 'a', encoding='utf-8') as f:
                f.write(prefix + '\n\n'.join(new_items) + '\n')

    print(f"Wrote {output_filename}")
    print(f"Total sentences:                     {len(translated_sentences)+len(untranslated_sentences)}")
    print(f"Translated sentences (full count):   {len(translated_sentences)}")
    print(f"Fully untranslated unique sentences: {len(unique)}")


if __name__ == '__main__':
    for file in input_files:
        translate_txt(file, db, f'hindi_{file}')

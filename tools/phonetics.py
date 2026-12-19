import re
import unicodedata

EXCEPTIONS = {
    "ravaillac": ("ʁavajak", 3, "ajak", "vajak", "ʁ", False),
    "cerbere": ("sɛʁbɛʁ", 2, "ɛʁ", "bɛʁ", "s", False),
    "cerbère": ("sɛʁbɛʁ", 2, "ɛʁ", "bɛʁ", "s", False),
    "brinvilliers": ("bʁɛ̃vilje", 3, "je", "lje", "b", False),
    "nuremberg": ("nyʁɛ̃bɛʁɡ", 3, "ɛʁɡ", "bɛʁɡ", "n", False),
    "baphomet": ("bafɔmɛ", 3, "ɛ", "mɛ", "b", False),
    "belisaire": ("belizaɛʁ", 3, "ɛʁ", "zɛʁ", "b", False),
    "bélisaire": ("belizaɛʁ", 3, "ɛʁ", "zɛʁ", "b", False),
    "lacenaire": ("lasenɛʁ", 3, "ɛʁ", "nɛʁ", "l", False),
    "castaing": ("kastɛ̃", 2, "ɛ̃", "tɛ̃", "k", False),
}

VOWELS = set("aeiouyàâäéèêëîïôöùûüœæɑɛɔøə̃")

def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s.lower())
        if unicodedata.category(c) != "Mn"
    )

def phonetize(text: str) -> dict:
    raw = (text or "").strip()
    key = re.sub(r"[^a-zàâäéèêëîïôöùûüœæ -]", " ", raw.lower())
    key_ascii = strip_accents(key).strip()
    last_word = key_ascii.split()[-1] if key_ascii.split() else key_ascii

    if last_word in EXCEPTIONS:
        phon, syll, rime, riche, atk, mute_e = EXCEPTIONS[last_word]
        return {
            "phon": phon,
            "syllabes": syll,
            "cle_rime": rime,
            "cle_riche": riche,
            "attaque": atk,
            "mute_e": mute_e,
        }

    s = re.sub(r"[^a-z]", "", last_word)
    mute_e = s.endswith("e") and len(s) > 2

    rules = [
        ("eau", "o"), ("au", "o"), ("ou", "u"), ("oi", "wa"),
        ("ch", "ʃ"), ("ph", "f"), ("gn", "ɲ"), ("qu", "k"),
        ("ain", "ɛ̃"), ("ein", "ɛ̃"), ("in", "ɛ̃"), ("on", "ɔ̃"),
        ("an", "ɑ̃"), ("en", "ɑ̃"), ("tion", "sjɔ̃"), ("ss", "s"),
        ("c", "k"), ("g", "ɡ"), ("j", "ʒ"), ("r", "ʁ"), ("z", "z"),
    ]
    p = s
    for src, dst in rules:
        p = p.replace(src, dst)
    p = re.sub(r"[ptsxdz]$", "", p) if len(p) > 2 else p

    vowel_groups = re.findall(r"[aeiouyɑɛɔøə̃]+", p)
    syll = max(1, len(vowel_groups))
    cle_rime = vowel_groups[-1] if vowel_groups else (p[-2:] if p else "")
    m_riche = re.search(r"([bcdfghjklmnpqrstvwxzʃʒɲʁ]?[aeiouyɑɛɔøə̃]+[^aeiouyɑɛɔøə̃]*)$", p)
    cle_riche = m_riche.group(1) if m_riche else cle_rime
    attaque = p[0] if p else ""

    return {
        "phon": p or s,
        "syllabes": syll,
        "cle_rime": cle_rime,
        "cle_riche": cle_riche,
        "attaque": attaque,
        "mute_e": mute_e,
    }

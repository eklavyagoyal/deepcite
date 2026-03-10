import hashlib
import re
import unicodedata


def normalize_whitespace(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def stable_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def snippetify(text: str, limit: int = 240) -> str:
    clean = normalize_whitespace(text)
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3].rstrip() + "..."


def tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = (
        normalized.replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )
    stopwords = {
        "a",
        "an",
        "and",
        "are",
        "das",
        "dem",
        "did",
        "does",
        "die",
        "der",
        "des",
        "dies",
        "diese",
        "dieses",
        "ein",
        "eine",
        "einem",
        "einer",
        "eines",
        "es",
        "fuer",
        "from",
        "geht",
        "how",
        "in",
        "is",
        "ist",
        "mit",
        "of",
        "on",
        "or",
        "thema",
        "the",
        "to",
        "ueber",
        "und",
        "was",
        "wird",
        "worum",
        "what",
        "which",
        "wie",
    }
    return [
        token
        for token in re.findall(r"[0-9]+|[^\W\d_]+", normalized, flags=re.UNICODE)
        if token not in stopwords and len(token) > 1
    ]


def formula_density(text: str) -> float:
    if not text:
        return 0.0
    formula_chars = re.findall(r"[=±⇔∑∫√∆/\^(){}\[\]0-9]", text)
    return len(formula_chars) / max(len(text), 1)


def is_summary_query(question: str) -> bool:
    normalized = unicodedata.normalize("NFKC", question).casefold()
    summary_markers = [
        "what is it about",
        "what is this document about",
        "summarize",
        "summary",
        "overview",
        "worum geht",
        "worum handelt",
        "zusammenf",
        "ueberblick",
        "überblick",
        "worum es geht",
    ]
    return any(marker in normalized for marker in summary_markers)


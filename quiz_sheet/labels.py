"""The letters used to label choices on a printed sheet."""

LATIN = "ABCDEFGH"
ARABIC = "أبجدهوزح"

STYLES = {"latin": LATIN, "arabic": ARABIC}


def choice_label(index: int, style: str = "latin") -> str:
    """Return the label for the choice at ``index`` (0-based)."""
    try:
        alphabet = STYLES[style]
    except KeyError:
        raise ValueError(f"unknown label style {style!r}; use one of {', '.join(sorted(STYLES))}") from None
    if not 0 <= index < len(alphabet):
        raise ValueError(f"choice {index} has no label in style {style!r}")
    return alphabet[index]

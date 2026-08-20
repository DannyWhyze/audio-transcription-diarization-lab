"""
Case-insensitive text search helpers for the GUI search bars.
"""


def find_matches(text: str, query: str) -> list[tuple[int, int]]:
    """Returns (start, end) character offsets of all case-insensitive query occurrences.

    An empty query returns no matches. Search resumes one character after each
    hit, so adjacent and overlapping occurrences are all reported (e.g. "aa"
    inside "aaa" yields offsets (0, 2) and (1, 3)).
    """
    if not query:
        return []
    low_text = text.lower()
    low_query = query.lower()
    matches = []
    start = 0
    while True:
        pos = low_text.find(low_query, start)
        if pos == -1:
            break
        matches.append((pos, pos + len(query)))
        start = pos + 1
    return matches


def next_match_index(current: int, total: int, direction: int) -> int:
    """Returns the next match index stepping by direction with wraparound.

    ``current`` is the active match index (``-1`` when none is active yet).
    With no matches at all the result is ``-1``. From no active match, forward
    starts at 0 and backward at the last match (``total - 1``).
    """
    if total <= 0:
        return -1
    if current < 0:
        return 0 if direction >= 0 else total - 1
    return (current + direction) % total

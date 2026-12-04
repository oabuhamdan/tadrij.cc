"""The "comes after" chain at one depth: the stored chain with hidden topics bypassed.

Pure and derived, never stored per depth (spec depth-maps, rule 3): a hidden topic's
predecessors connect to its successors, so what stays visible keeps one connected route.
"""

from collections.abc import Collection, Mapping, Sequence


def bypass_hidden(
    order: Sequence[str], comes_after: Mapping[str, Sequence[str]], hidden: Collection[str]
) -> dict[str, tuple[str, ...]]:
    """For each visible slug in `order`, the visible slugs it comes after (route order, no
    repeats) once every hidden slug is replaced by what it comes after."""
    rank = {slug: index for index, slug in enumerate(order)}
    hidden_set = set(hidden)
    memo: dict[str, tuple[str, ...]] = {}

    def visible_parents(slug: str) -> tuple[str, ...]:
        """The nearest visible ancestors of `slug` through hidden nodes only."""
        if slug in memo:
            return memo[slug]
        found: dict[str, None] = {}
        for parent in comes_after.get(slug, ()):
            if parent in hidden_set:
                found.update(dict.fromkeys(visible_parents(parent)))
            else:
                found[parent] = None
        memo[slug] = tuple(sorted(found, key=lambda s: rank.get(s, len(rank))))
        return memo[slug]

    return {slug: visible_parents(slug) for slug in order if slug not in hidden_set}

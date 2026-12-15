"""Per-match counters shown on the victory screen."""


def new_match_stats():
    return {'turns': 1, 'played': [0, 0], 'destroyed': [0, 0]}


def record(state, key, player_num=None):
    """Count one event in the state's match stats, if it is tracking any.

    Tests and non-play states have no match_stats, so this does nothing there.
    """
    stats = getattr(state, 'match_stats', None)
    if stats is None:
        return
    if player_num is None:
        stats[key] += 1
    elif 0 <= int(player_num) < len(stats[key]):
        stats[key][int(player_num)] += 1

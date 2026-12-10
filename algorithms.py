from collections import deque

from data import Showing


def place_show(screens: list[list[Showing]], show: Showing) -> bool:
    # Tries to put a showing on one of the screens.
    # A screen works if the showing doesn't overlap anything already on it.
    # If several screens work, pick the one with the smallest gap before the
    # showing (keeps the other screens' time open for other showings).
    # Returns True if it was placed, False if every screen was in conflict.
    best_screen = None
    best_gap = None

    for i in range(len(screens)):
        conflict = False
        latest_end = 0
        for other in screens[i]:
            if show.start < other.end and other.start < show.end:
                conflict = True
            elif other.end <= show.start and other.end > latest_end:
                latest_end = other.end

        if not conflict:
            gap = show.start - latest_end
            if best_gap is None or gap < best_gap:
                best_gap = gap
                best_screen = i

    if best_screen is None:
        return False

    screens[best_screen].append(show)
    return True


def total_revenue(screens: list[list[Showing]]) -> int:
    total = 0
    for screen in screens:
        for show in screen:
            total += show.revenue
    return total


def highest_revenue_first(
    shows: list[Showing], num_screens: int
) -> tuple[list[list[Showing]], int]:
    # Greedy: take the highest-revenue showing first, skip any that conflict.
    screens = [[] for i in range(num_screens)]
    ordered = sorted(shows, key=lambda s: s.revenue, reverse=True)

    for show in ordered:
        place_show(screens, show)

    return screens, total_revenue(screens)


def revenue_per_minute(
    shows: list[Showing], num_screens: int
) -> tuple[list[list[Showing]], int]:
    # Greedy: same idea, but ranked by revenue divided by length of showing.
    screens = [[] for i in range(num_screens)]
    ordered = sorted(shows, key=lambda s: s.revenue / (s.end - s.start), reverse=True)

    for show in ordered:
        place_show(screens, show)

    return screens, total_revenue(screens)


def earliest_finish_time(
    shows: list[Showing], num_screens: int
) -> tuple[list[list[Showing]], int]:
    # Greedy: always consider the showing that finishes earliest next.
    screens = [[] for i in range(num_screens)]
    ordered = sorted(shows, key=lambda s: s.end)

    for show in ordered:
        place_show(screens, show)

    return screens, total_revenue(screens)


def dynamic_revenue(
    shows: list[Showing], num_screens: int, open_time: int, close_time: int
) -> tuple[list[list[Showing]], int]:
    # Dynamic programming, one screen at a time.
    #
    # best[t]   = best possible revenue from opening time up to minute t
    # chosen[t] = the showing that ends at minute t in that best solution
    #             (None if the best solution at t is the same as at t-1)
    #
    # After solving one screen, its showings are removed from the pool and
    # the next screen is solved with what is left. The screens' schedules
    # together make up the full theater schedule.
    remaining = list(shows)
    screens = []

    for screen_number in range(num_screens):
        best = [0] * (close_time + 1)
        chosen = [None] * (close_time + 1)

        for t in range(open_time + 1, close_time + 1):
            best[t] = best[t - 1]  # option 1: nothing ends at t, keep previous best

            for show in remaining:
                if show.end == t and show.start >= open_time:
                    # option 2: use this showing, plus the best before it starts
                    value = best[show.start] + show.revenue
                    if value > best[t]:
                        best[t] = value
                        chosen[t] = show

        # walk backwards through the table to find which showings were used
        schedule = []
        t = close_time
        while t > open_time:
            if chosen[t] is not None:
                schedule.append(chosen[t])
                t = chosen[t].start
            else:
                t = t - 1
        schedule.reverse()

        screens.append(schedule)

        # Remove the chosen showings by identity (id), not by matching fields. With lots of
        # showings, two different showings can have identical fields (same movie, times,
        # attendance, revenue), and matching by fields would remove both.
        chosen_ids = {id(s) for s in schedule}
        remaining = [s for s in remaining if id(s) not in chosen_ids]

    return screens, total_revenue(screens)


def dynamic_revenue_compressed(
    shows: list[Showing], num_screens: int, open_time: int, close_time: int
) -> tuple[list[list[Showing]], int]:
    # Same DP as dynamic_revenue, with the time axis compressed to the minutes
    # where a showing starts or ends. The DP values cannot change between those
    # minutes, so this returns the same schedules using O(number of showings)
    # table space instead of O(close_time).
    #
    # Showings outside [open_time, close_time] can never be selected, so they
    # are dropped before the time points are collected.
    screens = []
    remaining = [s for s in shows if s.start >= open_time and s.end <= close_time]

    times = sorted(
        {open_time, close_time}
        | {s.start for s in remaining}
        | {s.end for s in remaining}
    )
    time_index = {time: i for i, time in enumerate(times)}

    for _ in range(num_screens):
        # Bucket by end time so each remaining showing is looked at once,
        # instead of scanning every showing for every minute.
        by_end: dict[int, list[Showing]] = {}
        for show in remaining:
            by_end.setdefault(show.end, []).append(show)

        best = [0] * len(times)
        chosen = [None] * len(times)

        for i in range(1, len(times)):
            best[i] = best[i - 1]
            for show in by_end.get(times[i], ()):
                value = best[time_index[show.start]] + show.revenue
                if value > best[i]:
                    best[i] = value
                    chosen[i] = show

        schedule = []
        i = len(times) - 1
        while i > 0:
            if chosen[i] is not None:
                schedule.append(chosen[i])
                i = time_index[chosen[i].start]
            else:
                i -= 1
        schedule.reverse()

        screens.append(schedule)

        chosen_ids = {id(s) for s in schedule}
        remaining = [s for s in remaining if id(s) not in chosen_ids]

    return screens, total_revenue(screens)


def _add_edge(
    graph: list[list[list[int]]], source: int, target: int, capacity: int, cost: int
) -> None:
    # Edge layout: [target, reverse edge index, remaining capacity, cost].
    graph[source].append([target, len(graph[target]), capacity, cost])
    graph[target].append([source, len(graph[source]) - 1, 0, -cost])


def _min_cost_flow(
    graph: list[list[list[int]]], source: int, sink: int, amount: int
) -> None:
    graph_size = len(graph)

    while amount > 0:
        distance: list[int | None] = [None] * graph_size
        previous_node = [-1] * graph_size
        previous_edge = [-1] * graph_size
        in_queue = [False] * graph_size
        distance[source] = 0
        queue = deque([source])
        in_queue[source] = True

        # Bellman-Ford/SPFA: costs are negative, so Dijkstra cannot be used.
        while queue:
            node = queue.popleft()
            in_queue[node] = False

            for edge_index, edge in enumerate(graph[node]):
                target, _, capacity, cost = edge
                if capacity == 0:
                    continue
                new_distance = distance[node] + cost
                if distance[target] is None or new_distance < distance[target]:
                    distance[target] = new_distance
                    previous_node[target] = node
                    previous_edge[target] = edge_index
                    if not in_queue[target]:
                        queue.append(target)
                        in_queue[target] = True

        if distance[sink] is None:
            return  # no more paths, should not happen while screens are available

        added = amount
        node = sink
        while node != source:
            edge = graph[previous_node[node]][previous_edge[node]]
            added = min(added, edge[2])
            node = previous_node[node]

        node = sink
        while node != source:
            edge = graph[previous_node[node]][previous_edge[node]]
            edge[2] -= added
            graph[node][edge[1]][2] += added
            node = previous_node[node]

        amount -= added


def min_cost_flow(
    shows: list[Showing], num_screens: int
) -> tuple[list[list[Showing]], int]:
    # Min-cost flow solution:
    # Each node is a time point, a showing is an edge that can carry one unit of flow (aka being shown on one screen),
    # and one unit of flow from opening to closing is one screen's schedule.
    # Sending one unit per screen therefore finds the highest-revenue set of showings that fits on the screens.
    screens: list[list[Showing]] = [[] for _ in range(num_screens)]
    if num_screens <= 0 or not shows:
        return screens, 0

    # Make a list of all unique time points to be used as nodes in the graph
    times = sorted({show.start for show in shows} | {show.end for show in shows})
    time_index = {time: i for i, time in enumerate(times)}
    graph: list[list[list[int]]] = [[] for _ in times]

    # A screen can sit idle between any two consecutive showings,
    # add a zero-cost edge for these cases
    for i in range(len(times) - 1):
        _add_edge(graph, i, i + 1, num_screens, 0)

    # Add edges for each showing, with capacity 1 and cost -revenue
    show_edges: list[tuple[int, int]] = []
    for show in shows:
        source = time_index[show.start]
        target = time_index[show.end]
        show_edges.append((source, len(graph[source])))
        _add_edge(graph, source, target, 1, -show.revenue)

    # Solve the min-cost flow problem
    _min_cost_flow(graph, 0, len(times) - 1, num_screens)

    # A showing edge has capacity 1, so zero remaining capacity means it was
    # selected by the optimal solution.
    selected = [
        show
        for show, (source, edge_index) in zip(shows, show_edges)
        if graph[source][edge_index][2] == 0
    ]

    # The flow guarantees at most num_screens showings overlap at any time, so
    # a screen is always free and place_show can place every selected showing.
    selected.sort(key=lambda s: s.start)
    for show in selected:
        place_show(screens, show)

    return screens, total_revenue(screens)

def brute_force(
    shows: list[Showing], num_screens: int
) -> tuple[list[list[Showing]], int]:
    # Exhaustive search: try every subset of showings and keep the one with the
    # highest revenue that fits on the screens. Exponential (2^n), so it is only
    # usable on small inputs. It exists to check that the other algorithms
    # (especially min-cost flow) really find the best answer.
    #
    # A set of showings fits on num_screens screens exactly when no more than
    # num_screens of them are running at the same moment (interval graph
    # coloring), so each subset is checked by counting overlaps.
    #
    # The search goes through showings in order of start time and decides
    # "use it" or "skip it" for each. The only shortcut: once a partial choice
    # already needs more than num_screens screens, every larger subset built
    # from it also does, so those are skipped. There is no revenue-based
    # pruning, so every subset that fits is still looked at.
    ordered = sorted(shows, key=lambda s: s.start)
    count = len(ordered)

    best_revenue = 0
    best_choice: list[Showing] = []
    chosen: list[Showing] = []

    def search(index: int, running_ends: list[int], revenue: int) -> None:
        nonlocal best_revenue, best_choice
        if index == count:
            if revenue > best_revenue:
                best_revenue = revenue
                best_choice = list(chosen)
            return

        show = ordered[index]
        # showings that ended at or before this start no longer take up a screen
        still_running = [end for end in running_ends if end > show.start]

        # option 1: skip this showing
        search(index + 1, still_running, revenue)

        # option 2: use this showing, if a screen is free
        if len(still_running) < num_screens:
            chosen.append(show)
            search(index + 1, still_running + [show.end], revenue + show.revenue)
            chosen.pop()

    search(0, [], 0)

    screens: list[list[Showing]] = [[] for _ in range(num_screens)]
    for show in best_choice:
        placed = place_show(screens, show)
        assert placed, "brute force picked a set that does not fit on the screens"

    return screens, total_revenue(screens)

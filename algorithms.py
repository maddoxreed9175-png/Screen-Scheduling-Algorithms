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
        remaining = [s for s in remaining if s not in schedule]

    return screens, total_revenue(screens)

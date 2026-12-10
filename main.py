import json
import math
import time
from typing import Literal, TypedDict, cast

from algorithms import (
    dynamic_revenue,
    dynamic_revenue_compressed,
    earliest_finish_time,
    highest_revenue_first,
    min_cost_flow,
    revenue_per_minute,
)
from data import Movie, ScreeningData, Showing
from util import to_minutes

SetName = Literal["sparse", "medium", "dense", "natural"]
SET_NAMES: list[SetName] = ["sparse", "medium", "dense", "natural"]

# How many times more showings per movie than the standard data.
# 1 = the standard files, 10 and 100 = the *_10x.json and *_100x.json files
# (made by generate_schedules.py)
SCALES = [1, 10, 100]


def data_file_name(set_name: SetName, scale: int) -> str:
    # the standard amount keeps the original file names
    if scale == 1:
        return f"screenings_{set_name}.json"
    return f"screenings_{set_name}_{scale}x.json"


AlgorithmName = Literal[
    "Highest revenue first",
    "Revenue per minute",
    "Earliest finish time",
    "Dynamic revenue",
    "Dynamic revenue (compressed)",
    "Min-cost flow",
]
ALGORITHM_NAMES: list[AlgorithmName] = [
    "Highest revenue first",
    "Revenue per minute",
    "Earliest finish time",
    "Dynamic revenue",
    "Dynamic revenue (compressed)",
    "Min-cost flow",
]


class AlgorithmStats(TypedDict):
    average_percent: float
    worst_percent: float
    best_percent: float
    std_dev: float
    shortfall_percent: float | None
    average_ms: float


class RunResults(TypedDict):
    set_names: list[SetName]
    algorithm_names: list[AlgorithmName]
    screen_counts: dict[SetName, list[int]]
    results: dict[SetName, dict[int, list[list[int]]]]
    tallies: dict[SetName, dict[int, list[int]]]
    ties: dict[SetName, dict[int, int]]
    tie_groups: dict[SetName, dict[int, dict[str, int]]]
    times: dict[SetName, dict[int, list[float]]]
    stats: dict[SetName, dict[int, list[AlgorithmStats]]]


def run_algorithms(scale: int = 1) -> RunResults:
    # all_results[set_name][num_screens] = one list of revenues per example
    # (same order as ALGORITHM_NAMES)
    all_results: dict[SetName, dict[int, list[list[int]]]] = {}

    # all_tallies[set_name][num_screens] = how many examples each algorithm had the highest revenue in
    all_tallies: dict[SetName, dict[int, list[int]]] = {}

    # all_ties[set_name][num_screens] = how many examples had 2 or more algorithms tied for highest
    all_ties: dict[SetName, dict[int, int]] = {}

    # all_tie_groups[set_name][num_screens] = which algorithms tied, and how many examples each group tied in
    # example: {"Highest revenue first + Dynamic revenue": 12, ...}
    all_tie_groups: dict[SetName, dict[int, dict[str, int]]] = {}

    # all_times[set_name][num_screens] = total seconds each algorithm spent running (all examples added up)
    all_times: dict[SetName, dict[int, list[float]]] = {}

    # all_screen_counts[set_name] = the screen counts tested for that set
    all_screen_counts: dict[SetName, list[int]] = {}

    for set_name in SET_NAMES:
        # ---- load the data ----
        file = open(data_file_name(set_name, scale))
        data: ScreeningData = cast(ScreeningData, json.load(file))
        file.close()

        theater = data["theater"]
        open_time = to_minutes(theater["open_time"])
        close_time = to_minutes(theater["close_time"])
        all_screen_counts[set_name] = theater["screen_counts"]

        all_results[set_name] = {}
        all_tallies[set_name] = {}
        all_ties[set_name] = {}
        all_tie_groups[set_name] = {}
        all_times[set_name] = {}
        for num_screens in theater["screen_counts"]:
            all_results[set_name][num_screens] = []
            all_tallies[set_name][num_screens] = [0] * len(ALGORITHM_NAMES)
            all_ties[set_name][num_screens] = 0
            all_tie_groups[set_name][num_screens] = {}
            all_times[set_name][num_screens] = [0.0] * len(ALGORITHM_NAMES)

        # ---- go through each example in the file ----
        for schedule in data["schedules"]:
            # build the movie objects for this example
            movies: list[Movie] = []
            for movie in schedule["movies"]:
                movies.append(Movie.from_dict(movie))

            # gather every showing into one list
            all_shows: list[Showing] = []
            for movie in movies:
                for show in movie.showings:
                    all_shows.append(show)

            # run every algorithm for each screen count, timing each one
            for num_screens in theater["screen_counts"]:
                start_time = time.perf_counter()
                revenue_1 = highest_revenue_first(all_shows, num_screens)[1]
                all_times[set_name][num_screens][0] += time.perf_counter() - start_time

                start_time = time.perf_counter()
                revenue_2 = revenue_per_minute(all_shows, num_screens)[1]
                all_times[set_name][num_screens][1] += time.perf_counter() - start_time

                start_time = time.perf_counter()
                revenue_3 = earliest_finish_time(all_shows, num_screens)[1]
                all_times[set_name][num_screens][2] += time.perf_counter() - start_time

                start_time = time.perf_counter()
                revenue_4 = dynamic_revenue(
                    all_shows, num_screens, open_time, close_time
                )[1]
                all_times[set_name][num_screens][3] += time.perf_counter() - start_time

                start_time = time.perf_counter()
                revenue_5 = dynamic_revenue_compressed(
                    all_shows, num_screens, open_time, close_time
                )[1]
                all_times[set_name][num_screens][4] += time.perf_counter() - start_time

                start_time = time.perf_counter()
                revenue_6 = min_cost_flow(all_shows, num_screens)[1]
                all_times[set_name][num_screens][5] += time.perf_counter() - start_time

                revenues = [
                    revenue_1,
                    revenue_2,
                    revenue_3,
                    revenue_4,
                    revenue_5,
                    revenue_6,
                ]
                all_results[set_name][num_screens].append(revenues)

                # every algorithm that reaches the highest revenue gets a point (ties count for all)
                best = max(revenues)
                winner_names: list[AlgorithmName] = []
                for i in range(len(ALGORITHM_NAMES)):
                    if revenues[i] == best:
                        all_tallies[set_name][num_screens][i] += 1
                        winner_names.append(ALGORITHM_NAMES[i])

                # if more than one algorithm reached the highest revenue, record who tied
                if len(winner_names) > 1:
                    all_ties[set_name][num_screens] += 1
                    group = " + ".join(winner_names)
                    if group in all_tie_groups[set_name][num_screens]:
                        all_tie_groups[set_name][num_screens][group] += 1
                    else:
                        all_tie_groups[set_name][num_screens][group] = 1

    # ---- summarize each algorithm's revenue percentages and running time ----
    all_stats: dict[SetName, dict[int, list[AlgorithmStats]]] = {}
    for set_name in SET_NAMES:
        all_stats[set_name] = {}
        for num_screens in all_screen_counts[set_name]:
            results = all_results[set_name][num_screens]
            total = len(results)
            stats: list[AlgorithmStats] = []
            for i in range(len(ALGORITHM_NAMES)):
                percents: list[float] = []
                shortfalls: list[float] = []
                for revenues in results:
                    top = max(revenues)
                    percent = revenues[i] / top * 100
                    percents.append(percent)
                    if revenues[i] < top:
                        shortfalls.append(100 - percent)

                average = sum(percents) / total

                # standard deviation of the percents (over all examples in this set)
                squared_differences = 0.0
                for percent in percents:
                    squared_differences += (percent - average) ** 2

                stats.append(
                    {
                        "average_percent": average,
                        "worst_percent": min(percents),
                        "best_percent": max(percents),
                        "std_dev": math.sqrt(squared_differences / total),
                        "shortfall_percent": (
                            sum(shortfalls) / len(shortfalls) if shortfalls else None
                        ),
                        # average running time per example, in milliseconds
                        "average_ms": all_times[set_name][num_screens][i]
                        / total
                        * 1000,
                    }
                )
            all_stats[set_name][num_screens] = stats

    return {
        "set_names": SET_NAMES,
        "algorithm_names": ALGORITHM_NAMES,
        "screen_counts": all_screen_counts,
        "results": all_results,
        "tallies": all_tallies,
        "ties": all_ties,
        "tie_groups": all_tie_groups,
        "times": all_times,
        "stats": all_stats,
    }


def print_results(run: RunResults) -> None:
    all_results = run["results"]
    all_tallies = run["tallies"]
    all_ties = run["ties"]
    all_tie_groups = run["tie_groups"]
    all_stats = run["stats"]
    algorithm_names = run["algorithm_names"]

    for set_name in run["set_names"]:
        print()
        print(f"===== {set_name} =====")

        for num_screens in all_tallies[set_name]:
            results = all_results[set_name][num_screens]
            total = len(results)

            # wins and ties
            print(
                f"{num_screens} screens ({total} examples, {all_ties[set_name][num_screens]} had a tie for highest):"
            )
            for i in range(len(ALGORITHM_NAMES)):
                print(
                    f"  {algorithm_names[i]:<24}{all_tallies[set_name][num_screens][i]:>3}"
                )

            if all_ties[set_name][num_screens] > 0:
                print("  Who tied:")
                groups = all_tie_groups[set_name][num_screens]
                for group in sorted(groups, key=lambda g: groups[g], reverse=True):
                    print(f"    {groups[group]:>3}  {group}")

            # percent-of-best statistics
            # percent of best = this algorithm's revenue / the best revenue in that example * 100
            # shortfall = how far below 100 it was, only counting examples it did not win
            print()
            print(
                f"  {'Algorithm':<24}{'Avg %':>8}{'Worst %':>9}{'Best %':>8}{'Std dev':>9}{'Shortfall':>11}{'Avg ms':>9}"
            )

            for i in range(len(ALGORITHM_NAMES)):
                stat = all_stats[set_name][num_screens][i]
                shortfall = stat["shortfall_percent"]
                shortfall_text = "n/a" if shortfall is None else f"{shortfall:.2f}"

                print(
                    f"  {algorithm_names[i]:<24}{stat['average_percent']:>8.2f}{stat['worst_percent']:>9.2f}{stat['best_percent']:>8.2f}{stat['std_dev']:>9.2f}{shortfall_text:>11}{stat['average_ms']:>9.2f}"
                )

            print()


if __name__ == "__main__":
    for scale in SCALES:
        print()
        print("#" * 60)
        if scale == 1:
            print("# STANDARD AMOUNT OF SHOWINGS PER MOVIE")
        else:
            print(f"# {scale}x THE SHOWINGS PER MOVIE")
        print("#" * 60)
        print_results(run_algorithms(scale))

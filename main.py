import json
from algorithms import Movie, to_minutes, to_time
from algorithms import highest_revenue_first, revenue_per_minute, earliest_finish_time, dynamic_revenue

DATA_FILE = "screenings.json"
RESULTS_FILE = "results.txt"   # created if it doesn't exist, overwritten if it does

# ---- load the data ----
file = open(DATA_FILE)
data = json.load(file)
file.close()

theater = data["theater"]
open_time = to_minutes(theater["open_time"])
close_time = to_minutes(theater["close_time"])

# ---- build the movie objects ----
movies = []
for m in data["movies"]:
    movies.append(Movie(m["title"], m["runtime_minutes"], m["showings"]))

# ---- gather every showing from every movie into one list ----
all_shows = []
for movie in movies:
    for show in movie.showings:
        all_shows.append(show)

print(f"{len(movies)} movies, {len(all_shows)} total showings")
print(f"Seats per screen: {theater['seats_per_screen']}")

# "w" mode creates the file if it's missing and overwrites it if it exists
results_file = open(RESULTS_FILE, "w")
results_file.write(f"{len(movies)} movies, {len(all_shows)} total showings\n")
results_file.write(f"Seats per screen: {theater['seats_per_screen']}\n")

# ---- run every algorithm for each screen count ----
for num_screens in theater["screen_counts"]:
    results = []

    screens, revenue = highest_revenue_first(all_shows, num_screens)
    results.append(("Highest revenue first", revenue, screens))

    screens, revenue = revenue_per_minute(all_shows, num_screens)
    results.append(("Revenue per minute", revenue, screens))

    screens, revenue = earliest_finish_time(all_shows, num_screens)
    results.append(("Earliest finish time", revenue, screens))

    screens, revenue = dynamic_revenue(all_shows, num_screens, open_time, close_time)
    results.append(("Dynamic revenue", revenue, screens))

    # summary on the screen
    print()
    print(f"===== {num_screens} screens =====")
    for name, revenue, screens in results:
        count = 0
        for screen in screens:
            count += len(screen)
        print(f"{name:<24} ${revenue:>7,}   ({count} showings)")

    best_name = ""
    best_revenue = -1
    for name, revenue, screens in results:
        if revenue > best_revenue:
            best_revenue = revenue
            best_name = name
    print(f"Best: {best_name}")

    # full schedules go in the results file
    results_file.write("\n")
    results_file.write("=" * 60 + "\n")
    results_file.write(f"THEATER WITH {num_screens} SCREENS\n")
    results_file.write("=" * 60 + "\n")

    for name, revenue, screens in results:
        results_file.write("\n")
        results_file.write(f"--- {name} (total revenue: ${revenue:,}) ---\n")

        for i in range(len(screens)):
            screen_revenue = 0
            for show in screens[i]:
                screen_revenue += show["revenue"]

            results_file.write(f"Screen {i + 1} (${screen_revenue:,}):\n")

            # sort by start time so the schedule reads in order
            ordered = sorted(screens[i], key=lambda s: s["start"])
            for show in ordered:
                results_file.write(f"  {to_time(show['start'])}-{to_time(show['end'])}  {show['title']}  ${show['revenue']:,}\n")

results_file.close()
print()
print(f"Schedules written to {RESULTS_FILE}")
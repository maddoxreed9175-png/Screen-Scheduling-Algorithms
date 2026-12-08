import json
import random

# ---------------- settings ----------------
RANDOM_SEED = 2026           # same seed = same files every time you run this
SCHEDULES_PER_SET = 50
SEATS_PER_SCREEN = 200
SCREEN_COUNTS = [4, 6, 8]
OPEN_TIME = 600              # 10:00, in minutes since midnight
CLOSE_TIME = 1440            # 24:00
MIN_SAME_MOVIE_GAP = 30      # two showings of the same movie start at least this far apart (standard amount only)

# How many times more showings each movie gets, compared with the standard data.
# 1   = the standard data (screenings_sparse.json, etc.)
# 10  = 10x the showings per movie (screenings_sparse_10x.json, etc.)
# 100 = 100x the showings per movie (screenings_sparse_100x.json, etc.)
#
# Everything else stays the same: the 10 movies and runtimes, the popularity, the times of day
# showings start, the attendance and ticket price rules, the 50 schedules per file, and the screen counts.
# Two rules have to change when there are more showings, because they could not hold:
#   - The same-movie minimum gap only applies to the standard amount. A day is only 14 hours long,
#     so one movie cannot start 60 or 600 times with 30 minutes between each. At 10x and 100x, several
#     screens can start the same movie at the same time (like a popular movie in several auditoriums).
#   - The overlap limit (max_at_once) is multiplied by the scale, so sparse stays sparse, dense stays
#     dense, and so on, relative to the number of showings.
SCALES = [1, 10, 100]

# title, runtime in minutes, base popularity (0 to 1)
MOVIES = [
    ("Oppenheimer", 180, 0.85),
    ("Barbie", 114, 0.85),
    ("Dune: Part Two", 166, 0.80),
    ("Inside Out 2", 96, 0.80),
    ("Deadpool & Wolverine", 128, 0.90),
    ("Top Gun: Maverick", 130, 0.75),
    ("The Dark Knight", 152, 0.75),
    ("Spider-Man: Across the Spider-Verse", 140, 0.75),
    ("Wicked", 160, 0.95),
    ("Gladiator II", 148, 0.70),
]

# sparse / medium / dense differ in how many showings each movie gets
# and in the most showings allowed to be running at the same moment
# (these numbers are for the standard amount, they get multiplied by the scale)
SETS = {
    "sparse": {"min": 1, "max": 2, "max_at_once": 5},
    "medium": {"min": 3, "max": 4, "max_at_once": 9},
    "dense":  {"min": 6, "max": 8, "max_at_once": 20},
}

# when showings tend to start: (earliest start, latest start, chance)
# more showings land in the evening than in the morning, like a real theater
TIME_BUCKETS = [(600, 715, 15), (720, 1015, 35), (1020, 1255, 40), (1260, 1440, 10)]
BUCKET_WEIGHTS = [15, 35, 40, 10]

# "natural" set: modeled on how multiplexes really schedule a film.
# A movie plays on one or more auditoriums. Each auditorium starts near opening
# and runs showings back to back, leaving time for trailers and cleaning.
# At 10x and 100x, each movie plays in 10x or 100x as many auditoriums.
NATURAL_GAP_MIN = 20
NATURAL_GAP_MAX = 35

THEATER = {
    "seats_per_screen": SEATS_PER_SCREEN,
    "screen_counts": SCREEN_COUNTS,
    "open_time": "10:00",
    "close_time": "24:00",
}


def data_file_name(set_name, scale):
    # the standard amount keeps the original file names
    if scale == 1:
        return f"screenings_{set_name}.json"
    return f"screenings_{set_name}_{scale}x.json"


def to_hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def to_minutes(text):
    parts = text.split(":")
    return int(parts[0]) * 60 + int(parts[1])


def make_showing(start, runtime, popularity, day_factor):
    # ticket price and crowd size depend on the time of day
    if start < 720:
        time_factor = 0.55
        price = 10
    elif start < 1020:
        time_factor = 0.70
        price = 12
    elif start < 1260:
        time_factor = 1.00
        price = 15
    else:
        time_factor = 0.80
        price = 13

    attendance = int(SEATS_PER_SCREEN * popularity * time_factor * day_factor * random.uniform(0.85, 1.15))
    if attendance > SEATS_PER_SCREEN:
        attendance = SEATS_PER_SCREEN
    if attendance < 25:
        attendance = 25

    return {
        "start": to_hhmm(start),
        "end": to_hhmm(start + runtime),
        "expected_attendance": attendance,
        "expected_revenue": attendance * price,
    }


def write_file(filename, set_name, schedules):
    out = open(filename, "w")
    out.write("{\n")
    out.write(f'  "schedule_type": "{set_name}",\n')
    out.write('  "theater": ' + json.dumps(THEATER) + ",\n")
    out.write('  "schedules": [\n')

    for i in range(len(schedules)):
        schedule = schedules[i]
        out.write("    {\n")
        out.write(f'      "schedule_id": {schedule["schedule_id"]},\n')
        if "day_type" in schedule:
            out.write(f'      "day_type": "{schedule["day_type"]}",\n')
        out.write('      "movies": [\n')

        for j in range(len(schedule["movies"])):
            movie = schedule["movies"][j]
            out.write("        {\n")
            out.write(f'          "title": {json.dumps(movie["title"])},\n')
            out.write(f'          "runtime_minutes": {movie["runtime_minutes"]},\n')
            out.write('          "showings": [\n')
            for k in range(len(movie["showings"])):
                comma = "," if k < len(movie["showings"]) - 1 else ""
                out.write("            " + json.dumps(movie["showings"][k]) + comma + "\n")
            out.write("          ]\n")
            comma = "," if j < len(schedule["movies"]) - 1 else ""
            out.write("        }" + comma + "\n")

        out.write("      ]\n")
        comma = "," if i < len(schedules) - 1 else ""
        out.write("    }" + comma + "\n")

    out.write("  ]\n")
    out.write("}\n")
    out.close()


random.seed(RANDOM_SEED)

for scale in SCALES:
    # the same-movie gap rule only applies to the standard amount (see the note at the top)
    if scale == 1:
        min_gap = MIN_SAME_MOVIE_GAP
    else:
        min_gap = 0

    # ---------------- sparse, medium, dense ----------------
    for set_name in ["sparse", "medium", "dense"]:
        settings = SETS[set_name]
        max_at_once = settings["max_at_once"] * scale
        schedules = []

        for schedule_id in range(1, SCHEDULES_PER_SET + 1):
            busy = [0] * (CLOSE_TIME + 1)   # busy[t] = how many showings are running at minute t
            placed = {}                      # title -> list of showings

            # shuffle so the same movie doesn't always get first pick of the time slots
            shuffled = list(MOVIES)
            random.shuffle(shuffled)

            for title, runtime, base_popularity in shuffled:
                # each schedule gives every movie a slightly different level of buzz
                popularity = base_popularity + random.uniform(-0.15, 0.15)
                if popularity > 1.0:
                    popularity = 1.0
                if popularity < 0.4:
                    popularity = 0.4

                wanted = random.randint(settings["min"] * scale, settings["max"] * scale)
                starts = []

                for attempt in range(wanted * 100):
                    if len(starts) == wanted:
                        break

                    bucket = random.choices(TIME_BUCKETS, weights=BUCKET_WEIGHTS)[0]
                    low = bucket[0]
                    high = min(bucket[1], CLOSE_TIME - runtime)
                    if low > high:
                        continue
                    start = random.randint(low // 5, high // 5) * 5

                    ok = True
                    if min_gap > 0:
                        for other in starts:
                            if abs(start - other) < min_gap:
                                ok = False
                    if max(busy[start:start + runtime]) >= max_at_once:
                        ok = False

                    if ok:
                        starts.append(start)
                        for t in range(start, start + runtime):
                            busy[t] += 1

                starts.sort()
                showings = []
                for start in starts:
                    showings.append(make_showing(start, runtime, popularity, 1.0))
                placed[title] = showings

            movies_out = []
            for title, runtime, base_popularity in MOVIES:
                movies_out.append({"title": title, "runtime_minutes": runtime, "showings": placed[title]})
            schedules.append({"schedule_id": schedule_id, "movies": movies_out})

        write_file(data_file_name(set_name, scale), set_name, schedules)

    # ---------------- natural ----------------
    schedules = []

    for schedule_id in range(1, SCHEDULES_PER_SET + 1):
        # cycle through the week: 5 weekdays, then 2 weekend days
        day_number = (schedule_id - 1) % 7
        if day_number >= 5:
            day_type = "weekend"
            day_factor = 1.25
            first_low, first_high = 600, 660     # weekends start early
            last_start = 1350                    # last showing starts by 22:30
        else:
            day_type = "weekday"
            day_factor = 1.0
            first_low, first_high = 660, 750     # weekday matinees start later
            last_start = 1320                    # last showing starts by 22:00

        placed = {}

        for title, runtime, base_popularity in MOVIES:
            popularity = base_popularity + random.uniform(-0.15, 0.15)
            if popularity > 1.0:
                popularity = 1.0
            if popularity < 0.4:
                popularity = 0.4

            # bigger draws get more auditoriums
            auditoriums = 1
            if popularity >= 0.85:
                auditoriums = 2
            if day_type == "weekend" and popularity >= 0.95:
                auditoriums = 3
            auditoriums = auditoriums * scale

            starts = []
            for a in range(auditoriums):
                start = random.randint(first_low // 5, first_high // 5) * 5

                while True:
                    # stagger the auditoriums so the same movie doesn't start twice at once
                    # (standard amount only)
                    if min_gap > 0:
                        too_close = True
                        while too_close:
                            too_close = False
                            for other in starts:
                                if abs(start - other) < min_gap:
                                    too_close = True
                            if too_close:
                                start += 5

                    if start + runtime > CLOSE_TIME or start > last_start:
                        break

                    starts.append(start)

                    # next showing on this auditorium: runtime + trailers/cleaning, rounded up to 5 min
                    gap = random.randint(NATURAL_GAP_MIN, NATURAL_GAP_MAX)
                    start = ((start + runtime + gap + 4) // 5) * 5

            starts.sort()
            showings = []
            for start in starts:
                showings.append(make_showing(start, runtime, popularity, day_factor))
            placed[title] = showings

        movies_out = []
        for title, runtime, base_popularity in MOVIES:
            movies_out.append({"title": title, "runtime_minutes": runtime, "showings": placed[title]})
        schedules.append({"schedule_id": schedule_id, "day_type": day_type, "movies": movies_out})

    write_file(data_file_name("natural", scale), "natural", schedules)

# ---------------- check the files that were written ----------------
print(f"{'set':<9}{'scale':>6}{'schedules':>10}{'avg showings':>14}{'peak overlap (min/avg/max)':>30}{'problems':>10}")

for scale in SCALES:
    for set_name in ["sparse", "medium", "dense", "natural"]:
        file = open(data_file_name(set_name, scale))
        data = json.load(file)    # fails right here if the JSON is broken
        file.close()

        problems = 0
        total_showings = 0
        peaks = []

        for schedule in data["schedules"]:
            busy = [0] * (CLOSE_TIME + 1)
            seen = set()

            for movie in schedule["movies"]:
                if len(movie["showings"]) == 0:
                    problems += 1

                for s in movie["showings"]:
                    start = to_minutes(s["start"])
                    end = to_minutes(s["end"])

                    if end - start != movie["runtime_minutes"]:
                        problems += 1
                    if start < OPEN_TIME or end > CLOSE_TIME:
                        problems += 1
                    if s["expected_attendance"] < 1 or s["expected_attendance"] > SEATS_PER_SCREEN:
                        problems += 1
                    if s["expected_revenue"] <= 0:
                        problems += 1

                    # same movie starting at the same time is only a problem for the standard amount
                    if scale == 1:
                        if (movie["title"], start) in seen:
                            problems += 1
                        seen.add((movie["title"], start))

                    total_showings += 1
                    for t in range(start, end):
                        busy[t] += 1

            peaks.append(max(busy))

        count = len(data["schedules"])
        avg_showings = total_showings / count
        avg_peak = sum(peaks) / count
        print(f"{set_name:<9}{str(scale) + 'x':>6}{count:>10}{avg_showings:>14.1f}{min(peaks):>12}/{avg_peak:>5.1f}/{max(peaks):<5}{problems:>10}")
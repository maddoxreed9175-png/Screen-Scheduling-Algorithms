def to_minutes(time_text: str) -> int:
    # "13:30" -> 810 (minutes since midnight). "24:00" -> 1440.
    parts = time_text.split(":")
    return int(parts[0]) * 60 + int(parts[1])


def to_time(minutes: int) -> str:
    # 810 -> "13:30"
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"

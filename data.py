from dataclasses import dataclass
from typing import TypedDict

from util import to_minutes


class TheaterData(TypedDict):
    seats_per_screen: int
    screen_counts: list[int]
    open_time: str
    close_time: str


class ShowingData(TypedDict):
    start: str
    end: str
    expected_attendance: int
    expected_revenue: int


class MovieData(TypedDict):
    title: str
    runtime_minutes: int
    showings: list[ShowingData]


class ScheduleData(TypedDict):
    schedule_id: int
    day_type: str
    movies: list[MovieData]


class ScreeningData(TypedDict):
    schedule_type: str
    theater: TheaterData
    schedules: list[ScheduleData]


@dataclass
class Showing:
    title: str
    start: int
    end: int
    attendance: int
    revenue: int

    @classmethod
    def from_dict(cls, title: str, data: ShowingData) -> "Showing":
        return cls(
            title=title,
            start=to_minutes(data["start"]),
            end=to_minutes(data["end"]),
            attendance=data["expected_attendance"],
            revenue=data["expected_revenue"],
        )


@dataclass
class Movie:
    title: str
    runtime: int
    showings: list[Showing]

    @classmethod
    def from_dict(cls, data: MovieData) -> "Movie":
        return cls(
            title=data["title"],
            runtime=data["runtime_minutes"],
            showings=[
                Showing.from_dict(data["title"], showing)
                for showing in data["showings"]
            ],
        )

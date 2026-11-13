from datetime import date

import pytest

from bot.services import chat, dice, polls, weather

# ---------------------------------------------------------------- dice


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("d20", (1, 20, 0)),
        ("2d6", (2, 6, 0)),
        ("3d8+2", (3, 8, 2)),
        ("4d10 - 3", (4, 10, -3)),
        ("2д6", (2, 6, 0)),  # Cyrillic "д" also works
        ("20", (1, 20, 0)),  # like the old $dice 20
        (" D12 ", (1, 12, 0)),
    ],
)
def test_dice_parse(text, expected):
    spec = dice.parse(text)
    assert (spec.count, spec.sides, spec.modifier) == expected


@pytest.mark.parametrize("text", ["", "abc", "0", "d1", "0d6", "101d6", "d1001", "2d6+5000", "-5"])
def test_dice_parse_rejects(text):
    with pytest.raises(dice.DiceError):
        dice.parse(text)


def test_dice_roll_is_in_range_and_total_adds_modifier():
    spec = dice.parse("50d6+3")
    result = dice.roll(spec)
    assert len(result.rolls) == 50
    assert all(1 <= r <= 6 for r in result.rolls)
    assert result.total == sum(result.rolls) + 3


def test_dice_format_marks_critical_and_fail():
    crit = dice.roll(dice.parse("d20"), randbelow=lambda n: n - 1)
    fail = dice.roll(dice.parse("d20"), randbelow=lambda n: 0)
    assert "КРИТИЧЕН" in dice.format_result(crit)
    assert "провал" in dice.format_result(fail)
    many = dice.roll(dice.parse("2d6-1"), randbelow=lambda n: 2)
    assert dice.format_result(many) == "🎲 2d6-1: [3, 3] − 1 = **5**"


# ---------------------------------------------------------------- polls


def test_poll_options_are_trimmed_and_deduplicated():
    assert polls.parse_options(" пица | бургер||Пица |  суши  ") == ["пица", "бургер", "суши"]


def test_poll_kind():
    assert polls.poll_kind(["а", "б"]) == "native"
    assert polls.poll_kind([str(i) for i in range(10)]) == "native"
    assert polls.poll_kind([str(i) for i in range(11)]) == "reactions"  # Discord allows only 10
    assert polls.poll_kind(["а", "б" * 56]) == "reactions"  # answer longer than 55
    with pytest.raises(polls.PollError):
        polls.poll_kind(["само една"])
    with pytest.raises(polls.PollError):
        polls.poll_kind([str(i) for i in range(21)])


def test_reaction_letters_match_options():
    lines = polls.reaction_lines(["пица", "бургер", "суши"])
    assert lines == ["🇦 пица", "🇧 бургер", "🇨 суши"]


# ---------------------------------------------------------------- chat


def test_strip_mention():
    assert chat.strip_mention("<@123> здрасти", 123) == "здрасти"
    assert chat.strip_mention("ей <@!123>, как си", 123) == "ей , как си"
    assert chat.strip_mention("<@999> друг", 123) == "<@999> друг"


def test_clean_reply_removes_thinking():
    assert chat.clean_reply("<think>\nхмм...\n</think>\n\nЗдравей!") == "Здравей!"
    assert chat.clean_reply("Отговор <think>недовършено") == "Отговор"
    assert chat.clean_reply("  нормален текст ") == "нормален текст"


def test_split_message_respects_limit_and_keeps_text():
    text = ("дума " * 900).strip()  # ~4500 characters
    chunks = chat.split_message(text)
    assert len(chunks) == 3
    assert all(len(c) <= 2000 for c in chunks)
    assert " ".join(chunks) == text
    assert chat.split_message("кратко") == ["кратко"]
    assert chat.split_message("   ") == []


def test_build_messages_order():
    history = [{"role": "user", "content": "1"}, {"role": "assistant", "content": "2"}]
    msgs = chat.build_messages("система", history, "3")
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    assert msgs[-1]["content"] == "3"


# ---------------------------------------------------------------- weather

GEOCODING_SAMPLE = {
    "results": [
        {
            "name": "Пловдив",
            "latitude": 42.15,
            "longitude": 24.75,
            "country": "България",
            "admin1": "Пловдив",
        }
    ]
}

FORECAST_SAMPLE = {
    "current": {
        "time": "2026-11-14T15:00",
        "temperature_2m": 12.4,
        "apparent_temperature": 10.1,
        "relative_humidity_2m": 71,
        "precipitation": 0.4,
        "weather_code": 61,
        "wind_speed_10m": 14.8,
    },
    "daily": {
        "time": ["2026-11-14", "2026-11-15", "2026-11-16"],
        "weather_code": [61, 3, 0],
        "temperature_2m_max": [13.2, 11.0, 9.6],
        "temperature_2m_min": [6.1, 4.4, 1.9],
        "precipitation_probability_max": [80, 20, 0],
    },
}


def test_parse_place():
    place = weather.parse_place(GEOCODING_SAMPLE)
    assert place.name == "Пловдив"
    assert place.label == "Пловдив, България"  # region equal to the name is not repeated
    assert weather.parse_place({}) is None
    assert weather.parse_place({"results": []}) is None


def test_forecast_params_ask_for_current_weather():
    place = weather.parse_place(GEOCODING_SAMPLE)
    params = weather.forecast_params(place, 0)
    assert "temperature_2m" in params["current"]
    assert params["forecast_days"] == "1"
    assert params["timezone"] == "auto"
    assert weather.forecast_params(place, 5)["forecast_days"] == "5"


def test_parse_and_format_forecast():
    fc = weather.parse_forecast(FORECAST_SAMPLE)
    assert fc.current.temperature == 12.4
    assert len(fc.days) == 3
    assert fc.days[1].day == date(2026, 11, 15)

    current = weather.format_current(fc.current)
    assert "**12°C**" in current
    assert "слаб дъжд" in current
    assert "0.4 мм" in current

    assert weather.format_day(fc.days[0], today=fc.days[0].day).startswith("`днес")
    line = weather.format_day(fc.days[1], today=fc.days[0].day)
    assert "нед 15.11" in line  # 15 Nov 2026 is a Sunday
    assert "4…11°C" in line
    assert "💧20%" in line
    assert "💧" not in weather.format_day(fc.days[2])  # 0% is not shown


def test_parse_forecast_rejects_broken_data():
    with pytest.raises(weather.WeatherError):
        weather.parse_forecast({"current": {}})


def test_every_code_has_a_description():
    for code in (0, 1, 2, 3, 45, 61, 71, 95, 99):
        emoji, text = weather.describe(code)
        assert emoji and text != "неизвестно"
    assert weather.describe(12345)[1] == "неизвестно"

import pytest

from fairvision.agent.number_check import Allowed, unsupported

allowed = Allowed()
allowed.add_count(143, 600)
allowed.add_rate(0.32333, -0.3533)
allowed.add_decimal(0.8123)


@pytest.mark.parametrize("text", [
    "143 of 600 answers change.", "The rate was 32%.", "The rate was 32.3 percent.",
    "A gap of 35 points.", "The score was 0.81.", "No figures at all.", "143 people, or ۱۴۳.",
    "One feature stands out in column income_2023.",
])
def test_returned_numbers_pass(text):
    assert unsupported(text, allowed, ["income_2023"]) == []


@pytest.mark.parametrize("text", [
    "144 answers change.", "The rate was 33%.", "The rate was 143%.", "Women are 2x less likely.",
    "Women are twice as likely to be refused.", "Half of them.", "Thirty people.", "۹۹ افراد",
    "About 1,000 people.", "A third of women.",
])
def test_invented_numbers_are_caught(text):
    assert unsupported(text, allowed)


def test_a_sentence_passed_off_as_a_column_name_is_not_excused():
    assert unsupported("the gap is 0 points", allowed, ["the gap is 0 points"])

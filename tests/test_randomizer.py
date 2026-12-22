from bot.adapters.driven.randomness.randomizer import SystemRandomizer


def test_chooses_only_from_the_options_and_each_of_them_in_time():
    randomizer = SystemRandomizer()
    options = [3, 5, 8]

    chosen = {randomizer.choose(options) for _ in range(300)}

    # Each option is missed 300 times in a row with probability (2/3)^300.
    assert chosen == set(options)

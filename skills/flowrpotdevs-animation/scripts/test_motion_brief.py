"""The game block's name lookups (lesson 2026-12-15): a hyphenated anatomy or must-show item must be found
however the brief spells it. Run: python -m unittest test_motion_brief (from scripts/)."""
import unittest

import motion_brief as mb


def game(anatomy, shows=None):
    return {"game": {"anatomy": anatomy, "state": "locomotion", "rarity": "rare", "shows": shows or {}}}


def checks(brief):
    bad, note = [], []
    mb.game_checks(brief, {}, bad, note)
    return bad, note


def missing(brief):
    return [key for key, *_ in mb.game_missing(brief)]


class NameLookups(unittest.TestCase):
    def test_multi_legged_is_a_known_anatomy_in_any_spelling(self):
        for spelling in ("multi-legged", "multi legged", "Multi_Legged", ["quadruped", "multi-legged"]):
            bad, note = checks(game(spelling))
            self.assertEqual(bad, [], spelling)
            self.assertTrue(any(x.startswith("anatomy multi-legged must show") for x in note), spelling)

    def test_multi_legged_must_show_item_is_asked(self):
        self.assertIn("game.shows.gait", missing(game("multi-legged")))
        self.assertNotIn("game.shows.gait", missing(game("multi-legged", {"gait": "a tripod: three legs a set"})))

    def test_hyphenated_must_show_item_is_found(self):
        answered = {"segmented movement": "a travelling wave", "follow-through": "the tip lags most"}
        self.assertEqual(missing(game("serpentine", answered)), [])
        self.assertEqual(missing(game("serpentine", {"segmented_movement": "wave", "Follow Through": "lag"})), [])
        self.assertEqual(missing(game("serpentine", {"segmented movement": "wave"})), ["game.shows.follow-through"])

    def test_a_bare_na_is_still_no_answer(self):
        self.assertIn("game.shows.follow-through", missing(game("serpentine", {"segmented movement": "wave",
                                                                               "follow-through": "n/a"})))

    def test_written_brief_shows_the_hyphenated_answer(self):
        text = mb.game_section(game("serpentine", {"segmented movement": "wave", "follow-through": "the tip lags"}))
        self.assertIn("| serpentine | follow-through | the tip lags |", text)

    def test_unknown_anatomy_still_fails(self):
        bad, _ = checks(game("octopod"))
        self.assertTrue(any("game.anatomy 'octopod' is not one of" in x for x in bad))


if __name__ == "__main__":
    unittest.main()

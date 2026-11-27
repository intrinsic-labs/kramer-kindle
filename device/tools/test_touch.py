"""Tests for the pure part of touch.py (the drag paths); run from device/tools:
python3 -B -m unittest test_touch"""
import unittest

import touch


class PathTest(unittest.TestCase):
    def test_a_landing_always_says_its_position_even_where_the_last_finger_was(self):
        X, Y = touch.ABS_MT_POSITION_X, touch.ABS_MT_POSITION_Y
        events = touch.position(500, 700, landing=True)
        self.assertEqual([c for _, c, _ in events], [X, Y, X, Y])
        self.assertNotEqual(events[0][2], 500)
        self.assertEqual(events[2:], ((touch.EV_ABS, X, 500), (touch.EV_ABS, Y, 700)))
        self.assertEqual(touch.position(0, 0, landing=True)[:2], ((touch.EV_ABS, X, 1), (touch.EV_ABS, Y, 1)))
        self.assertEqual(touch.position(5, 6), ((touch.EV_ABS, X, 5), (touch.EV_ABS, Y, 6)))

    def test_parse(self):
        self.assertEqual(touch.parse("1,2>30,40"), [(1, 2), (30, 40)])
        with self.assertRaises(ValueError):
            touch.parse("1,2,3")

    def test_a_single_point_is_a_tap(self):
        self.assertEqual(touch.path([(5, 6)]), [(5, 6)])

    def test_long_ways_are_cut_into_short_steps(self):
        p = touch.path([(0, 0), (0, 100)], 12)
        self.assertEqual(p[0], (0, 0))
        self.assertEqual(p[-1], (0, 100))
        self.assertTrue(all(abs(b[1] - a[1]) <= 12 for a, b in zip(p, p[1:])))

    def test_path_through_corners_keeps_them(self):
        p = touch.path([(0, 0), (30, 0), (30, 30)], 12)
        self.assertIn((30, 0), p)
        self.assertEqual(p[-1], (30, 30))

    def test_two_fingers_move_in_step_and_the_short_one_rests(self):
        a = touch.path([(0, 0), (0, 36)], 12)
        b = [(100, 100)]
        frames = touch.moves([a, b])
        self.assertEqual(len(frames), len(a))
        self.assertEqual(frames[-1], [(0, 0, 36), (1, 100, 100)])


if __name__ == "__main__":
    unittest.main()

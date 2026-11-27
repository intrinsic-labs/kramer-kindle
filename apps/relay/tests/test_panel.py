"""A finger on the touch panel: held, tapped or dragged, as the panel's events say."""
import threading
import time
import unittest

from relay import panel
from relay.panel import ABS_MT_POSITION_X as X, ABS_MT_POSITION_Y as Y, ABS_MT_SLOT as SLOT, ABS_MT_TRACKING_ID as TID
from relay.panel import EV_ABS, EV_SYN, Finger, Panel


def frame(finger, now, *events):
    """Feed events then the frame's SYN_REPORT; the gestures it made."""
    out = []
    for code, value in events:
        out += finger.event(now, EV_ABS, code, value)
    return out + finger.event(now, EV_SYN, 0, 0)


def down(finger, now, x, y, tid=1):
    return frame(finger, now, (SLOT, 0), (TID, tid), (X, x), (Y, y))


def up(finger, now):
    return frame(finger, now, (SLOT, 0), (TID, -1))


class FingerTest(unittest.TestCase):
    def test_a_still_finger_is_a_hold_when_half_a_second_is_up(self):
        f = Finger(hold=0.5, slop=24)
        down(f, 10.0, 300, 700)
        self.assertEqual(f.deadline(), 10.5)
        self.assertEqual(f.tick(10.49), [])
        self.assertEqual(f.tick(10.5), [("hold", 300, 700)])
        self.assertEqual(f.tick(11.0), [])                    # once
        self.assertEqual(up(f, 11.2), [])                     # lifting a hold is not a drag
        self.assertIsNone(f.deadline())

    def test_a_tap_is_neither(self):
        f = Finger()
        down(f, 10.0, 300, 700)
        self.assertEqual(up(f, 10.1), [])
        self.assertEqual(f.tick(11.0), [])

    def test_a_small_tremor_still_holds(self):
        f = Finger(slop=24)
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (X, 310), (Y, 695))
        frame(f, 10.3, (X, 296), (Y, 712))
        self.assertEqual(f.tick(10.5), [("hold", 296, 712)])

    def test_a_drag_never_holds_and_is_told_when_it_lifts(self):
        f = Finger(slop=24)
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (X, 340), (Y, 702))                    # past the slop
        self.assertIsNone(f.deadline())
        self.assertEqual(f.tick(11.0), [])                    # resting at the end of a drag is not a hold
        frame(f, 11.5, (X, 342))
        self.assertEqual(up(f, 12.0), [("drag", 342, 702)])

    def test_a_drag_back_to_where_it_began_is_still_a_drag(self):
        f = Finger(slop=24)
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (X, 400))
        frame(f, 10.2, (X, 300))
        self.assertEqual(f.tick(11.0), [])
        self.assertEqual(up(f, 11.1), [("drag", 300, 700)])

    def test_two_fingers_are_not_a_hold(self):
        f = Finger()
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (SLOT, 1), (TID, 2), (X, 600), (Y, 900))
        self.assertEqual(f.tick(11.0), [])
        self.assertEqual(up(f, 11.1), [])

    def test_the_next_finger_starts_clean(self):
        f = Finger()
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (X, 500))
        up(f, 10.2)
        down(f, 20.0, 100, 100, tid=2)
        self.assertEqual(f.tick(20.5), [("hold", 100, 100)])

    def test_the_events_of_other_slots_are_not_its_position(self):
        f = Finger()
        down(f, 10.0, 300, 700)
        frame(f, 10.1, (SLOT, 1), (X, 900), (Y, 900))
        self.assertEqual(f.tick(10.5), [("hold", 300, 700)])


class PanelTest(unittest.TestCase):
    def test_only_what_happens_while_a_poll_is_open_is_told(self):
        p = Panel("/nonexistent")
        p.deliver(("hold", 1, 2))                             # nobody asked
        self.assertEqual(p.wait(0.05), {})
        answers = []
        t = threading.Thread(target=lambda: answers.append(p.wait(5)))
        t.start()
        while not p.waiting:
            time.sleep(0.01)
        p.deliver(("hold", 300, 700))
        t.join(5)
        self.assertEqual(answers, [{"kind": "hold", "x": 300, "y": 700}])
        self.assertEqual(p.waiting, 0)

    def test_no_panel_no_thread(self):
        self.assertFalse(Panel("/nonexistent").start())

    def test_the_hold_is_half_a_second_and_the_slop_a_finger_wide(self):
        self.assertEqual((panel.HOLD, panel.SLOP), (0.5, 24))


if __name__ == "__main__":
    unittest.main()

import threading
import time
import unittest
from unittest import mock

from reader import hn
from reader.errors import ReadError
from relay.upstream import UpstreamError


class Together(unittest.TestCase):
    def serve(self, answers, pause=0.2):
        active, most = [0], [0]

        def fetch_json(url, cap=0):
            active[0] += 1
            most[0] = max(most[0], active[0])
            time.sleep(pause)
            active[0] -= 1
            for part, answer in answers.items():
                if part in url:
                    if isinstance(answer, Exception):
                        raise answer
                    return answer
        return fetch_json, most

    def test_front_page_asks_both_at_once_and_orders_by_hn(self):
        fetch, most = self.serve({"search": {"hits": [{"objectID": "1"}, {"objectID": "2"}]}, "topstories": [2, 1]})
        with mock.patch.object(hn.web, "fetch_json", fetch):
            started = time.time()
            hits = hn.HackerNews().front_page()
        self.assertEqual([h["objectID"] for h in hits], ["2", "1"])
        self.assertEqual(most[0], 2)
        self.assertLess(time.time() - started, 0.38)

    def test_without_the_order_algolias_own_stands(self):
        fetch, _ = self.serve({"search": {"hits": [{"objectID": "1"}, {"objectID": "2"}]}, "topstories": ReadError("down")})
        with mock.patch.object(hn.web, "fetch_json", fetch):
            self.assertEqual([h["objectID"] for h in hn.HackerNews().front_page()], ["1", "2"])

    def test_a_failed_answer_is_still_an_error_and_leaves_no_thread_behind(self):
        fetch, _ = self.serve({"items": ReadError("down"), "item/": [1]})
        before = threading.active_count()
        with mock.patch.object(hn.web, "fetch_json", fetch):
            with self.assertRaises(UpstreamError):
                hn.HackerNews().item("5")
        self.assertEqual(threading.active_count(), before)

    def test_thread_comments_are_put_in_hns_order(self):
        fetch, _ = self.serve({"items": {"children": [{"id": 1}, {"id": 2}]}, "item/": [2, 1]})
        with mock.patch.object(hn.web, "fetch_json", fetch):
            self.assertEqual([c["id"] for c in hn.HackerNews().item("5")["children"]], [2, 1])


if __name__ == "__main__":
    unittest.main()

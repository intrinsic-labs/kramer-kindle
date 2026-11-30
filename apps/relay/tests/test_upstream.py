import http.client
import socket
import unittest

from relay.upstream import Upstream, UpstreamError


class Reply:
    status = 200

    def read(self):
        return b"{}"

    def getheader(self, name):
        return None

    def getheaders(self):
        return []


class Conn:
    """A kept connection: `sock` is one end of a pair, `gone` how its answer fails."""
    def __init__(self, sent, gone=None, closed=False):
        self.sent, self.gone = sent, gone
        self.sock, self._peer = socket.socketpair()
        if closed:
            self._peer.close()      # the Mac closed it while it sat idle

    def request(self, method, path, data, headers):
        self.sent.append((self, method))

    def getresponse(self):
        if self.gone:
            raise self.gone
        return Reply()

    def close(self):
        self.sock.close()


class Writes(unittest.TestCase):
    def upstream(self, kept):
        up, sent = Upstream("writer.example"), []
        up._conn = kept(sent)
        up._connect = lambda: Conn(sent)
        return up, sent

    def test_a_write_that_went_out_and_got_no_answer_is_not_sent_again(self):
        up, sent = self.upstream(lambda sent: Conn(sent, gone=http.client.RemoteDisconnected("closed")))
        with self.assertRaises(UpstreamError) as said:
            up.request("POST", "/api/review", {"a": 1})
        self.assertEqual(len(sent), 1)
        self.assertIn("may have gone through", str(said.exception))

    def test_a_kept_connection_closed_while_idle_is_replaced_before_a_write_goes_out(self):
        up, sent = self.upstream(lambda sent: Conn(sent, closed=True))
        old = up._conn
        self.assertEqual(up.request("POST", "/api/review", {"a": 1})[0], 200)
        self.assertEqual(len(sent), 1)
        self.assertIsNot(sent[0][0], old)

    def test_a_kept_connection_still_open_is_used(self):
        up, sent = self.upstream(lambda sent: Conn(sent))
        old = up._conn
        up.request("POST", "/api/review", {"a": 1})
        self.assertIs(sent[0][0], old)

    def test_a_read_with_no_answer_is_asked_again(self):
        up, sent = self.upstream(lambda sent: Conn(sent, gone=http.client.RemoteDisconnected("closed")))
        self.assertEqual(up.request("GET", "/api/today")[0], 200)
        self.assertEqual(len(sent), 2)

    def test_a_kept_connection_spanning_suspend_is_replaced_before_sending(self):
        import time
        up, sent = self.upstream(lambda sent: Conn(sent))
        old = up._conn
        up._used_mono = time.monotonic() - 1.0
        up._used_wall = time.time() - 600.0      # wall jumped 10 min while monotonic barely moved (suspend)
        self.assertEqual(up.request("POST", "/api/review", {"a": 1})[0], 200)
        self.assertEqual(len(sent), 1)
        self.assertIsNot(sent[0][0], old)

    def test_a_kept_connection_past_idle_max_is_replaced_before_sending(self):
        import time
        up, sent = self.upstream(lambda sent: Conn(sent))
        old = up._conn
        up._used_mono = time.monotonic() - 120.0
        up._used_wall = time.time() - 120.0
        self.assertEqual(up.request("GET", "/api/today")[0], 200)
        self.assertEqual(len(sent), 1)
        self.assertIsNot(sent[0][0], old)


if __name__ == "__main__":
    unittest.main()

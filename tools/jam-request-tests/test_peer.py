"""Regression tests for the controlled peer's per-stream request transcript."""

from collections import deque
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from aioquic.quic.events import StopSendingReceived

from peer import Transport, hexstr


class RequestCompletionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.wire = bytes([128, 1, 0, 0, 0, 7])
        case = SimpleNamespace(wire=self.wire, name="fixture", stall=True)
        self.peer = SimpleNamespace(pending=deque([case, case]), records=[], started=[], errors=[], publish=Mock())
        with patch("peer.QuicConnectionProtocol.__init__", return_value=None):
            self.transport = Transport(peer=self.peer, web=True)
        self.transport.reset = Mock()

    async def test_duplicate_fin_does_not_consume_the_next_request(self):
        receive = self.transport.receive
        receive(112, self.wire, True)
        receive(112, b"", True)
        receive(112, b"", True)
        self.assertEqual(len(self.peer.pending), 1)
        receive(116, self.wire, False)
        receive(116, b"", True)
        self.assertEqual(self.peer.records, [hexstr(self.wire)] * 2)
        self.assertEqual(self.peer.started, [128, 128])
        self.assertFalse(self.peer.pending or self.peer.errors)
        self.transport.reset.assert_not_called()

    async def test_first_empty_request_is_still_invalid(self):
        self.transport.receive(112, b"", True)
        self.assertEqual(len(self.peer.errors), 1)
        self.transport.reset.assert_called_once_with(112)

    async def test_payload_after_fin_is_still_invalid(self):
        self.transport.receive(112, self.wire, True)
        self.transport.receive(112, self.wire, True)
        self.assertEqual(self.peer.errors, ["data after request FIN"])
        self.assertEqual(len(self.peer.pending), 1)
        self.transport.reset.assert_called_once_with(112)

    async def test_stop_sending_cancels_only_its_own_fragmented_reply(self):
        case = self.peer.pending[0]
        case.stall, case.response = False, b"abcd"
        self.transport._quic = Mock(_close_event=None)
        self.transport.transmit = Mock()
        self.transport.receive(112, self.wire, True)
        self.transport.receive(116, self.wire, True)
        cancelled = self.transport.pending_replies[112]
        other = self.transport.pending_replies[116]
        self.transport.quic_event_received(StopSendingReceived(error_code=0, stream_id=112))
        self.assertTrue(cancelled.cancelled())
        self.assertEqual(self.transport.pending_replies, {116: other})
        self.assertFalse(other.cancelled())
        other.cancel()

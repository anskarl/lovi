"""Unit tests for FrameDispatcher (FR-11)."""

import threading

import numpy as np

from lovi_vision.frame_dispatcher import FrameDispatcher


def _frame(val: int = 1) -> np.ndarray:
    return np.full((4, 4, 3), val, dtype=np.uint8)


class TestFrameDispatcherBasic:
    def test_take_returns_none_when_empty(self) -> None:
        d = FrameDispatcher()
        assert d.take() is None

    def test_has_frame_false_when_empty(self) -> None:
        d = FrameDispatcher()
        assert d.has_frame is False

    def test_post_then_take(self) -> None:
        d = FrameDispatcher()
        f = _frame(42)
        d.post(f)
        result = d.take()
        assert result is not None
        np.testing.assert_array_equal(result, f)

    def test_take_clears_slot(self) -> None:
        d = FrameDispatcher()
        d.post(_frame())
        d.take()
        assert d.take() is None

    def test_has_frame_true_after_post(self) -> None:
        d = FrameDispatcher()
        d.post(_frame())
        assert d.has_frame is True

    def test_has_frame_false_after_take(self) -> None:
        d = FrameDispatcher()
        d.post(_frame())
        d.take()
        assert d.has_frame is False


class TestFrameDispatcherLatestFrameSemantics:
    def test_second_post_overwrites_first(self) -> None:
        """FR-11: only the newest frame is retained."""
        d = FrameDispatcher()
        d.post(_frame(1))
        d.post(_frame(99))
        result = d.take()
        assert result is not None
        assert result[0, 0, 0] == 99

    def test_multiple_posts_single_take(self) -> None:
        d = FrameDispatcher()
        for val in range(10):
            d.post(_frame(val))
        result = d.take()
        assert result is not None
        assert result[0, 0, 0] == 9
        assert d.take() is None


class TestFrameDispatcherCallback:
    def test_callback_called_on_post(self) -> None:
        calls: list[int] = []
        d = FrameDispatcher(on_frame_ready=lambda: calls.append(1))
        d.post(_frame())
        assert len(calls) == 1

    def test_callback_called_each_post(self) -> None:
        calls: list[int] = []
        d = FrameDispatcher(on_frame_ready=lambda: calls.append(1))
        d.post(_frame())
        d.post(_frame())
        assert len(calls) == 2

    def test_no_callback_ok(self) -> None:
        d = FrameDispatcher()
        d.post(_frame())  # must not raise


class TestFrameDispatcherThreadSafety:
    def test_concurrent_posts_and_take(self) -> None:
        """Multiple threads posting should not corrupt the dispatcher."""
        d = FrameDispatcher()
        errors: list[Exception] = []

        def producer(val: int) -> None:
            try:
                for _ in range(50):
                    d.post(_frame(val))
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=producer, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors
        # After all posts, take() must return something or None without error.
        d.take()

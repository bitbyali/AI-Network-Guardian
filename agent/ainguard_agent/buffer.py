from collections import deque


class RingBuffer:
    """
    Bounded FIFO ring buffer for serialized telemetry payloads (UTF-8 JSON bytes).
    Drops oldest entries automatically when capacity is reached so network partitions
    can never exhaust VPS memory.
    """

    def __init__(self, max_samples: int = 500) -> None:
        if max_samples < 1:
            raise ValueError("max_samples must be >= 1")
        self._max_samples = max_samples
        self._queue: deque[bytes] = deque()
        self._dropped_count = 0

    @property
    def max_samples(self) -> int:
        return self._max_samples

    @property
    def dropped_count(self) -> int:
        return self._dropped_count

    def __len__(self) -> int:
        return len(self._queue)

    def push(self, payload_bytes: bytes) -> bool:
        """
        Append a serialized sample to the tail of the buffer.
        Returns True if an oldest sample had to be evicted.
        """
        evicted = False
        if len(self._queue) >= self._max_samples:
            self._queue.popleft()
            self._dropped_count += 1
            evicted = True
        self._queue.append(payload_bytes)
        return evicted

    def peek_oldest(self) -> bytes | None:
        return self._queue[0] if self._queue else None

    def pop_oldest(self) -> bytes | None:
        return self._queue.popleft() if self._queue else None

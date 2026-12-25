"""동적 배열 (보너스 1)."""


class DynamicArray:
    """고정 길이 배열 위에 만든 가변 길이 배열.

    파이썬 list의 append/pop 등은 쓰지 않는다. `[None] * capacity`로 만든
    고정 길이 배열에 인덱스로만 접근하고, 가득 차면 2배 크기 배열로 옮긴다.
    """

    INITIAL_CAPACITY = 8

    def __init__(self):
        self._capacity = self.INITIAL_CAPACITY
        self._items = [None] * self._capacity
        self._size = 0

    def append(self, value):
        """맨 뒤에 추가한다. 확장이 가끔 일어나도 평균(분할 상환) O(1)."""
        if self._size == self._capacity:
            self._grow()
        self._items[self._size] = value
        self._size += 1

    def get(self, index):
        """index 위치의 값을 반환한다. O(1)."""
        self._check_index(index)
        return self._items[index]

    def set(self, index, value):
        """index 위치의 값을 바꾼다. O(1)."""
        self._check_index(index)
        self._items[index] = value

    def remove(self, index):
        """index 위치의 값을 제거하고 반환한다.

        뒤쪽 원소를 한 칸씩 당기므로 O(n)이고, 마지막 원소일 때만 O(1)이다.
        """
        self._check_index(index)
        removed = self._items[index]
        for i in range(index, self._size - 1):
            self._items[i] = self._items[i + 1]
        self._size -= 1
        self._items[self._size] = None
        return removed

    def pop(self):
        """마지막 값을 제거하고 반환한다. O(1)."""
        return self.remove(self._size - 1)

    def capacity(self):
        """현재 확보된 칸 수를 반환한다."""
        return self._capacity

    def __len__(self):
        return self._size

    def __iter__(self):
        for i in range(self._size):
            yield self._items[i]

    def _grow(self):
        """용량을 2배로 늘리고 기존 원소를 복사한다."""
        new_capacity = self._capacity * 2
        new_items = [None] * new_capacity
        for i in range(self._size):
            new_items[i] = self._items[i]
        self._items = new_items
        self._capacity = new_capacity

    def _check_index(self, index):
        if not 0 <= index < self._size:
            raise IndexError("인덱스가 범위를 벗어났습니다")

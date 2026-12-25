"""최소 힙."""

from .dynamic_array import DynamicArray


class HeapNode:
    """힙에 저장되는 원소와 현재 위치.

    위치(index)를 함께 들고 있어 중간 원소도 탐색 없이 제거할 수 있다.
    """

    __slots__ = ("item", "index")

    def __init__(self, item, index):
        self.item = item
        self.index = index


class MinHeap:
    """가장 작은 원소가 항상 맨 위에 있는 완전 이진 트리.

    트리를 배열로 표현한다. i번 원소의 부모는 (i - 1) // 2,
    자식은 2i + 1과 2i + 2에 있다.

    TTL 관리에서는 (expire_at, key) 튜플을 넣는다. 튜플은 앞 원소부터
    비교되므로 만료 시각이 가장 이른 키가 맨 위로 온다.
    """

    def __init__(self):
        self._nodes = DynamicArray()

    def push(self, item):
        """원소를 추가하고, remove_node에 쓸 노드를 반환한다. O(log n)."""
        node = HeapNode(item, len(self._nodes))
        self._nodes.append(node)
        self._heapify_up(node.index)
        return node

    def pop(self):
        """가장 작은 원소를 제거하고 반환한다. 비어 있으면 None. O(log n)."""
        if len(self._nodes) == 0:
            return None
        return self.remove_node(self._nodes.get(0))

    def peek(self):
        """가장 작은 원소를 제거하지 않고 반환한다. 비어 있으면 None. O(1)."""
        if len(self._nodes) == 0:
            return None
        return self._nodes.get(0).item

    def size(self):
        """원소 개수를 반환한다."""
        return len(self._nodes)

    def remove_node(self, node):
        """push가 돌려준 노드를 제거하고 원소를 반환한다. O(log n).

        마지막 원소를 빈자리로 옮긴 뒤 힙 조건을 복구한다. 옮겨 온 원소가
        부모보다 작을 수도, 자식보다 클 수도 있어 양쪽을 모두 확인한다.
        """
        index = node.index
        if index < 0:
            raise ValueError("이미 힙에서 제거된 노드입니다")
        last = self._nodes.pop()
        if last is not node:
            self._place(index, last)
            self._heapify_up(index)
            self._heapify_down(last.index)
        node.index = -1
        return node.item

    def _heapify_up(self, index):
        """부모보다 작으면 위로 올린다."""
        while index > 0:
            parent = (index - 1) // 2
            if not self._less(index, parent):
                return
            self._swap(index, parent)
            index = parent

    def _heapify_down(self, index):
        """더 작은 자식과 자리를 바꾸며 아래로 내린다."""
        size = len(self._nodes)
        while True:
            smallest = index
            left = 2 * index + 1
            right = 2 * index + 2
            if left < size and self._less(left, smallest):
                smallest = left
            if right < size and self._less(right, smallest):
                smallest = right
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest

    def _less(self, i, j):
        return self._nodes.get(i).item < self._nodes.get(j).item

    def _swap(self, i, j):
        node_i = self._nodes.get(i)
        node_j = self._nodes.get(j)
        self._place(i, node_j)
        self._place(j, node_i)

    def _place(self, index, node):
        """노드를 배열의 index 칸에 놓고 노드가 기억하는 위치도 맞춘다."""
        self._nodes.set(index, node)
        node.index = index

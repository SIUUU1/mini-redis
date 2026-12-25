"""이중 연결 리스트.

이 프로젝트에서 세 가지 용도로 재사용한다.
- 해시맵의 충돌 체인 (재해싱 때 노드를 새로 만들지 않고 옮겨 붙인다)
- LRU 사용 순서 목록 (앞 = 최근 사용, 뒤 = 가장 오래 사용하지 않음)
- Pub/Sub 구독자의 메시지 큐
"""


class Node:
    """연결 리스트의 노드. 앞뒤 노드의 참조와 데이터를 가진다."""

    __slots__ = ("prev", "next", "data")

    def __init__(self, data=None):
        self.prev = None
        self.next = None
        self.data = data


class DoublyLinkedList:
    """모든 삽입/삭제/이동이 O(1)인 이중 연결 리스트.

    양 끝에 데이터가 없는 보초(sentinel) 노드를 둔다. 실제 노드는 항상
    앞뒤 이웃이 있으므로 "첫 노드인가, 마지막 노드인가" 분기가 필요 없다.

        head(보초) <-> A <-> B <-> C <-> tail(보초)
    """

    def __init__(self):
        self._head = Node()
        self._tail = Node()
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0

    def insert_front(self, data):
        """맨 앞에 추가하고, 이후 O(1) 접근에 쓸 노드를 반환한다."""
        node = Node(data)
        self._link_after(self._head, node)
        return node

    def insert_back(self, data):
        """맨 뒤에 추가하고 노드를 반환한다."""
        node = Node(data)
        self._link_after(self._tail.prev, node)
        return node

    def insert_node_back(self, node):
        """리스트에서 떨어진 노드를 새로 만들지 않고 맨 뒤에 다시 연결한다.

        다른 리스트에서 remove_node로 떼어 낸 노드를 옮겨 붙일 때 쓴다.
        해시맵의 재해싱이 이 방법으로 노드를 재사용한다.
        """
        if node.prev is not None or node.next is not None:
            raise ValueError("이미 리스트에 연결되어 있는 노드입니다")
        self._link_after(self._tail.prev, node)
        return node

    def remove_front(self):
        """맨 앞 노드를 제거하고 데이터를 반환한다. 비어 있으면 None."""
        if self._size == 0:
            return None
        return self.remove_node(self._head.next)

    def remove_back(self):
        """맨 뒤 노드를 제거하고 데이터를 반환한다. 비어 있으면 None."""
        if self._size == 0:
            return None
        return self.remove_node(self._tail.prev)

    def remove_node(self, node):
        """주어진 노드를 제거하고 데이터를 반환한다.

        노드가 자기 이웃을 알고 있으므로 탐색 없이 O(1)에 끝난다.
        """
        self._unlink(node)
        return node.data

    def move_to_front(self, node):
        """노드를 맨 앞으로 옮긴다. 노드 객체는 그대로 재사용한다."""
        self._unlink(node)
        self._link_after(self._head, node)

    def back(self):
        """맨 뒤 데이터를 제거하지 않고 반환한다. 비어 있으면 None."""
        return self._tail.prev.data

    def nodes(self):
        """앞에서 뒤로 노드를 순회한다.

        다음 노드를 미리 기억해 두므로, 순회 중에 지금 노드를 remove_node로
        떼어 내도 순회가 끊기지 않는다. 해시맵의 재해싱이 이 성질을 쓴다.
        """
        node = self._head.next
        while node is not self._tail:
            next_node = node.next
            yield node
            node = next_node

    def __iter__(self):
        """앞에서 뒤로 데이터를 순회한다."""
        for node in self.nodes():
            yield node.data

    def __len__(self):
        return self._size

    def _link_after(self, prev_node, node):
        """prev_node 바로 뒤에 node를 끼워 넣는다."""
        next_node = prev_node.next
        node.prev = prev_node
        node.next = next_node
        prev_node.next = node
        next_node.prev = node
        self._size += 1

    def _unlink(self, node):
        """앞뒤 이웃을 서로 연결해 node를 리스트에서 떼어낸다."""
        if node.prev is None or node.next is None:
            raise ValueError("리스트에 연결되어 있지 않은 노드입니다")
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = None
        node.next = None
        self._size -= 1

"""체이닝 방식 해시맵."""

from .doubly_linked_list import DoublyLinkedList
from .dynamic_array import DynamicArray


def hash_string(text):
    """문자열을 32비트 정수로 바꾸는 해시 함수.

    1단계: UTF-8 바이트마다 h = h * 31 + byte 를 누적한다(다항식 해시).
           자리마다 곱해지는 횟수가 달라 "ab"와 "ba"가 다른 값이 된다.
    2단계: 상위 16비트를 하위 16비트에 섞는다. 버킷 수가 2의 거듭제곱이라
           인덱스가 하위 비트로만 정해지므로, 상위 비트도 반영하기 위해서다.
    """
    h = 31
    for byte in text.encode("utf-8"):
        h = (h * 31 + byte) & 0xFFFFFFFF
    return h ^ (h >> 16)


class _Pair:
    """버킷 체인에 저장되는 키-값 쌍. 재해싱에 쓰려고 해시값도 보관한다."""

    __slots__ = ("key", "value", "hash")

    def __init__(self, key, value, hash_value):
        self.key = key
        self.value = value
        self.hash = hash_value


class HashMap:
    """문자열 키를 쓰는 해시맵.

    버킷 배열의 각 칸에 이중 연결 리스트를 두고, 같은 칸에 배정된 키들을
    그 리스트에 이어 붙인다(체이닝). 평균 O(1), 최악 O(n).

    체인은 LRU 목록과 같은 DoublyLinkedList 클래스를 재사용한다. 키 하나의
    노드는 put에서 한 번만 만들고, 키가 삭제될 때까지 같은 객체를 쓴다.
    - 덮어쓰기: 노드를 그대로 두고 값만 바꾼다.
    - 삭제: 탐색에서 찾은 노드를 그대로 remove_node에 넘겨 O(1)에 떼어 낸다.
    - 재해싱: 노드를 새로 만들지 않고 새 버킷의 체인에 다시 연결한다(_grow).
    """

    INITIAL_CAPACITY = 8

    def __init__(self):
        self._capacity = self.INITIAL_CAPACITY
        self._buckets = [None] * self._capacity
        self._size = 0

    def put(self, key, value):
        """키에 값을 저장한다. 이미 있는 키면 값만 바꾼다."""
        hash_value = hash_string(key)
        node = self._find_node(key, hash_value)
        if node is not None:
            node.data.value = value  # 노드를 새로 만들지 않고 값만 바꾼다
            return
        self._add_to_bucket(_Pair(key, value, hash_value))
        self._size += 1
        # 로드 팩터(size / capacity)가 0.75를 넘으면 2배로 확장한다.
        # 부동소수점 오차가 없도록 정수 곱셈으로 비교한다.
        if self._size * 4 > self._capacity * 3:
            self._grow()

    def get(self, key, default=None):
        """키의 값을 반환한다. 없으면 default."""
        node = self._find_node(key, hash_string(key))
        return default if node is None else node.data.value

    def remove(self, key):
        """키를 제거한다. 제거했으면 True, 없는 키면 False."""
        hash_value = hash_string(key)
        node = self._find_node(key, hash_value)
        if node is None:
            return False
        # 탐색에서 찾은 노드를 그대로 넘기므로 다시 찾지 않고 O(1)에 떼어 낸다.
        # 비게 된 체인 리스트는 지우지 않고 남겨 두었다가 다음 put에 재사용한다.
        self._buckets[hash_value % self._capacity].remove_node(node)
        self._size -= 1
        return True

    def contains(self, key):
        """키가 있으면 True."""
        return self._find_node(key, hash_string(key)) is not None

    def keys(self):
        """모든 키를 동적 배열로 반환한다. 순서는 버킷 순서를 따른다."""
        result = DynamicArray()
        for bucket in self._buckets:
            if bucket is not None:
                for pair in bucket:
                    result.append(pair.key)
        return result

    def size(self):
        """저장된 키 개수를 반환한다."""
        return self._size

    def capacity(self):
        """현재 버킷 수를 반환한다."""
        return self._capacity

    def _find_node(self, key, hash_value):
        """키가 속한 버킷의 체인을 따라가며 노드를 찾는다. 없으면 None."""
        bucket = self._buckets[hash_value % self._capacity]
        if bucket is None:
            return None
        for node in bucket.nodes():
            # 해시값(정수)을 먼저 비교해 불필요한 문자열 비교를 줄인다.
            if node.data.hash == hash_value and node.data.key == key:
                return node
        return None

    def _add_to_bucket(self, pair):
        """쌍을 해당 버킷 체인의 맨 뒤에 추가한다."""
        self._chain_at(pair.hash % self._capacity).insert_back(pair)

    def _chain_at(self, index):
        """index번 버킷의 체인을 반환한다. 처음 쓰이는 버킷이면 리스트를 만든다."""
        chain = self._buckets[index]
        if chain is None:
            chain = DoublyLinkedList()
            self._buckets[index] = chain
        return chain

    def _grow(self):
        """버킷 수를 2배로 늘리고 키를 다시 배치한다(재해싱).

        인덱스가 hash % capacity라서 버킷 수가 바뀌면 위치도 바뀐다. 다만 버킷 수가
        c에서 2c가 되면 hash % 2c는 hash % c이거나 거기에 c를 더한 값이다.
        그래서 옛 i번 버킷의 키는 새 배열의 i번 또는 i + c번으로만 간다.

        이 성질을 이용해 기존 노드와 리스트를 그대로 재사용한다.
        - i + c번으로 가야 하는 노드만 떼어 그 버킷의 체인에 다시 연결한다.
          새 노드를 만들지 않고, 해시값은 _Pair에 저장된 값을 써서 다시 계산하지 않는다.
        - i번에 남는 노드가 있으면 옛 체인 리스트를 새 i번 버킷으로 그대로 쓴다.
        - 비어 버린 리스트(모두 옮겨 갔거나 삭제로 비었던 리스트)는 버린다.
          빈 리스트도 보초 노드 2개만큼 메모리를 차지하기 때문이다.
        """
        old_capacity = self._capacity
        old_buckets = self._buckets
        self._capacity = old_capacity * 2
        self._buckets = [None] * self._capacity
        for index in range(old_capacity):
            chain = old_buckets[index]
            if chain is None or len(chain) == 0:
                continue
            high = index + old_capacity
            for node in chain.nodes():
                if node.data.hash % self._capacity == high:
                    chain.remove_node(node)
                    self._chain_at(high).insert_node_back(node)
            if len(chain) > 0:
                self._buckets[index] = chain

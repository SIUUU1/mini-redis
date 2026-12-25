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
            node.data.value = value
            return
        self._add_to_bucket(_Pair(key, value, hash_value))
        self._size += 1
        # 로드 팩터(size / capacity)가 0.75를 넘으면 2배로 확장한다.
        # 부동소수점 오차가 없도록 정수 곱셈으로 비교한다.
        if self._size * 4 > self._capacity * 3:
            self._resize(self._capacity * 2)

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
        """쌍을 해당 버킷 체인에 추가한다. 버킷은 처음 쓰일 때 만든다."""
        index = pair.hash % self._capacity
        if self._buckets[index] is None:
            self._buckets[index] = DoublyLinkedList()
        self._buckets[index].insert_back(pair)

    def _resize(self, new_capacity):
        """버킷 배열을 새로 만들고 모든 쌍을 다시 배치한다(재해싱).

        인덱스가 hash % capacity라서 버킷 수가 바뀌면 위치도 바뀐다.
        """
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [None] * new_capacity
        for bucket in old_buckets:
            if bucket is not None:
                for pair in bucket:
                    self._add_to_bucket(pair)

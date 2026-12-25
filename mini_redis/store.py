"""키-값 저장소 엔진. 해시맵과 LRU 리스트를 하나로 묶는다."""

from .structures.doubly_linked_list import DoublyLinkedList
from .structures.hash_map import HashMap


class Entry:
    """키 하나의 정보.

    lru_node는 LRU 리스트 안의 자기 자리다. 해시맵에서 Entry를 찾기만 하면
    리스트에서도 탐색 없이 접근할 수 있다.
    """

    __slots__ = ("key", "value", "lru_node")

    def __init__(self, key):
        self.key = key
        self.value = None
        self.lru_node = None


class Store:
    """Mini Redis의 데이터 저장소.

    - _map : key -> Entry (조회)
    - _lru : Entry를 사용 순서대로 보관 (앞 = 최근, 뒤 = 가장 오래 사용하지 않음)
    """

    def __init__(self):
        self._map = HashMap()
        self._lru = DoublyLinkedList()

    # ---- String 명령어 ----

    def set(self, key, value):
        """값을 저장하고 최근 사용으로 표시한다."""
        entry = self._map.get(key)
        if entry is None:
            entry = Entry(key)
            entry.lru_node = self._lru.insert_front(entry)
            self._map.put(key, entry)
        else:
            self._lru.move_to_front(entry.lru_node)
        entry.value = value

    def get(self, key):
        """값을 반환하고 최근 사용으로 표시한다. 없으면 None."""
        entry = self._map.get(key)
        if entry is None:
            return None
        self._lru.move_to_front(entry.lru_node)
        return entry.value

    def delete(self, key):
        """키를 삭제한다. 삭제했으면 True."""
        entry = self._map.get(key)
        if entry is None:
            return False
        self._remove_entry(entry)
        return True

    def exists(self, key):
        """키가 있으면 True. LRU 순서는 바꾸지 않는다."""
        return self._map.contains(key)

    def dbsize(self):
        """저장된 키 개수를 반환한다."""
        return self._map.size()

    def keys(self):
        """모든 키를 동적 배열로 반환한다."""
        return self._map.keys()

    # ---- 내부 동작 ----

    def _remove_entry(self, entry):
        """엔트리를 해시맵과 LRU 리스트에서 함께 제거한다."""
        self._map.remove(entry.key)
        self._lru.remove_node(entry.lru_node)

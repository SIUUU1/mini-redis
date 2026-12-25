"""키-값 저장소 엔진. 해시맵과 LRU 리스트를 하나로 묶는다."""

from .structures.doubly_linked_list import DoublyLinkedList
from .structures.hash_map import HashMap


class OutOfMemoryError(Exception):
    """키+값 하나의 크기가 maxmemory보다 커서 저장할 수 없을 때 발생한다."""


class Entry:
    """키 하나의 정보.

    lru_node는 LRU 리스트 안의 자기 자리다. 해시맵에서 Entry를 찾기만 하면
    리스트에서도 탐색 없이 접근할 수 있다.
    """

    __slots__ = ("key", "value", "size", "lru_node")

    def __init__(self, key):
        self.key = key
        self.value = None
        self.size = 0
        self.lru_node = None


def entry_size(key, value):
    """used_memory 산정 기준: 키와 값의 UTF-8 바이트 수 합."""
    return len(key.encode("utf-8")) + len(value.encode("utf-8"))


class Store:
    """Mini Redis의 데이터 저장소.

    - _map : key -> Entry (조회)
    - _lru : Entry를 사용 순서대로 보관 (앞 = 최근, 뒤 = 제거 1순위)
    """

    def __init__(self):
        self._map = HashMap()
        self._lru = DoublyLinkedList()
        self._used_memory = 0
        self._maxmemory = 0  # 0은 무제한
        self._evicted_keys = 0

    # ---- String 명령어 ----

    def set(self, key, value):
        """값을 저장한다. 메모리를 넘으면 LRU 키를 제거한다."""
        size = entry_size(key, value)
        if 0 < self._maxmemory < size:
            # 상태를 바꾸기 전에 검사하므로 기존 키의 값은 그대로 남는다.
            raise OutOfMemoryError()

        entry = self._map.get(key)
        if entry is None:
            entry = Entry(key)
            entry.lru_node = self._lru.insert_front(entry)
            self._map.put(key, entry)
        else:
            self._lru.move_to_front(entry.lru_node)

        self._used_memory += size - entry.size
        entry.value = value
        entry.size = size
        self._evict_if_needed()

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

    # ---- 메모리 관리 ----

    def set_maxmemory(self, limit):
        """최대 메모리를 바이트 단위로 설정한다. 0은 무제한.

        과제 규칙대로 제거는 SET 이후에만 수행한다. 한도를 현재 사용량보다
        낮춰도 여기서 바로 지우지 않고 다음 SET에서 정리한다.
        """
        self._maxmemory = limit

    def memory_info(self):
        """(used_memory, maxmemory, evicted_keys)를 반환한다."""
        return self._used_memory, self._maxmemory, self._evicted_keys

    # ---- 내부 동작 ----

    def _evict_if_needed(self):
        """used_memory가 한도 이하가 될 때까지 LRU 키를 제거한다.

        방금 SET한 키는 맨 앞에 있고 혼자서는 한도를 넘지 않으므로 남는다.
        """
        while 0 < self._maxmemory < self._used_memory:
            self._remove_entry(self._lru.back())
            self._evicted_keys += 1

    def _remove_entry(self, entry):
        """엔트리를 해시맵과 LRU 리스트에서 함께 제거한다.

        DEL과 LRU 제거가 모두 이 메서드를 거치므로 두 구조와
        used_memory가 항상 일치한다.
        """
        self._map.remove(entry.key)
        self._lru.remove_node(entry.lru_node)
        self._used_memory -= entry.size

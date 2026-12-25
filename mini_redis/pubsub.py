"""채널 기반 메시징 (보너스 5)."""

from .structures.doubly_linked_list import DoublyLinkedList
from .structures.hash_map import HashMap


class Subscriber:
    """구독자. 아직 읽지 않은 메시지를 자기 큐에 보관한다."""

    def __init__(self):
        self.channels = HashMap()  # 구독 중인 채널 (중복 구독 방지)
        self._queue = DoublyLinkedList()

    def enqueue(self, channel, message):
        """메시지를 큐 뒤에 넣는다. O(1)."""
        self._queue.insert_back((channel, message))

    def next_message(self):
        """가장 오래된 (채널, 메시지)를 꺼낸다. 없으면 None. O(1)."""
        return self._queue.remove_front()


class PubSub:
    """채널별 구독자 목록을 관리하고 메시지를 전달한다."""

    def __init__(self):
        self._channels = HashMap()  # 채널 이름 -> 구독자 리스트

    def subscribe(self, subscriber, channel):
        """채널을 구독하고, 이 구독자가 구독 중인 채널 수를 반환한다."""
        if not subscriber.channels.contains(channel):
            subscriber.channels.put(channel, True)
            subscribers = self._channels.get(channel)
            if subscribers is None:
                subscribers = DoublyLinkedList()
                self._channels.put(channel, subscribers)
            subscribers.insert_back(subscriber)
        return subscriber.channels.size()

    def publish(self, channel, message):
        """채널의 모든 구독자 큐에 메시지를 넣고, 받은 구독자 수를 반환한다."""
        subscribers = self._channels.get(channel)
        if subscribers is None:
            return 0
        for subscriber in subscribers:
            subscriber.enqueue(channel, message)
        return len(subscribers)

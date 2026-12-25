"""자료구조 단위 테스트."""

import unittest

from mini_redis.structures.doubly_linked_list import DoublyLinkedList
from mini_redis.structures.dynamic_array import DynamicArray


class DoublyLinkedListTest(unittest.TestCase):
    def setUp(self):
        self.items = DoublyLinkedList()

    def test_insert_and_remove_both_ends(self):
        self.items.insert_back("B")
        self.items.insert_back("C")
        self.items.insert_front("A")
        self.assertEqual(list(self.items), ["A", "B", "C"])
        self.assertEqual(self.items.remove_front(), "A")
        self.assertEqual(self.items.remove_back(), "C")
        self.assertEqual(list(self.items), ["B"])

    def test_remove_node_in_middle(self):
        self.items.insert_back("A")
        middle = self.items.insert_back("B")
        self.items.insert_back("C")
        self.items.remove_node(middle)
        self.assertEqual(list(self.items), ["A", "C"])
        self.assertEqual(len(self.items), 2)

    def test_move_to_front(self):
        self.items.insert_back("A")
        self.items.insert_back("B")
        last = self.items.insert_back("C")
        self.items.move_to_front(last)
        self.assertEqual(list(self.items), ["C", "A", "B"])
        self.items.move_to_front(last)  # 이미 맨 앞이어도 그대로 유지
        self.assertEqual(list(self.items), ["C", "A", "B"])
        self.assertEqual(self.items.back(), "B")

    def test_empty_list(self):
        self.assertIsNone(self.items.remove_front())
        self.assertIsNone(self.items.remove_back())
        self.assertIsNone(self.items.back())

    def test_removing_twice_is_rejected(self):
        node = self.items.insert_back("A")
        self.items.remove_node(node)
        with self.assertRaises(ValueError):
            self.items.remove_node(node)


class DynamicArrayTest(unittest.TestCase):
    def test_append_get_set_remove(self):
        array = DynamicArray()
        for value in "ABCD":
            array.append(value)
        array.set(0, "Z")
        self.assertEqual(array.get(0), "Z")
        self.assertEqual(array.remove(1), "B")
        self.assertEqual(list(array), ["Z", "C", "D"])
        self.assertEqual(array.pop(), "D")

    def test_capacity_doubles_when_full(self):
        array = DynamicArray()
        for i in range(8):
            array.append(i)
        self.assertEqual(array.capacity(), 8)
        array.append(8)
        self.assertEqual(array.capacity(), 16)
        self.assertEqual(list(array), list(range(9)))

    def test_index_out_of_range(self):
        array = DynamicArray()
        for index in (-1, 0):
            with self.assertRaises(IndexError):
                array.get(index)


if __name__ == "__main__":
    unittest.main()

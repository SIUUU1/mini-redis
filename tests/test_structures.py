"""자료구조 단위 테스트."""

import unittest

from mini_redis.structures.dynamic_array import DynamicArray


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

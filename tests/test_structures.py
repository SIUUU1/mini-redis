"""자료구조 단위 테스트."""

import random
import unittest

from mini_redis.structures.binary_search_tree import BinarySearchTree
from mini_redis.structures.binary_tree import BinaryTree
from mini_redis.structures.doubly_linked_list import DoublyLinkedList
from mini_redis.structures.dynamic_array import DynamicArray
from mini_redis.structures.hash_map import HashMap, hash_string
from mini_redis.structures.min_heap import MinHeap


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

    def test_insert_node_back_reuses_detached_node(self):
        other = DoublyLinkedList()
        node = self.items.insert_back("A")
        self.items.remove_node(node)
        self.assertIs(other.insert_node_back(node), node)  # 같은 노드 객체를 옮겨 붙인다
        self.assertEqual(list(other), ["A"])
        self.assertEqual(len(self.items), 0)
        with self.assertRaises(ValueError):  # 연결된 노드는 먼저 떼어 내야 한다
            self.items.insert_node_back(node)

    def test_current_node_can_be_removed_while_iterating(self):
        for value in "ABCDE":
            self.items.insert_back(value)
        for node in self.items.nodes():
            if node.data in ("B", "D"):
                self.items.remove_node(node)
        self.assertEqual(list(self.items), ["A", "C", "E"])


class HashMapTest(unittest.TestCase):
    def setUp(self):
        self.map = HashMap()

    def test_put_get_remove(self):
        self.map.put("a", 1)
        self.map.put("a", 2)  # 덮어쓰기
        self.assertEqual(self.map.get("a"), 2)
        self.assertEqual(self.map.size(), 1)
        self.assertTrue(self.map.remove("a"))
        self.assertFalse(self.map.remove("a"))
        self.assertFalse(self.map.contains("a"))
        self.assertIsNone(self.map.get("a"))

    def test_resize_when_load_factor_exceeds_075(self):
        for i in range(6):  # 6 / 8 = 0.75, 초과가 아니므로 그대로
            self.map.put("key{}".format(i), i)
        self.assertEqual(self.map.capacity(), 8)
        self.map.put("key6", 6)  # 7 / 8 = 0.875, 초과
        self.assertEqual(self.map.capacity(), 16)
        for i in range(7):  # 재해싱 이후에도 모두 조회된다
            self.assertEqual(self.map.get("key{}".format(i)), i)

    def test_resize_reuses_nodes_and_chains(self):
        # 내부 구조를 직접 확인한다: 확장 전의 노드와 체인 리스트 객체를 기억해 둔다.
        keys = ["key{}".format(i) for i in range(6)]
        for key in keys:
            self.map.put(key, key)
        nodes = [self.map._find_node(key, hash_string(key)) for key in keys]
        chains = [self.map._buckets[i] for i in range(8)]
        self.map.put("key6", "key6")  # 7 / 8 > 0.75 이므로 16칸으로 확장
        self.assertEqual(self.map.capacity(), 16)
        for key, node in zip(keys, nodes):  # 노드를 새로 만들지 않았다
            self.assertIs(self.map._find_node(key, hash_string(key)), node)
        reused = 0
        for i in range(8):  # 옛 i번 체인에 남은 키가 있으면 그 리스트를 새 i번 버킷으로 쓴다
            if chains[i] is not None and self.map._buckets[i] is not None:
                self.assertIs(self.map._buckets[i], chains[i])
                reused += 1
        self.assertGreater(reused, 0)
        lengths = [len(chain) for chain in self.map._buckets if chain is not None]
        self.assertNotIn(0, lengths)  # 비어 버린 리스트는 남기지 않는다
        self.assertEqual(sum(lengths), 7)

    def test_colliding_keys_share_a_bucket(self):
        # 8로 나눈 나머지가 같은 키 4개를 골라 한 버킷에 몰아넣는다.
        colliding = []
        i = 0
        while len(colliding) < 4:
            key = "k{}".format(i)
            if hash_string(key) % 8 == 0:
                colliding.append(key)
            i += 1
        for key in colliding:
            self.map.put(key, key.upper())
        self.assertEqual(self.map.capacity(), 8)
        self.assertTrue(self.map.remove(colliding[1]))
        self.assertFalse(self.map.contains(colliding[1]))
        for key in (colliding[0], colliding[2], colliding[3]):
            self.assertEqual(self.map.get(key), key.upper())

    def test_many_keys(self):
        for i in range(2000):
            self.map.put("키{}".format(i), i)
        self.assertEqual(self.map.size(), 2000)
        self.assertEqual(sorted(self.map.keys()), sorted("키{}".format(i) for i in range(2000)))

    def test_hash_depends_on_order(self):
        self.assertNotEqual(hash_string("ab"), hash_string("ba"))


class MinHeapTest(unittest.TestCase):
    def setUp(self):
        self.heap = MinHeap()

    def test_pop_in_ascending_order(self):
        values = [5, 3, 8, 1, 9, 2, 3]
        for value in values:
            self.heap.push(value)
        self.assertEqual(self.heap.peek(), 1)
        self.assertEqual([self.heap.pop() for _ in values], sorted(values))
        self.assertIsNone(self.heap.pop())
        self.assertIsNone(self.heap.peek())

    def test_earliest_expiration_comes_first(self):
        self.heap.push((30.0, "a"))
        self.heap.push((10.0, "b"))
        self.heap.push((20.0, "c"))
        self.assertEqual(self.heap.peek(), (10.0, "b"))
        self.assertEqual(self.heap.size(), 3)

    def test_remove_any_node(self):
        generator = random.Random(0)
        for _ in range(200):
            values = [generator.randrange(50) for _ in range(20)]
            heap = MinHeap()
            nodes = [heap.push(value) for value in values]
            for index in generator.sample(range(20), 8):
                self.assertEqual(heap.remove_node(nodes[index]), values[index])
                values[index] = None
            expected = sorted(value for value in values if value is not None)
            self.assertEqual([heap.pop() for _ in expected], expected)

    def test_removing_twice_is_rejected(self):
        node = self.heap.push(1)
        self.heap.remove_node(node)
        with self.assertRaises(ValueError):
            self.heap.remove_node(node)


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


class BinaryTreeTest(unittest.TestCase):
    def test_traversals(self):
        #        1
        #      2   3
        #     4 5 6
        tree = BinaryTree.from_level_order([1, 2, 3, 4, 5, 6])
        self.assertEqual(list(tree.preorder()), [1, 2, 4, 5, 3, 6])
        self.assertEqual(list(tree.inorder()), [4, 2, 5, 1, 6, 3])
        self.assertEqual(list(tree.postorder()), [4, 5, 2, 6, 3, 1])
        self.assertEqual(list(tree.level_order()), [1, 2, 3, 4, 5, 6])

    def test_empty_tree(self):
        tree = BinaryTree()
        self.assertEqual(list(tree.preorder()), [])
        self.assertEqual(list(tree.inorder()), [])
        self.assertEqual(list(tree.postorder()), [])
        self.assertEqual(list(tree.level_order()), [])


class BinarySearchTreeTest(unittest.TestCase):
    def test_inorder_is_sorted_and_duplicates_are_ignored(self):
        tree = BinarySearchTree()
        for value in [50, 30, 70, 20, 40, 60, 80]:
            self.assertTrue(tree.insert(value))
        self.assertFalse(tree.insert(50))
        self.assertTrue(tree.contains(60))
        self.assertFalse(tree.contains(65))
        self.assertEqual(list(tree.inorder()), [20, 30, 40, 50, 60, 70, 80])

    def test_delete_leaf_one_child_two_children_and_root(self):
        tree = BinarySearchTree()
        for value in [50, 30, 70, 20, 40, 60, 80, 65]:
            tree.insert(value)
        remaining = [20, 30, 40, 50, 60, 65, 70, 80]
        for value in [20, 60, 70, 50]:  # 리프, 자식 1개, 자식 2개, 루트
            self.assertTrue(tree.delete(value))
            remaining.remove(value)
            self.assertEqual(list(tree.inorder()), remaining)
        self.assertFalse(tree.delete(999))

    def test_skewed_tree_does_not_hit_recursion_limit(self):
        tree = BinarySearchTree()
        for value in range(1500):
            tree.insert(value)
        self.assertEqual(list(tree.inorder()), list(range(1500)))
        self.assertEqual(len(tree.postorder()), 1500)


if __name__ == "__main__":
    unittest.main()

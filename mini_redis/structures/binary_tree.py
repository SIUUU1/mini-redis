"""이진 트리와 네 가지 순회 (보너스 3)."""

from .doubly_linked_list import DoublyLinkedList
from .dynamic_array import DynamicArray


class TreeNode:
    """이진 트리의 노드."""

    __slots__ = ("value", "left", "right")

    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


class BinaryTree:
    """이진 트리.

    전위/중위/후위 순회는 재귀 대신 스택(DynamicArray)을 직접 쓴다. 한쪽으로
    길게 치우친 트리에서도 파이썬 재귀 깊이 제한에 걸리지 않는다.
    모든 순회는 노드를 한 번씩 방문하므로 O(n)이다.
    """

    def __init__(self):
        self.root = None

    @classmethod
    def from_level_order(cls, values):
        """배열을 레벨 순서로 채운 완전 이진 트리를 만든다.

        힙과 같은 규칙(i의 자식 = 2i + 1, 2i + 2)으로 연결한다. 그래서
        힙의 내부 배열을 넘기면 그 힙이 나타내는 트리가 그대로 만들어진다.
        """
        nodes = DynamicArray()
        for value in values:
            nodes.append(TreeNode(value))
        for i in range(len(nodes)):
            if 2 * i + 1 < len(nodes):
                nodes.get(i).left = nodes.get(2 * i + 1)
            if 2 * i + 2 < len(nodes):
                nodes.get(i).right = nodes.get(2 * i + 2)
        tree = cls()
        if len(nodes) > 0:
            tree.root = nodes.get(0)
        return tree

    def preorder(self):
        """전위 순회: 루트 -> 왼쪽 -> 오른쪽."""
        result = DynamicArray()
        stack = DynamicArray()
        if self.root is not None:
            stack.append(self.root)
        while len(stack) > 0:
            node = stack.pop()
            result.append(node.value)
            # 스택은 나중에 넣은 것이 먼저 나오므로 오른쪽부터 넣는다.
            if node.right is not None:
                stack.append(node.right)
            if node.left is not None:
                stack.append(node.left)
        return result

    def inorder(self):
        """중위 순회: 왼쪽 -> 루트 -> 오른쪽."""
        result = DynamicArray()
        stack = DynamicArray()
        node = self.root
        while node is not None or len(stack) > 0:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            result.append(node.value)
            node = node.right
        return result

    def postorder(self):
        """후위 순회: 왼쪽 -> 오른쪽 -> 루트."""
        result = DynamicArray()
        stack = DynamicArray()  # (노드, 자식을 이미 스택에 넣었는지)
        if self.root is not None:
            stack.append((self.root, False))
        while len(stack) > 0:
            node, children_pushed = stack.pop()
            if children_pushed:
                result.append(node.value)
                continue
            stack.append((node, True))
            if node.right is not None:
                stack.append((node.right, False))
            if node.left is not None:
                stack.append((node.left, False))
        return result

    def level_order(self):
        """레벨 순회: 위에서 아래로, 같은 층은 왼쪽부터. 큐를 사용한다."""
        result = DynamicArray()
        queue = DoublyLinkedList()
        if self.root is not None:
            queue.insert_back(self.root)
        while len(queue) > 0:
            node = queue.remove_front()
            result.append(node.value)
            if node.left is not None:
                queue.insert_back(node.left)
            if node.right is not None:
                queue.insert_back(node.right)
        return result

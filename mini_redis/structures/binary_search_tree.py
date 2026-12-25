"""이진 탐색 트리 (보너스 4)."""

from .binary_tree import BinaryTree, TreeNode


class BinarySearchTree(BinaryTree):
    """왼쪽 자손 < 노드 < 오른쪽 자손을 유지하는 이진 트리.

    이 규칙 덕분에 BinaryTree에서 물려받은 inorder()가 정렬된 결과를 낸다.
    삽입/탐색/삭제는 트리 높이에 비례한다. 평균 O(log n)이고, 정렬된 순서로
    넣어 한쪽으로 치우치면 O(n)이다(균형은 맞추지 않는다).
    """

    def insert(self, value):
        """값을 추가한다. 이미 있으면 아무것도 하지 않고 False."""
        parent, node = self._find(value)
        if node is not None:
            return False
        new_node = TreeNode(value)
        if parent is None:
            self.root = new_node
        elif value < parent.value:
            parent.left = new_node
        else:
            parent.right = new_node
        return True

    def contains(self, value):
        """값이 있으면 True."""
        return self._find(value)[1] is not None

    def delete(self, value):
        """값을 제거한다. 없으면 False."""
        parent, node = self._find(value)
        if node is None:
            return False
        if node.left is not None and node.right is not None:
            # 자식이 둘이면 오른쪽 서브트리의 최솟값(후속자)을 가져온다.
            # 후속자는 왼쪽 자식이 없으므로 아래의 단순한 경우로 바뀐다.
            parent = node
            successor = node.right
            while successor.left is not None:
                parent = successor
                successor = successor.left
            node.value = successor.value
            node = successor
        child = node.left if node.left is not None else node.right
        self._replace_child(parent, node, child)
        return True

    def _find(self, value):
        """(부모, 노드)를 반환한다. 값이 없으면 노드는 None이다."""
        parent = None
        node = self.root
        while node is not None and node.value != value:
            parent = node
            node = node.left if value < node.value else node.right
        return parent, node

    def _replace_child(self, parent, old, new):
        """parent의 자식 old를 new로 바꾼다. parent가 None이면 old는 루트다."""
        if parent is None:
            self.root = new
        elif parent.left is old:
            parent.left = new
        else:
            parent.right = new

"""第 9 章的数据结构：单链表、二叉搜索树、图和 1D 动态规划。"""

from collections import deque


class Node:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def from_list(values):
    head = None
    for value in reversed(values):
        head = Node(value, head)
    return head


def to_list(head):
    values = []
    node = head
    while node is not None:
        values.append(node.value)
        node = node.next
    return values


def prepend(head, value):
    return Node(value, head)


def reverse(head):
    prev = None
    node = head
    while node is not None:
        next_node = node.next
        node.next = prev
        prev = node
        node = next_node
    return prev


class TreeNode:
    def __init__(self, price, item_id, left=None, right=None):
        self.price = price
        self.item_id = item_id
        self.left = left
        self.right = right


def bst_insert(root, price, item_id):
    if root is None:
        return TreeNode(price, item_id)
    if price < root.price:
        root.left = bst_insert(root.left, price, item_id)
    elif price > root.price:
        root.right = bst_insert(root.right, price, item_id)
    return root


def bst_search(root, price):
    node = root
    while node is not None:
        if price == node.price:
            return node.price, node.item_id
        if price < node.price:
            node = node.left
        else:
            node = node.right
    return None


def bst_contains(root, price):
    return bst_search(root, price) is not None


def build_bst(pairs):
    root = None
    for price, item_id in pairs:
        root = bst_insert(root, price, item_id)
    return root


def _inorder(node, order):
    if node is None:
        return
    _inorder(node.left, order)
    order.append((node.price, node.item_id))
    _inorder(node.right, order)


def inorder(root):
    order = []
    _inorder(root, order)
    return order


def _preorder(node, order):
    if node is None:
        return
    order.append((node.price, node.item_id))
    _preorder(node.left, order)
    _preorder(node.right, order)


def preorder(root):
    order = []
    _preorder(root, order)
    return order


def _postorder(node, order):
    if node is None:
        return
    _postorder(node.left, order)
    _postorder(node.right, order)
    order.append((node.price, node.item_id))


def postorder(root):
    order = []
    _postorder(root, order)
    return order


def level_order(root):
    if root is None:
        return []
    order = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        order.append((node.price, node.item_id))
        if node.left is not None:
            queue.append(node.left)
        if node.right is not None:
            queue.append(node.right)
    return order


def height(root):
    if root is None:
        return 0
    return 1 + max(height(root.left), height(root.right))


def build_graph(views):
    by_user = {}
    for user_id, item_id in views:
        if user_id not in by_user:
            by_user[user_id] = []
        by_user[user_id].append(item_id)

    graph = {}
    for _, item_id in views:
        graph[item_id] = set()

    for items in by_user.values():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                left = items[i]
                right = items[j]
                if left == right:
                    continue
                graph[left].add(right)
                graph[right].add(left)

    return {node: sorted(neighbors) for node, neighbors in sorted(graph.items())}


def bfs_order(graph, start):
    if start not in graph:
        raise ValueError(f"起点不在图中：{start}")
    visited = {start}
    queue = deque([start])
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbor in graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return order


def _dfs_visit(graph, node, visited, order):
    visited.add(node)
    order.append(node)
    for neighbor in graph[node]:
        if neighbor not in visited:
            _dfs_visit(graph, neighbor, visited, order)


def dfs_order(graph, start):
    if start not in graph:
        raise ValueError(f"起点不在图中：{start}")
    visited = set()
    order = []
    _dfs_visit(graph, start, visited, order)
    return order


def count_components(graph):
    visited = set()
    count = 0
    for node in graph:
        if node not in visited:
            count += 1
            _dfs_visit(graph, node, visited, [])
    return count


def max_gain(changes):
    if not changes:
        raise ValueError("changes 不能为空")
    best_ending = changes[0]
    best = changes[0]
    for change in changes[1:]:
        best_ending = max(change, best_ending + change)
        best = max(best, best_ending)
    return best


def max_gain_bruteforce(changes):
    if not changes:
        raise ValueError("changes 不能为空")
    best = changes[0]
    for start in range(len(changes)):
        total = 0
        for end in range(start, len(changes)):
            total += changes[end]
            best = max(best, total)
    return best

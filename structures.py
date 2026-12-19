from collections import deque

from models import Task


class TreeNode:
    def __init__(self, task):
        self.task = task
        self.children = []


def build_task_tree(tasks):
    nodes = {t.id: TreeNode(t) for t in tasks}
    roots = []
    for t in tasks:
        node = nodes[t.id]
        if t.parent_id in nodes:
            nodes[t.parent_id].children.append(node)
        else:
            roots.append(node)
    return roots

def count_all(node):
    total = 1
    for child in node.children:
        total += count_all(child)
    return total

def count_done(node):
    total = 1 if node.task.done else 0
    for child in node.children:
        total += count_done(child)
    return total

def tree_to_dict(node):
    data = node.task.to_dict()
    data["total"] = count_all(node)
    data["done_count"] = count_done(node)
    data["children"] = [tree_to_dict(c) for c in node.children]
    return data


class WorkQueue:
    def __init__(self):
        self.queue = deque()

    def enqueue(self, task_id):
        if task_id in self.queue:
            return False
        self.queue.append(task_id)
        return True

    def dequeue(self):
        if not self.queue:
            return None
        return self.queue.popleft()

    def to_list(self):
        return list(self.queue)

    def remove(self, task_id):
        if task_id in self.queue:
            self.queue.remove(task_id)


def build_graph(tasks):
    return {t.id: set(t.depends_on) for t in tasks}

def can_reach(graph, start, target, visited=None):
    if visited is None:
        visited = set()
    if start == target:
        return True
    visited.add(start)
    for nxt in graph.get(start, []):
        if nxt not in visited and can_reach(graph, nxt, target, visited):
            return True
    return False

def creates_cycle(graph, task_id, dep_id):
    return can_reach(graph, dep_id, task_id)

def work_order(graph):
    remaining = {tid: len([d for d in deps if d in graph]) for tid, deps in graph.items()}
    queue = deque([tid for tid, n in remaining.items() if n == 0])
    order = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for tid, deps in graph.items():
            if current in deps:
                remaining[tid] -= 1
                if remaining[tid] == 0:
                    queue.append(tid)
    return order

"""
# deque হলো Python-এর Standard library-র দুই মাথাওয়ালা লাইন। Queue বানাতে দ্রুত কাজ করে।
from collections import deque


# ---------- Tree: কাজ আর সাব-কাজের গাছ ----------

# গাছের একটা ডাল। ডালে থাকে একটা কাজ আর তার সাব-কাজগুলোর তালিকা।
class TreeNode:
    def __init__(self, task):
        self.task = task        # এই ডালের কাজ
        self.children = []      # এই কাজের সাব-কাজের ডাল, শুরুতে ফাঁকা


# সব কাজের তালিকা থেকে গাছ বানায়। parent_id দেখে কে কার সাব-কাজ বোঝা যায়।
# ফেরত দেয় সবচেয়ে ওপরের কাজগুলোর (যাদের বাবা নেই) তালিকা।
def build_task_tree(tasks):
    # প্রতিটা কাজের জন্য একটা ডাল বানিয়ে id দিয়ে খুঁজতে পারার মতো dictionary রাখছি
    nodes = {t.id: TreeNode(t) for t in tasks}
    roots = []                  # বাবা-ছাড়া কাজগুলো এখানে জমবে
    for t in tasks:
        node = nodes[t.id]
        if t.parent_id in nodes:
            # বাবা-কাজ আছে, তাই এই ডালকে বাবার সন্তান হিসেবে জুড়ে দিচ্ছি
            nodes[t.parent_id].children.append(node)
        else:
            # বাবা নেই, তাই এটা সবচেয়ে ওপরের কাজ
            roots.append(node)
    return roots


# Recursion: একটা কাজ আর তার নিচের সব সাব-কাজ মিলিয়ে মোট কয়টা, গুনে দেয়
def count_all(node):
    total = 1                               # নিজেকে গুনলাম
    for child in node.children:
        total += count_all(child)           # প্রতিটা সন্তানের জন্য একই কাজ, নিজেকেই ডাকছি
    return total                            # সন্তান না থাকলে লুপ চলে না, তাই recursion থামে


# Recursion: একই নিয়মে গুনে দেয় কয়টা কাজ শেষ হয়েছে
def count_done(node):
    total = 1 if node.task.done else 0      # নিজের কাজ শেষ হলে ১, নাহলে ০
    for child in node.children:
        total += count_done(child)
    return total


# Recursion: পুরো গাছকে dictionary বানায়, যাতে ব্রাউজারে JSON হিসেবে পাঠানো যায়
def tree_to_dict(node):
    data = node.task.to_dict()              # কাজের নিজের তথ্য
    data["total"] = count_all(node)         # এই ডালের নিচে মোট কাজ
    data["done_count"] = count_done(node)   # তার মধ্যে শেষ হওয়া কাজ
    # list comprehension দিয়ে প্রতিটা সন্তানের জন্য নিজেকেই ডাকছি
    data["children"] = [tree_to_dict(c) for c in node.children]
    return data


# ---------- Queue: আজকের কাজের লাইন ----------

# আগে লাইনে এলে আগে সেবা (FIFO)। দোকানের লাইনের মতো।
class WorkQueue:
    def __init__(self):
        self.queue = deque()        # খালি লাইন

    # কাজের id লাইনের শেষে দাঁড় করায়। আগে থেকে লাইনে থাকলে আবার বসায় না।
    def enqueue(self, task_id):
        if task_id in self.queue:
            return False
        self.queue.append(task_id)
        return True

    # লাইনের সামনের কাজটা বের করে আনে। লাইন ফাঁকা থাকলে None।
    def dequeue(self):
        if not self.queue:
            return None
        return self.queue.popleft()     # popleft বাঁ দিক থেকে, মানে সবার আগের জনকে

    # লাইনের সব id একটা সাধারণ তালিকা হিসেবে দেয়
    def to_list(self):
        return list(self.queue)

    # একটা কাজ মুছে গেলে তাকে লাইন থেকেও সরিয়ে দেয়
    def remove(self, task_id):
        if task_id in self.queue:
            self.queue.remove(task_id)


# ---------- Graph: কাজের নির্ভরতা ----------

# graph বানায়। প্রতিটা কাজের id-র পাশে তার আগে শেষ করতে হবে এমন কাজের id-এর সেট।
# যেমন {3: {1, 2}} মানে ৩ নম্বর কাজ শুরুর আগে ১ আর ২ শেষ হতে হবে।
def build_graph(tasks):
    return {t.id: set(t.depends_on) for t in tasks}


# Recursion + DFS: start থেকে নির্ভরতার পথ ধরে ধরে target-এ পৌঁছানো যায় কি না দেখে
def can_reach(graph, start, target, visited=None):
    if visited is None:
        visited = set()                 # যেসব কাজ দেখা হয়ে গেছে, আবার দেখব না
    if start == target:
        return True                     # পৌঁছে গেছি
    visited.add(start)
    for nxt in graph.get(start, []):    # start যেসব কাজের ওপর নির্ভর করে
        if nxt not in visited and can_reach(graph, nxt, target, visited):
            return True
    return False


# task_id কাজকে dep_id কাজের ওপর নির্ভরশীল করলে চক্র হবে কি না বলে।
# চক্র মানে ক খ-এর জন্য অপেক্ষা করে, খ আবার ক-এর জন্য। তাহলে কোনোটাই শুরু হবে না।
def creates_cycle(graph, task_id, dep_id):
    # dep_id যদি আগে থেকেই (সরাসরি বা ঘুরিয়ে) task_id-র ওপর নির্ভর করে, তাহলে চক্র
    return can_reach(graph, dep_id, task_id)


# Kahn-এর পদ্ধতি (BFS + Queue): কোন ক্রমে কাজ করলে সব নির্ভরতা মানা হয়, সেই ক্রম দেয়
def work_order(graph):
    # প্রতিটা কাজের কয়টা নির্ভরতা বাকি, তার হিসাব
    remaining = {tid: len([d for d in deps if d in graph]) for tid, deps in graph.items()}
    # যাদের কোনো নির্ভরতা নেই, তারা আগে শুরু করতে পারে
    queue = deque([tid for tid, n in remaining.items() if n == 0])
    order = []
    while queue:
        current = queue.popleft()       # লাইনের সামনের কাজ
        order.append(current)
        # current শেষ হলো, তাই যারা current-এর জন্য অপেক্ষা করছিল তাদের হিসাব কমছে
        for tid, deps in graph.items():
            if current in deps:
                remaining[tid] -= 1
                if remaining[tid] == 0:
                    queue.append(tid)   # এখন তার সব নির্ভরতা শেষ, লাইনে দাঁড়াক
    return order
"""

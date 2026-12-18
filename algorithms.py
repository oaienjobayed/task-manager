import numbers
import time
import random
from unittest import result


def linear_search(items, target):
    for i, value in enumerate(items):
        if value == target:
            return i
    return -1


def binary_search(items, target):
    low = 0
    high = len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        elif items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return  -1


def merge_sort(items, key=lambda x: x):
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    return _merge(left, right, key)


def _merge(left, right, key):
    result = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result

def compare_speed(size=200000):
    numbers = list(range(size))
    target = size - 1

    start = time.perf_counter()
    linear_search(numbers, target)
    linear_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    binary_search(numbers, target)
    binary_ms = (time.perf_counter() - start) * 1000

    messy = [random.randint(0, 1000000) for _ in range(20000)]

    start = time.perf_counter()
    merge_sort(messy)
    merge_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    sorted(messy)
    builtin_ms = (time.perf_counter() - start) * 1000

    return  {
        "size": size,
        "linear_ms": round(linear_ms, 3),
        "binary_ms": round(binary_ms, 5),
        "merge_ms": round(merge_ms, 3),
        "builtin_ms": round(builtin_ms, 3),
    }


class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class LinkedList:
    def __init__(self):
        self.head = None

    def add_first(self, data):
        node = Node(data)
        node.next = self.head
        self.head = node

    def to_list(self, limit=None):
        items = []
        current = self.head

        while current and (limit is None or len(items) < limit):
            items.append(current.data)
            current = current.next
        return items

if __name__ == "__main__":
    print(merge_sort([5, 2, 9, 1]))             # সাজানো: [1, 2, 5, 9]
    print(binary_search([1, 2, 5, 9], 5))       # 5 আছে ২ নম্বর ঘরে
    print(merge_sort(["গ", "ক", "খ"]))          # বাংলা অক্ষরও সাজাতে পারে কি না
    print(compare_speed())                      # গতির তুলনা

    history = LinkedList()
    history.add_first("কাজ যোগ: রিপোর্ট")
    history.add_first("কাজ মোছা: পুরনো কাজ")
    print(history.to_list())                    # নতুনটা আগে আসার কথা

"""
import time     # কোড কত সময় নিল মাপার Standard library
import random   # এলোমেলো সংখ্যা বানানোর Standard library


# Linear search: প্রথম ঘর থেকে একটা একটা করে দেখে যায়
def linear_search(items, target):
    # enumerate একসঙ্গে ঘরের নম্বর (i) আর ভেতরের মান (value) দেয়
    for i, value in enumerate(items):
        if value == target:
            return i      # পেয়ে গেলে ঘরের নম্বর ফেরত
    return -1             # শেষ পর্যন্ত না পেলে -1


# Binary search: তালিকা আগে থেকে সাজানো থাকতে হবে।
# প্রতিবার মাঝখানে দেখে অর্ধেক বাদ দেয়, তাই অনেক দ্রুত।
def binary_search(items, target):
    low = 0                      # খোঁজার সীমার শুরু
    high = len(items) - 1        # খোঁজার সীমার শেষ
    while low <= high:           # সীমা শেষ না হওয়া পর্যন্ত চলবে
        mid = (low + high) // 2  # মাঝের ঘর। // মানে ভাগফলের পূর্ণ অংশ।
        if items[mid] == target:
            return mid           # মাঝেই পেয়ে গেলাম
        elif items[mid] < target:
            low = mid + 1        # মাঝের মান ছোট, তাই বাঁ দিকের অর্ধেক বাদ
        else:
            high = mid - 1       # মাঝের মান বড়, তাই ডান দিকের অর্ধেক বাদ
    return -1                    # সীমা শেষ, পাওয়া যায়নি


# Merge sort: তালিকা ভেঙে ছোট করে, তারপর সাজিয়ে জোড়া লাগায়।
# এটা Recursion, কারণ ফাংশন নিজেকেই নিজে ডাকছে।
# key মানে কোন ঘর ধরে সাজাবে। ডিফল্ট Lambda মানটাই ধরে।
def merge_sort(items, key=lambda x: x):
    # একটা বা শূন্য ঘর থাকলে সাজানোর কিছু নেই। এটাই recursion থামার শর্ত।
    if len(items) <= 1:
        return items
    mid = len(items) // 2                  # তালিকার মাঝখান
    left = merge_sort(items[:mid], key)    # বাঁ অর্ধেক সাজাও (নিজেকেই ডাকছি)
    right = merge_sort(items[mid:], key)   # ডান অর্ধেক সাজাও (নিজেকেই ডাকছি)
    return _merge(left, right, key)        # সাজানো দুই অর্ধেক জোড়া লাগাও


# দুটো সাজানো তালিকাকে একটা সাজানো তালিকায় মেশায়
def _merge(left, right, key):
    result = []        # মেশানো ফলাফল জমবে এখানে
    i = 0              # বাঁ তালিকায় কোথায় আছি
    j = 0              # ডান তালিকায় কোথায় আছি
    while i < len(left) and j < len(right):
        # দুই তালিকার সামনের দুটো মান তুলনা করে ছোটটা আগে নিচ্ছি
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    # এক তালিকা শেষ হলে অন্যটার বাকি অংশ সোজা জুড়ে দিচ্ছি
    result.extend(left[i:])
    result.extend(right[j:])
    return result


# Time complexity মাপার ফাংশন। দুই search আর দুই sort-এর গতি তুলনা করে।
def compare_speed(size=200000):
    numbers = list(range(size))    # ০ থেকে size-১ পর্যন্ত সাজানো সংখ্যা
    target = size - 1              # সবচেয়ে খারাপ ক্ষেত্র: খোঁজার জিনিস একদম শেষে

    start = time.perf_counter()    # ঘড়ি চালু
    linear_search(numbers, target)
    linear_ms = (time.perf_counter() - start) * 1000    # সেকেন্ডকে মিলিসেকেন্ডে বদলাচ্ছি

    start = time.perf_counter()
    binary_search(numbers, target)
    binary_ms = (time.perf_counter() - start) * 1000

    # sort-এর তুলনার জন্য ২০ হাজার এলোমেলো সংখ্যা
    messy = [random.randint(0, 1000000) for _ in range(20000)]

    start = time.perf_counter()
    merge_sort(messy)              # আমাদের লেখা merge sort
    merge_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    sorted(messy)                  # Python-এর বানানো sorted (C ভাষায় লেখা, তাই দ্রুত)
    builtin_ms = (time.perf_counter() - start) * 1000

    return {
        "size": size,
        "linear_ms": round(linear_ms, 3),
        "binary_ms": round(binary_ms, 5),
        "merge_ms": round(merge_ms, 3),
        "builtin_ms": round(builtin_ms, 3),
    }


# Linked list-এর একটা ঘর। ঘরে থাকে তথ্য আর পরের ঘরের ঠিকানা।
class Node:
    def __init__(self, data):
        self.data = data    # ঘরের তথ্য
        self.next = None    # পরের ঘর, শুরুতে কিছু নেই


# Linked list: ঘরগুলো একটার পর একটা ঠিকানা দিয়ে জোড়া
class LinkedList:
    def __init__(self):
        self.head = None    # প্রথম ঘর। শুরুতে তালিকা ফাঁকা।

    # নতুন ঘর সবার আগে বসায়, তাই সবচেয়ে নতুন কাজ আগে আসে
    def add_first(self, data):
        node = Node(data)       # নতুন ঘর বানালাম
        node.next = self.head   # নতুন ঘরের পরের ঘর হলো আগের প্রথম ঘর
        self.head = node        # এখন নতুন ঘরই প্রথম ঘর

    # head থেকে শুরু করে next ধরে ধরে সব ঘর ঘুরে একটা সাধারণ তালিকা বানায়
    def to_list(self, limit=None):
        items = []
        current = self.head     # প্রথম ঘর থেকে শুরু
        # ঘর থাকা পর্যন্ত, আর limit দিলে তার বেশি না
        while current and (limit is None or len(items) < limit):
            items.append(current.data)
            current = current.next    # পরের ঘরে যাচ্ছি
        return items
"""

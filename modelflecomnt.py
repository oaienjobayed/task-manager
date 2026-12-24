"""
from datetime import date  # Standard library: তারিখ নিয়ে কাজ করার মডিউল থেকে date আনছি

from storage import load_tasks, save_tasks  # storage.py থেকে ফাইল পড়া আর ফাইলে সেভ করার ফাংশন
from algorithms import LinkedList, binary_search, merge_sort  # ইতিহাসের Linked list, Binary search, Merge sort
from structures import (WorkQueue, build_task_tree, tree_to_dict,  # আজকের লাইন (Queue), কাজের গাছ (Tree), গাছকে dictionary করা
                        build_graph, creates_cycle, work_order)  # নির্ভরতার Graph, চক্র ধরা, করার ক্রম বের করা


class Task:  # একটা কাজ কেমন হবে তার নকশা। এটাই OOP-এর class।
    def __init__(self, task_id, title, deadline, priority,  # নতুন Task অবজেক্ট বানালেই এই ফাংশন নিজে চলে
                 done=False, parent_id=None, depends_on=None):  # শেষ তিনটা না দিলে ডিফল্ট মান বসবে
        self.id = task_id  # প্রতিটা কাজের আলাদা নম্বর
        self.title = title  # কাজের নাম
        self.deadline = deadline  # ডেডলাইন, "2026-12-31" আকারের লেখা
        self.priority = priority  # অগ্রাধিকার: "high", "medium" বা "low"
        self.done = done  # কাজ শেষ হলে True, নাহলে False
        self.parent_id = parent_id  # সাব-কাজ হলে বাবা-কাজের id (Tree-তে লাগে), নাহলে None
        # তালিকা না দিলে নতুন খালি তালিকা বসাচ্ছি। সরাসরি [] ডিফল্ট দিলে সব Task একই তালিকা ভাগ করে নিত।
        self.depends_on = depends_on if depends_on is not None else []  # এই কাজের আগে যেসব কাজ শেষ হতে হবে তাদের id (Graph-এ লাগে)

    def is_overdue(self):  # ডেডলাইন পেরিয়ে গেছে কি না জানায়
        if self.done:  # কাজ শেষ হয়ে থাকলে
            return False  # শেষ কাজ কখনো "দেরি" ধরা হবে না
        return date.fromisoformat(self.deadline) < date.today()  # লেখা তারিখকে date বানিয়ে আজকের তারিখের সঙ্গে তুলনা, আগের হলে True

    def to_dict(self):  # Task অবজেক্টকে dictionary বানায়, কারণ JSON ফাইল আর API শুধু dictionary বোঝে
        return {  # নিচের চাবি-মান জোড়াগুলো নিয়ে একটা dictionary ফেরত দিচ্ছি
            "id": self.id,  # কাজের নম্বর
            "title": self.title,  # কাজের নাম
            "deadline": self.deadline,  # ডেডলাইন
            "priority": self.priority,  # অগ্রাধিকার
            "done": self.done,  # শেষ হয়েছে কি না
            "parent_id": self.parent_id,  # বাবা-কাজের id
            "depends_on": self.depends_on,  # নির্ভরতার id-র তালিকা
            "overdue": self.is_overdue(),  # দেরি হয়েছে কি না, ফ্রন্টএন্ড এটা দেখে তারিখ লাল করে
        }

    @staticmethod  # এই ফাংশন কোনো একটা Task-এর নয়, ক্লাসের সাধারণ সহায়ক। তাই self লাগে না।
    def from_dict(data):  # ফাইল থেকে পড়া dictionary-কে আবার Task অবজেক্ট বানায় (to_dict-এর উল্টো)
        return Task(  # নতুন Task বানিয়ে ফেরত দিচ্ছি
            data["id"], data["title"], data["deadline"], data["priority"],  # এই চারটা অবশ্যই থাকতে হবে, না থাকলে এরর
            data.get("done", False),  # .get দিলে চাবি না থাকলে ডিফল্ট (False) নেয়, প্রোগ্রাম ভাঙে না
            data.get("parent_id"),  # চাবি না থাকলে None
            data.get("depends_on", []),  # চাবি না থাকলে খালি তালিকা
        )


PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}  # অগ্রাধিকারের ক্রম। ছোট সংখ্যা মানে আগে আসবে, সাজানোর সময় লাগে।


class TaskManager:  # সব কাজ সামলানোর ক্লাস: যোগ, মোছা, খোঁজা, সাজানো, আনডু সব এখানে
    def __init__(self):  # TaskManager বানালে একবার চলে
        self.tasks = [Task.from_dict(d) for d in load_tasks()]  # ফাইলের প্রতিটা dictionary থেকে একটা করে Task বানাচ্ছি (list comprehension)
        self.undo_stack = []  # আনডুর জন্য Stack, শেষে করা কাজ সবার ওপরে জমে
        self.history = LinkedList()  # Linked list: কাজের ইতিহাস, নতুনটা আগে
        self.queue = WorkQueue()  # Queue: আজকের কাজের লাইন

    def _save(self):  # সব কাজ ফাইলে সেভ করে। নামের শুরুতে _ মানে এটা ভেতরের ব্যবহারের জন্য।
        save_tasks([t.to_dict() for t in self.tasks])  # প্রতিটা Task-কে dictionary বানিয়ে তালিকাসহ ফাইলে লিখছি

    def _next_id(self):  # নতুন কাজের জন্য পরের id বের করে
        return max((t.id for t in self.tasks), default=0) + 1  # সবচেয়ে বড় id-র সঙ্গে ১ যোগ, তালিকা ফাঁকা হলে default=0 তাই প্রথম id ১

    def _find(self, task_id):  # id দিয়ে একটা কাজ খুঁজে বের করে
        for task in self.tasks:  # প্রতিটা কাজ একটা একটা করে দেখছি
            if task.id == task_id:  # id মিলে গেলে
                return task  # কাজটা ফেরত দিলাম
        return None  # পুরো তালিকায় না পেলে None

    def add_task(self, title, deadline, priority, parent_id=None, depends_on=None):  # নতুন কাজ যোগ করে। parent_id দিলে সাব-কাজ, depends_on দিলে নির্ভরতা।
        if priority not in PRIORITY_RANK:  # অগ্রাধিকার high, medium, low ছাড়া অন্য কিছু হলে
            raise ValueError("অগ্রাধিকার ঠিক নেই")  # ভুল জানিয়ে থামিয়ে দিচ্ছি
        try:  # নিচের লাইন এরর দিতে পারে, তাই ধরার জন্য প্রস্তুত
            date.fromisoformat(deadline)  # তারিখ YYYY-MM-DD আকারে না থাকলে (বা ফাঁকা হলে) এই লাইনেই এরর
        except (TypeError, ValueError):  # ফাঁকা হলে TypeError, ভুল আকার হলে ValueError
            raise ValueError("ডেডলাইন বেছে নিন")  # বোঝার মতো বাংলা মেসেজ দিয়ে আবার ছুড়ছি
        if parent_id is not None and self._find(parent_id) is None:  # বাবা-কাজ দেওয়া হয়েছে, কিন্তু সেই কাজ নেই
            raise ValueError("এই বাবা-কাজটা নেই")  # ভুল জানালাম
        depends_on = depends_on or []  # None এলে খালি তালিকা বানিয়ে নিলাম
        missing = [d for d in depends_on if self._find(d) is None]  # যেসব নির্ভরতার কাজ খুঁজে পাওয়া যায় না, তাদের তালিকা (list comprehension)
        if missing:  # তালিকায় কিছু থাকলে মানে নির্ভরতার কাজ নেই
            raise ValueError("নির্ভরতার কাজটা নেই")  # ভুল জানালাম
        task = Task(self._next_id(), title, deadline, priority,  # নতুন id দিয়ে Task বানাচ্ছি
                    False, parent_id, depends_on)  # নতুন কাজ শেষ নয়, তাই done=False
        self.tasks.append(task)  # কাজটা তালিকার শেষে যোগ
        self.undo_stack.append(("add", task.id))  # Stack-এ মনে রাখলাম: "add" হয়েছে, কোন id
        self.history.add_first(f"কাজ যোগ: {title}")  # ইতিহাসের Linked list-এর সামনে লিখলাম
        self._save()  # ফাইলে সেভ
        return task  # নতুন কাজটা ফেরত দিলাম

    def delete_task(self, task_id):  # id দিয়ে কাজ মোছে। মুছতে পারলে True, না পেলে False।
        task = self._find(task_id)  # কাজটা খুঁজলাম
        if task is None:  # না পেলে
            return False  # মোছা গেল না
        self.tasks.remove(task)  # তালিকা থেকে সরালাম
        self.undo_stack.append(("delete", task))  # পুরো Task-টাই Stack-এ রাখছি, যাতে আনডুতে ফিরিয়ে আনা যায়
        self.queue.remove(task_id)  # আজকের লাইনে থাকলে সেখান থেকেও সরাও
        self.history.add_first(f"কাজ মোছা: {task.title}")  # ইতিহাসে লিখলাম
        self._save()  # ফাইলে সেভ
        return True  # মোছা সফল

    def toggle_done(self, task_id):  # টিক দেয় বা তোলে। নির্ভরতার কাজ বাকি থাকলে টিক দিতে দেয় না।
        task = self._find(task_id)  # কাজটা খুঁজলাম
        if task is None:  # না পেলে
            return False  # কিছু করার নেই
        if not task.done and self.is_blocked(task):  # এখন শেষ নয়, অথচ আগের কাজ বাকি, মানে শেষ করতে যাওয়া ভুল
            raise ValueError("আগে নির্ভরতার কাজ শেষ করুন")  # আটকে দিলাম
        task.done = not task.done  # True হলে False, False হলে True
        self.undo_stack.append(("toggle", task_id))  # Stack-এ মনে রাখলাম, আনডুতে আবার উল্টানো হবে
        self.history.add_first(f"টিক বদল: {task.title}")  # ইতিহাসে লিখলাম
        self._save()  # ফাইলে সেভ
        return True  # সফল

    def search(self, query):  # নাম মিলিয়ে কাজ খোঁজে
        query = query.lower()  # ছোট হাতের অক্ষর করে নিলাম, যাতে বড়-ছোট নিয়ে সমস্যা না হয়
        return [t for t in self.tasks if query in t.title.lower()]  # যে কাজের নামের ভেতরে লেখাটা আছে (in), শুধু সেগুলো রাখছি

    def filter_tasks(self, tasks, mode):  # শেষ বা বাকি কাজ ছেঁকে দেখায়
        if mode == "todo":  # বাকি কাজ চাইলে
            return [t for t in tasks if not t.done]  # যেগুলো শেষ হয়নি
        if mode == "done":  # শেষ কাজ চাইলে
            return [t for t in tasks if t.done]  # যেগুলো শেষ হয়েছে
        return tasks  # অন্য কিছু হলে ("all") সব কাজই ফেরত

    def sort_tasks(self, tasks, key):  # কাজ সাজায়। কোন ঘর ধরে সাজাবে সেটা Lambda দিয়ে ঠিক হয়।
        keys = {  # নাম অনুযায়ী Lambda-র তালিকা
            "deadline": lambda t: t.deadline,  # ডেডলাইন ধরে। "2026-12-31" লেখা অক্ষর হিসেবে সাজালেও তারিখের ক্রমেই সাজে।
            "priority": lambda t: (PRIORITY_RANK[t.priority], t.deadline),  # আগে অগ্রাধিকারের সংখ্যা, সমান হলে ডেডলাইন (দুই মান একসঙ্গে = tuple)
            "title": lambda t: t.title,  # নাম ধরে
        }
        return sorted(tasks, key=keys[key])  # keys[key] দিয়ে ঠিক Lambda বেছে sorted-কে দিচ্ছি

    def undo(self):  # শেষ কাজটা ফেরত নেয় (Stack-এর pop)
        if not self.undo_stack:  # Stack ফাঁকা হলে
            return False  # আনডু করার কিছু নেই
        action, data = self.undo_stack.pop()  # সবার ওপরের কাজটা বের করলাম (LIFO)
        if action == "add":  # শেষ কাজ ছিল "যোগ করা"
            self.tasks = [t for t in self.tasks if t.id != data]  # ওই id বাদ দিয়ে বাকিগুলো রাখলাম
        elif action == "delete":  # শেষ কাজ ছিল "মোছা"
            self.tasks.append(data)  # মোছা Task ফিরিয়ে আনলাম
        else:  # শেষ কাজ ছিল "টিক বদল"
            task = self._find(data)  # কাজটা খুঁজলাম
            task.done = not task.done  # টিক আবার উল্টে দিলাম
        self.history.add_first("আনডু করা হলো")  # ইতিহাসে লিখলাম (else-এর বাইরে, তাই তিন ক্ষেত্রেই চলে)
        self._save()  # ফাইলে সেভ
        return True  # আনডু সফল

    def is_blocked(self, task):  # নির্ভরতার কাজ কি এখনো বাকি? বাকি থাকলে এই কাজ "আটকে আছে"।
        pending = [d for d in task.depends_on  # নির্ভরতার প্রতিটা id-র মধ্যে থেকে
                   if self._find(d) is not None and not self._find(d).done]  # যে কাজ আছে অথচ শেষ হয়নি, শুধু সেগুলো
        return len(pending) > 0 and not task.done  # বাকি কাজ থাকলে, আর নিজে শেষ না হলে True

    def describe(self, task):  # Task-এর তথ্যের সঙ্গে "আটকে আছে কি না" জুড়ে ফ্রন্টএন্ডের জন্য dictionary বানায়
        data = task.to_dict()  # সাধারণ তথ্যের dictionary
        data["blocked"] = self.is_blocked(task)  # তার সঙ্গে নতুন একটা চাবি যোগ
        return data  # ফেরত দিলাম

    def find_by_deadline(self, deadline):  # Binary search দিয়ে ডেডলাইন মিলিয়ে কাজ খোঁজে
        ordered = merge_sort(self.tasks, key=lambda t: t.deadline)  # Binary search-এর জন্য আগে সাজাতে হয়, তাই নিজের merge_sort আর Lambda
        dates = [t.deadline for t in ordered]  # শুধু তারিখগুলোর আলাদা তালিকা, যার ওপর খোঁজা হবে
        i = binary_search(dates, deadline)  # তারিখটা কোন ঘরে আছে, না পেলে -1
        if i == -1:  # না পেলে
            return []  # খালি তালিকা
        left = right = i  # দুটো সীমাই পাওয়া ঘর থেকে শুরু
        while left > 0 and dates[left - 1] == deadline:  # বাঁ পাশের ঘরেও একই তারিখ থাকলে
            left -= 1  # বাঁয়ে এক ঘর সরলাম
        while right < len(dates) - 1 and dates[right + 1] == deadline:  # ডান পাশের ঘরেও একই তারিখ থাকলে
            right += 1  # ডানে এক ঘর সরলাম
        return ordered[left:right + 1]  # একই তারিখের সব কাজ কেটে ফেরত দিলাম

    def task_tree(self):  # Tree: কাজ আর সাব-কাজের গাছ বানায়
        roots = build_task_tree(self.tasks)  # যাদের বাবা নেই সেই সবচেয়ে ওপরের কাজগুলো, প্রত্যেকের নিচে সাব-কাজ জোড়া
        return [tree_to_dict(r) for r in roots]  # প্রতিটা গাছকে (Recursion দিয়ে) dictionary বানিয়ে তালিকা ফেরত

    def add_dependency(self, task_id, dep_id):  # Graph: task_id কাজকে dep_id কাজের ওপর নির্ভরশীল করে
        task = self._find(task_id)  # যে কাজ অপেক্ষা করবে
        dep = self._find(dep_id)  # যে কাজের জন্য অপেক্ষা করবে
        if task is None or dep is None:  # দুটোর একটাও না পেলে
            raise ValueError("কাজটা পাওয়া যায়নি")  # ভুল জানালাম
        if task_id == dep_id:  # একই কাজ নিজের ওপর নির্ভর করতে চাইলে
            raise ValueError("একটা কাজ নিজের ওপর নির্ভর করতে পারে না")  # ভুল জানালাম
        if dep_id in task.depends_on:  # এই নির্ভরতা আগেই দেওয়া থাকলে
            raise ValueError("এই নির্ভরতা আগেই আছে")  # ভুল জানালাম
        if creates_cycle(build_graph(self.tasks), task_id, dep_id):  # Graph বানিয়ে দেখছি এতে চক্র (ক→খ→ক) হয় কি না
            raise ValueError("এতে চক্র তৈরি হবে, তাই করা যাবে না")  # চক্র হলে কোনো কাজই শুরু হতো না, তাই আটকালাম
        task.depends_on.append(dep_id)  # সব ঠিক, নির্ভরতা যোগ করলাম
        self.history.add_first(f"নির্ভরতা: {task.title} শুরুর আগে {dep.title}")  # ইতিহাসে লিখলাম
        self._save()  # ফাইলে সেভ

    def work_order(self):  # Graph + Queue: কোন ক্রমে কাজ করলে সব নির্ভরতা মানা হয়
        ids = work_order(build_graph(self.tasks))  # structures.py-র ফাংশন ক্রমানুসারে id-র তালিকা দেয়
        return [self._find(i) for i in ids]  # প্রতিটা id থেকে Task বের করে তালিকা ফেরত

    def queue_add(self, task_id):  # Queue: আজকের লাইনে কাজ দাঁড় করায়
        task = self._find(task_id)  # কাজটা খুঁজলাম
        if task is None:  # না পেলে
            raise ValueError("কাজটা পাওয়া যায়নি")  # ভুল জানালাম
        if not self.queue.enqueue(task_id):  # লাইনে বসাতে না পারলে (আগে থেকেই আছে)
            raise ValueError("কাজটা আগেই লাইনে আছে")  # ভুল জানালাম
        self.history.add_first(f"লাইনে দেওয়া: {task.title}")  # ইতিহাসে লিখলাম

    def queue_next(self):  # Queue: লাইনের সামনের কাজ বের করে আনে (যে আগে এসেছে সে আগে)
        task_id = self.queue.dequeue()  # সামনের id বের করলাম, লাইন ফাঁকা হলে None
        if task_id is None:  # লাইন ফাঁকা হলে
            raise ValueError("লাইন ফাঁকা")  # ভুল জানালাম
        task = self._find(task_id)  # id থেকে Task খুঁজলাম
        if task is not None:  # কাজটা এখনো থাকলে
            self.history.add_first(f"শুরু করা: {task.title}")  # ইতিহাসে লিখলাম
        return task  # কাজটা ফেরত দিলাম

    def queue_tasks(self):  # লাইনের কাজগুলো পূর্ণ Task অবজেক্ট হিসেবে দেয়
        found = [self._find(i) for i in self.queue.to_list()]  # লাইনের প্রতিটা id থেকে Task খুঁজছি
        return [t for t in found if t is not None]  # মুছে যাওয়া কাজ (None) বাদ দিয়ে ফেরত
"""
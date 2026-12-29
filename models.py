#models.py (OOP, datetime)
#datetime হলো Python-এর Standard library। তারিখ নিয়ে কাজ করতে লাগে।
from datetime import date

from werkzeug.debug.repr import missing

# storage.py থেকে ফাইল পড়া আর লেখার ফাংশন দুটো আনছি
from storage import load_tasks, save_tasks
# আমাদের বানানো algorithm আর structure ফাইল থেকে যা যা লাগবে
from algorithms import LinkedList, binary_search, merge_sort
from structures import (WorkQueue, build_task_tree, tree_to_dict,
                        build_graph, creates_cycle, work_order)

## একটা কাজ (Task) কেমন হবে, তার নকশা। এটাই OOP-এর class।
class Task:
     ## __init__ চলে যখন নতুন Task অবজেক্ট বানানো হয়। এখানে কাজের সব তথ্য রাখা হয়।
    def __init__(self, task_id, title, deadline, priority,
                 done=False, parent_id=None, depends_on=None):
        self.id = task_id                #প্রতিটা কাজের আলাদা নম্বর
        self.title = title                #কাজের নাম
        self.deadline = deadline          #ডেডলাইন, "2026-12-31" এরকম লেখা
        self.priority = priority           #"high", "medium" বা "low"
        self.done = done                   # কাজ শেষ হলে True
        self.parent_id = parent_id          #সাব-টাস্ক হলে বাবা-কাজের id (পরে Tree-তে লাগবে)
     # depends_on মানে এই কাজের আগে কোন কোন কাজ শেষ করতে হবে (পরে Graph-এ লাগবে)
     # তালিকা সরাসরি ডিফল্ট মানে না দিয়ে None দিয়েছি, কারণ Python-এ ডিফল্ট তালিকা সবাই ভাগ করে নেয়
        self.depends_on = depends_on if depends_on is not None else []

    # ডেডলাইন পেরিয়ে গেছে কি না জানায়। True বা False ফেরত দেয়।
    def is_overdue(self):
        # শেষ হয়ে যাওয়া কাজ কখনো "দেরি" ধরা হবে না
        if self.done:
            return False
        # লেখা তারিখকে date অবজেক্টে বদলে আজকের তারিখের সঙ্গে তুলনা করছি
        return date.fromisoformat(self.deadline) < date.today()

    # Task অবজেক্টকে dictionary বানায়, কারণ JSON ফাইল আর API শুধু dictionary বোঝে
    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "deadline": self.deadline,
            "priority": self.priority,
            "done": self.done,
            "parent_id": self.parent_id,
            "depends_on": self.depends_on,
            "overdue": self.is_overdue(), # ফ্রন্টএন্ড এটা দেখে লাল রং দেয়
        }

     # @staticmethod মানে এই ফাংশন কোনো একটা Task-এর নয়, ক্লাসের সাধারণ সহায়ক
     # ফাইল থেকে পড়া dictionary-কে আবার Task অবজেক্ট বানায়
    @staticmethod
    def from_dict(data):
      return Task(
       data["id"], data["title"], data["deadline"], data["priority"],
        data.get("done", False),       # .get দিলে চাবি না থাকলে ডিফল্ট মান নেয়, ভাঙে না
        data.get("parent_id"),
        data.get("depends_on", [])
         )
# অগ্রাধিকারের ক্রম। ছোট সংখ্যা মানে আগে আসবে। সাজানোর সময় এই সংখ্যা কাজে লাগবে।
PRIORITY_RANK = {"high":0, "medium": 1, "low": 2}
# সব কাজ সামলানোর ক্লাস। যোগ, মোছা, খোঁজা, সাজানো, আনডু সব এখানে।
class TaskManager:
    def __init__(self):
        ## ফাইলের প্রতিটা dictionary থেকে একটা করে Task অবজেক্ট বানাচ্ছি (list comprehension)
        self.tasks = [Task.from_dict(d) for d in load_tasks()]
        #আনডুর জন্য Stack। শেষে করা কাজ সবার ওপরে জমবে।
        self.undo_stack = []
        # Linked list: কাজের ইতিহাস, সবচেয়ে নতুনটা আগে
        self.history = LinkedList()
        # Queue: আজকের কাজের লাইন
        self.queue = WorkQueue()

    # সব কাজ ফাইলে সেভ করে। নিচের সব ফাংশন বদলের পরে এটা ডাকবে।
    # নামের শুরুতে _ মানে এটা ক্লাসের ভেতরের ব্যবহারের জন্য।
    def _save(self):
        save_tasks([t.to_dict() for t in self.tasks])

    # নতুন কাজের জন্য পরের id বের করে
    def _next_id(self):
        # # সবচেয়ে বড় id-র সঙ্গে ১ যোগ। তালিকা ফাঁকা থাকলে default=0, তাই প্রথম id হবে ১।
        return max((t.id for t in self.tasks), default=0) + 1

    #id দিয়ে একটা কাজ খুঁজে ফেরত দেয়। না পেলে None দেয়।
    def _find(self, task_id):
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    #নতুন কাজ যোগ করে। parent_id দিলে সাব-কাজ হয়, depends_on দিলে নির্ভরতা থাকে।
    def add_task(self, title, deadline, priority, parent_id=None, depends_on=None):
        if priority not in PRIORITY_RANK:
            raise ValueError("অগ্রাধিকার ঠিক নেই")
        try:
            date.fromisoformat(deadline)
        except (TypeError, ValueError):
            raise ValueError ("ডেডলাইন বেছে নিন")
        # বাবা-কাজ দিলে সেটা সত্যিই আছে কি না দেখছি
        if parent_id is not None and self._find(parent_id) is None:
            raise ValueError("এই বাবা-কাজটা নেই")
        depends_on = depends_on or [] #None এলে খালি তালিকা
        # যে নির্ভরতার কাজ খুঁজে পাওয়া যায় না, list comprehension দিয়ে তাদের বের করছি
        missing = [d for d in depends_on if self._find(d) is None]
        if missing:
            raise ValueError("নির্ভরতার কাজটা নেই")
        task = Task(self._next_id(), title, deadline, priority,
                    False, parent_id, depends_on)
        self.tasks.append(task)
        self.undo_stack.append(("add", task.id))
        self.history.add_first(f"কাজ যোগ: {title}") #ইতিহাসে লিখলাম
        self._save()
        return task

    # id দিয়ে কাজ মোছে। মুছতে পারলে True, না পেলে False।
    def delete_task(self, task_id):
        task = self._find(task_id)
        if task is None:
            return False
        self.tasks.remove(task)
        # মোছা কাজটা পুরোটাই রাখছি, যাতে আনডুতে ফেরত আনা যায়
        self.undo_stack.append(("delete", task))
        self.queue.remove(task_id)    # লাইনে থাকলে সেখান থেকেও সরাও
        self.history.add_first(f"কাজ মোছা: {task.title}")
        self._save()
        return True

 #টিক দেয় বা তোলে। নির্ভরতার কাজ বাকি থাকলে টিক দিতে দেয় না।
    def toggle_done(self, task_id):
        task = self._find(task_id)
        if task is None:
           return False
        # শেষ করতে যাচ্ছি (এখন done নয়), অথচ আগের কাজ বাকি, তাহলে আটকাও
        if not task.done and self.is_blocked(task):
           raise ValueError("আগে নির্ভরতার কাজ শেষ করুন")
        task.done = not task.done
        self.undo_stack.append(("toggle", task_id))
        self.history.add_first(f"টিক বদল: {task.title}")
        self._save()
        return True

#নাম মিলিয়ে খোঁজে। list comprehension-এ শর্ত বসিয়ে ছেঁকে নিচ্ছি।
    def search(self, query):
        query = query.lower()  # ছোট হাতের করে নিলে বড়-ছোট অক্ষর নিয়ে সমস্যা হয় না
        return [t for t in self.tasks if query in t.title.lower()]

    # "all" হলে সব, "todo" হলে বাকি কাজ, "done" হলে শেষ কাজ
    def filter_tasks(self, tasks, mode):
        if mode == "todo":
            return [t for t in tasks if not t.done]
        if mode == "done":
            return [t for t in tasks if t.done]
        return tasks

     # কাজগুলো সাজায়। কোন ঘর ধরে সাজাবে, সেটা Lambda দিয়ে ঠিক করা।
    def sort_tasks(self, tasks, key):
        keys = {
            # ISO তারিখ ("2026-12-31") অক্ষর হিসেবে সাজালেও তারিখের ক্রমেই সাজে
            "deadline": lambda t: t.deadline,
            # আগে অগ্রাধিকার, সমান হলে ডেডলাইন। দুটো মান একসঙ্গে দিলে একে tuple বলে।
            "priority": lambda t: (PRIORITY_RANK[t.priority], t.deadline),
            "title": lambda t: t.title,
        }
        # keys[key] দিয়ে সঠিক Lambda তুলে sorted-এর key-তে দিচ্ছি
        return sorted(tasks, key=keys[key])

     # শেষ কাজটা ফেরত নেয় (Stack-এর pop)
    def undo(self):
        if not self.undo_stack:
            return False
        action, data = self.undo_stack.pop()  # সবার ওপরের কাজটা বের করলাম
        if action == "add":
            # যোগ করা কাজ বাদ দিয়ে বাকিগুলো রাখছি
            self.tasks = [t for t in self.tasks if t.id != data]
        elif action == "delete":
            self.tasks.append(data)  # মোছা কাজ ফিরিয়ে আনলাম
        else:
            task = self._find(data)
            task.done = not task.done  # টিক আবার উল্টে দিলাম
        self.history.add_first("আনডু করা হলো")
        self._save()
        return True


    def is_blocked(self, task):
        pending = [d for d in task.depends_on
                   if self._find(d) is not None and not self._find(d).done]
        return len(pending) > 0 and not task.done

    def describe(self, task):
        data = task.to_dict()
        data["blocked"] = self.is_blocked(task)
        return data

    def find_by_deadline(self, deadline):
        ordered = merge_sort(self.tasks, key=lambda t: t.deadline)
        dates = [t.deadline for t in ordered]
        i = binary_search(dates, deadline)
        if i == -1:
            return []
        left = right = i

        while left > 0 and dates[left - 1] == deadline:
            left -= 1
        while right < len(dates) - 1 and dates[right + 1] == deadline:
            right += 1
        return ordered[left:right + 1]

    def task_tree(self):
        roots = build_task_tree(self.tasks)
        return [tree_to_dict(r) for r in roots]


    def add_dependency(self, task_id, dep_id):
        task = self._find(task_id)
        dep = self._find(dep_id)
        if task is None or dep is None:
            raise ValueError("কাজটা পাওয়া যায়নি")
        if task_id == dep_id:
            raise ValueError("একটা কাজ নিজের ওপর নির্ভর করতে পারে না")
        if dep_id in task.depends_on:
            raise ValueError("এই নির্ভরতা আগেই আছে")
        if creates_cycle(build_graph(self.tasks), task_id, dep_id):
            raise ValueError("এতে চক্র তৈরি হবে, তাই করা যাবে না")
        task.depends_on.append(dep_id)
        self.history.add_first(f"নির্ভরতা: {task.title} শুরুর আগে {dep.title}")
        self._save()

    def work_order(self):
        ids = work_order(build_graph(self.tasks))
        return  [self._find(i) for i in ids]

    def queue_add(self, task_id):
        task = self._find(task_id)
        if task is None:
            raise ValueError("কাজটা পাওয়া যায়নি")
        if not self.queue.enqueue(task_id):
            raise ValueError("কাজটা আগেই লাইনে আছে")
        self.history.add_first(f"লাইনে দেওয়া: {task.title}")

    def queue_next(self):
        task_id = self.queue.dequeue()
        if task_id is None:
            raise ValueError("লাইন ফাঁকা")
        task = self._find(task_id)
        if task is not None:
            self.history.add_first(f"শুরু করা: {task.title}")
        return task

    def queue_tasks(self):
        found = [self._find(i) for i in self.queue.to_list()]
        return [t for t in found if t is not None]



if __name__ == "__main__":
    tm = TaskManager()
    a = tm.add_task("প্রজেক্ট", "2030-01-01", "high")
    b = tm.add_task("কোড", "2030-01-02", "medium", parent_id=a.id)
    c = tm.add_task("টেস্ট", "2030-01-03", "low", depends_on=[b.id])
    print(tm.is_blocked(c))                  # কোড শেষ হয়নি, তাই True
    try:
        tm.toggle_done(c.id)                 # আটকাবে
    except ValueError as e:
        print(e)
    tm.toggle_done(b.id)                     # কোড শেষ করলাম
    print(tm.is_blocked(c))                  # এখন False
    try:
        tm.add_dependency(b.id, c.id)        # কোড নির্ভর করবে টেস্টের ওপর, চক্র হবে
    except ValueError as e:
        print(e)
    print([t.title for t in tm.find_by_deadline("2030-01-02")])
    print([t.title for t in tm.work_order()])
    print(tm.history.to_list(3))

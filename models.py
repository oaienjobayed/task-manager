#models.py (OOP, datetime)
#datetime হলো Python-এর Standard library। তারিখ নিয়ে কাজ করতে লাগে।
from datetime import date
# storage.py থেকে ফাইল পড়া আর লেখার ফাংশন দুটো আনছি
from storage import load_tasks, save_tasks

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

    # নতুন কাজ যোগ করে
    def add_task(self, title, deadline, priority):
        # অগ্রাধিকার উচ্চ, মাঝারি বা নিম্ন ছাড়া অন্য কিছু হলে ভুল। ValueError দিয়ে জানিয়ে দিচ্ছি।
        if priority not in PRIORITY_RANK:
            raise ValueError("অগ্রাধিকার ঠিক নেই")
        try:
            # তারিখ ঠিক আকারে (YYYY-MM-DD) না থাকলে এই লাইনেই ValueError আসবে
            date.fromisoformat(deadline)
        except (TypeError, ValueError):
            raise ValueError("ডেডলাইন বেছে নিন")
        task = Task(self._next_id(), title, deadline, priority)
        self.tasks.append(task)
        #আনডুর জন্য মনে রাখছি: "add" কাজ হয়েছে, আর কোন id
        self.undo_stack.append(("add", task.id))
        self._save()
        return task

    ## id দিয়ে কাজ মোছে। মুছতে পারলে True, না পেলে False।
    def delete_task(self, task_id):
        task = self._find(task_id)
        if task is None:
            return False
        self.tasks.remove(task)
        # মোছা কাজটা পুরোটাই রাখছি, যাতে আনডুতে ফেরত আনা যায়
        self.undo_stack.append(("delete", task))
        self._save()
        return True

    # কাজ শেষ হলে টিক দেয়, আবার চাপলে টিক তুলে নেয়
    def toggle_done(self, task_id):
        task = self._find(task_id)
        if task is None:
            return False
        task.done = not task.done    #True হলে False, False হলে True
        self.undo_stack.append(("toggle", task_id))
        self._save()
        return True

    # নাম মিলিয়ে খোঁজে। list comprehension-এ শর্ত বসিয়ে ছেঁকে নিচ্ছি।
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
        self._save()
        return True

if __name__ == "__main__":
    tm = TaskManager()
    t = tm.add_task("টেস্ট কাজ", "2030-01-01", "high")   # একটা কাজ যোগ
    print([x.title for x in tm.tasks])                    # তালিকায় কাজটা আছে কি না
    tm.toggle_done(t.id)                                  # টিক দিলাম
    print(tm.tasks[-1].done)                              # True আসার কথা
    tm.undo()                                             # টিক আনডু
    print(tm.tasks[-1].done)                              # False আসার কথা
    tm.undo()                                             # যোগ করা আনডু
    print([x.title for x in tm.tasks])                    # তালিকা ফাঁকা হওয়ার কথা
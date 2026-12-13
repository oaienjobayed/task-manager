#models.py (OOP, datetime)
#datetime হলো Python-এর Standard library। তারিখ নিয়ে কাজ করতে লাগে।
from datetime import date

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

# এই অংশ শুধু তখনই চলে যখন models.py সরাসরি রান করা হয়, অন্য ফাইল থেকে import করলে চলে না
if __name__ == "__main__":
    t = Task(1, "রিপোর্ট লেখা", "2020-01-01", "high")   # একটা পুরনো ডেডলাইনের কাজ
    print(t.to_dict())                                  # dictionary হিসেবে দেখাও
    print(t.is_overdue())                               # ডেডলাইন তো পেরিয়ে গেছে, তাই True আসার কথা
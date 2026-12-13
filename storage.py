import json #JSON ফাইল পড়া-লেখার Standard library
import os   #ফাইল আছে কি না, ফোল্ডার বানানো, এসবের জন্য

#ডেটা কোন ফাইলে জমা থাকবে। os.path.join Windows-এ ঠিক চিহ্ন (\) বসিয়ে দেয়।
FILE_PATH = os.path.join("data", "tasks.json")

#ফাইল থেকে সব কাজ পড়ে তালিকা হিসেবে ফেরত দেয়
def load_tasks():
    #ফাইল না থাকলে (প্রথমবার চালালে) খালি তালিকা ফেরত দিচ্ছি, যাতে প্রোগ্রাম না ভাঙে
    if not os.path.exists(FILE_PATH):
        return []
    # "r" মানে পড়ার জন্য খোলা। with দিলে কাজ শেষে ফাইল নিজে বন্ধ হয়।
    # encoding="utf-8" না দিলে বাংলা অক্ষর ভেঙে যাবে।
    with open(FILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)   #ফাইলের লেখা থেকে Python-এর তালিকা বানায়

#কাজের তালিকা ফাইলে সেভ করে
def save_tasks(tasks):
    #data ফোল্ডার না থাকলে বানায়। exist_ok=True মানে থাকলে এরর দেবে না।
   os.makedirs("data", exist_ok=True)
   # "w" মানে লেখার জন্য খোলা (পুরনো লেখা মুছে নতুন লেখে)
   with open(FILE_PATH, "w", encoding="utf=8") as f:
        # ensure_ascii=False দিলে বাংলা অক্ষর যেমন আছে তেমন থাকে
        # indent=2 দিলে ফাইল সুন্দর করে সাজানো দেখায়
         json.dump(tasks, f, ensure_ascii=False, indent=2)


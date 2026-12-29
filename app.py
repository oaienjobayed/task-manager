from flask import Flask, jsonify, request, send_from_directory  # Flask: সার্ভার, jsonify: JSON উত্তর, request: আসা তথ্য পড়া, send_from_directory: HTML পাঠানো
from models import TaskManager  # আমাদের বানানো TaskManager ক্লাস
from algorithms import compare_speed  # গতির তুলনার ফাংশন (Time complexity)

app = Flask(__name__)  # সার্ভার অ্যাপ তৈরি
manager = TaskManager()  # একটাই TaskManager, সব রিকোয়েস্ট এটাই ব্যবহার করবে


@app.route("/")  # মূল ঠিকানায় ঢুকলে
def home():  # এই ফাংশন চলবে
    return send_from_directory("static", "index.html")  # static ফোল্ডারের index.html ব্রাউজারকে পাঠাচ্ছি


@app.route("/api/tasks", methods=["GET"])  # GET মানে তথ্য চাওয়া
def get_tasks():  # কাজের তালিকা পাঠায়
    query = request.args.get("q", "")  # ঠিকানার ?q=... অংশ, না থাকলে ফাঁকা লেখা
    sort_key = request.args.get("sort", "deadline")  # ?sort=... অংশ, না থাকলে ডেডলাইন
    mode = request.args.get("filter", "all")  # ?filter=... অংশ, না থাকলে সব কাজ
    if sort_key not in ("deadline", "priority", "title"):  # অচেনা sort নাম এলে
        sort_key = "deadline"  # প্রোগ্রাম না ভেঙে ডিফল্টে ফেরাচ্ছি
    found = manager.search(query)  # প্রথমে নাম মিলিয়ে খোঁজা
    filtered = manager.filter_tasks(found, mode)  # তারপর শেষ বা বাকি ছেঁকে নেওয়া
    ordered = manager.sort_tasks(filtered, sort_key)  # তারপর সাজানো
    return jsonify({  # ফলাফল JSON বানিয়ে ব্রাউজারকে পাঠাচ্ছি
        "total": len(manager.tasks),  # মোট কাজ কয়টা
        "done": len([t for t in manager.tasks if t.done]),  # তার মধ্যে শেষ কয়টা
        "tasks": [manager.describe(t) for t in ordered],  # দেখানোর কাজগুলো, "blocked" তথ্যসহ
    })


@app.route("/api/tasks", methods=["POST"])  # POST মানে নতুন তথ্য পাঠানো
def add_task():  # নতুন কাজ যোগ করে
    data = request.get_json()  # ব্রাউজারের পাঠানো JSON পড়ছি
    title = data.get("title", "").strip()  # নাম নিলাম, .strip() দুই পাশের ফাঁকা কেটে দেয়
    if not title:  # নাম ফাঁকা হলে
        return jsonify({"error": "কাজের নাম লিখুন"}), 400  # 400 মানে ব্যবহারকারীর ভুল
    try:  # নিচে ValueError আসতে পারে
        task = manager.add_task(  # TaskManager-কে কাজ যোগ করতে বললাম
            title, data.get("deadline"), data.get("priority", "medium"),  # নাম, ডেডলাইন, অগ্রাধিকার
            data.get("parent_id"), data.get("depends_on", []),  # বাবা-কাজ আর নির্ভরতা
        )
    except ValueError as e:  # TaskManager ভুল ধরলে
        return jsonify({"error": str(e)}), 400  # মেসেজ ফ্রন্টএন্ডে পাঠালাম
    return jsonify(task.to_dict()), 201  # 201 মানে সফলভাবে নতুন কিছু তৈরি হয়েছে


@app.route("/api/tasks/<int:task_id>/toggle", methods=["POST"])  # <int:task_id> মানে ঠিকানার ওই অংশ সংখ্যা
def toggle_task(task_id):  # টিক দেয় বা তোলে
    try:  # নির্ভরতার কাজ বাকি থাকলে ValueError আসবে
        found = manager.toggle_done(task_id)  # টিক বদলাতে বললাম
    except ValueError as e:  # আটকে গেলে
        return jsonify({"error": str(e)}), 400  # কারণ জানালাম
    if found:  # কাজ পাওয়া গেলে
        return jsonify({"ok": True})  # সফল
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404  # 404 মানে খুঁজে পাওয়া যায়নি


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])  # DELETE মানে মুছে ফেলা
def delete_task(task_id):  # কাজ মোছে
    if manager.delete_task(task_id):  # মুছতে পারলে
        return jsonify({"ok": True})  # সফল
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404  # না পেলে


@app.route("/api/undo", methods=["POST"])  # শেষ কাজ ফেরত নেওয়া
def undo():  # আনডু
    if manager.undo():  # Stack থেকে ফেরত নিতে পারলে
        return jsonify({"ok": True})  # সফল
    return jsonify({"error": "আনডু করার মতো কিছু নেই"}), 400  # Stack ফাঁকা


@app.route("/api/tasks/by-deadline/<deadline>")  # ডেডলাইন দিয়ে খোঁজা
def by_deadline(deadline):  # Binary search ব্যবহার করে
    found = manager.find_by_deadline(deadline)  # একই তারিখের কাজগুলো
    return jsonify({"tasks": [t.to_dict() for t in found]})  # তালিকা পাঠালাম


@app.route("/api/tree")  # Tree: কাজ আর সাব-কাজের গাছ
def tree():  # গাছ পাঠায়
    return jsonify({"roots": manager.task_tree()})  # সবচেয়ে ওপরের কাজগুলো, প্রতিটার নিচে সাব-কাজ


@app.route("/api/dependencies", methods=["POST"])  # Graph: নির্ভরতা যোগ করা
def dependencies():  # একটা কাজকে আরেকটার ওপর নির্ভরশীল করে
    data = request.get_json()  # পাঠানো তথ্য পড়লাম
    try:  # চক্র বা ভুল হলে ValueError
        manager.add_dependency(data.get("task_id"), data.get("depends_on"))  # নির্ভরতা যোগ করতে বললাম
    except ValueError as e:  # ভুল হলে
        return jsonify({"error": str(e)}), 400  # কারণ জানালাম
    return jsonify({"ok": True}), 201  # সফল


@app.route("/api/order")  # Graph: করার সঠিক ক্রম
def order():  # ক্রম পাঠায়
    return jsonify({"tasks": [t.to_dict() for t in manager.work_order()]})  # ক্রমানুসারে কাজের তালিকা


@app.route("/api/queue", methods=["GET"])  # Queue: লাইনের কাজ দেখা
def queue_list():  # লাইন পাঠায়
    return jsonify({"tasks": [t.to_dict() for t in manager.queue_tasks()]})  # লাইনের কাজগুলো, সামনের জন আগে


@app.route("/api/queue", methods=["POST"])  # Queue: লাইনে দাঁড় করানো
def queue_add():  # একটা কাজ লাইনে বসায়
    try:  # আগেই লাইনে থাকলে ValueError
        manager.queue_add(request.get_json().get("task_id"))  # লাইনে দিতে বললাম
    except ValueError as e:  # ভুল হলে
        return jsonify({"error": str(e)}), 400  # কারণ জানালাম
    return jsonify({"ok": True}), 201  # সফল


@app.route("/api/queue/next", methods=["POST"])  # Queue: সামনের কাজ শুরু করা
def queue_next():  # সবার আগের কাজ বের করে
    try:  # লাইন ফাঁকা থাকলে ValueError
        task = manager.queue_next()  # সামনের কাজ বের করলাম
    except ValueError as e:  # ফাঁকা হলে
        return jsonify({"error": str(e)}), 400  # কারণ জানালাম
    return jsonify({"ok": True, "task": task.to_dict() if task else None})  # কাজটা পাঠালাম


@app.route("/api/history")  # Linked list: ইতিহাস
def history():  # শেষ কয়েকটা ঘটনা পাঠায়
    return jsonify({"items": manager.history.to_list(10)})  # নতুনটা আগে, সর্বোচ্চ ১০টা


@app.route("/api/speed")  # Time complexity: গতির তুলনা
def speed():  # দুই search আর দুই sort-এর সময় মাপে
    return jsonify(compare_speed())  # ফলাফল পাঠালাম


if __name__ == "__main__":  # এই ফাইল সরাসরি রান করলে
    app.run(debug=True)  # সার্ভার চালু, debug=True থাকলে কোড বদলালে নিজে রিস্টার্ট হয়
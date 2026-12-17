from idlelib.run import manage_socket

from flask import Flask, jsonify, request, send_from_directory
from models import TaskManager

app = Flask(__name__)
manager = TaskManager()

@app.route("/")
def home():
    return send_from_directory("static", "index.html")



@app.route("/api/tasks", methods=["GET"])
def get_tasks():

    query = request.args.get("q", "")
    sort_key = request.args.get("sort", "deadline")
    mode = request.args.get("filter", "all")

    if sort_key not in ("deadline", "priority", "title"):
        sort_key = "deadline"

    found = manager.search(query)
    filtered = manager.filter_tasks(found, mode)
    ordered = manager.sort_tasks(filtered, sort_key)
    return jsonify({
        "total": len(manager.tasks),
        "done": len([t for t in manager.tasks if t.done]),
        "tasks": [t.to_dict() for t in ordered]
    })

@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_josn()
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "কাজের নাম লিখুন"}), 400
    try:
        task = manager.add_task(title, data.get("deadline"), data.get("priority", "medium"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(task.to_dict()), 201

@app.route("/api/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    if manager.toggle_done(task_id):
        return jsonify({"ok": True})
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404

@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    if manager.delete_task(task_id):
        return jsonify({"ok": True})
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404

@app.route("/api/undo", methods=["POST"])
def undo():
    if manager.undo():
        return jsonify({"ok": True})
    return jsonify({"error": "আনডু করার মতো কিছু নেই"}), 400

if __name__ == "__main__":
    app.run(debug=True)

"""
# Flask থেকে যা যা লাগবে আনছি:
# Flask = সার্ভার অ্যাপ, jsonify = উত্তর JSON-এ বদলানো,
# request = ব্রাউজার থেকে আসা তথ্য পড়া, send_from_directory = HTML ফাইল পাঠানো
from flask import Flask, jsonify, request, send_from_directory
# আমাদের বানানো TaskManager ক্লাস
from models import TaskManager

# সার্ভার অ্যাপ তৈরি করছি
app = Flask(__name__)
# একটাই TaskManager অবজেক্ট বানাচ্ছি, সব রিকোয়েস্ট এটাই ব্যবহার করবে
manager = TaskManager()


# মূল ঠিকানায় (http://127.0.0.1:5000) ঢুকলে ফ্রন্টএন্ড পেজ পাঠায়
@app.route("/")
def home():
    return send_from_directory("static", "index.html")


# GET মানে তথ্য চাওয়া। কাজের তালিকা পাঠায়, খোঁজা, ছাঁকা আর সাজানোসহ।
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    # ঠিকানার শেষে ?q=...&sort=...&filter=... আকারে আসা মান পড়ছি, না এলে ডিফল্ট
    query = request.args.get("q", "")
    sort_key = request.args.get("sort", "deadline")
    mode = request.args.get("filter", "all")
    # অচেনা sort নাম এলে প্রোগ্রাম ভাঙত, তাই ডিফল্টে ফিরিয়ে নিচ্ছি
    if sort_key not in ("deadline", "priority", "title"):
        sort_key = "deadline"
    # ধাপে ধাপে কাজ: খোঁজা, তারপর ছাঁকা, তারপর সাজানো
    found = manager.search(query)
    filtered = manager.filter_tasks(found, mode)
    ordered = manager.sort_tasks(filtered, sort_key)
    # jsonify দিয়ে dictionary-কে JSON বানিয়ে ব্রাউজারকে পাঠাচ্ছি
    return jsonify({
        "total": len(manager.tasks),                          # মোট কাজ
        "done": len([t for t in manager.tasks if t.done]),    # শেষ হওয়া কাজ
        "tasks": [t.to_dict() for t in ordered],              # দেখানোর তালিকা
    })


# POST মানে নতুন তথ্য পাঠানো। নতুন কাজ যোগ করে।
@app.route("/api/tasks", methods=["POST"])
def add_task():
    # ব্রাউজার যে JSON পাঠিয়েছে সেটা পড়ছি
    data = request.get_json()
    title = data.get("title", "").strip()    # .strip() দুই পাশের ফাঁকা জায়গা কেটে দেয়
    if not title:
        # 400 মানে ব্যবহারকারীর ভুল। ফ্রন্টএন্ড এই মেসেজ লাল রঙে দেখাবে।
        return jsonify({"error": "কাজের নাম লিখুন"}), 400
    try:
        # ডেডলাইন বা অগ্রাধিকার ভুল হলে TaskManager ValueError ছোড়ে, সেটা ধরছি
        task = manager.add_task(title, data.get("deadline"), data.get("priority", "medium"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    # 201 মানে সফলভাবে নতুন কিছু তৈরি হয়েছে
    return jsonify(task.to_dict()), 201


# <int:task_id> মানে ঠিকানার ওই অংশটা সংখ্যা, সেটা task_id নামে ফাংশনে আসে
@app.route("/api/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    if manager.toggle_done(task_id):
        return jsonify({"ok": True})
    # 404 মানে খুঁজে পাওয়া যায়নি
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404


# DELETE মানে মুছে ফেলা
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    if manager.delete_task(task_id):
        return jsonify({"ok": True})
    return jsonify({"error": "এই কাজটা পাওয়া যায়নি"}), 404


# শেষ কাজ আনডু করে
@app.route("/api/undo", methods=["POST"])
def undo():
    if manager.undo():
        return jsonify({"ok": True})
    return jsonify({"error": "আনডু করার মতো কিছু নেই"}), 400


# এই ফাইল সরাসরি রান করলে সার্ভার চালু হয়।
# debug=True থাকলে কোড বদলালে সার্ভার নিজে রিস্টার্ট হয়।
if __name__ == "__main__":
    app.run(debug=True)
"""
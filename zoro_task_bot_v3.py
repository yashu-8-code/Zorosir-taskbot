import requests
import re
import time
import json
import os
import threading
from urllib.parse import urlparse, parse_qs
from datetime import datetime
from html import escape

# ================= CONFIG =================
BOT_TOKEN = "8810772123:AAEjal5a85PPf78-BW85BKe2rzXLZB9lt6s"
BASE_URL = "https://api.telegram.org/bot" + BOT_TOKEN

SUPER_ADMIN_ID = 6720764664
ADMIN_IDS = [7641052727]
ALERT_GROUP_ID = "-1003924175622"
START_IMAGE_URL = ""

IMAGE_FILE = "bot_image.json"
ADMINS_FILE = "admins.json"
USERS_FILE = "users.json"
BANNED_FILE = "banned.json"
TASKS_FILE = "tasks.json"

print("🤖 Bot Starting...")


class Bot:
    def __init__(self):
        self.offset = 0
        self.user_mode = {}
        self.custom_tasks = {}
        self.adding_task = {}
        self.running_ids = {}
        self.running_lock = threading.Lock()
        self.image_url = START_IMAGE_URL.strip()
        self.admins = set()
        self.users = {}
        self.banned = set()
        self.load_tasks()
        self.load_image()
        self.load_admins()
        self.load_users()
        self.load_banned()

    # ---------------- STORAGE ----------------
    def load_tasks(self):
        if os.path.exists(TASKS_FILE):
            try:
                with open(TASKS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.custom_tasks = data if isinstance(data, dict) else {}
            except Exception as e:
                print("❌ Load tasks error:", e)
                self.custom_tasks = {}
        else:
            self.custom_tasks = {}

    def save_tasks(self):
        try:
            with open(TASKS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.custom_tasks, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print("❌ Save tasks error:", e)

    def load_image(self):
        if os.path.exists(IMAGE_FILE):
            try:
                with open(IMAGE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("url"):
                        self.image_url = data["url"]
            except Exception as e:
                print("❌ Load image error:", e)

    def save_image(self, url):
        self.image_url = url
        try:
            with open(IMAGE_FILE, "w", encoding="utf-8") as f:
                json.dump({"url": url}, f)
        except Exception as e:
            print("❌ Save image error:", e)

    # ---------------- ADMINS ----------------
    def load_admins(self):
        self.admins = set()
        for a in ADMIN_IDS:
            try:
                self.admins.add(int(a))
            except:
                pass
        try:
            self.admins.add(int(SUPER_ADMIN_ID))
        except:
            pass
        if os.path.exists(ADMINS_FILE):
            try:
                with open(ADMINS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for a in data:
                            try:
                                self.admins.add(int(a))
                            except:
                                pass
            except Exception as e:
                print("❌ Load admins error:", e)

    def save_admins(self):
        try:
            with open(ADMINS_FILE, "w", encoding="utf-8") as f:
                json.dump(sorted(self.admins), f, indent=2)
        except Exception as e:
            print("❌ Save admins error:", e)

    def is_admin(self, user_id):
        try:
            return int(user_id) in self.admins
        except:
            return False

    def is_super_admin(self, user_id):
        try:
            return int(user_id) == int(SUPER_ADMIN_ID)
        except:
            return False

    # ---------------- USERS ----------------
    def load_users(self):
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.users = data if isinstance(data, dict) else {}
            except Exception as e:
                print("❌ Load users error:", e)
                self.users = {}

    def save_users(self):
        try:
            with open(USERS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.users, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print("❌ Save users error:", e)

    def track_user(self, user):
        try:
            uid = str(user.get("id"))
            if not uid or uid == "None":
                return
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            entry = self.users.get(uid, {})
            self.users[uid] = {
                "name": user.get("first_name", entry.get("name", "Unknown")),
                "username": user.get("username", entry.get("username", "")),
                "first_seen": entry.get("first_seen", now),
                "last_seen": now,
            }
            self.save_users()
        except Exception as e:
            print("❌ Track user error:", e)

    # ---------------- BANNED ----------------
    def load_banned(self):
        self.banned = set()
        if os.path.exists(BANNED_FILE):
            try:
                with open(BANNED_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for b in data:
                            try:
                                self.banned.add(int(b))
                            except:
                                pass
            except Exception as e:
                print("❌ Load banned error:", e)

    def save_banned(self):
        try:
            with open(BANNED_FILE, "w", encoding="utf-8") as f:
                json.dump(sorted(self.banned), f, indent=2)
        except Exception as e:
            print("❌ Save banned error:", e)

    def is_banned(self, user_id):
        try:
            return int(user_id) in self.banned
        except:
            return False

    # ---------------- TELEGRAM API ----------------
    def send_message(self, chat_id, text, parse_mode=None, buttons=None):
        try:
            data = {"chat_id": chat_id, "text": text}
            if parse_mode:
                data["parse_mode"] = parse_mode
            if buttons is not None:
                data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
            r = requests.post(BASE_URL + "/sendMessage", data=data, timeout=15)
            return r.json()
        except Exception as e:
            print("❌ Send error:", e)
            return None

    def send_photo(self, chat_id, caption, buttons=None, photo_url=None):
        url = photo_url or self.image_url
        if not url:
            return self.send_message(chat_id, caption, "HTML", buttons)
        try:
            data = {
                "chat_id": chat_id,
                "photo": url,
                "caption": caption,
                "parse_mode": "HTML",
            }
            if buttons is not None:
                data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
            r = requests.post(BASE_URL + "/sendPhoto", data=data, timeout=20)
            result = r.json()
            if not result.get("ok"):
                return self.send_message(chat_id, caption, "HTML", buttons)
            return result
        except Exception as e:
            print("❌ Photo error:", e)
            return self.send_message(chat_id, caption, "HTML", buttons)

    def delete_message(self, chat_id, message_id):
        if not message_id:
            return
        try:
            requests.post(
                BASE_URL + "/deleteMessage",
                data={"chat_id": chat_id, "message_id": message_id},
                timeout=10,
            )
        except Exception as e:
            print("❌ Delete error:", e)

    def clear_and_send(self, chat_id, old_message_id, text, parse_mode=None, buttons=None):
        """Delete old message, send fresh one (clean interface)."""
        if old_message_id:
            self.delete_message(chat_id, old_message_id)
        return self.send_message(chat_id, text, parse_mode, buttons)

    def clear_and_edit(self, chat_id, old_message_id, text, parse_mode=None, buttons=None):
        """Edit old message if possible, else send new."""
        if old_message_id:
            try:
                data = {"chat_id": chat_id, "message_id": old_message_id, "text": text}
                if parse_mode:
                    data["parse_mode"] = parse_mode
                if buttons is not None:
                    data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
                r = requests.post(BASE_URL + "/editMessageText", data=data, timeout=10)
                result = r.json()
                if result.get("ok"):
                    return result
            except:
                pass
        return self.send_message(chat_id, text, parse_mode, buttons)

    def answer_cb(self, cb_id, text=None):
        try:
            payload = {"callback_query_id": cb_id}
            if text:
                payload["text"] = text
            requests.post(BASE_URL + "/answerCallbackQuery", json=payload, timeout=10)
        except:
            pass

    def send_alert(self, user_id, username, first_name, task_name, value):
        try:
            text = (
                "🔔 <b>TASK ALERT</b>\n\n"
                f"👤 <b>Name:</b> {escape(first_name or 'Unknown')}\n"
                f"👤 <b>Username:</b> @{escape(username or 'No Username')}\n"
                f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
                f"📌 <b>Task:</b> {escape(task_name)}\n"
                f"🔗 <b>Value:</b> <code>{escape(value)}</code>\n"
                f"🕐 <b>Time:</b> {datetime.now().strftime('%I:%M:%S %p')}"
            )
            requests.post(
                BASE_URL + "/sendMessage",
                data={"chat_id": ALERT_GROUP_ID, "text": text, "parse_mode": "HTML"},
                timeout=10,
            )
        except Exception as e:
            print("❌ Alert error:", e)

    def get_updates(self):
        try:
            r = requests.get(
                BASE_URL + "/getUpdates",
                params={"offset": self.offset, "timeout": 15},
                timeout=20,
            )
            if r.status_code == 200:
                data = r.json()
                if data.get("ok"):
                    return data.get("result", [])
            return []
        except Exception as e:
            print("❌ Get updates error:", e)
            return []

    # ---------------- HELPERS ----------------
    def extract_value(self, text, key):
        key_esc = re.escape(key)
        for pattern in (
            rf"[?&]{key_esc}=([^&\s]+)",
            rf"[?&]~{key_esc}=([^&\s]+)",
            rf"[?&]_{key_esc}=([^&\s]+)",
        ):
            m = re.search(pattern, text)
            if m:
                return m.group(1)
        try:
            params = parse_qs(urlparse(text).query)
            for k in (key, "~" + key, "_" + key):
                if k in params:
                    return params[k][0]
        except:
            pass
        return None

    # ---------------- UI BUILDERS ----------------
    def back_button(self, callback="admin_panel"):
        return [{"text": "⬅️ Back", "callback_data": callback, "style": "primary"}]

    def start_buttons(self, user_id=None):
        task_buttons = []
        for key, task in self.custom_tasks.items():
            task_buttons.append({
                "text": f"{task.get('emoji', '🔹')} {task.get('name', key)}"[:60],
                "callback_data": "mode_" + key,
                "style": "primary",
            })
        buttons = [task_buttons[i:i + 2] for i in range(0, len(task_buttons), 2)]
        if user_id is not None and self.is_admin(user_id):
            buttons.append([{
                "text": "⚙️ Admin Panel",
                "callback_data": "admin_panel",
                "style": "danger",
            }])
        return buttons

    def task_prompt_buttons(self):
        return [
            [{"text": "🔄 Change Task", "callback_data": "change_task", "style": "primary"}],
            [{"text": "🏠 Main Menu", "callback_data": "back", "style": "success"}],
        ]

    def admin_buttons(self, user_id=None):
        buttons = [
            [{"text": "🟢 Add Task", "callback_data": "admin_addtask", "style": "success"}],
            [{"text": "🔴 Delete Task", "callback_data": "admin_deltask", "style": "danger"}],
            [{"text": "📋 Task List", "callback_data": "admin_tasks", "style": "primary"}],
            [{"text": "🔄 Running IDs", "callback_data": "admin_running", "style": "primary"}],
            [{"text": "👥 Users", "callback_data": "admin_users", "style": "primary"}],
            [{"text": "🚫 Ban / Unban", "callback_data": "admin_banmenu", "style": "danger"}],
            [{"text": "🖼️ Set Image", "callback_data": "admin_setimage", "style": "primary"}],
        ]
        if self.is_super_admin(user_id):
            buttons.append([{"text": "🔑 Manage Admins", "callback_data": "admin_admins", "style": "danger"}])
        buttons.append([{"text": "🏠 Main Menu", "callback_data": "back", "style": "success"}])
        return buttons

    def admin_manage_buttons(self):
        return [
            [{"text": "➕ Add Admin", "callback_data": "admin_addadmin", "style": "success"}],
            [{"text": "➖ Remove Admin", "callback_data": "admin_remadmin", "style": "danger"}],
            [{"text": "📋 List Admins", "callback_data": "admin_listadmins", "style": "primary"}],
            [{"text": "⬅️ Back", "callback_data": "admin_panel", "style": "primary"}],
        ]

    def ban_manage_buttons(self):
        return [
            [{"text": "➕ Ban User", "callback_data": "admin_banuser", "style": "danger"}],
            [{"text": "➖ Unban User", "callback_data": "admin_unbanmenu", "style": "success"}],
            [{"text": "📋 Banned List", "callback_data": "admin_banned", "style": "primary"}],
            [{"text": "⬅️ Back", "callback_data": "admin_panel", "style": "primary"}],
        ]

    def start_caption(self, first_name):
        return (
            "╔══════════════════════════════╗\n"
            "║       ⚡ <b>ZORO TASK BOT V3</b> ⚡       ║\n"
            "╚══════════════════════════════╝\n\n"
            f"👋 Welcome, <b>{escape(first_name or 'User')}</b>!\n\n"
            "⚡ Select a task below, then send its link.\n"
            "📤 Progress will be shown step by step.\n"
            "🗑️ Your link will be deleted after completion.\n"
            "──────────────────────────────\n"
            "🟢 Ready to go!"
        )

    # ---------------- HANDLERS ----------------
    def handle_start(self, chat_id, user_id, first_name):
        self.user_mode.pop(chat_id, None)
        self.send_photo(chat_id, self.start_caption(first_name), self.start_buttons(user_id))

    def show_task_prompt(self, chat_id, key, old_message_id=None):
        task = self.custom_tasks.get(key)
        if not task:
            self.clear_and_send(chat_id, old_message_id, "❌ Task not found. Send /start")
            return
        self.user_mode[chat_id] = key
        param_key = task.get("param_key", "clickid")
        text = (
            f"📤 <b>{escape(task.get('name', key))}</b> selected.\n\n"
            f"Send a link containing <code>{escape(param_key)}</code>.\n"
            f"──────────────────────────────\n"
            f"⚡ Progress shown step by step\n"
            f"🗑️ Your link auto-deletes after completion"
        )
        self.clear_and_edit(chat_id, old_message_id, text, "HTML", self.task_prompt_buttons())

    def show_admin(self, chat_id, user_id, old_message_id=None):
        self.clear_and_send(
            chat_id, old_message_id,
            "⚙️ <b>ADMIN PANEL</b>\n──────────────────────────────\nChoose an action:",
            "HTML",
            self.admin_buttons(user_id),
        )

    def show_manage_admins(self, chat_id, old_message_id=None):
        self.clear_and_send(
            chat_id, old_message_id,
            "🔑 <b>MANAGE ADMINS</b>\n──────────────────────────────\nChoose an action:",
            "HTML",
            self.admin_manage_buttons(),
        )

    def show_ban_menu(self, chat_id, old_message_id=None):
        self.clear_and_send(
            chat_id, old_message_id,
            "🚫 <b>BAN / UNBAN</b>\n──────────────────────────────\nChoose an action:",
            "HTML",
            self.ban_manage_buttons(),
        )

    def show_list_admins(self, chat_id, old_message_id=None):
        lines = ["🔑 <b>Admins</b>", "──────────────────────────────"]
        for a in sorted(self.admins):
            tag = " 👑" if int(a) == int(SUPER_ADMIN_ID) else ""
            info = self.users.get(str(a), {})
            name = info.get("name", "Unknown")
            lines.append(f"• <code>{a}</code> — {escape(name)}{tag}")
        self.clear_and_send(
            chat_id, old_message_id, "\n".join(lines), "HTML",
            [self.back_button("admin_admins")]
        )

    def show_users(self, chat_id, old_message_id=None):
        if not self.users:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No users tracked yet.", None,
                [self.back_button()]
            )
            return
        items = sorted(self.users.items(), key=lambda x: x[1].get("last_seen", ""), reverse=True)
        lines = [f"👥 <b>Users</b> — total: <b>{len(items)}</b>", "──────────────────────────────"]
        for uid, info in items[:50]:
            uname = info.get("username") or ""
            banned_tag = " 🚫" if self.is_banned(uid) else ""
            line = f"• <b>{escape(info.get('name', 'Unknown'))}</b>{banned_tag}"
            if uname:
                line += f" (@{escape(uname)})"
            line += f"\n  🆔 <code>{escape(uid)}</code>\n  🕐 {escape(info.get('last_seen', ''))}"
            lines.append(line)
        if len(items) > 50:
            lines.append(f"\n… and {len(items) - 50} more")
        self.clear_and_send(
            chat_id, old_message_id, "\n".join(lines), "HTML",
            [self.back_button()]
        )

    def show_banned(self, chat_id, old_message_id=None):
        if not self.banned:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No banned users.", None,
                [self.back_button("admin_banmenu")]
            )
            return
        lines = [f"🚫 <b>Banned Users</b> — total: <b>{len(self.banned)}</b>", "──────────────────────────────"]
        for uid in sorted(self.banned):
            info = self.users.get(str(uid), {})
            name = info.get("name", "Unknown")
            uname = info.get("username") or ""
            line = f"• <b>{escape(name)}</b>"
            if uname:
                line += f" (@{escape(uname)})"
            line += f"\n  🆔 <code>{uid}</code>"
            lines.append(line)
        self.clear_and_send(
            chat_id, old_message_id, "\n".join(lines), "HTML",
            [self.back_button("admin_banmenu")]
        )

    def show_unban_list(self, chat_id, old_message_id=None):
        if not self.banned:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No banned users to unban.", None,
                [self.back_button("admin_banmenu")]
            )
            return
        buttons = []
        for uid in sorted(self.banned):
            info = self.users.get(str(uid), {})
            name = info.get("name", "Unknown")
            buttons.append([{
                "text": f"🟢 Unban {name} ({uid})"[:60],
                "callback_data": f"unban_{uid}",
                "style": "success",
            }])
        buttons.append(self.back_button("admin_banmenu"))
        self.clear_and_send(chat_id, old_message_id, "Tap to unban a user:", "HTML", buttons)

    def show_rem_admin_list(self, chat_id, old_message_id=None):
        removable = [a for a in sorted(self.admins) if int(a) != int(SUPER_ADMIN_ID)]
        if not removable:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No removable admins.", None,
                [self.back_button("admin_admins")]
            )
            return
        buttons = []
        for a in removable:
            info = self.users.get(str(a), {})
            name = info.get("name", "Unknown")
            buttons.append([{
                "text": f"➖ Remove {name} ({a})"[:60],
                "callback_data": f"remadmin_{a}",
                "style": "danger",
            }])
        buttons.append(self.back_button("admin_admins"))
        self.clear_and_send(chat_id, old_message_id, "Tap to remove an admin:", "HTML", buttons)

    def show_tasks(self, chat_id, old_message_id=None):
        if not self.custom_tasks:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No tasks saved", None,
                [self.back_button()]
            )
            return
        msg = "📋 <b>Task List</b>\n──────────────────────────────\n"
        for key, task in self.custom_tasks.items():
            msg += (
                f"• {escape(task.get('emoji', '🔹'))} <b>{escape(task.get('name', key))}</b> "
                f"(<code>{escape(key)}</code>) — {len(task.get('steps', []))} steps\n"
            )
        self.clear_and_send(
            chat_id, old_message_id, msg, "HTML",
            [self.back_button()]
        )

    def show_running(self, chat_id, old_message_id=None):
        if not self.running_ids:
            self.clear_and_send(
                chat_id, old_message_id, "📭 No IDs running", None,
                [self.back_button()]
            )
            return
        msg = "🔄 <b>Running IDs</b>\n──────────────────────────────\n"
        for cid, info in self.running_ids.items():
            msg += f"• 🆔 <code>{escape(cid)}</code>\n   📌 {escape(info.get('task_name', 'Unknown'))}\n"
        self.clear_and_send(
            chat_id, old_message_id, msg, "HTML",
            [self.back_button()]
        )

    # ---------------- DELETE ANIMATION ----------------
    def delete_with_animation(self, chat_id, message_id):
        if not message_id:
            return
        for frame in [
            "🗑️ Deleting your link .",
            "🗑️ Deleting your link . .",
            "🗑️ Deleting your link . . .",
        ]:
            try:
                data = {"chat_id": chat_id, "message_id": message_id, "text": frame}
                requests.post(BASE_URL + "/editMessageText", data=data, timeout=10)
            except:
                pass
            time.sleep(0.4)
        self.delete_message(chat_id, message_id)

    # ---------------- TASK EXECUTION ----------------
    def fire_task(self, chat_id, task_key, param, user_id, username, first_name, original_message_id):
        task = self.custom_tasks.get(task_key)
        if not task:
            self.send_message(chat_id, "❌ Task not found!")
            with self.running_lock:
                self.running_ids.pop(param, None)
            return

        task_name = task.get("name", "Unknown")
        emoji = task.get("emoji", "🔹")
        steps = task.get("steps", [])
        total = len(steps)

        self.send_message(
            chat_id,
            f"{emoji} <b>{escape(task_name)}</b> started\n"
            f"🆔 ID: <code>{escape(param)}</code>\n"
            f"📊 Total steps: <b>{total}</b>\n"
            f"──────────────────────────────\n"
            f"⏳ Working...",
            "HTML",
        )
        self.send_alert(user_id, username, first_name, task_name, param)

        success = 0
        failed = 0
        for i, step in enumerate(steps, 1):
            url = step.get("url", "").replace("{id}", param)
            delay = max(0, int(step.get("delay", 0)))
            if delay > 0:
                self.send_message(chat_id, f"⏳ Waiting {delay} sec before step {i}...")
                time.sleep(delay)
            try:
                r = requests.get(url, timeout=30, allow_redirects=True)
                snippet = r.text[:180].replace("\n", " ")
                if 200 <= r.status_code < 400:
                    success += 1
                    self.send_message(
                        chat_id,
                        f"🟢 Step {i}/{total} complete\nHTTP: <code>{r.status_code}</code>\nResponse: <code>{escape(snippet)}</code>",
                        "HTML",
                    )
                else:
                    failed += 1
                    self.send_message(
                        chat_id,
                        f"🟡 Step {i}/{total} returned {r.status_code}\nResponse: <code>{escape(snippet)}</code>",
                        "HTML",
                    )
            except Exception as e:
                failed += 1
                self.send_message(chat_id, f"🔴 Step {i}/{total} failed\n<code>{escape(str(e)[:200])}</code>", "HTML")

        if failed == 0:
            final = (
                f"🎉 <b>{escape(task_name)} completed</b>\n"
                f"🆔 ID: <code>{escape(param)}</code>\n"
                f"✅ Success: <b>{success}</b> / {total}"
            )
        else:
            final = (
                f"⚠️ <b>{escape(task_name)} finished with errors</b>\n"
                f"🆔 ID: <code>{escape(param)}</code>\n"
                f"✅ Success: <b>{success}</b>\n"
                f"❌ Failed: <b>{failed}</b>"
            )
        self.send_message(chat_id, final, "HTML")
        time.sleep(1)
        self.delete_with_animation(chat_id, original_message_id)
        with self.running_lock:
            self.running_ids.pop(param, None)

    def process_link(self, message, mode, user_id, username, first_name):
        chat_id = message["chat"]["id"]
        message_id = message.get("message_id")
        text = message.get("text", "")
        task = self.custom_tasks.get(mode)
        if not task:
            return
        param_key = task.get("param_key", "clickid")
        param = self.extract_value(text, param_key)
        if not param:
            self.send_message(
                chat_id,
                f"❌ No '<code>{escape(param_key)}</code>' found in URL\n\n"
                f"Send link with <b>{escape(param_key)}</b> parameter.\n"
                f"Or use /start to go to menu.",
                "HTML",
            )
            return
        with self.running_lock:
            if param in self.running_ids:
                info = self.running_ids[param]
                self.send_message(
                    chat_id,
                    f"⚠️ ID already running!\n\n"
                    f"🆔 ID: <code>{escape(param)}</code>\n"
                    f"📌 Task: {escape(info.get('task_name', 'Unknown'))}\n\n"
                    f"⏳ Please wait for it to complete.",
                    "HTML",
                )
                return
            self.running_ids[param] = {"task_name": task.get("name", "Unknown")}
        threading.Thread(
            target=self.fire_task,
            args=(chat_id, mode, param, user_id, username, first_name, message_id),
            daemon=True,
        ).start()

    # ---------------- ADMIN TEXT INPUT FLOW ----------------
    def handle_admin_text(self, chat_id, text, user_id):
        state = self.adding_task.get(chat_id)
        if not state:
            return False
        if text == "/cancel":
            self.adding_task.pop(chat_id, None)
            self.show_admin(chat_id, user_id)
            return True
        step = state.get("step")

        # ---- Add admin ----
        if step == "add_admin":
            if not self.is_super_admin(user_id):
                self.adding_task.pop(chat_id, None)
                self.send_message(chat_id, "🔒 Only super admin.")
                return True
            tid = text.strip()
            if not tid.isdigit():
                self.send_message(chat_id, "❌ Send a numeric user ID.")
                return True
            new_id = int(tid)
            self.admins.add(new_id)
            self.save_admins()
            self.adding_task.pop(chat_id, None)
            self.send_message(
                chat_id,
                f"🟢 Admin added: <code>{new_id}</code>",
                "HTML",
                [self.back_button("admin_admins")]
            )
            try:
                self.send_message(new_id, "🟢 You are now an admin of Zoro Task Bot. Send /start.")
            except:
                pass
            return True

        # ---- Ban user ----
        if step == "ban_user":
            tid = text.strip()
            if not tid.isdigit():
                self.send_message(chat_id, "❌ Send a numeric user ID.")
                return True
            bid = int(tid)
            if self.is_admin(bid):
                self.send_message(chat_id, "🔒 Cannot ban an admin.")
                self.adding_task.pop(chat_id, None)
                return True
            self.banned.add(bid)
            self.save_banned()
            self.adding_task.pop(chat_id, None)
            self.send_message(
                chat_id,
                f"🚫 Banned: <code>{bid}</code>",
                "HTML",
                [self.back_button("admin_banmenu")]
            )
            try:
                self.send_message(bid, "🚫 You have been banned from using this bot.")
            except:
                pass
            return True

        # ---- Add task: name ----
        if step == "name":
            if not text.strip():
                self.send_message(chat_id, "Send a task name.")
                return True
            state["name"] = text.strip()
            state["step"] = "param"
            self.send_message(
                chat_id,
                "📝 Step 2/3: Send parameter key\nExample: clickid / click_id / tid\n\nSend /cancel to go back.",
                None,
                [self.back_button()]
            )
            return True

        # ---- Add task: param ----
        if step == "param":
            if not re.fullmatch(r"[A-Za-z0-9_~-]{1,40}", text.strip()):
                self.send_message(chat_id, "Invalid parameter key.")
                return True
            state["param_key"] = text.strip()
            state["step"] = "urls"
            self.send_message(
                chat_id,
                "📝 Step 3/3: Send URLs with delays\n\n"
                "Format:\nurl1,delay1|url2,delay2\n\n"
                "Each URL MUST contain {id}\n\n"
                "Send /cancel to go back.",
                None,
                [self.back_button()]
            )
            return True

        # ---- Add task: urls ----
        if step == "urls":
            try:
                steps = []
                for part in text.split("|"):
                    part = part.strip()
                    if not part:
                        continue
                    if "," in part:
                        url, delay = part.rsplit(",", 1)
                        delay = int(delay.strip())
                    else:
                        url, delay = part, 0
                    url = url.strip()
                    if "{id}" not in url:
                        raise ValueError("Every URL must contain {id}")
                    steps.append({"url": url, "delay": delay})
                if not steps:
                    raise ValueError("No URLs supplied")
                key = re.sub(r"[^a-z0-9_]+", "_", state["name"].lower()).strip("_")
                if not key:
                    raise ValueError("Bad task name")
                self.custom_tasks[key] = {
                    "name": state["name"],
                    "emoji": "⚡",
                    "param_key": state.get("param_key", "clickid"),
                    "steps": steps,
                }
                self.save_tasks()
                self.send_message(
                    chat_id,
                    f"🟢 Task <b>{escape(state['name'])}</b> added!\nKey: <code>{escape(key)}</code>",
                    "HTML",
                    [self.back_button()]
                )
            except Exception as e:
                self.send_message(
                    chat_id,
                    f"🔴 Error:\n<code>{escape(str(e))}</code>\n\nSend URLs again or /cancel",
                    "HTML",
                    [self.back_button()]
                )
                return True
            self.adding_task.pop(chat_id, None)
            return True

        # ---- Delete task ----
        if step == "delete":
            if text in self.custom_tasks:
                self.custom_tasks.pop(text)
                self.save_tasks()
                self.send_message(
                    chat_id,
                    f"🟢 Task <code>{escape(text)}</code> deleted!",
                    "HTML",
                    [self.back_button()]
                )
            else:
                self.send_message(
                    chat_id,
                    f"🔴 Task <code>{escape(text)}</code> not found!",
                    "HTML",
                    [self.back_button()]
                )
            self.adding_task.pop(chat_id, None)
            return True
        return False

    # ---------------- IMAGE HANDLER ----------------
    def handle_setimage(self, message, user_id):
        if not self.is_admin(user_id):
            return False
        photos = message.get("photo")
        if not photos:
            return False
        file_id = photos[-1]["file_id"]
        self.save_image(file_id)
        self.send_message(
            message["chat"]["id"],
            "🟢 Banner image set! It will be used on /start.",
            None,
            [self.back_button()]
        )
        return True

    # ---------------- MESSAGE ROUTER ----------------
    def handle_message(self, message):
        chat_id = message["chat"]["id"]
        user = message.get("from", {})
        user_id = user.get("id")
        username = user.get("username") or "No Username"
        first_name = user.get("first_name") or "Unknown"
        text = message.get("text", "") or message.get("caption", "")

        self.track_user(user)

        if self.is_banned(user_id) and not self.is_admin(user_id):
            self.send_message(chat_id, "🚫 You are banned from using this bot.")
            return

        if message.get("photo") and text.strip() == "/setimage":
            self.handle_setimage(message, user_id)
            return

        if not text:
            return

        if self.is_admin(user_id) and self.handle_admin_text(chat_id, text, user_id):
            return

        if text == "/start":
            self.handle_start(chat_id, user_id, first_name)
            return

        if text.startswith("/") and self.is_admin(user_id):
            if self.handle_admin_command(chat_id, text, user_id):
                return

        if chat_id in self.user_mode:
            self.process_link(message, self.user_mode[chat_id], user_id, username, first_name)
            return

        self.handle_start(chat_id, user_id, first_name)

    def handle_admin_command(self, chat_id, text, user_id):
        if text == "/admin":
            self.show_admin(chat_id, user_id)
            return True
        if text == "/users":
            self.show_users(chat_id)
            return True
        if text == "/banned":
            self.show_banned(chat_id)
            return True
        if text == "/admins":
            self.show_list_admins(chat_id)
            return True
        if text == "/tasks":
            self.show_tasks(chat_id)
            return True
        if text == "/running":
            self.show_running(chat_id)
            return True
        if text == "/removeimage":
            self.save_image("")
            self.send_message(chat_id, "🟢 Image removed.", None, [self.back_button()])
            return True
        if text == "/cancel":
            self.adding_task.pop(chat_id, None)
            self.show_admin(chat_id, user_id)
            return True
        return False

    # ---------------- CALLBACK ROUTER ----------------
    def handle_callback(self, cb):
        msg = cb.get("message", {})
        chat_id = msg.get("chat", {}).get("id")
        old_message_id = msg.get("message_id")
        user = cb.get("from", {})
        user_id = user.get("id")
        username = user.get("username") or "No Username"
        first_name = user.get("first_name") or "Unknown"
        data = cb.get("data", "")
        self.answer_cb(cb["id"])
        self.track_user(user)

        if self.is_banned(user_id) and not self.is_admin(user_id):
            self.clear_and_send(chat_id, old_message_id, "🚫 You are banned from using this bot.")
            return

        # -------- User side --------
        if data == "back" or data == "change_task":
            self.delete_message(chat_id, old_message_id)
            self.handle_start(chat_id, user_id, first_name)
            return

        if data.startswith("mode_"):
            key = data[5:]
            if key in self.custom_tasks:
                self.show_task_prompt(chat_id, key, old_message_id)
            return

        # Everything below is admin-only
        if not self.is_admin(user_id):
            self.clear_and_send(chat_id, old_message_id, "⚠️ Invalid button. Send /start")
            return

        # -------- Admin panel main --------
        if data == "admin_panel":
            self.show_admin(chat_id, user_id, old_message_id)

        elif data == "admin_addtask":
            self.clear_and_edit(
                chat_id, old_message_id,
                "📝 Step 1/3: Send task name\nExample: MY TASK\n\nSend /cancel to go back.",
                None,
                [self.back_button()]
            )
            self.adding_task[chat_id] = {"step": "name"}

        elif data == "admin_deltask":
            if self.custom_tasks:
                msg_txt = "🗑️ Send task key to delete:\n\n"
                for key, task in self.custom_tasks.items():
                    msg_txt += f"• <code>{escape(key)}</code> — {escape(task.get('name', key))}\n"
                self.clear_and_edit(
                    chat_id, old_message_id, msg_txt, "HTML",
                    [self.back_button()]
                )
                self.adding_task[chat_id] = {"step": "delete"}
            else:
                self.clear_and_edit(
                    chat_id, old_message_id, "📭 No tasks to delete", None,
                    [self.back_button()]
                )

        elif data == "admin_tasks":
            self.show_tasks(chat_id, old_message_id)

        elif data == "admin_running":
            self.show_running(chat_id, old_message_id)

        elif data == "admin_users":
            self.show_users(chat_id, old_message_id)

        elif data == "admin_setimage":
            self.clear_and_edit(
                chat_id, old_message_id,
                "🖼️ Send a photo with caption <code>/setimage</code> to set the welcome banner.\n"
                "Or send <code>/removeimage</code> to remove.",
                "HTML",
                [self.back_button()]
            )

        # -------- Ban menu --------
        elif data == "admin_banmenu":
            self.show_ban_menu(chat_id, old_message_id)

        elif data == "admin_banuser":
            self.clear_and_edit(
                chat_id, old_message_id,
                "🚫 Send the <b>user ID</b> to ban.\n\n"
                "Tip: check 👥 Users to find the ID.\n\n"
                "Send /cancel to go back.",
                "HTML",
                [self.back_button("admin_banmenu")]
            )
            self.adding_task[chat_id] = {"step": "ban_user"}

        elif data == "admin_unbanmenu":
            self.show_unban_list(chat_id, old_message_id)

        elif data == "admin_banned":
            self.show_banned(chat_id, old_message_id)

        elif data.startswith("unban_"):
            try:
                uid = int(data[6:])
            except:
                return
            if uid in self.banned:
                self.banned.discard(uid)
                self.save_banned()
                try:
                    self.send_message(uid, "🟢 You have been unbanned. Send /start to continue.")
                except:
                    pass
            self.show_unban_list(chat_id, old_message_id)

        # -------- Admin management --------
        elif data == "admin_admins":
            if self.is_super_admin(user_id):
                self.show_manage_admins(chat_id, old_message_id)
            else:
                self.clear_and_edit(chat_id, old_message_id, "🔒 Only super admin can manage admins.", None, [self.back_button()])

        elif data == "admin_addadmin":
            if not self.is_super_admin(user_id):
                self.clear_and_edit(chat_id, old_message_id, "🔒 Only super admin can add admins.", None, [self.back_button()])
                return
            self.clear_and_edit(
                chat_id, old_message_id,
                "➕ Send the <b>user ID</b> to add as admin.\n\n"
                "Tip: check 👥 Users to find the ID.\n\n"
                "Send /cancel to go back.",
                "HTML",
                [self.back_button("admin_admins")]
            )
            self.adding_task[chat_id] = {"step": "add_admin"}

        elif data == "admin_remadmin":
            if not self.is_super_admin(user_id):
                self.clear_and_edit(chat_id, old_message_id, "🔒 Only super admin can remove admins.", None, [self.back_button()])
                return
            self.show_rem_admin_list(chat_id, old_message_id)

        elif data == "admin_listadmins":
            if self.is_super_admin(user_id):
                self.show_list_admins(chat_id, old_message_id)
            else:
                self.clear_and_edit(chat_id, old_message_id, "🔒 Only super admin can view admins.", None, [self.back_button()])

        elif data.startswith("remadmin_"):
            if not self.is_super_admin(user_id):
                return
            try:
                rid = int(data[9:])
            except:
                return
            if rid == int(SUPER_ADMIN_ID):
                self.clear_and_edit(chat_id, old_message_id, "🔒 Cannot remove super admin.", None, [self.back_button("admin_admins")])
                return
            if rid in self.admins:
                self.admins.discard(rid)
                self.save_admins()
            self.show_rem_admin_list(chat_id, old_message_id)

        else:
            self.clear_and_edit(chat_id, old_message_id, "⚠️ Invalid button. Send /start", None, [self.back_button()])

    # ---------------- MAIN LOOP ----------------
    def run(self):
        if BOT_TOKEN == "PASTE_NEW_TOKEN_HERE":
            print("❌ Set BOT_TOKEN at the top of this file.")
            return
        print("✅ Bot is running...")
        while True:
            try:
                for update in self.get_updates():
                    self.offset = update["update_id"] + 1
                    if "callback_query" in update:
                        self.handle_callback(update["callback_query"])
                    elif "message" in update:
                        self.handle_message(update["message"])
            except KeyboardInterrupt:
                print("Bot stopped.")
                break
            except Exception as e:
                print("❌ Loop error:", e)
                time.sleep(3)


if __name__ == "__main__":
    bot = Bot()
    bot.run()
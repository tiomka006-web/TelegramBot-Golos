import json, os, html, time, telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

F = "data.json"
DEF_DB={'token': '9264581668:AAEj8sgO9WekGMMrBbxWMshpnSPF8c4hgLY', 'admin_id': 7948321179, 'groups': {'-1003780588094': {'title': '🔥ティオムカ🔥 и Ляля ❤️', 'users': {}}, '-1005893009990': {'title': 'БаБсОвЕт только свежие новости', 'users': {}}}, 'admins': [7948321179, 6066453917], 'last': '-1005893009990'}
db=json.load(open(F,encoding="utf-8")) if os.path.exists(F) else DEF_DB.copy()
save = lambda: json.dump(db, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

if not db.get("token") or not db.get("admin_id"):
    db["token"] = input("TOKEN: ").strip()
    db["admin_id"] = int(input("ADMIN_ID: ").strip())
    db.setdefault("groups", {})
    save()

OWN = int(db["admin_id"])
db.setdefault("admins", [])
if OWN not in db["admins"]:
    db["admins"].append(OWN)
    save()

bot = telebot.TeleBot(db["token"], parse_mode="HTML")
st = {}
adm = lambda u: int(u) in [int(x) for x in db.get("admins", [])]

def kb_main():
    k = ReplyKeyboardMarkup(resize_keyboard=True)
    k.row(KeyboardButton("📋 Мои группы"), KeyboardButton("✍️ Быстрый пост"))
    k.row(KeyboardButton("📣 Созвать всех"), KeyboardButton("⚡️ В последнюю группу"))
    return k

def find_g(q):
    it = list(db["groups"].items())
    if q.isdigit() and 0 <= int(q) - 1 < len(it):
        return it[int(q) - 1][0], it[int(q) - 1][1]["title"]
    for c, i in it:
        if q.lower() in i["title"].lower():
            return c, i["title"]
    return None, None

def tag_all(cid, txt=""):
    u = {}
    try:
        for a in bot.get_chat_administrators(cid):
            if not a.user.is_bot:
                u[str(a.user.id)] = a.user.first_name
    except Exception:
        pass
    for uid, i in db["groups"].get(str(cid), {}).get("users", {}).items():
        u[uid] = i["name"]
    if not u:
        return 0
    if txt:
        bot.send_message(cid, html.escape(txt))
    m = [f'<a href="tg://user?id={k}">{html.escape(v)}</a>' for k, v in u.items()]
    for i in range(0, len(m), 5):
        bot.send_message(cid, "📣 " + " ".join(m[i:i + 5]))
        time.sleep(0.4)
    return len(m)

def pick_g(cid, act, txt="Выберите группу:"):
    if not db["groups"]:
        return bot.send_message(cid, "Нет групп. Добавьте бота в группу и напишите там сообщение.", reply_markup=kb_main())
    k = InlineKeyboardMarkup()
    for i, (c, inf) in enumerate(db["groups"].items(), 1):
        k.add(InlineKeyboardButton(f"{i}. {inf['title']}", callback_data=f"{act}_{c}"))
    bot.send_message(cid, txt, reply_markup=k)

@bot.my_chat_member_handler()
def on_grp(e):
    if e.chat.type in ["group", "supergroup"]:
        c = str(e.chat.id)
        if e.new_chat_member.status in ["member", "administrator"]:
            db["groups"].setdefault(c, {"title": e.chat.title, "users": {}})["title"] = e.chat.title
            db["last"] = c
            save()
            for a in db["admins"]:
                try:
                    bot.send_message(a, f"✅ Добавлен в: <b>{html.escape(e.chat.title)}</b>", reply_markup=kb_main())
                except Exception:
                    pass
        elif e.new_chat_member.status in ["left", "kicked"]:
            db["groups"].pop(c, None)
            save()

@bot.message_handler(content_types=["migrate_to_chat_id"])
def on_migrate(m):
    old, new = str(m.chat.id), str(m.migrate_to_chat_id)
    if old in db["groups"]:
        db["groups"][new] = db["groups"].pop(old)
    if db.get("last") == old:
        db["last"] = new
    save()

@bot.message_handler(content_types=["new_chat_members", "left_chat_member"])
def clean(m):
    try:
        bot.delete_message(m.chat.id, m.message_id)
    except Exception:
        pass
    if m.new_chat_members:
        c = str(m.chat.id)
        db["groups"].setdefault(c, {"title": m.chat.title, "users": {}})
        for x in m.new_chat_members:
            if not x.is_bot:
                db["groups"][c]["users"][str(x.id)] = {"name": x.first_name, "username": f"@{x.username}" if x.username else "нет"}
        save()
@bot.message_handler(commands=["addadmin"], func=lambda m: m.chat.type == "private" and m.from_user.id == OWN)
def add_a(m):
    p = m.text.split(maxsplit=1)
    if len(p) < 2 or not p[1].isdigit():
        return bot.send_message(m.chat.id, "Формат: <code>/addadmin 123456789</code>")
    nid = int(p[1])
    if nid not in db["admins"]:
        db["admins"].append(nid)
        save()
    bot.send_message(m.chat.id, f"✅ Админ <code>{nid}</code> добавлен!")

@bot.message_handler(commands=["deladmin"], func=lambda m: m.chat.type == "private" and m.from_user.id == OWN)
def del_a(m):
    p = m.text.split(maxsplit=1)
    if len(p) < 2 or not p[1].isdigit() or int(p[1]) == OWN:
        return bot.send_message(m.chat.id, "Формат: <code>/deladmin 123456789</code>")
    rid = int(p[1])
    if rid in db["admins"]:
        db["admins"].remove(rid)
        save()
    bot.send_message(m.chat.id, f"🗑 Админ <code>{rid}</code> удалён.")

@bot.message_handler(commands=["admins"], func=lambda m: m.chat.type == "private" and adm(m.from_user.id))
def list_a(m):
    bot.send_message(m.chat.id, "<b>👑 Админы:</b>\n" + "\n".join(f"• <code>{x}</code>" for x in db["admins"]))

@bot.message_handler(commands=["all"], func=lambda m: m.chat.type in ["group", "supergroup"] and adm(m.from_user.id))
def all_g(m):
    try:
        bot.delete_message(m.chat.id, m.message_id)
    except Exception:
        pass
    p = m.text.split(maxsplit=1)
    try:
        tag_all(m.chat.id, p[1] if len(p) > 1 else "Внимание всем!")
    except Exception:
        pass

@bot.message_handler(commands=["start", "groups"], func=lambda m: m.chat.type == "private" and adm(m.from_user.id))
def start(m):
    st.pop(m.from_user.id, None)
    bot.send_message(m.chat.id, "<b>Пульт готов!</b>\n<code>/say 1 текст</code>\n<code>/tag 1 текст</code>\n<code>/addadmin ID</code>", reply_markup=kb_main())
    pick_g(m.chat.id, "g", "<b>Ваши группы:</b>")

@bot.message_handler(commands=["say"], func=lambda m: m.chat.type == "private" and adm(m.from_user.id))
def say(m):
    p = m.text.split(maxsplit=2)
    if len(p) < 3:
        return bot.send_message(m.chat.id, "<code>/say 1 текст</code>")
    c, ttl = find_g(p[1])
    if not c:
        return bot.send_message(m.chat.id, "Не найдено")
    try:
        bot.send_message(int(c), html.escape(p[2]))
        db["last"] = c
        save()
        bot.send_message(m.chat.id, f"✅ Отправлено в <b>{html.escape(ttl)}</b>", reply_markup=kb_main())
    except Exception as e:
        db["groups"].pop(c, None)
        save()
        bot.send_message(m.chat.id, f"❌ Ошибка (группа удалена из списка, напишите в ней любое сообщение): {e}")

@bot.message_handler(commands=["tag"], func=lambda m: m.chat.type == "private" and adm(m.from_user.id))
def tag(m):
    p = m.text.split(maxsplit=2)
    if len(p) < 2:
        return bot.send_message(m.chat.id, "<code>/tag 1 текст</code>")
    c, ttl = find_g(p[1])
    if not c:
        return bot.send_message(m.chat.id, "Не найдено")
    try:
        n = tag_all(int(c), p[2] if len(p) > 2 else "")
        db["last"] = c
        save()
        bot.send_message(m.chat.id, f"📣 Упомянуто: {n}", reply_markup=kb_main())
    except Exception as e:
        bot.send_message(m.chat.id, f"❌ Ошибка: {e}")

@bot.callback_query_handler(func=lambda cb: adm(cb.from_user.id))
def cbs(cb):
    uid = cb.from_user.id
    act, c = cb.data.split("_", 1)
    if c not in db["groups"]:
        return bot.answer_callback_query(cb.id, "Группа устарела, обновите /start")
    db["last"] = c
    save()
    ttl = db["groups"][c]["title"]
    if act == "g":
        k = InlineKeyboardMarkup()
        k.row(InlineKeyboardButton("✍️ Написать", callback_data=f"w_{c}"), InlineKeyboardButton("📌 И закрепить", callback_data=f"p_{c}"))
        k.row(InlineKeyboardButton("📣 Тегнуть всех", callback_data=f"t_{c}"), InlineKeyboardButton("👥 Участники", callback_data=f"u_{c}"))
        bot.edit_message_text(f"Группа: <b>{html.escape(ttl)}</b>", cb.message.chat.id, cb.message.message_id, reply_markup=k)
    elif act in ["w", "p", "t"]:
        st[uid] = (act, int(c))
        msg = {"w": "Отправьте сообщение или медиа:", "p": "Отправьте пост для закрепления:", "t": "Текст созыва (или -):"}[act]
        bot.send_message(cb.message.chat.id, f"<b>[{html.escape(ttl)}]</b> {msg}")
    elif act == "u":
        try:
            adms = bot.get_chat_administrators(int(c))
            al = [f"• {html.escape(a.user.first_name)} (@{a.user.username or 'нет'})" for a in adms]
            ul = [f"• {html.escape(v['name'])} ({v['username']})" for v in db["groups"][c]["users"].values()]
            bot.send_message(cb.message.chat.id, f"<b>👑 Админы:</b>\n" + "\n".join(al) + "\n\n<b>👥 Участники:</b>\n" + ("\n".join(ul) or "Пусто"))
        except Exception as e:
            bot.send_message(cb.message.chat.id, f"❌ Ошибка: {e}")
    bot.answer_callback_query(cb.id)

@bot.message_handler(content_types=["text", "photo", "video", "voice", "video_note", "sticker", "document", "audio"], func=lambda m: True)
def msgs(m):
    if m.chat.type in ["group", "supergroup"]:
        c = str(m.chat.id)
        db["groups"].setdefault(c, {"title": m.chat.title, "users": {}})["title"] = m.chat.title
        u = m.from_user
        if u and not u.is_bot:
            db["groups"][c]["users"][str(u.id)] = {"name": u.full_name, "username": f"@{u.username}" if u.username else "нет"}
        save()
        return
    uid = m.from_user.id
    if m.chat.type != "private" or not adm(uid):
        return
    if m.text == "📋 Мои группы":
        st.pop(uid, None)
        return pick_g(m.chat.id, "g", "<b>Ваши группы:</b>")
    elif m.text == "✍️ Быстрый пост":
        st.pop(uid, None)
        return pick_g(m.chat.id, "w", "Куда отправить?")
    elif m.text == "📣 Созвать всех":
        st.pop(uid, None)
        return pick_g(m.chat.id, "t", "Где созвать всех?")
    elif m.text == "⚡️ В последнюю группу":
        last = db.get("last")
        if not last or last not in db["groups"]:
            return bot.send_message(m.chat.id, "Сначала выберите группу.")
        st[uid] = ("w", int(last))
        return bot.send_message(m.chat.id, f"⚡️ <b>[{html.escape(db['groups'][last]['title'])}]</b> Отправьте сообщение:")
    if uid in st:
        act, cid = st.pop(uid)
        try:
            if act == "w":
                bot.copy_message(cid, m.chat.id, m.message_id)
                bot.send_message(m.chat.id, "✅ Опубликовано!", reply_markup=kb_main())
            elif act == "p":
                s = bot.copy_message(cid, m.chat.id, m.message_id)
                try:
                    bot.pin_chat_message(cid, s.message_id)
                    bot.send_message(m.chat.id, "📌 Закреплено!", reply_markup=kb_main())
                except Exception:
                    bot.send_message(m.chat.id, "✅ Отправлено (дайте права админа для закрепа).", reply_markup=kb_main())
            elif act == "t":
                n = tag_all(cid, "" if m.text == "-" else (m.text or ""))
                bot.send_message(m.chat.id, f"📣 Упомянуто: {n}", reply_markup=kb_main())
        except Exception as e:
            db["groups"].pop(str(cid), None)
            save()
            bot.send_message(m.chat.id, f"❌ Не удалось отправить (напишите в группе любое сообщение и выберите её заново): {e}", reply_markup=kb_main())

from flask import Flask
from threading import Thread
app=Flask(__name__)
@app.route("/")
def home(): return "OK"
Thread(target=lambda:app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))).start()
print("🚀 Бот запущен!")
bot.infinity_polling(allowed_updates=["message", "callback_query", "my_chat_member"])

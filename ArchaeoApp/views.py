from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CommandHandler, ContextTypes, ApplicationBuilder, MessageHandler, filters, CallbackContext, CallbackQueryHandler
import os, json
from dotenv import load_dotenv
import logging
import itertools
from ArchaeoApp.defs import connect_to_db, get_cities, get_towns, get_sites, get_site_detail, insert_botlog, insert_into_tempsites


# === 初始化 ===
load_dotenv()
token = str(os.getenv("Archaeo_TOKEN"))

BOT = ApplicationBuilder().token(token).build()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


# === db 資料 ===
RAWDATA = connect_to_db()
CITYLIST = get_cities(RAWDATA)  # type: ignore


# === 工具函式 ===
def buildKeyboard(tablelist: list, prefix=""):

    keyboard = []
    for a, b in itertools.zip_longest(tablelist[::2], tablelist[1::2], fillvalue=None):
        if a is not None and b is not None:
            keyboard.append([InlineKeyboardButton(a, callback_data=f"{prefix}{a}"), InlineKeyboardButton(b, callback_data=f"{prefix}{b}")])
        elif a is not None and b is None:
            keyboard.append([InlineKeyboardButton(a, callback_data=f"{prefix}{a}")])
    return keyboard


# === Bot handlers ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.message:
        await update.message.reply_text("Hello, I'm your test TG bot!")


# async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):

#     if update.message:
#         await update.message.reply_text(f"{update.message.text}")


async def add_new_site(update: Update, context: CallbackContext):
    if update.message and context.user_data.get("city") and context.user_data.get("town") and (context.user_data.get("name")) is None:
        # print(context.user_data)
        context.user_data["name"] = update.message.text.strip()
        await update.message.reply_text(text=f"You enetered {context.user_data["name"]}, please enter the 文化類型: ")

    elif update.message and context.user_data.get("name") and (context.user_data.get("culturetype")) is None:
        # print(context.user_data)
        context.user_data["culturetype"] = update.message.text.strip()
        await update.message.reply_text(text=f"You enetered {context.user_data["culturetype"]}, please enter the 文化內涵: ")

    elif update.message and context.user_data.get("culturetype") and (context.user_data.get("des")) is None:
        # print(context.user_data)
        context.user_data["des"] = update.message.text.strip()
        await update.message.reply_text(text=f"You enetered {context.user_data["des"]}, please enter the 經緯度座標(範例(23.5, 121.3)): ")

    elif update.message and context.user_data.get("des") and (context.user_data.get("lat")) is None:
        # 取出 update_id
        update_id = update.update_id
        # 取出 chat id
        chat_id = update.message.chat.id
        # 取出訊息的日期 (UTC)
        date_utc = update.message.date
        # print(update_id, chat_id, date_utc)

        city = context.user_data["city"]
        town = context.user_data["town"]
        name = context.user_data["name"]
        culturetype = context.user_data["culturetype"]
        des = context.user_data["des"]
        addtime = update.message.date
        try:
            lat = update.message.text.split(",")[0].replace("(", "").strip()
            lng = update.message.text.split(",")[1].replace(")", "").strip()
            # print(city, town, name, culturetype, des, lat, lng)
            insert_botlog(update_id, chat_id, date_utc)
            insert_into_tempsites(name, culturetype, lat, lng, town, city, des, addtime)
            await update.message.reply_text(text=f"已新增")
            context.user_data.clear()
        except Exception as e:
            # print(e)
            context.user_data.clear()
            await update.message.reply_text(text=f"座標格式錯誤！請重新步驟")
    else:
        await update.message.reply_text(text=f"不要亂輸入！")


async def cityButton(update: Update, context: CallbackContext):

    if update.message:
        cmd = update.message.text
        if cmd == "/as":
            await update.message.reply_text("Please wait, it may take a few seconds")
            reply_markup = InlineKeyboardMarkup(buildKeyboard(CITYLIST, prefix=cmd))  # type: ignore
            await update.message.reply_text("Please choose the city: ", reply_markup=reply_markup)
        elif cmd == "/new":
            await update.message.reply_text("Please wait, it may take a few seconds")
            reply_markup = InlineKeyboardMarkup(buildKeyboard(CITYLIST, prefix=cmd))  # type: ignore
            await update.message.reply_text("Please choose the city: ", reply_markup=reply_markup)


async def queryButton(update: Update, context: CallbackContext):

    query = update.callback_query
    await query.answer()  # type: ignore

    # 　查詢
    if query.data and "/as" in query.data:
        data = query.data[-3:]
        towns = get_towns(RAWDATA, data)
        reply_markup = InlineKeyboardMarkup(buildKeyboard(towns, prefix=f"{data}*"))

        await query.edit_message_text(text=f"You choose {data}, please choose town: ", reply_markup=reply_markup)

    elif query.data and "*" in query.data:
        city, town = query.data.split("*")
        sites = get_sites(RAWDATA, city=city, town=town)
        reply_markup = InlineKeyboardMarkup(buildKeyboard(tablelist=sites, prefix=f"{city}_{town}_"))

        await query.edit_message_text(f"You choose {town}, please choose site: ", reply_markup=reply_markup)

    elif query.data and "_" in query.data:
        # 本次 query 的唯一值
        chat_instance = query.chat_instance
        # 使用者 id
        chat_id = query.message.chat.id  # type: ignore
        # 查詢時間
        _time = query.message.edit_date  # type: ignore

        insert_botlog(chat_instance, chat_id, _time)

        city, town, site = query.data.split("_")
        site_detail = get_site_detail(RAWDATA, city, town, site)
        await query.edit_message_text(f"You choose {site}")
        await context.bot.send_venue(
            chat_id=chat_id, latitude=float(site_detail["lat"]), longitude=float(site_detail["lng"]), title=site_detail["name"], address="NONE"
        )
        if site_detail["rating"]:
            await context.bot.send_message(chat_id=chat_id, text=f"遺址等級：{site_detail['rating']}")
        if site_detail["culture_type"]:
            await context.bot.send_message(
                chat_id=chat_id, text=f"文化類型：{str(site_detail['culture_type']).replace("\", \"", "、").replace("[\"", "").replace("\"]", "")}"
            )
        if site_detail["era"]:
            await context.bot.send_message(
                chat_id=chat_id, text=f"所屬年代：{str(site_detail['era']).replace("\", \"", "、").replace("[\"", "").replace("\"]", "")}"
            )

        # 新增
    elif query.data and "/new" in query.data:  # type: ignore
        data = query.data[-3:]  # type: ignore
        towns = get_towns(RAWDATA, data)  # type: ignore
        reply_markup = InlineKeyboardMarkup(buildKeyboard(towns, prefix=f"{data}$"))
        await query.edit_message_text(text=f"You choose {data}, please choose town: ", reply_markup=reply_markup)

    elif query.data and "$" in query.data:  # type: ignore
        city, town = query.data.split("$")  # type: ignore
        context.user_data["city"] = city
        context.user_data["town"] = town
        # print(context.user_data)
        await query.edit_message_text(text=f"You choose {city}, please choose {town}, please enter the site name: ")


# === 註冊 handlers ===
BOT.add_handler(CommandHandler("start", start))
BOT.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, add_new_site))
BOT.add_handler(CommandHandler("as", cityButton))
BOT.add_handler(CommandHandler("new", cityButton))
BOT.add_handler(CallbackQueryHandler(queryButton))


# === Django view ===
@csrf_exempt
async def ArchaeoBOT(request):
    if request.method == "POST":
        try:
            body = request.body.decode("utf-8")
            if not body:
                return JsonResponse({"status": "error", "reason": "empty body"}, status=400)

            data = json.loads(body)
            """
            if not isinstance(data, dict):
                return JsonResponse({"status": "error", "reason": "invalid JSON type"}, status=400)

            update = Update.de_json(data, app.bot)
            await app.process_update(update)
            """

            # 使用 'async with app:' 會自動幫你處理 initialize() 和 start()
            # 並且在結束時安全地關閉連線，避免 httpx 報錯
            async with BOT:
                update = Update.de_json(data, BOT.bot)
                await BOT.process_update(update)

            return JsonResponse({"status": "ok"})
        except json.JSONDecodeError:
            return JsonResponse({"status": "error", "reason": "invalid JSON"}, status=400)
        except Exception as e:
            return JsonResponse({"status": "error", "reason": str(e)}, status=500)

    return JsonResponse({"status": "Not ok"}, status=405)

import os
from datetime import time
from typing import List
from pytz import timezone
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# ========= 설정(환경변수 우선) =========
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")  # 반드시 Render Environment에 넣기

# TARGET_CHAT_IDS: 쉼표로 구분된 chat_id들. 예: "-1001111111111,-1002222222222,123456789"
def _parse_chat_ids(env_val: str) -> List[int]:
    if not env_val:
        return []
    items = [x.strip() for x in env_val.split(",") if x.strip()]
    out = []
    for it in items:
        try:
            out.append(int(it))
        except Exception:
            print(f"[경고] 잘못된 chat_id 무시됨: {it}")
    return out

TARGET_CHAT_IDS = _parse_chat_ids(os.getenv("TARGET_CHAT_IDS", ""))

# 시간대와 발송 시각(기본: 11:00,16:00,19:00)
TZ = timezone(os.getenv("TIMEZONE", "Asia/Manila"))
POST_TIMES = [t.strip() for t in os.getenv("POST_TIMES", "11:00,16:00,19:00").split(",") if t.strip()]

# ========= 명령어 =========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "안녕! 예약 글쓰기 봇입니다.\n"
        "/id - 이 채팅의 chat_id 알려주기\n"
        "/now 텍스트 - 지금 이 채팅에 즉시 보내기\n"
        "/help - 도움말"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "환경변수 사용:\n"
        "- TELEGRAM_BOT_TOKEN: BotFather 토큰\n"
        "- TARGET_CHAT_IDS: 쉼표구분 chat_id들 (예: -100123,-100456,123456)\n"
        "- TIMEZONE: 기본 Asia/Manila\n"
        "- POST_TIMES: 기본 11:00,16:00,19:00\n"
        "\n/id 로 chat_id 확인 후 TARGET_CHAT_IDS에 넣어주세요."
    )

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"이 채팅의 chat_id: {update.effective_chat.id}")

async def now_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("사용법: /now 보낼_텍스트")
        return
    text = " ".join(context.args)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=text, parse_mode=ParseMode.HTML)
    await update.message.reply_text("보냈습니다!")

# ========= 스케줄 콜백 =========
async def post_report(context: ContextTypes.DEFAULT_TYPE):
    if not TARGET_CHAT_IDS:
        print("[알림] TARGET_CHAT_IDS가 비어있어요. /id로 확인해서 환경변수에 추가하세요.")
        return
    for chat_id in TARGET_CHAT_IDS:
        try:
            await context.bot.send_message(chat_id=chat_id, text="보고!!", parse_mode=ParseMode.HTML)
            print(f"[보냄] chat_id={chat_id}")
        except Exception as e:
            print(f"[실패] chat_id={chat_id} → {e}")

def main():
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 환경변수가 비어있습니다. Render Environment에 추가하세요.")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # 명령어 등록
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("now", now_cmd))

    # 매일 지정된 시각에 '보고!!'
    for t in POST_TIMES:
        try:
            hh, mm = map(int, t.split(":"))
            app.job_queue.run_daily(
                post_report,
                time=time(hour=hh, minute=mm, tzinfo=TZ),
                name=f"report_{hh:02d}{mm:02d}",
            )
            print(f"[스케줄 등록] 매일 {hh:02d}:{mm:02d}")
        except Exception as e:
            print(f"[경고] 잘못된 시간 형식 무시: {t} → {e}")

    print("봇 실행 중. Ctrl+C로 종료.")
    app.run_polling()

if __name__ == "__main__":
    main()
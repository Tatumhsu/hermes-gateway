import os
import subprocess
from fastapi import FastAPI, Request, Response
from telegram import Bot
import asyncio

app = FastAPI()

@app.post("/webhook")
async def webhook(request: Request):
    # 1. 获取更新数据
    update = await request.json()
    # 2. 获取用户消息
    message = update.get("message", {})
    user_text = message.get("text")
    chat_id = message.get("chat", {}).get("id")
    
    if not user_text or not chat_id:
        return {"status": "ok"}

    # 3. 从环境变量中读取密钥
    openrouter_key = os.environ.get("OPENROUTER_API_KEY")
    telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    
    if not openrouter_key or not telegram_token:
        print("Error: Missing API keys in environment variables")
        return Response(status_code=500, content="Server configuration error")

    # 4. 调用 Hermes Agent 核心逻辑
    try:
        # 构建 hermes 命令行指令
        cmd = [
            "hermes", "chat",
            "--provider", "openrouter",
            "--api-key", openrouter_key,
            "--message", user_text,
            "--gateway", "telegram",
            "--bot-token", telegram_token
        ]
        # 执行命令
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(f"Agent error: {result.stderr}")
            return Response(status_code=500, content="Agent processing failed")
        
        # 5. 将 Agent 的回复发送回 Telegram
        bot = Bot(token=telegram_token)
        await bot.send_message(chat_id=chat_id, text=result.stdout)
        
    except subprocess.TimeoutExpired:
        print("Agent processing timeout")
        await bot.send_message(chat_id=chat_id, text="处理超时，请稍后再试。")
    except Exception as e:
        print(f"Unexpected error: {e}")
        await bot.send_message(chat_id=chat_id, text="内部错误，请联系管理员。")
    
    return {"status": "ok"}

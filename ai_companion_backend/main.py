# main.py
import os
import sys
from pathlib import Path

# --- 【终极解决方案】将路径修复代码放在main.py的最顶端 ---
# 这确保了在导入任何其他自定义模块之前，路径就已经设置正确
project_root = str(Path(__file__).parent)
if project_root not in sys.path:
    sys.path.append(project_root)
# ---------------------------------------------------------

import httpx
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import AsyncGenerator

# --- 现在，导入我们自己的模块就万无一失了 ---
from llm_services import get_ai_reply
from auth import create_access_token, get_current_user
import database as db

app = FastAPI()

# --- 应用启动事件 ---
@app.on_event("startup")
async def on_startup():
    """应用启动时，初始化数据库"""
    await db.init_db()

# --- Pydantic模型定义 ---
class UserSettingsUpdate(BaseModel):
    persona_id: str

class WechatLoginRequest(BaseModel):
    code: str

class ChatRequest(BaseModel):
    content: str

# --- 数据库会话依赖项 ---
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """一个FastAPI依赖项，为每个请求提供一个数据库会话"""
    async with db.AsyncSessionLocal() as session:
        yield session

# --- API 端点定义 (后续所有代码保持不变) ---
@app.get("/")
def read_root():
    return {"message": "知音伴侣V2.0后端服务器已启动"}

@app.post("/api/wx/login", summary="微信登录接口")
async def wechat_login(
    request: WechatLoginRequest, 
    db_session: AsyncSession = Depends(get_db)
):
    APPID = os.getenv("WECHAT_APPID")
    SECRET = os.getenv("WECHAT_APPSECRET")
    
    if not APPID or not SECRET:
        raise HTTPException(status_code=500, detail="服务器配置错误：未找到微信AppID或AppSecret")

    url = f"https://api.weixin.qq.com/sns/jscode2session?appid={APPID}&secret={SECRET}&js_code={request.code}&grant_type=authorization_code"
    
    try:
        async with httpx.AsyncClient() as client:
            wx_response = await client.get(url)
            wx_response.raise_for_status()
            res_json = wx_response.json()

        if "errcode" in res_json and res_json["errcode"] != 0:
            raise HTTPException(status_code=400, detail=f"微信登录失败: {res_json.get('errmsg', '未知错误')}")
        
        openid = res_json.get("openid")
        if not openid:
            raise HTTPException(status_code=500, detail="从微信获取openid失败")
        
        await db.get_or_create_user(db_session, openid)
        access_token = create_access_token(data={"sub": openid})
        
        return {"access_token": access_token, "token_type": "bearer"}

    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"请求微信服务器时网络错误: {exc}")

@app.post("/api/chat", summary="聊天接口 (受保护)")
async def handle_chat(
    message: ChatRequest,
    current_openid: str = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_db)
):
    print(f"收到了来自用户【{current_openid}】的消息: {message.content}")
    try:
        ai_reply = await get_ai_reply(
            user_message=message.content, 
            session_id=current_openid,
            db_session=db_session
        )
        print(f"对用户【{current_openid}】的回复: {ai_reply}")
        return {"role": "ai", "content": ai_reply}
    except Exception as e:
        print(f"处理消息时发生错误: {e}")
        raise HTTPException(status_code=500, detail="服务器内部错误，请稍后再试。")

@app.get("/api/user/settings", summary="获取当前用户设置 (受保护)")
async def get_settings(
    current_openid: str = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_db)
):
    settings = await db.get_user_settings(db_session, current_openid)
    return {"selected_persona_id": settings.selected_persona_id}

@app.post("/api/user/settings", summary="更新当前用户设置 (受保护)")
async def update_settings(
    update_data: UserSettingsUpdate,
    current_openid: str = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_db)
):
    updated_settings = await db.update_user_settings(db_session, current_openid, update_data.persona_id)
    return {"message": "设置更新成功", "settings": {"selected_persona_id": updated_settings.selected_persona_id}}
# auth.py
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

# --- 从.env加载配置 ---
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES"))

# OAuth2PasswordBearer 定义了前端请求头中携带Token的格式
# 它的参数 tokenUrl 告诉FastAPI哪个端点是用来“获取”令牌的，这里指向我们的微信登录接口
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/wx/login")

# --- JWT令牌相关函数 ---

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """
    根据传入的数据（payload）创建一个新的JWT令牌
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    
    # 使用密钥和算法对payload进行签名，生成最终的JWT字符串
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str, credentials_exception):
    """
    验证令牌的有效性
    """
    try:
        # 解码令牌，如果签名不匹配、过期或格式错误，会抛出JWTError
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # 从payload中提取我们的数据（例如 openid）
        openid: str = payload.get("sub")
        if openid is None:
            raise credentials_exception
        return openid
    except JWTError:
        raise credentials_exception

# --- FastAPI依赖项 ---

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """
    一个FastAPI依赖项，用于保护需要登录才能访问的接口。
    它会自动从请求头中获取令牌，验证它，并返回用户信息（这里是openid）。
    如果验证失败，会直接返回401未授权错误。
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭证",
        headers={"WWW-Authenticate": "Bearer"},
    )
    return verify_token(token, credentials_exception)
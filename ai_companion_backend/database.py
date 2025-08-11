# database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, Integer, String, ForeignKey

# --- 数据库连接配置 ---
DATABASE_URL = "sqlite+aiosqlite:///./user_settings.db"

# 创建异步数据库引擎
engine = create_async_engine(DATABASE_URL, echo=True)

# 创建一个基类，我们所有的数据库模型都将继承它
Base = declarative_base()

# --- ORM 模型定义 ---

class User(Base):
    """用户表模型"""
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String, unique=True, index=True, nullable=False)
    # 我们可以预留更多字段，如 nickname, avatar_url 等

class UserSettings(Base):
    """用户设置表模型"""
    __tablename__ = "user_settings"
    id = Column(Integer, primary_key=True, index=True)
    user_openid = Column(String, ForeignKey("users.openid"), nullable=False)
    # 存储用户选择的人格ID，例如 "persona-gentle-sister"
    selected_persona_id = Column(String, default="persona-gentle-sister")

# 创建一个异步会话工厂，用于与数据库进行交互
AsyncSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine, class_=AsyncSession
)

async def init_db():
    """
    初始化数据库，创建所有定义的表。
    这个函数应该在应用启动时被调用一次。
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# --- 数据库操作函数 ---

async def get_or_create_user(db: AsyncSession, openid: str) -> User:
    """获取或创建用户"""
    user = await db.get(User, openid) # 假设openid是主键，或者需要一个查询
    # 更正：因为主键是id，我们需要用查询来找用户
    from sqlalchemy.future import select
    result = await db.execute(select(User).filter(User.openid == openid))
    user = result.scalar_one_or_none()
    
    if not user:
        new_user = User(openid=openid)
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return new_user
    return user

async def get_user_settings(db: AsyncSession, openid: str) -> UserSettings:
    """获取用户的设置，如果不存在则创建默认设置"""
    from sqlalchemy.future import select
    result = await db.execute(select(UserSettings).filter(UserSettings.user_openid == openid))
    settings = result.scalar_one_or_none()
    
    if not settings:
        # 确保用户存在
        await get_or_create_user(db, openid)
        new_settings = UserSettings(user_openid=openid) # 使用默认值
        db.add(new_settings)
        await db.commit()
        await db.refresh(new_settings)
        return new_settings
    return settings

async def update_user_settings(db: AsyncSession, openid: str, persona_id: str) -> UserSettings:
    """更新用户的设置"""
    settings = await get_user_settings(db, openid)
    settings.selected_persona_id = persona_id
    await db.commit()
    await db.refresh(settings)
    return settings
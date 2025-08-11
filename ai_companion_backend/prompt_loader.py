# prompt_loader.py
import aiofiles
from functools import lru_cache
from pathlib import Path

# 定义prompts文件夹的根路径
# Path(__file__) -> 当前文件(prompt_loader.py)的完整路径
# .parent      -> 包含它的目录 (也就是项目根目录 AI_COMPANION_BACKEND)
PROMPT_ROOT = Path(__file__).parent / "prompts"

@lru_cache(maxsize=128)
def get_prompt_path(prompt_id: str, prompt_type: str) -> Path | None:
    """根据ID和类型查找Prompt文件的完整路径。"""
    file_path = PROMPT_ROOT / prompt_type / f"{prompt_id}.md"
    if file_path.exists():
        return file_path
    
    # 打印一个调试信息，方便未来排错
    print(f"调试信息：在路径 {file_path} 未找到Prompt文件。")
    return None

async def get_prompt_content(prompt_id: str, prompt_type: str) -> str | None:
    """
    根据ID和类型，异步地从本地文件系统加载Prompt内容。
    """
    file_path = get_prompt_path(prompt_id, prompt_type)
    if not file_path:
        return None
    
    try:
        async with aiofiles.open(file_path, mode='r', encoding='utf-8') as f:
            return await f.read()
    except Exception as e:
        print(f"读取Prompt文件 {file_path} 时发生错误: {e}")
        return None
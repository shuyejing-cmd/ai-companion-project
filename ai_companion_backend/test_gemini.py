# test_gemini.py
import os
import google.generativeai as genai
from dotenv import load_dotenv

print("--- 开始独立测试Gemini API连接 ---")

# 1. 加载环境变量
print("1. 正在加载.env文件...")
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("❌ 错误：未在.env文件中找到GEMINI_API_KEY。")
else:
    print("✅ 成功读取到API Key。")
    try:
        # 2. 配置并创建客户端
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        print("✅ Gemini客户端创建成功，准备发送一个简单的测试请求...")

        # 3. 发送一个最简单的请求
        # 这一步会真正地发生网络通信
        response = model.generate_content("用中文介绍一下你自己")
        
        # 4. 打印结果
        print("\n🎉🎉🎉 Gemini API调用成功！🎉🎉🎉")
        print("模型回复内容:", response.text)
        print("----------------------------------\n")

    except Exception as e:
        print("\n❌❌❌ Gemini API调用失败！❌❌❌")
        print("详细错误信息:", e)
        print("----------------------------------\n")
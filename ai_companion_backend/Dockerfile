# 使用一个官方的、轻量级的Python 3.12镜像作为基础
FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 将我们上传的模型缓存文件夹复制到镜像中正确的位置
# 注意：这里假设你已经把 huggingface_cache.zip 解压，并把huggingface文件夹放在了项目根目录
# 我们需要先将 .cache/huggingface 文件夹完整地复制到项目根目录下
COPY ./huggingface /root/.cache/huggingface

# 复制依赖清单文件
COPY requirements.txt .

# 安装所有Python依赖库
# --no-cache-dir 参数可以减小镜像体积
RUN pip install --no-cache-dir -r requirements.txt --index-url https://pypi.org/simple/

# 复制项目的所有代码到镜像中
COPY . .

# 声明容器对外暴露的端口
EXPOSE 8000

# 容器启动时运行的命令
# 使用Gunicorn以生产模式启动我们的应用
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "main:app"]
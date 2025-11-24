FROM python:3.11-slim

WORKDIR /app

# 시스템 패키지 업데이트 및 필요한 패키지 설치
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# pip 업그레이드
RUN pip install --upgrade pip

COPY ./requirements.txt ./requirements.txt

# 패키지 설치 (캐시 없이)
RUN pip install --no-cache-dir -r ./requirements.txt
RUN apt-get update && apt-get install -y ca-certificates && update-ca-certificates

COPY . .

CMD ["uvicorn", "main:socketio_app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]


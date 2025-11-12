FROM python:3.11

# Python 출력 버퍼링 비활성화 (Docker 로그에 즉시 출력)
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY ./requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade -r ./requirements.txt
RUN apt-get update && apt-get install -y ca-certificates && update-ca-certificates

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]
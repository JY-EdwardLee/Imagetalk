FROM python:3.11

WORKDIR /media-consumer

COPY ./requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# 빌드 유발 3
COPY . .

# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]

CMD ["python", "-u", "consumer_script.py"]
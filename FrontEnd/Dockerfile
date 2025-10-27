FROM node:22-alpine

WORKDIR /app

COPY package*.json ./

RUN npm install

# 빌드 유발 3
COPY . .

# 개발 서버 포트
EXPOSE 5173

# 개발용 명령어 실행
CMD ["npm", "run", "dev", "--", "--host"]
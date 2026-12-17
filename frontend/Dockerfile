# 서버의 web 컨테이너: 프론트를 빌드해 nginx로 내보낸다 (개발 PC에서는 쓰지 않는다, 개발은 npm run dev)
# 1단계(build): node로 npm run build → dist/  2단계: nginx 이미지에 dist와 nginx.conf만 담는다 (node는 최종 이미지에 없다)

FROM node:22-alpine AS build
WORKDIR /app
# 의존성만 먼저 설치한다 (코드가 바뀌어도 이 층은 다시 하지 않는다)
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# 빌드한 화면은 같은 주소의 /api로 요청한다 (src/api.js의 SERVER_URL)
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

# 多阶段构建：Node 只负责编译，最终镜像里没有 Node
FROM node:20-alpine AS build

WORKDIR /app
COPY package*.json ./
# 国内网络用镜像源；海外环境可去掉 --registry
RUN npm install --registry=https://registry.npmmirror.com

COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80

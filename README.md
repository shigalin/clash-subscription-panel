# Clash Subscription Panel

自托管的 Clash YAML 订阅分发和管理面板。每个订阅者拥有独立令牌和 UUID，链接采用以下格式。

```text
https://subscriptions.example.com/<token>/<email-local-part>.yaml
```

## 功能

- 新增、编辑、启用、停用和删除订阅，导出包含邮箱、UUID、链接和状态的 TSV。删除前确认所选账号，删除后标准地址和旧兼容地址立即失效，并清理该订阅的 UA 记录。同名文件或相同 UUID 的其他订阅独立保留。
- 在「编辑模板」通过页签编辑标准版和兼容版两份全局 YAML，支持 `{{UUID}}`。同一订阅链接按 UA 开头的产品和版本下发。标准版最低版本为 ClashMetaForAndroid 2.11.37、clash.meta 1.19.34、clash-verge 2.5.11、mihomo.party 2.0.5、Shadowrocket 构建 3233。其他 UA 使用兼容版。清空标准版并保存后，全局订阅统一使用兼容版。
- 订阅按「个人专属 > 特定配置 > 全局模板」选择完整 YAML。只有全局模板按 UA 分流。列表在邮箱下方显示当前生效的「个人专属」或「特定 · 配置名称」，点击可直接编辑。使用全局模板时不显示标记。
- 在「特定配置」创建命名配置，搜索并勾选多个用户，使用 `{{UUID}}` 代入各自的 UUID。每人最多关联一份特定配置。取消勾选或删除配置后，没有个人配置的用户恢复全局模板。
- 在指定订阅的「编辑 → 个人配置」页签中保存完整 YAML，支持 `{{UUID}}`。清空后优先恢复已关联的特定配置。更换令牌保留个人配置和关联，删除订阅时移除个人配置和关联，其他用户不受影响。
- 在「UA 规则」中填写 User-Agent 正则和最低版本。例如 `^Shadowrocket/` 会读取紧随其后的版本号。可用一个捕获组或 `(?P<version>...)` 捕获其他位置的版本。第一条启用且命中的规则决定门槛，达到门槛用标准版，低于门槛或无法读取版本用兼容版。未命中时使用内置门槛。规则随实例数据卷保留。旧规则编辑并保存最低版本后生效。
- 自定义令牌支持 32～255 个 URL 安全字符，区分大小写，默认生成 64 位随机十六进制令牌。
- 每页最多 100 条订阅，搜索覆盖全部订阅。
- 订阅可设置到期时间，按北京时间填写，留空表示长期有效。每次请求检查状态，到期后返回 404。延长时间后恢复访问。
- 点击列表中的状态、到期时间、最近请求表头切换升序或降序，先对全部搜索结果排序，再分页。长期有效和暂无请求的条目排在对应排序的最后。
- 在“特殊转发”中添加、修改、停用或删除完整路径到 HTTPS 目标的规则，也可设置到期时间。由服务器返回上游内容，客户端地址保持原样。规则优先于同路径订阅。
- 记录最近访问时间，按完整 User-Agent 去重，支持弹窗分页、搜索和逐条删除。
- 更新总次数累计通过校验的 GET 订阅请求。新版按 UA 显示客户端更新（Clash、Mihomo、Shadowrocket）、浏览器访问和其他请求。UA 弹窗显示每条 UA 的类别和更新次数，旧版次数在总数旁标为“旧版未分类”。
- 更换令牌后保留该订阅的请求历史。
- Nginx 提供 HTTPS 和可直接在浏览器查看的 YAML。管理面板使用网页登录，登录会话有效期为 24 小时，可随时退出。重启容器后需要重新登录。
- 应用通过 Unix socket 通信。数据和运行目录使用绑定挂载。

## 镜像与更新

`ghcr.io/shigalin/clash-subscription-panel:latest`，当前构建平台为 `linux/amd64`。

推送到 `main` 或 `v*` 标签时，GitHub Actions 构建镜像，发布 `latest`、提交 SHA 和分支或版本标签。

在 VPS 的实例目录执行以下命令。

```sh
docker compose pull
docker compose up -d --wait --wait-timeout 60
```

需要锁定版本时，把 `.env` 中的 `IMAGE` 指向版本标签或 `ghcr.io/...@sha256:...`。更新前备份数据目录，回滚时切换回原镜像引用并重新执行 `docker compose up -d --wait`。

从 v0.1.x 升级至 v0.2.0 时，还需使用新版 `deploy/render-nginx.py` 重新生成各实例的 Nginx 配置并重载。新版通过应用检查每次请求的到期时间，再由 Nginx 发送 YAML 或获取转发目标。应用不可用时请求失败，避免继续发出已到期的配置。旧数据缺少到期时间时按长期有效处理。

从浏览器 Basic Auth 切换到网页登录时，先在每套实例的 `.env` 中设置 `PANEL_AUTH_FILE`，指向原有的 SHA-512 crypt 管理员口令文件。以新版镜像和 Compose 配置重建容器，确认健康后再调整该站点的 Nginx。用新版模板中的登录限流配置、`location = /panel/login` 与 `location ^~ /panel/` 替换相应部分，保留实例原有的其他 location 和 include。通过 `nginx -t` 后重载并登录验证。需要回滚时先恢复原有 Nginx 认证，再切回原镜像和 Compose 配置。

原先手写在 Nginx 中的特殊转发需先录入对应实例面板，再移除旧 location 或 include。之后增删改转发仅通过面板完成，后续镜像更新无需再次生成 Nginx 配置。回滚至 v0.1.x 时须同时恢复升级前的 Nginx 配置，此旧版本无法执行到期检查或面板转发。

## 首次部署

需要已有的 Docker Compose、Nginx 和域名证书。

1. 克隆项目并准备实例配置。

   ```sh
   git clone https://github.com/shigalin/clash-subscription-panel.git
   cd clash-subscription-panel
   cp .env.example .env
   chmod 600 .env
   ```

2. 修改 `.env`，设置域名、绝对数据路径、运行路径和 `PANEL_AUTH_FILE`。新实例可使用 UID/GID 10001，宿主机的 Nginx 工作组通常为 33，先用 `id`、`getent group www-data` 核对。

   按实际路径创建目录。

   ```sh
   install -d -o 10001 -g 33 -m 750 /opt/clash-subscriptions/data
   install -d -o 10001 -g 33 -m 750 /opt/clash-subscriptions/runtime
   ```

3. 在 `PANEL_AUTH_FILE` 指定的位置创建管理员口令文件。用 `openssl passwd -6` 交互生成 SHA-512 crypt 哈希，保存成 `admin:<hash>` 格式。文件应位于版本库和镜像之外，并允许运行面板的组读取，例如 root:www-data、640。证书私钥权限为 600。

4. 将带 `{{UUID}}` 的模板保存为私密的 `imports/template.yaml`，将名单保存为 `imports/users.csv`。CSV 表头为 `email,uuid` 或 `email,uuid,token`，目录名使用邮箱 `@` 前的部分加 `.yaml`，令牌必须唯一，同名文件和相同 UUID 可以拥有多条独立订阅。

   `imports` 和文件应由实例运行用户拥有，目录权限 700，文件权限 600。

   ```sh
   docker compose pull
   docker compose run --rm -v "$PWD/imports:/imports:ro" panel python /app/manage.py      --users /imports/users.csv --template /imports/template.yaml
   docker compose up -d --wait --wait-timeout 60
   ```

5. 生成 Nginx 站点配置，参数使用该实例的实际路径。

   ```sh
   python3 deploy/render-nginx.py      --domain subscriptions.example.com      --data-dir /opt/clash-subscriptions/data      --runtime-dir /opt/clash-subscriptions/runtime      --cert-file /etc/nginx/subscriptions/fullchain.pem      --key-file /etc/nginx/subscriptions/privkey.pem      > /etc/nginx/conf.d/subscriptions.conf
   nginx -t
   systemctl reload nginx
   ```

管理入口为 `https://subscriptions.example.com/panel/`。证书续期由宿主机的证书工具负责，续期后重载 Nginx。

特殊转发使用 Nginx 的 `http_auth_request_module`、HTTPS 证书验证和 DNS resolver。模板中的 resolver 为本机 systemd-resolved 的 `127.0.0.53`，其他宿主机需按实际 DNS 服务修改。目标限 HTTPS 域名、443 端口，不支持 IP 地址或 URL 登录凭据，不跟随上游重定向。只有经过管理员认证的面板可以修改规则。

## 多个域名

每个域名使用独立的 Compose 项目名、`.env`、数据目录、运行目录、证书和管理员口令文件。同一镜像可以运行多个实例，各自维护模板、邮箱、UUID、令牌和 UA 数据。

为第二套实例复制 `compose.yaml` 和 `.env.example` 到新目录，设置不同的 `COMPOSE_PROJECT_NAME`，再按首次部署步骤初始化。第二个站点的 Nginx 配置必须指向第二套数据与 socket 路径。

## 旧 Gist 订阅迁移

初始化工具同时支持表头为 `Gist ID,UUID,备注,哈希值` 的 CSV。此格式将 Gist ID 原样作为订阅令牌，`备注` 必须填写原来的 YAML 文件名。相同文件名和 UUID 的多条记录按独立订阅 ID 管理。

渲染该站点的 Nginx 配置时增加 `--legacy-owner YOUR_GITHUB_USERNAME`，即可同时接受 `/<token>/raw/<filename>` 和 `/<owner>/<token>/raw/<filename>`。面板生成的标准地址仍为 `/<token>/<filename>`。

## 现有数据迁移

数据格式与原 Python/systemd 版本兼容。停止旧应用后，直接把旧的 `store` 目录作为 `DATA_DIR` 挂载，使用原运行用户的数字 UID/GID，Nginx 的静态文件路径继续指向该目录。

切换步骤为备份数据、启动容器并通过健康检查、更新 Nginx 的 socket 路径、验证订阅和面板，最后停用旧应用的自启动。旧程序与数据备份可用于迁移回退。

## 数据与访问

数据目录包含模板、用户凭据、生成的 YAML、特殊转发规则和 SQLite UA 记录。订阅、模板和转发规则在同一代快照中原子保存，修改任一项都会保留其他项。更新、重建容器时继续挂载同一数据目录即可保留配置。请将其作为私密数据备份。镜像仅打包应用程序和依赖。

删除 UA 记录后，相同 UA 后续再次请求时会重新记录。订阅链接本身是访问凭据，完整链接应只分发给对应用户。

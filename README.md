# mowrt 25.12 固件（GitHub Actions 云编译）

基于 GitHub Actions 一键编译 [OpenWrt 25.12.6](https://github.com/openwrt/openwrt) 并定制为 **mowrt** 固件。
默认主题为 [Carbon](https://github.com/mrjoechen/luci-theme-carbon)，另预装 [Vantage](https://github.com/lawzhougc/luci-theme-vantage) 主题（可在「系统 → 语言和界面」里切换），以及 Vantage 仪表盘 `luci-app-vantage`。提供「纯交换机」「路由器」「旁路由」三类配置。软件包源默认走[中科大镜像](https://mirrors.ustc.edu.cn/openwrt/releases/25.12.6)。8MB 闪存机型（RT-N56U，以及 `psg1218_flash=8M` 时的 PSG1218）用 Bootstrap 主题（`99-switch` / `99-router` / `99-bypass` 会自动判断：装了 Carbon 用 Carbon，否则回退 Bootstrap），且不含 Vantage、定时重启等额外包；PSG1218 选 16M 时正常使用 Carbon / Vantage / 定时重启。

**中文界面**：配置里用 `CONFIG_LUCI_LANG_zh_Hans=y`（总开关，所有已装 app 的中文翻译默认开启）+ 各 `luci-i18n-*-zh-cn` 包，编译时若 `defconfig` 丢了中文包会自动补回。

**源码**：`x86_64` 用官方 [openwrt/openwrt](https://github.com/openwrt/openwrt) `v25.12.6`；**ramips 设备（CR660X / Newifi_D2 / PSG1218 / RT-N56U）用 [yangchlin/immortalwrt](https://github.com/yangchlin/immortalwrt) `openwrt-25.12`**（CR660X 含 MTK 闭源 WiFi 驱动，其余为开源驱动）。CR660X 固定使用 MTK 闭源 MT7915 驱动（替换开源的 `kmod-mt7915e`），WiFi 名称/密码会写入 MTK 的 `/etc/wireless/mediatek/mt7915.dbdc.b0/b1.dat`，AP 接口由 hotplug 自动加入 `br-lan`。

## 支持设备

| 类型 | 设备 | 配置文件 | WiFi |
| --- | --- | --- | --- |
| 交换机 | x86_64（裸机 + PVE/VMware/ISO） | `x86_64-switch.config` | 无 |
| 交换机 | 小米 CR6606/6608/6609（CR660X） | `CR660X-switch.config` | 有（MT7915 WiFi6） |
| 交换机 | 新路由 3 D2 | `Newifi_D2-switch.config` | 有（MT7603E + MT7612E） |
| 交换机 | 斐讯 PSG1218 rev.B（K2，8MB/16MB 可选） | `PSG1218-switch.config`（16M）/ `PSG1218-8M-switch.config`（8M） | 有（MT7620A + MT7612E） |
| 交换机 | ASUS RT-N56U（原版 RT3883） | `RT-N56U-switch.config` | 有（RT3883 + RT3090） |
| 路由器 | x86_64 软路由 | `x86_64.config` | 无 |
| 路由器 | 小米 CR6606/6608/6609（CR660X） | `CR660X.config` | 有（MT7915 WiFi6） |
| 路由器 | 新路由 3 D2 | `Newifi_D2.config` | 有（MT7603E + MT7612E） |
| 路由器 | 斐讯 PSG1218 rev.B（K2，8MB/16MB 可选） | `PSG1218.config`（16M）/ `PSG1218-8M.config`（8M） | 有（MT7620A + MT7612E） |
| 路由器 | ASUS RT-N56U（原版 RT3883） | `RT-N56U.config` | 有（RT3883 + RT3090） |
| 旁路由 | x86_64 | `x86_64-bypass.config` | 无 |
| 旁路由 | 小米 CR6606/6608/6609（CR660X） | `CR660X-bypass.config` | 有（MT7915 WiFi6） |
| 旁路由 | 新路由 3 D2 | `Newifi_D2-bypass.config` | 有（MT7603E + MT7612E） |
| 旁路由 | 斐讯 PSG1218 rev.B（K2，8MB/16MB 可选） | `PSG1218-bypass.config`（16M）/ `PSG1218-8M-bypass.config`（8M） | 有（MT7620A + MT7612E） |
| 旁路由 | ASUS RT-N56U（原版 RT3883） | `RT-N56U-bypass.config` | 有（RT3883 + RT3090） |

> **PSG1218 闪存说明**：工作流新增 `psg1218_flash` 输入框（默认 `16M`）：选 `16M` 时用 `PSG1218*.config`，并把 rev.B 的 firmware 分区从 `0x50000/0x7b0000` 扩到 `0x50000/0xfb0000`、`IMAGE_SIZE` 从 `7872k` 改为 `16064k`（对应 16MB 闪存 W25Q128F）；选 `8M` 时用 `PSG1218-8M*.config`，保持 OpenWrt 原厂 8MB 分区/镜像大小，不打分区补丁。16M 固件首次刷机请用 Breed / 原厂恢复方式写到 `0x50000`，且不要刷进原厂 8MB 的 K2。

> **RT-N56U 8MB 说明**：构建 `RT-N56U` 时，工作流会自动忽略 `iptv`、`epgserver`、`frp` 选项，以及 `packages` 输入中的大包（`luci-app-ddns-go`、`ddns-go`、`rtp2httpd`、`epgserver`、`samba4`、`diskman`、`frp`、`rustdesk`、`python3`、`golang` 等，完整列表见工作流中的 `N56U_SKIP_PKGS`），避免 8MB 闪存镜像超限。RT-N56U 的 8MB 限制来自设备本身，与 `psg1218_flash` 无关。

## 用法

1. 把本仓库推送到 GitHub；
2. 打开 **Actions → 编译 mowrt 25.12 固件 → Run workflow**；
3. 下拉选择**设备**（`x86_64` / `CR660X` / `Newifi_D2` / `PSG1218` / `RT-N56U`，按工作流而定；RT-N56U 为原版 RT3883，不是 B1）；PSG1218 在 `psg1218_flash` 中选择闪存容量（`16M` / `8M`，默认 16M）；一次运行会**并行编译「纯交换机 / 路由器 / 旁路由」三种模式**（Artifacts 分别产出）；在 `packages` 里填要追加的源码自带插件（空格分隔，见下方插件清单）；如需要 IPTV 组播（`rtp2httpd` + `luci-app-rtp2httpd` + `igmpproxy` + 99-iptv 默认配置），勾选 `iptv`；在 `frp` 里选服务端/客户端，x86_64 需要 RustDesk 再勾 `rustdesk`、需要 KMS 激活服务器再勾 `kms`；如果是 CR660X，在 `cr660x_model` 里选具体型号（CR6606/CR6608/CR6609）；可选在 `ipaddr` 填管理 IP（如 `192.168.2.1`）：填 `x.x.x.1` 时 路由=`.1`、旁路由=`.249`、交换机=`.248`；填其它值（如 `.3`）时 路由=`.1`、旁路由/交换机=该值；旁路由/交换机网关都=`x.x.x.1`（`gateway` 可覆盖），在 `wifi_ssid_2g` / `wifi_ssid_5g` / `wifi_pass` 填 WiFi 名称与密码（留空都用默认）；点击运行；
4. 编译完成后，在运行页下载固件（Artifacts，保留 30 天）。

## 三类固件的默认行为

> 三类固件的默认主机名（hostname）都是 `mowrt`；改 `99-switch` / `99-router` / `99-bypass` 里的 `hostname='mowrt'` 即可。

**纯交换机（`*-switch.config`，由 `99-switch` 设置）**
- 所有物理网口并入 `br-lan`，无 WAN；
- 关闭 DHCP，管理 IP `192.168.6.5`，网关 / DNS 指向主路由 `192.168.6.1`（方便交换机自己 apk 更新）；
- 极简纯二层：不含 `dnsmasq` / `firewall4` / `nftables`（LuCI 的「防火墙」「DHCP/DNS」页会因包缺失自动隐藏）；
- 隐藏「网络 → 路由」和「状态 → 路由」（纯二层不做三层转发）；
- WiFi 设备默认把无线桥进 `br-lan`。

**路由器（`*.config`，由 `99-router` 设置）**
- 保留 WAN / NAT / DHCP / PPPoE；
- 管理 IP `192.168.6.2`；
- 不含额外插件（已精简）；x86_64 / CR660X / Newifi_D2 保留**磁盘管理**（带 USB 的设备还保留 Samba）；PSG1218 无 USB、RT-N56U 因 8MB 闪存未带；需要其它插件时在对应 `.config` 里自行加回。

**旁路由（`*-bypass.config`，由 `99-bypass` 设置）**
- 无 WAN，所有网口 + WiFi 并入 `br-lan`，流量全走 LAN；
- 管理 IP `192.168.6.2`，网关 / DNS 指向主路由 `192.168.6.1`（改 `99-bypass` 里的变量即可）；
- 关闭 DHCP（由主路由分配），开启 IPv4 转发；
- 不含额外插件（已精简）；x86_64 / CR660X / Newifi_D2 保留**磁盘管理**（带 USB 的设备还保留 Samba）；PSG1218 无 USB、RT-N56U 因 8MB 闪存未带；需要其它插件时在对应 `.config` 里自行加回。

## FRP / RustDesk（仅路由器/旁路由，两个独立选项）

- **frp** 下拉：`不编译` / `服务端(frps)` / `客户端(frpc)` / `服务端加客户端`；
- **rustdesk** 勾选框：编译 RustDesk 服务端，**仅 x86_64**（MIPS 无预编译二进制，ramips 设备会跳过）。

x86_64 勾选 RustDesk 时，构建会自动下载官方 musl zip 里的 `hbbs`/`hbbr` 放进镜像：
官方 OpenWrt 直接放到 `/usr/bin`（其 `luci-app-rustdesk-server` 不依赖 `rustdesk-server` 源包）；
ImmortalWrt 旧版 LuCI 依赖 `rustdesk-server` 源包，则用本地预编译二进制包替换，不编译 Rust 源码。
其它架构只有 FRP。

## 根分区大小（VMDK / ESXi）

每个 x86_64 配置自己控制 `CONFIG_TARGET_ROOTFS_PARTSIZE`（单位 MB），不再是工作流统一 195：

| 配置 | 默认 |
|---|---|
| `x86_64-switch.config` | 96 |
| `x86_64.config` | 512 |
| `x86_64-bypass.config` | 1024 |

插件多、空间不够时，直接改对应 `.config` 里的这个值即可。

## 定时重启

x86_64 / CR660X / Newifi_D2 与 PSG1218 16MB 版共 12 个配置预装 `luci-app-autoreboot`（来自 [sbwml/openwrt_pkgs](https://github.com/sbwml/openwrt_pkgs)），刷机后在 LuCI 里找到「定时重启」设置页，可配置每天/每周固定时间自动重启。PSG1218 8MB 版（`PSG1218-8M*.config`）和 RT-N56U 的 6 个配置为省 8MB 闪存空间未预装，需要时在对应 `.config` 里加 `CONFIG_PACKAGE_luci-app-autoreboot=y` 和 `CONFIG_PACKAGE_luci-i18n-autoreboot-zh-cn=y`。

## 默认 WiFi（仅带无线网卡的 CR660X / Newifi_D2 / PSG1218 / RT-N56U）

- 2.4G：`MyHome`，5G：`MyHome-5G`；
- 密码：`1234567890`（WPA2-PSK 加密）；
- 要改的话，编辑 `99-switch` / `99-router` / `99-bypass` 里的 `WIFI_SSID_2G` / `WIFI_SSID_5G` / `WIFI_PASS` 即可。

## 目录说明

- `.github/workflows/Build-x86_64.yml` — **x86_64 架构**（纯交换机 / 路由器 / 旁路由**三模式并行**，官方 openwrt 源）；
- `.github/workflows/Build-ramips.yml` — **ramips 架构**（MT7621：CR660X / Newifi_D2；MT7620：PSG1218；RT3883：RT-N56U；yangchlin/immortalwrt 源，CR660X 含 MTK 闭源 WiFi 选项；**保留设备选择，三模式并行**）；
- `.github/workflows/Build.yml` — **合并工作流**（x86_64 / CR660X / Newifi_D2 / PSG1218 / RT-N56U，按架构自动选源：x86_64 官方源、ramips yangchlin 源，三模式并行）；
- `*-switch.config` — 纯交换机配置；
- `*.config` — 路由器配置；
- `*-bypass.config` — 旁路由配置；
- `99-switch` / `99-router` / `99-bypass` — 三类固件的首次开机默认配置脚本；
- `99-iptv` — 路由器/旁路由的可选 IPTV 组播 + IGMP 默认配置（构建时勾选 `iptv` 才写入；改 `IPTV_IFACE` 启用 igmpproxy 转发）；
- `files/banner` / `files/apk-cheatsheet.sh` / `files/00-passwordless-root.sh` — 自定义 SSH 登录 banner（mowrt）、中文 apk 提示与 root 密码警告；`files/openwrt_release` / `files/os-release` — 发行版名 mowrt；`files/zzz-mowrt-menu.json` — 纯交换机隐藏「路由 / DHCP / DNS / 防火墙」菜单；`files/20-mtk-wifi-bridge` — 把 MTK WiFi 的 AP 接口自动加入 `br-lan`。

> IPTV 的 `rtp2httpd`：**x86_64** 走第三方 [stackia/rtp2httpd](https://github.com/stackia/rtp2httpd) 外部源，固定 **v3.17.2**（feed 锁 `v3.17.2` + `Makefile.versioned`）；**CR660X / Newifi_D2 / PSG1218 / RT-N56U** 的 immortalwrt 源码自带 `luci-app-rtp2httpd`，不再追加外部源。

## 插件清单与添加新插件

> **完整插件清单（带作用说明 + 链接）：**
> - x86_64（openwrt 官方源，107 个）→ [PLUGINS.md](PLUGINS.md)
> - CR660X / Newifi_D2 / PSG1218 / RT-N56U（immortalwrt 源，169 个）→ [PLUGINS-immortalwrt.md](PLUGINS-immortalwrt.md)

### 官方 feed 里的插件（直接用 `packages` 输入）

运行工作流时在 **`packages`** 里填包名（空格分隔），例如：`luci-app-ttyd luci-app-upnp luci-app-ddns`。填写的插件会应用到本次并行编译的**三种模式**固件。

常用插件：

| 插件 | 作用 |
| --- | --- |
| `luci-app-ttyd` | Web 终端 |
| `luci-app-upnp` | UPnP 端口映射 |
| `luci-app-ddns` | 动态 DNS |
| `luci-app-wol` | 网络唤醒 |
| `luci-app-sqm` | QoS 智能队列 |
| `luci-app-nlbwmon` | 带宽监控 |
| `luci-app-arpbind` | ARP 绑定 |
| `luci-app-openvpn` / `luci-app-wireguard` | VPN |
| `luci-app-statistics` | 统计图表 |
| `luci-app-samba4` | SMB 共享 |
| `luci-app-diskman` | 磁盘管理（**第三方**，**仅 x86_64**，工作流已自动 clone） |
| `luci-app-hd-idle` | 硬盘休眠 |
| `luci-app-minidlna` | DLNA 媒体服务器 |
| `luci-app-transmission` / `luci-app-qbittorrent` | BT 下载 |

### 第三方插件（需要 git）

官方 feed 没有的插件，要在工作流里加 `git clone`。以 `luci-app-xxx` 为例，三步：

1. **克隆到 `feeds/luci/applications/`**（LuCI 应用）或 `package/xxx`（独立包）：
   ```sh
   git clone --depth 1 https://github.com/作者/仓库.git feeds/luci/applications/luci-app-xxx
   ./scripts/feeds update -i
   ./scripts/feeds install -p luci luci-app-xxx
   ```
2. **配置启用**（在 step 5 加）：
   ```sh
   echo 'CONFIG_PACKAGE_luci-app-xxx=y' >> .config
   ```
3. **重编**即可。

### 已有的第三方插件

| 插件 | 来源 | 触发方式 |
| --- | --- | --- |
| `luci-app-autoreboot` | sbwml/openwrt_pkgs | 默认带 |
| `luci-theme-carbon` / `vantage` | 各自仓库 | 默认带 |
| `luci-app-vantage` | lawzhougc | 默认带 |
| `rtp2httpd` + `luci-app-rtp2httpd` | stackia/rtp2httpd（**仅 x86_64**；immortalwrt 源码自带） | 勾 `iptv` |
| `luci-app-diskman`（+`parted` 覆盖） | lisaac/luci-app-diskman（**仅 x86_64**） | 默认带（路由器/旁路由 `.config` 已启用） |
| `vlmcsd` + `luci-app-vlmcsd` | yangchlin/Openwrt-vlmcsd（**仅 x86_64**） | 勾 `kms` |

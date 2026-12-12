# 官方 LuCI 插件清单（OpenWrt 25.12）

> 来源：<https://github.com/openwrt/luci/tree/openwrt-25.12/applications>
> 共 **107** 个 `luci-app-*`。官方 feed 里的插件，直接在构建表单的 **`packages`** 输入里填包名（空格分隔）即可，不用改 `.config`。
> **注意：磁盘管理 `luci-app-diskman` 不在官方 feed**（第三方 `lisaac/luci-app-diskman`），已由工作流自动 clone，不在此表。
> 其他第三方插件（主题、rtp2httpd、vlmcsd 等）也不在本表，见 README「插件清单与添加新插件」。

## 目录（按用途）

- [网络 / 路由 / VPN](#网络--路由--vpn)
- [DNS / 去广告 / 代理](#dns--去广告--代理)
- [存储 / 文件 / 下载](#存储--文件--下载)
- [监控 / 状态](#监控--状态)
- [系统 / 工具](#系统--工具)
- [无线](#无线)
- [其他](#其他)

## 网络 / 路由 / VPN

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-firewall` | 防火墙（默认带） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-firewall) |
| `luci-app-upnp` | UPnP 端口映射 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-upnp) |
| `luci-app-ddns` | 动态 DNS | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ddns) |
| `luci-app-wol` | 网络唤醒 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-wol) |
| `luci-app-sqm` | 智能队列 QoS（防缓冲膨胀） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-sqm) |
| `luci-app-qos` | QoS（旧版） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-qos) |
| `luci-app-mwan3` | 多拨 / 负载均衡 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-mwan3) |
| `luci-app-pbr` | 策略路由（Policy Based Routing） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-pbr) |
| `luci-app-keepalived` | 高可用（VRRP） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-keepalived) |
| `luci-app-eoip` | EoIP 隧道 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-eoip) |
| `luci-app-omcproxy` | IGMP/MLD 代理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-omcproxy) |
| `luci-app-udpxy` | IPTV 组播转 HTTP | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-udpxy) |
| `luci-app-banip` | IP 黑名单（自动封禁） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-banip) |
| `luci-app-bcp38` | 防 IP 欺骗 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-bcp38) |
| `luci-app-crowdsec-firewall-bouncer` | CrowdSec 防火墙联动 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-crowdsec-firewall-bouncer) |
| `luci-app-fwknopd` | 单包认证（SPA） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-fwknopd) |
| `luci-app-openvpn` | OpenVPN | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-openvpn) |
| `luci-app-ocserv` | OpenConnect VPN | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ocserv) |
| `luci-app-softether` | SoftEther VPN | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-softether) |
| `luci-app-strongswan-swanctl` | IPSec（strongSwan） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-strongswan-swanctl) |
| `luci-app-libreswan` | IPSec（Libreswan） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-libreswan) |
| `luci-app-tailscale-community` | Tailscale 组网 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-tailscale-community) |
| `luci-app-tor` | Tor 匿名网络 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-tor) |
| `luci-app-frpc` | FRP 客户端 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-frpc) |
| `luci-app-frps` | FRP 服务端 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-frps) |
| `luci-app-xfrpc` | xfrpc（FRP 客户端） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-xfrpc) |
| `luci-app-natmap` | NAT 穿透映射 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-natmap) |
| `luci-app-sshtunnel` | SSH 隧道 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-sshtunnel) |
| `luci-app-cloudflared` | Cloudflare Tunnel | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-cloudflared) |
| `luci-app-pagekitec` | PageKite 隧道 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-pagekitec) |
| `luci-app-babeld` | Babel 路由协议 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-babeld) |
| `luci-app-olsr` | OLSR 路由 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr) |
| `luci-app-olsr-services` | OLSR 服务 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr-services) |
| `luci-app-olsr-viz` | OLSR 拓扑可视化 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr-viz) |
| `luci-app-bmx7` | BMX7 网状网络路由 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-bmx7) |
| `luci-app-lldpd` | LLDP 邻居发现 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-lldpd) |

## DNS / 去广告 / 代理

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-adblock` | 广告拦截（DNS） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-adblock) |
| `luci-app-adblock-fast` | 广告拦截（快速版） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-adblock-fast) |
| `luci-app-adguardhome` | AdGuard Home（DNS 去广告/过滤） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-adguardhome) |
| `luci-app-antiblock` | 反广告屏蔽检测 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-antiblock) |
| `luci-app-smartdns` | 智能 DNS | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-smartdns) |
| `luci-app-unbound` | 递归 DNS | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-unbound) |
| `luci-app-https-dns-proxy` | DNS over HTTPS | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-https-dns-proxy) |
| `luci-app-nextdns` | NextDNS | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-nextdns) |
| `luci-app-pbr` | 策略路由（见网络） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-pbr) |
| `luci-app-polipo` | 缓存代理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-polipo) |
| `luci-app-privoxy` | 过滤代理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-privoxy) |
| `luci-app-squid` | 缓存代理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-squid) |
| `luci-app-tinyproxy` | 轻量代理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-tinyproxy) |
| `luci-app-v2raya` | V2Ray/Xray 管理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-v2raya) |

## 存储 / 文件 / 下载

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-samba4` | SMB 共享 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-samba4) |
| `luci-app-ksmbd` | SMB（内核态共享） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ksmbd) |
| `luci-app-hd-idle` | 硬盘休眠 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-hd-idle) |
| `luci-app-minidlna` | DLNA 媒体服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-minidlna) |
| `luci-app-aria2` | Aria2 下载 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-aria2) |
| `luci-app-transmission` | Transmission BT 下载 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-transmission) |
| `luci-app-alist` | AList 网盘挂载 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-alist) |
| `luci-app-openlist` | OpenList 网盘挂载 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-openlist) |
| `luci-app-filebrowser` | Web 文件管理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-filebrowser) |
| `luci-app-filemanager` | 文件管理器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-filemanager) |
| `luci-app-dockerman` | Docker 管理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-dockerman) |

## 监控 / 状态

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-statistics` | 统计图表（CPU/流量/温度） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-statistics) |
| `luci-app-nlbwmon` | 带宽监控 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-nlbwmon) |
| `luci-app-vnstat2` | 流量统计 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-vnstat2) |
| `luci-app-apinger` | 网络质量监控 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-apinger) |
| `luci-app-snmpd` | SNMP | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-snmpd) |
| `luci-app-nut` | UPS 管理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-nut) |
| `luci-app-watchcat` | 断网自动重启/重连 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-watchcat) |
| `luci-app-librespeed` | 测速服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-librespeed) |
| `luci-app-dump1090` | ADS-B 飞机信号接收 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-dump1090) |

## 系统 / 工具

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-ttyd` | Web 终端 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ttyd) |
| `luci-app-commands` | 自定义命令（网页按钮） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-commands) |
| `luci-app-package-manager` | 软件包管理（默认带） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-package-manager) |
| `luci-app-opkg` | 软件包管理（旧） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-opkg) |
| `luci-app-attendedsysupgrade` | 在线升级（保留配置） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-attendedsysupgrade) |
| `luci-app-advanced-reboot` | 高级重启（切分区/系统） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-advanced-reboot) |
| `luci-app-acl` | 访问控制（按用户/组限制） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-acl) |
| `luci-app-acme` | Let's Encrypt 证书自动申请 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-acme) |
| `luci-app-email` | 邮件通知 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-email) |
| `luci-app-chrony` | NTP 时间同步 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-chrony) |
| `luci-app-irqbalance` | 中断负载均衡（多核） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-irqbalance) |
| `luci-app-clamav` | ClamAV 杀毒 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-clamav) |
| `luci-app-lxc` | LXC 容器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-lxc) |
| `luci-app-mosquitto` | MQTT 服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-mosquitto) |
| `luci-app-radicale3` | CalDAV/CardDAV 服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-radicale3) |
| `luci-app-ser2net` | 串口转网络 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ser2net) |
| `luci-app-p910nd` | 打印服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-p910nd) |
| `luci-app-rp-pppoe-server` | PPPoE 服务器 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-rp-pppoe-server) |
| `luci-app-coovachilli` | CoovaChilli 认证网关 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-coovachilli) |
| `luci-app-splash` | 认证页（强制门户） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-splash) |
| `luci-app-openwisp` | OpenWISP 管理 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-openwisp) |
| `luci-app-csshnpd` | SSH 别名 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-csshnpd) |
| `luci-app-xinetd` | xinetd 服务 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-xinetd) |
| `luci-app-weechat` | 聊天（IRC） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-weechat) |
| `luci-app-rustdesk-server` | RustDesk 服务端 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-rustdesk-server) |
| `luci-app-ustreamer` | 摄像头推流 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ustreamer) |
| `luci-app-example` | 示例 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-example) |

## 无线

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-dawn` | 无线漫游（DAWN） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-dawn) |
| `luci-app-usteer` | 无线漫游（usteer） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-usteer) |
| `luci-app-dcwapd` | 动态信道/功率（DCS） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-dcwapd) |
| `luci-app-travelmate` | 旅行模式（连不同 WiFi） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-travelmate) |
| `luci-app-wifischedule` | 定时开关 WiFi | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-wifischedule) |
| `luci-app-wifihistory` | WiFi 连接历史 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-wifihistory) |
| `luci-app-ledtrig-rssi` | LED 信号强度 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-rssi) |
| `luci-app-ledtrig-switch` | LED 开关 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-switch) |
| `luci-app-ledtrig-usbport` | LED USB 端口 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-usbport) |
| `luci-app-lorawan-basicstation` | LoRaWAN 网关 | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-lorawan-basicstation) |

## 其他

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-uhttpd` | Web 服务器（默认带） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-uhttpd) |
| `luci-app-mwan3` | 多拨（见网络） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-mwan3) |
| `luci-app-lldpd` | LLDP（见网络） | [GitHub](https://github.com/openwrt/luci/tree/openwrt-25.12/applications/luci-app-lldpd) |

---

## 怎么用

1. 在运行工作流时，把要装的插件名填进 **`packages`** 输入（空格分隔），例如：

   ```
   luci-app-ttyd luci-app-upnp luci-app-ddns luci-app-sqm
   ```

2. 工作流会自动 `CONFIG_PACKAGE_<名字>=y`，编译进固件。

> 部分插件需要较大的根分区（Docker、AdGuardHome、ClamAV 等），x86 记得把 `CONFIG_TARGET_ROOTFS_PARTSIZE` 调大（512MB 起）。
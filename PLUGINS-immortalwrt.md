# immortalwrt LuCI 插件清单（yangchlin/immortalwrt，openwrt-25.12）

> 来源：<https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications>
> 共 **169** 个 `luci-app-*`（比 openwrt 官方 107 个多 62 个）。
> CR660X / Newifi_D2 用这个源码，列表里的插件都能直接在配置里启用。
> 官方 feed 的插件可填进 `packages` 输入；第三方（diskman、autoreboot、主题、rtp2httpd、vlmcsd）已由工作流自动 clone。

## 目录

- [网络 / 路由 / VPN](#网络--路由--vpn)
- [DNS / 去广告 / 代理](#dns--去广告--代理)
- [存储 / 文件 / 下载](#存储--文件--下载)
- [监控 / 状态](#监控--状态)
- [系统 / 工具](#系统--工具)
- [无线 / 物联网](#无线--物联网)
- [immortalwrt 特色 / 校园网](#immortalwrt-特色--校园网)

## 网络 / 路由 / VPN

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-firewall` | 防火墙（默认带） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-firewall) |
| `luci-app-upnp` | UPnP 端口映射 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-upnp) |
| `luci-app-ddns` | 动态 DNS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ddns) |
| `luci-app-ddns-go` | DDNS-Go（多平台动态 DNS） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ddns-go) |
| `luci-app-wol` | 网络唤醒 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-wol) |
| `luci-app-timewol` | 定时唤醒 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-timewol) |
| `luci-app-sqm` | 智能队列 QoS（防缓冲膨胀） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-sqm) |
| `luci-app-eqos` | 均衡 QoS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-eqos) |
| `luci-app-qos` | QoS（旧版） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-qos) |
| `luci-app-mwan3` | 多拨 / 负载均衡 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-mwan3) |
| `luci-app-syncdial` | 同步拨号（多拨同步） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-syncdial) |
| `luci-app-pbr` | 策略路由（Policy Based Routing） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-pbr) |
| `luci-app-keepalived` | 高可用（VRRP） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-keepalived) |
| `luci-app-eoip` | EoIP 隧道 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-eoip) |
| `luci-app-omcproxy` | IGMP/MLD 代理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-omcproxy) |
| `luci-app-udpxy` | IPTV 组播转 HTTP | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-udpxy) |
| `luci-app-msd_lite` | IPTV 组播转 HTTP（轻量） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-msd_lite) |
| `luci-app-rtp2httpd` | RTP 组播转 HTTP（IPTV） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-rtp2httpd) |
| `luci-app-banip` | IP 黑名单（自动封禁） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-banip) |
| `luci-app-bcp38` | 防 IP 欺骗 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-bcp38) |
| `luci-app-crowdsec-firewall-bouncer` | CrowdSec 防火墙联动 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-crowdsec-firewall-bouncer) |
| `luci-app-fwknopd` | 单包认证（SPA） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-fwknopd) |
| `luci-app-openvpn` | OpenVPN 客户端/服务 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-openvpn) |
| `luci-app-openvpn-server` | OpenVPN 服务端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-openvpn-server) |
| `luci-app-ocserv` | OpenConnect VPN | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ocserv) |
| `luci-app-softether` | SoftEther VPN | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-softether) |
| `luci-app-softethervpn` | SoftEther VPN（另一个版本） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-softethervpn) |
| `luci-app-ipsec-vpnd` | IPSec VPN | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ipsec-vpnd) |
| `luci-app-strongswan-swanctl` | IPSec（strongSwan） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-strongswan-swanctl) |
| `luci-app-libreswan` | IPSec（Libreswan） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-libreswan) |
| `luci-app-tailscale-community` | Tailscale 组网 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-tailscale-community) |
| `luci-app-zerotier` | ZeroTier 组网 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-zerotier) |
| `luci-app-n2n` | n2n VPN | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-n2n) |
| `luci-app-tor` | Tor 匿名网络 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-tor) |
| `luci-app-frpc` | FRP 客户端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-frpc) |
| `luci-app-frps` | FRP 服务端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-frps) |
| `luci-app-xfrpc` | xfrpc（FRP 客户端） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-xfrpc) |
| `luci-app-nps` | NPS 内网穿透 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nps) |
| `luci-app-ngrokc` | ngrok 客户端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ngrokc) |
| `luci-app-natmap` | NAT 穿透映射 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-natmap) |
| `luci-app-sshtunnel` | SSH 隧道 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-sshtunnel) |
| `luci-app-cloudflared` | Cloudflare Tunnel | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-cloudflared) |
| `luci-app-pagekitec` | PageKite 隧道 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-pagekitec) |
| `luci-app-gost` | GOST 代理（多协议转发） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-gost) |
| `luci-app-babeld` | Babel 路由协议 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-babeld) |
| `luci-app-olsr` | OLSR 路由 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr) |
| `luci-app-olsr-services` | OLSR 服务 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr-services) |
| `luci-app-olsr-viz` | OLSR 拓扑可视化 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-olsr-viz) |
| `luci-app-bmx7` | BMX7 网状网络路由 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-bmx7) |
| `luci-app-lldpd` | LLDP 邻居发现 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-lldpd) |
| `luci-app-arpbind` | ARP 绑定（防 IP 冲突） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-arpbind) |
| `luci-app-pppoe-server` | PPPoE 服务端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-pppoe-server) |
| `luci-app-rp-pppoe-server` | RP-PPPoE 服务端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-rp-pppoe-server) |
| `luci-app-pppoe-relay` | PPPoE 中继 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-pppoe-relay) |
| `luci-app-appfilter` | 应用过滤（按应用限速/拦截） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-appfilter) |
| `luci-app-ua2f` | UA2F（防代理检测/改 UA） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ua2f) |

## DNS / 去广告 / 代理

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-adblock` | 广告拦截（DNS） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-adblock) |
| `luci-app-adblock-fast` | 广告拦截（快速版） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-adblock-fast) |
| `luci-app-adguardhome` | AdGuard Home（DNS 去广告/过滤） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-adguardhome) |
| `luci-app-antiblock` | 反广告屏蔽检测 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-antiblock) |
| `luci-app-smartdns` | 智能 DNS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-smartdns) |
| `luci-app-unbound` | 递归 DNS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-unbound) |
| `luci-app-https-dns-proxy` | DNS over HTTPS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-https-dns-proxy) |
| `luci-app-nextdns` | NextDNS | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nextdns) |
| `luci-app-passwall` | PassWall（科学上网） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-passwall) |
| `luci-app-openclash` | OpenClash（Clash 客户端） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-openclash) |
| `luci-app-homeproxy` | HomeProxy（sing-box 代理） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-homeproxy) |
| `luci-app-v2raya` | V2Ray/Xray 管理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-v2raya) |
| `luci-app-dae` | dae（eBPF 代理） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dae) |
| `luci-app-daed` | daed（dae 守护） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-daed) |
| `luci-app-microsocks` | MicroSOCKS（SOCKS5 代理） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-microsocks) |
| `luci-app-polipo` | 缓存代理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-polipo) |
| `luci-app-privoxy` | 过滤代理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-privoxy) |
| `luci-app-squid` | 缓存代理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-squid) |
| `luci-app-tinyproxy` | 轻量代理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-tinyproxy) |

## 存储 / 文件 / 下载

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-samba4` | SMB 共享 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-samba4) |
| `luci-app-ksmbd` | SMB（内核态共享） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ksmbd) |
| `luci-app-nfs` | NFS 网络文件系统 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nfs) |
| `luci-app-cifs-mount` | CIFS 挂载（Windows 共享） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-cifs-mount) |
| `luci-app-vsftpd` | FTP 服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-vsftpd) |
| `luci-app-diskman` | 磁盘管理（分区/格式化/挂载） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-diskman) |
| `luci-app-hd-idle` | 硬盘休眠 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-hd-idle) |
| `luci-app-minidlna` | DLNA 媒体服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-minidlna) |
| `luci-app-aria2` | Aria2 下载 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-aria2) |
| `luci-app-transmission` | Transmission BT 下载 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-transmission) |
| `luci-app-qbittorrent` | qBittorrent 下载 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-qbittorrent) |
| `luci-app-amule` | aMule（电驴） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-amule) |
| `luci-app-rclone` | Rclone（网盘同步/挂载） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-rclone) |
| `luci-app-syncthing` | Syncthing（文件同步） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-syncthing) |
| `luci-app-alist` | AList 网盘挂载 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-alist) |
| `luci-app-openlist` | OpenList 网盘挂载 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-openlist) |
| `luci-app-dufs` | Dufs 文件服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dufs) |
| `luci-app-filebrowser` | Web 文件管理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-filebrowser) |
| `luci-app-filebrowser-go` | FileBrowser（Go 版） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-filebrowser-go) |
| `luci-app-filemanager` | 文件管理器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-filemanager) |
| `luci-app-docker` | Docker（容器） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-docker) |
| `luci-app-dockerman` | Docker 管理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dockerman) |
| `luci-app-lxc` | LXC 容器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-lxc) |
| `luci-app-ps3netsrv` | PS3 网络共享 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ps3netsrv) |
| `luci-app-usb-printer` | USB 打印机共享 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-usb-printer) |
| `luci-app-p910nd` | 打印服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-p910nd) |

## 监控 / 状态

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-statistics` | 统计图表（CPU/流量/温度） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-statistics) |
| `luci-app-nlbwmon` | 带宽监控 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nlbwmon) |
| `luci-app-vnstat2` | 流量统计 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-vnstat2) |
| `luci-app-netdata` | Netdata 实时监控 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-netdata) |
| `luci-app-apinger` | 网络质量监控 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-apinger) |
| `luci-app-snmpd` | SNMP | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-snmpd) |
| `luci-app-nut` | UPS 管理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nut) |
| `luci-app-watchcat` | 断网自动重启/重连 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-watchcat) |
| `luci-app-librespeed` | 测速服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-librespeed) |
| `luci-app-dump1090` | ADS-B 飞机信号接收 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dump1090) |
| `luci-app-ramfree` | 内存释放 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ramfree) |

## 系统 / 工具

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-ttyd` | Web 终端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ttyd) |
| `luci-app-commands` | 自定义命令（网页按钮） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-commands) |
| `luci-app-package-manager` | 软件包管理（默认带） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-package-manager) |
| `luci-app-opkg` | 软件包管理（旧） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-opkg) |
| `luci-app-attendedsysupgrade` | 在线升级（保留配置） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-attendedsysupgrade) |
| `luci-app-advanced-reboot` | 高级重启（切分区/系统） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-advanced-reboot) |
| `luci-app-autoreboot` | 定时重启 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-autoreboot) |
| `luci-app-acl` | 访问控制（按用户/组限制） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-acl) |
| `luci-app-acme` | Let's Encrypt 证书自动申请 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-acme) |
| `luci-app-email` | 邮件通知 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-email) |
| `luci-app-wechatpush` | 微信推送 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-wechatpush) |
| `luci-app-chrony` | NTP 时间同步 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-chrony) |
| `luci-app-irqbalance` | 中断负载均衡（多核） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-irqbalance) |
| `luci-app-cpufreq` | CPU 调频 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-cpufreq) |
| `luci-app-cpulimit` | CPU 占用限制 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-cpulimit) |
| `luci-app-clamav` | ClamAV 杀毒 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-clamav) |
| `luci-app-mosquitto` | MQTT 服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-mosquitto) |
| `luci-app-radicale3` | CalDAV/CardDAV 服务器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-radicale3) |
| `luci-app-ser2net` | 串口转网络 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ser2net) |
| `luci-app-coovachilli` | CoovaChilli 认证网关 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-coovachilli) |
| `luci-app-splash` | 认证页（强制门户） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-splash) |
| `luci-app-openwisp` | OpenWISP 管理 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-openwisp) |
| `luci-app-csshnpd` | SSH 别名 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-csshnpd) |
| `luci-app-xinetd` | xinetd 服务 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-xinetd) |
| `luci-app-weechat` | 聊天（IRC） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-weechat) |
| `luci-app-rustdesk-server` | RustDesk 服务端 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-rustdesk-server) |
| `luci-app-vlmcsd` | KMS 激活（Windows/Office） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-vlmcsd) |
| `luci-app-ustreamer` | 摄像头推流 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ustreamer) |
| `luci-app-oscam` | OSCam 读卡（卫星/有线电视卡） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-oscam) |
| `luci-app-spotifyd` | Spotify 接收器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-spotifyd) |
| `luci-app-airplay2` | AirPlay 2 接收器 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-airplay2) |
| `luci-app-music-remote-center` | 音乐远程控制 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-music-remote-center) |
| `luci-app-unblockneteasemusic` | 解锁网易云音乐 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-unblockneteasemusic) |
| `luci-app-example` | 示例 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-example) |

## 无线 / 物联网

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-dawn` | 无线漫游（DAWN） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dawn) |
| `luci-app-usteer` | 无线漫游（usteer） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-usteer) |
| `luci-app-dcwapd` | 动态信道/功率（DCS） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-dcwapd) |
| `luci-app-travelmate` | 旅行模式（连不同 WiFi） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-travelmate) |
| `luci-app-wifischedule` | 定时开关 WiFi | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-wifischedule) |
| `luci-app-wifihistory` | WiFi 连接历史 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-wifihistory) |
| `luci-app-modemband` | 模块频段锁定（4G/5G） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-modemband) |
| `luci-app-3ginfo-lite` | 3G/4G 网卡信息 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-3ginfo-lite) |
| `luci-app-cd8021x` | 802.1x 认证 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-cd8021x) |
| `luci-app-ledtrig-rssi` | LED 信号强度 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-rssi) |
| `luci-app-ledtrig-switch` | LED 开关 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-switch) |
| `luci-app-ledtrig-usbport` | LED USB 端口 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ledtrig-usbport) |
| `luci-app-lorawan-basicstation` | LoRaWAN 网关 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-lorawan-basicstation) |
| `luci-app-oled` | OLED 屏幕显示 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-oled) |
| `luci-app-k3screenctrl` | 斐讯 K3 屏幕控制 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-k3screenctrl) |

## immortalwrt 特色 / 校园网

| 插件 | 作用 | 链接 |
| --- | --- | --- |
| `luci-app-3cat` | 3CAT 宽带拨号 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-3cat) |
| `luci-app-bitsrunlogin-go` | 北理工校园网登录 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-bitsrunlogin-go) |
| `luci-app-njitclient` | 南京工程学院校园网 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-njitclient) |
| `luci-app-scutclient` | 华南理工校园网 | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-scutclient) |
| `luci-app-sysuh3c` | 中山大学校园网（H3C） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-sysuh3c) |
| `luci-app-sms-tool-js` | 短信收发工具（4G 模块） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-sms-tool-js) |
| `luci-app-xlnetacc` | 迅雷快鸟（提速） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-xlnetacc) |
| `luci-app-uhttpd` | Web 服务器（默认带） | [GitHub](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-uhttpd) |

---

## 怎么用

1. 在运行工作流时，把要装的插件名填进 **`packages`** 输入（空格分隔），例如：

   ```
   luci-app-diskman luci-app-ttyd luci-app-ddns-go luci-app-cpufreq
   ```

2. 工作流会自动 `CONFIG_PACKAGE_<名字>=y`，编译进固件。

> 注意：CR660X/Newifi 用的是 `yangchlin/immortalwrt`，上表插件都在它的 `immortalwrt/luci` feed 里，可直接启用；
> x86_64 用的是 openwrt 官方源，只有其中 107 个（见 `PLUGINS.md`）。
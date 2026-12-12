#!/bin/sh
# /etc/profile.d/30-sysinfo.sh —— 登录时显示系统状态（BusyBox ash 兼容版）
# 注意：ANSI 转义（\033 等）必须写在 printf 的“格式串”里，
#       放进 %s 的参数是不会被解释的（会原样打印 \033[0;92m）。

export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LANG=zh_CN.UTF-8

# $1=名称 $2=值 $3=变红阈值 $4=最小显示值 $5=单位 $6=后缀
display() {
	if [ "$1" = "Battery" ]; then
		great="<"
	else
		great=">"
	fi
	if [ -n "$2" ] && [ "$2" != "0" ] && [ "${2%.*}" -ge "$4" ] 2>/dev/null; then
		printf "%-14s" "$1:"
		if awk "BEGIN{exit ! ($2 $great $3)}"; then
			printf "\033[0;91m %s" "$2"
		else
			printf "\033[0;92m %s" "$2"
		fi
		printf "%-1s\033[0m" "$5"
		printf "%-11s%s\t" "$6"
	fi
}

get_ip_addresses() {
	local ips="" f intf tmp
	for f in /sys/class/net/*; do
		intf=$(basename "$f")
		case "$intf" in
			e*|w*|r*|br*|lt*|umts*)
				tmp=$(ip -4 addr show dev "$intf" 2>/dev/null | awk '/inet/ {print $2}' | cut -d'/' -f1)
				[ -n "$tmp" ] && ips="$ips $tmp"
				;;
		esac
	done
	echo "$ips"
}

storage_info() {
	local RootInfo root_usage root_total
	RootInfo=$(df -h /)
	root_usage=$(echo "$RootInfo" | awk '/\// {print $(NF-1)}' | sed 's/%//g')
	root_total=$(echo "$RootInfo" | awk '/\// {print $(NF-4)}')
}

storage_info
critical_load=$(( 1 + $(grep -c processor /proc/cpuinfo) / 2 ))

UptimeString=$(uptime | tr -d ',')
upt=$(echo "$UptimeString" | awk -F" " '{print $3" "$4}')
load=$(echo "$UptimeString" | awk -F"average: " '{print $2}')
case ${upt} in
	1:*)  upt=$(echo "$UptimeString" | awk -F" " '{print $3" 小时"}') ;;
	*:*)  upt=$(echo "$UptimeString" | awk -F" " '{print $3" 小时"}') ;;
	*day)
		days=$(echo "$UptimeString" | awk -F" " '{print $3"天"}')
		upt=$(echo "$UptimeString" | awk -F" " '{print $5}')
		upt="$days "$(echo "$upt" | awk -F":" '{print $1"小时 "$2"分钟"}')
		;;
esac

mem_info=$(LC_ALL=C free -w 2>/dev/null | grep "^Mem" || LC_ALL=C free | grep "^Mem")
memory_usage=$(echo "$mem_info" | awk '{printf("%.0f",(($2-($4+$6))/$2) * 100)}')
memory_total=$(echo "$mem_info" | awk '{printf("%d",$2/1024)}')
swap_info=$(LC_ALL=C free -m | grep "^Swap")
swap_usage=$(echo "$swap_info" | awk '/Swap/ { printf("%3.0f", $3/$2*100) }' 2>/dev/null | tr -c -d '[:digit:]')
swap_total=$(echo "$swap_info" | awk '{print $2}')

c=0
while [ -z "$(get_ip_addresses)" ]; do
	[ $c -eq 3 ] && break
	c=$((c + 1))
	sleep 1
done
ip_address="$(get_ip_addresses)"

display "系统负载" "${load%% *}" "${critical_load}" "0" "" "${load#* }"
printf "运行时间:  \033[92m%s\033[0m\t\t" "$upt"
echo ""

display "内存已用" "$memory_usage" "70" "0" " %" " of ${memory_total}MB"
display "交换内存" "$swap_usage" "10" "0" " %" " of ${swap_total}Mb"
printf "IP  地址:  \033[92m%s\033[0m" "$ip_address"
echo ""

display "系统存储" "$root_usage" "90" "1" "%" " of $root_total"
if [ -x /sbin/cpuinfo ]; then
	printf "CPU 信息: \033[92m%s\033[0m\t" "$(/sbin/cpuinfo | cut -d ' ' -f -4)"
fi
echo ""
echo ""

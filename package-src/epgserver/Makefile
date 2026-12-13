#
# EPG server for China IPTV (Huawei / ZTE / YD)
#
# Upstream source lives in ./src (pure Python 3, no compilation).
# License: please confirm with the upstream author before redistributing.
#

include $(TOPDIR)/rules.mk

PKG_NAME:=epgserver
PKG_VERSION:=1.0.0
PKG_RELEASE:=1
PKGARCH:=all

include $(INCLUDE_DIR)/package.mk

define Package/epgserver
  SECTION:=net
  CATEGORY:=Network
  SUBMENU:=IPTV
  TITLE:=EPG server for China IPTV
  DEPENDS:=+python3-light +python3-codecs +python3-urllib +python3-openssl \
	+python3-multiprocessing +python3-logging +python3-uuid +ca-bundle +openssl-util
  PKGARCH:=all
endef

define Package/epgserver/description
  Fetches channel lists and EPG data from China IPTV platforms
  (Huawei, ZTE, YD), then generates XMLTV and M3U files that can be
  served by uhttpd or nginx.
endef

define Package/epgserver/conffiles
/etc/config/epgserver
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	$(CP) ./src/. $(PKG_BUILD_DIR)/
endef

define Build/Compile
endef

define Package/epgserver/install
	$(INSTALL_DIR) $(1)/usr/lib/epgserver
	$(CP) ./src/. $(1)/usr/lib/epgserver/
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) ./files/epgserver $(1)/usr/bin/epgserver
	$(INSTALL_BIN) ./files/epgserver-job $(1)/usr/bin/epgserver-job
	$(INSTALL_BIN) ./files/epgserver-async $(1)/usr/bin/epgserver-async
	$(INSTALL_BIN) ./files/epgserver-watch $(1)/usr/bin/epgserver-watch
	$(INSTALL_DIR) $(1)/usr/sbin
	$(INSTALL_BIN) ./files/epgserver-route $(1)/usr/sbin/epgserver-route
	$(INSTALL_BIN) ./files/epgserver-cron $(1)/usr/sbin/epgserver-cron
	$(INSTALL_DIR) $(1)/etc/hotplug.d/iface
	$(INSTALL_BIN) ./files/99-epgserver-route $(1)/etc/hotplug.d/iface/99-epgserver-route
	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/epgserver.init $(1)/etc/init.d/epgserver
	$(INSTALL_DIR) $(1)/etc/config
	$(INSTALL_CONF) ./files/epgserver.config $(1)/etc/config/epgserver
	$(INSTALL_DIR) $(1)/etc/uci-defaults
	$(INSTALL_BIN) ./files/epgserver-uci-defaults $(1)/etc/uci-defaults/99-epgserver-route
endef

$(eval $(call BuildPackage,epgserver))

# SPDX-License-Identifier: GPL-2.0-only
#
# Prebuilt RustDesk server package for the x86_64 router/bypass builds.
# hbbs/hbbr are fetched by the GitHub workflow into ./files/.  Building the
# upstream source pulls in rust/host and fails when its CI LLVM artifact is
# no longer downloadable, so this package only packages the prebuilt binaries
# plus the upstream init script and UCI config.

include $(TOPDIR)/rules.mk

PKG_NAME:=rustdesk-server
PKG_VERSION:=1.1.16
PKG_RELEASE:=1
PKG_LICENSE:=AGPL-3.0-only

include $(INCLUDE_DIR)/package.mk

define Package/rustdesk-server
  SECTION:=net
  CATEGORY:=Network
  TITLE:=RustDesk Server Program
  DEPENDS:=@(aarch64||arm||x86_64) @(!arm||TARGET_bcm53xx||HAS_FPU)
  URL:=https://rustdesk.com/server
  USERID:=rustdesk-server:rustdesk-server
endef

define Package/rustdesk-server/description
  Self-host your own RustDesk server, it is free and open source.
endef

define Package/rustdesk-server/conffiles
/etc/config/rustdesk-server
/etc/rustdesk-server
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
endef

define Build/Compile
endef

define Package/rustdesk-server/install
	$(INSTALL_DIR) $(1)/usr/bin
	if [ -f ./files/hbbs ]; then $(INSTALL_BIN) ./files/hbbs $(1)/usr/bin/hbbs; fi
	if [ -f ./files/hbbr ]; then $(INSTALL_BIN) ./files/hbbr $(1)/usr/bin/hbbr; fi
	$(INSTALL_DIR) $(1)/etc/config
	$(INSTALL_CONF) ./files/rustdesk-server.conf $(1)/etc/config/rustdesk-server
	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/rustdesk-server.init $(1)/etc/init.d/rustdesk-server
endef

$(eval $(call BuildPackage,rustdesk-server))

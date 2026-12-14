'use strict';
'require view';
'require form';
'require fs';
'require uci';
'require rpc';
'require ui';
'require tools.widgets as widgets';

const callUciCommit = rpc.declare({
	object: 'uci',
	method: 'commit',
	params: [ 'config' ]
});

function platformLabel(p) {
	return ({ huawei: '华为', zte: '中兴', yd: '移动' })[p] || p;
}
const WEEKDAYS = [
	[ '0', 'Sunday' ],
	[ '1', 'Monday' ],
	[ '2', 'Tuesday' ],
	[ '3', 'Wednesday' ],
	[ '4', 'Thursday' ],
	[ '5', 'Friday' ],
	[ '6', 'Saturday' ]
];

function pad2(n) {
	n = String(n);
	return (n.length < 2) ? '0' + n : n;
}

function uciGet(opt, def) {
	const val = uci.get('epgserver', 'main', opt);
	return (val == null || val === '') ? def : val;
}

function scheduleTimes() {
	let times = uci.get('epgserver', 'main', 'schedule_times');

	if (!times) {
		times = pad2(uciGet('schedule_hour', '4')) + ':' + pad2(uciGet('schedule_minute', '0'));
	}

	if (!Array.isArray(times))
		times = String(times).split(/[,\s]+/).filter(function(x) { return x; });

	return times || [];
}

function scheduleText() {
	if (uciGet('enabled', '0') !== '1')
		return _('Disabled');

	const time = scheduleTimes().join(', ');

	if (uciGet('schedule_mode', 'daily') !== 'weekly')
		return String.format(_('Daily at %s'), time);

	const weekday = String(uciGet('schedule_weekday', '1'));
	let name = weekday;

	for (let i = 0; i < WEEKDAYS.length; i++)
		if (WEEKDAYS[i][0] === weekday)
			name = _(WEEKDAYS[i][1]);

	return String.format(_('Weekly on %s at %s'), name, time);
}

function routeText() {
	if (uciGet('route_enabled', '0') !== '1')
		return _('Disabled');

	const routes = (uci.sections('epgserver', 'route') || []).filter(function(s) {
		return (s.enabled || '1') === '1' && s.iface;
	});

	if (!routes.length)
		return _('Disabled');

	const ifaces = [];

	routes.forEach(function(s) {
		const item = s.platform ? platformLabel(s.platform) + ':' + s.iface : s.iface;

		if (ifaces.indexOf(item) < 0)
			ifaces.push(item);
	});

	return String.format('%s (%s)', ifaces.join(', '), routes.length);
}

function reportError(err) {
	const message = (err && (err.message || err.toString())) || 'unknown error';

	notify(message, 'error', 8000);
}

function notify(message, type, timeout) {
	if (typeof ui.addTimeLimitedNotification === 'function')
		return ui.addTimeLimitedNotification(null, E('p', {}, message),
			timeout || 2500, type || 'info');

	return ui.addNotification(null, E('p', {}, message), type || 'info');
}

function refreshLog() {
	/* /var 是指向 /tmp 的软链，rpcd 会按 realpath 校验 ACL，
	   所以这里直接用解析后的真实路径读取。 */
	return fs.read('/tmp/log/epgserver.log').catch(function() {
		return fs.read('/tmp/epgserver.log').catch(function() {
			return '';
		});
	}).then(function(data) {
		const el = document.getElementById('epgserver_log');

		if (!el)
			return;

		const lines = String(data || '').split('\n');
		el.textContent = lines.slice(-300).join('\n') || _('(empty)');
		el.scrollTop = el.scrollHeight;

		const stamp = document.getElementById('epgserver_log_time');

		if (stamp)
			stamp.textContent = new Date().toLocaleTimeString();
	});
}

/* ───────── 高级配置：JSON 段读写（走 CLI 子命令 config get/set） ───────── */
const EPG_PLATFORMS = [ 'huawei', 'zte', 'yd' ];

function callEpg(args) {
	return fs.exec('/usr/bin/epgserver', args).then(function(r) {
		if (r.code !== 0)
			throw new Error(String(r.stderr || '').trim() || ('exit code ' + r.code));
		return r;
	});
}

function b64encode(s) {
	return btoa(unescape(encodeURIComponent(s)));
}

function loadSection(section) {
	return callEpg([ 'config', 'get', section ]).then(function(r) {
		try { return JSON.parse(r.stdout || '{}'); }
		catch (e) { return {}; }
	});
}

function saveSection(section, data) {
	return callEpg([ 'config', 'set', section, b64encode(JSON.stringify(data)) ]);
}

function mkInput(value, placeholder) {
	const el = document.createElement('input');
	el.type = 'text';
	el.value = (value == null) ? '' : String(value);
	el.style.width = '100%';
	el.style.boxSizing = 'border-box';
	el.style.minWidth = '0';
	if (placeholder) el.placeholder = placeholder;
	return el;
}

function mkButton(label, cls, handler) {
	const el = document.createElement('button');
	el.className = 'cbi-button ' + (cls || '');
	el.textContent = label;
	el.addEventListener('click', handler);
	return el;
}

function mkTable(headers, widths, minWidth) {
	const wrap = document.createElement('div');
	wrap.style.overflowX = 'auto';
	wrap.style.maxWidth = '100%';
	wrap.style.width = '100%';
	wrap.style.minWidth = '0';
	wrap.style.paddingBottom = '.15em';

	const table = document.createElement('table');
	table.className = 'cbi-section-table';
	table.style.width = '100%';
	table.style.tableLayout = 'fixed';
	table.style.minWidth = (minWidth || Math.max(320, headers.length * 90)) + 'px';

	const thead = document.createElement('thead');
	const tr = document.createElement('tr');
	for (let i = 0; i < headers.length; i++) {
		const th = document.createElement('th');
		th.textContent = headers[i];
		th.style.textAlign = 'left';

		if (widths && widths[i]) {
			th.style.width = widths[i];
		}
		else if (i === headers.length - 1) {
			th.style.width = '5em';
			th.style.textAlign = 'center';
		}

		tr.appendChild(th);
	}
	thead.appendChild(tr);
	table.appendChild(thead);
	const tbody = document.createElement('tbody');
	table.appendChild(tbody);
	wrap.appendChild(table);
	return { table: wrap, tbody: tbody };
}

function renderAliases(data) {
	const t = mkTable([ _('频道原名'), _('显示名'), _('tvg_id'), '' ],
		[ '32%', '30%', '30%' ], 380);

	function addRow(name, info) {
		info = info || {};
		const tr = document.createElement('tr');
		const td1 = document.createElement('td'); td1.appendChild(mkInput(name, 'CCTV1'));
		const td2 = document.createElement('td'); td2.appendChild(mkInput(info.name || '', _('显示名')));
		const td3 = document.createElement('td'); td3.appendChild(mkInput(info.tvg_id || '', 'tvg_id'));
		const td4 = document.createElement('td'); td4.appendChild(mkButton(_('删除'), 'cbi-button-remove', function() { tr.remove(); }));
		tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3); tr.appendChild(td4);
		t.tbody.appendChild(tr);
	}

	Object.keys(data || {}).forEach(function(k) { addRow(k, data[k]); });

	const actions = document.createElement('div');
	actions.style.marginTop = '.6em';
	actions.appendChild(mkButton(_('添加一行'), 'cbi-button-add', function() { addRow('', {}); }));
	actions.appendChild(document.createTextNode(' '));
	actions.appendChild(mkButton(_('保存'), 'cbi-button-apply', function() {
		const out = {};
		t.tbody.querySelectorAll('tr').forEach(function(tr) {
			const ins = tr.querySelectorAll('input');
			const k = ins[0].value.trim();
			if (!k) return;
			out[k] = { name: ins[1].value.trim() || k, tvg_id: ins[2].value.trim() || k };
		});
		saveSection('aliases', out).then(function() {
			notify(_('频道别名已保存'));
		}).catch(reportError);
	}));

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' }, _('登记过的频道会按右侧 tvg_id 归类；保存后下次抓取生效。')),
		t.table, actions
	]);
}

function mkSelect(values, current) {
	const el = document.createElement('select');
	el.style.width = '100%';
	el.style.boxSizing = 'border-box';

	values.forEach(function(v) {
		const o = document.createElement('option');
		o.value = v;
		o.textContent = v;
		el.appendChild(o);
	});

	if (current && values.indexOf(current) < 0) {
		const o = document.createElement('option');
		o.value = current;
		o.textContent = current;
		el.appendChild(o);
	}

	el.value = current || values[0];
	return el;
}

function renderSources(data) {
	const t = mkTable([ 'URL', _('备注'), _('规则'), _('后缀'), _('启用'), '' ],
		[ null, '7em', '6em', '6em', '3.5em' ], 620);

	function addRow(src) {
		src = src || {};
		const tr = document.createElement('tr');
		const td1 = document.createElement('td'); td1.appendChild(mkInput(src.url || '', 'http://...'));
		const td2 = document.createElement('td'); td2.appendChild(mkInput(src.remark || '', 'remark'));
		const td3 = document.createElement('td'); td3.appendChild(mkSelect([ 'auto', '51zmt', '112114' ], src.rule || 'auto'));
		const td4 = document.createElement('td'); td4.appendChild(mkInput(src.suffix || '', 'suffix'));
		const td5 = document.createElement('td');
		const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = !!src.enabled;
		td5.appendChild(cb);
		const td6 = document.createElement('td'); td6.appendChild(mkButton(_('删除'), 'cbi-button-remove', function() { tr.remove(); }));
		tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3); tr.appendChild(td4); tr.appendChild(td5); tr.appendChild(td6);
		t.tbody.appendChild(tr);
	}

	(data || []).forEach(function(s) { addRow(s); });

	const actions = document.createElement('div');
	actions.style.marginTop = '.6em';
	actions.appendChild(mkButton(_('添加一行'), 'cbi-button-add', function() { addRow({}); }));
	actions.appendChild(document.createTextNode(' '));
	actions.appendChild(mkButton(_('保存'), 'cbi-button-apply', function() {
		const out = [];
		t.tbody.querySelectorAll('tr').forEach(function(tr) {
			const ins = tr.querySelectorAll('input, select');
			const url = ins[0].value.trim();
			if (!url) return;
			out.push({
				url: url,
				remark: ins[1].value.trim(),
				rule: ins[2].value.trim() || 'auto',
				suffix: ins[3].value.trim(),
				enabled: ins[4].checked
			});
		});
		saveSection('sources', out).then(function() {
			notify(_('外部 EPG 源已保存'));
		}).catch(reportError);
	}));

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' }, _('抓取时按“启用”决定是否使用该外部 EPG 源。')),
		t.table, actions
	]);
}

function renderPlatform(data, huaweiCfg, zteCfg, ydCfg) {
	const cur = (data && data.platform) || 'huawei';
	const boxes = {};

	const row = document.createElement('div');
	row.style.display = 'flex';
	row.style.flexWrap = 'wrap';
	row.style.gap = '.8em';
	row.style.marginBottom = '.6em';

	[ [ 'huawei', '华为' ], [ 'zte', '中兴' ], [ 'yd', '移动' ] ].forEach(function(item) {
		const label = document.createElement('label');
		label.style.whiteSpace = 'nowrap';

		const cb = document.createElement('input');
		cb.type = 'checkbox';
		cb.value = item[0];

		boxes[item[0]] = cb;
		label.appendChild(cb);
		label.appendChild(document.createTextNode(' ' + item[1]));
		row.appendChild(label);
	});

	boxes.huawei.checked = (cur === 'huawei');
	boxes.zte.checked = (cur === 'zte');
	boxes.yd.checked = (cur === 'yd') || !!(ydCfg && ydCfg.enabled);

	const btn = mkButton(_('保存'), 'cbi-button-apply', function() {
		const h = boxes.huawei.checked;
		const z = boxes.zte.checked;
		const y = boxes.yd.checked;

		if (!h && !z && !y) {
			notify(_('至少选择一个平台'), 'error', 6000);
			return;
		}

		if (h && z) {
			notify(_('华为和中兴只能选一个（要同时用请选“全部”）'), 'error', 6000);
			return;
		}

		const target = h ? 'huawei' : (z ? 'zte' : 'yd');
		const flags = { huawei: !!h, zte: !!z, yd: !!y };
		const configs = { huawei: huaweiCfg, zte: zteCfg, yd: ydCfg };

		saveSection('platform', { platform: target }).then(function() {
			let chain = Promise.resolve();

			/* 勾选哪个平台，就把该平台参数里的 enabled 设为 true，其余设为 false */
			Object.keys(flags).forEach(function(name) {
				const cfg = configs[name];

				if (!cfg)
					return;

				chain = chain.then(function() {
					const next = {};
					Object.keys(cfg).forEach(function(k) { next[k] = cfg[k]; });
					next.enabled = flags[name];
					return saveSection('settings-' + name, next);
				});
			});

			return chain;
		}).then(function() {
			/* 默认平台变了，让守护进程按新平台重新应用路由 */
			fs.write('/tmp/epgserver.trigger', 'routes').catch(function() {});
			notify(_('默认平台已保存'));
		}).catch(reportError);
	});

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' },
			_('选一个主平台（华为或中兴），再勾“移动”就同时包含移动频道，例如 华为+移动、中兴+移动；只想用移动时只勾移动。')),
		row,
		btn
	]);
}

function renderJsonEditor(section, data) {
	const ta = document.createElement('textarea');
	ta.style.width = '100%';
	ta.style.boxSizing = 'border-box';
	ta.style.height = '20em';
	ta.style.fontFamily = 'monospace';
	ta.style.fontSize = '12px';
	ta.value = JSON.stringify(data || {}, null, 2);

	const btn = mkButton(_('保存'), 'cbi-button-apply', function() {
		let parsed;
		try { parsed = JSON.parse(ta.value); }
		catch (e) {
			notify(_('JSON 格式错误: ') + e.message, 'error', 8000);
			return;
		}
		saveSection(section, parsed).then(function() {
			notify(_('已保存') + ' ' + section);
		}).catch(reportError);
	});

	return E('div', {}, [ ta, E('div', { 'style': 'margin-top:.6em' }, [ btn ]) ]);
}

const FIELD_LABELS = {
	enabled: '启用',
	platform: '平台标识',
	AuthenticationIP: '认证服务器',
	key: '认证 Key',
	UserID: 'UserID',
	mac: 'MAC 地址',
	STBID: 'STBID',
	ip: '机顶盒 IP',
	StbIP: '机顶盒 IP',
	STBType: 'STB 型号',
	STBVersion: 'STB 版本',
	UserAgent: 'User-Agent',
	Authenticator: 'Authenticator',
	auth_require_key: '认证需要 Key',
	RTP2HTTPD: 'rtp2httpd 地址',
	r2h_token: 'rtp2httpd Token',
	enable_group: '按分组过滤',
	templateName: '模板名',
	areaId: '区域 ID',
	epg_server_url: 'EPG 服务器地址',
	epgname: 'EPG 文件名',
	logo_url: '台标地址',
	merge_output_files: '合并输出文件',
	epg_days: '抓取天数',
	server: '服务器地址',
	UserToken: 'UserToken',
	UserGroupNMB: '用户组号',
	EPGGroupNMB: 'EPG 组号',
	LastTermno: '最后终端号',
	stbinfo: 'STB 信息',
	live_proxy: '直播代理地址',
	replay_proxy: '回看代理地址',
	rtsp_proxy_enabled: '启用 RTSP 代理',
	rtsp_proxy_port: 'RTSP 代理端口',
	rtsp_upstream: 'RTSP 上游地址',
	rtsp_upstream_port: 'RTSP 上游端口',
	rtsp_proxy_bad_server: 'RTSP 备用服务器',
	PROXY_PREFIX: '代理前缀',
	USER_ID: '用户 ID',
	EPG_UID: 'EPG UID',
	USER_TOKEN: '用户 Token',
	YAUTH: 'YAUTH',
	URL_SEARCH: '搜索接口地址',
	BIMS_ABILITY_STRING: 'BIMS 能力串'
};

function fieldLabel(key) {
	return FIELD_LABELS[key] || key;
}

function fieldIsSecret(key) {
	return /key|token|auth|secret|password/i.test(key);
}

function mkFieldCell(labelText, hint, input) {
	const cell = document.createElement('div');
	cell.style.minWidth = '0';

	const label = document.createElement('label');
	label.textContent = labelText;
	label.title = hint || labelText;

	if (input.type === 'checkbox') {
		cell.style.display = 'flex';
		cell.style.alignItems = 'center';
		cell.style.gap = '.4em';
		cell.appendChild(input);
		label.style.margin = '0';
		cell.appendChild(label);
	}
	else {
		label.style.display = 'block';
		label.style.fontSize = '12px';
		label.style.color = '#666';
		label.style.marginBottom = '.15em';
		cell.appendChild(label);
		cell.appendChild(input);
	}

	return cell;
}

function renderPlatformForm(platform, data) {
	const fields = document.createElement('div');
	const inputs = [];

	fields.style.display = 'grid';
	fields.style.gridTemplateColumns = 'repeat(auto-fill, minmax(22em, 1fr))';
	fields.style.gap = '.7em 1em';

	Object.keys(data || {}).forEach(function(key) {
		const val = data[key];

		/* 平台标识由“默认平台”决定（华为/中兴/移动），这里不再显示，
		   以免看起来像“只在华为设置里有平台标识”。 */
		if (key === 'platform')
			return;

		if (val !== null && typeof val === 'object')
			return;

		/* “启用”不做输入，显示为状态标签（由「默认平台」勾选决定） */
		if (key === 'enabled') {
			const on = !!val;
			const badge = document.createElement('span');
			badge.textContent = on ? _('已启用') : _('未启用');
			badge.title = _('由「默认平台」的勾选决定');
			badge.style.display = 'inline-block';
			badge.style.padding = '.15em .7em';
			badge.style.borderRadius = '1em';
			badge.style.fontSize = '12px';
			badge.style.color = '#fff';
			badge.style.background = on ? '#16a34a' : '#dc2626';

			fields.appendChild(mkFieldCell(fieldLabel(key), key, badge));
			return;
		}

		const el = document.createElement('input');

		if (typeof val === 'boolean') {
			el.type = 'checkbox';
			el.checked = val;
		}
		else if (typeof val === 'number') {
			el.type = 'number';
			el.value = val;
			el.style.width = '8em';
		}
		else {
			el.type = fieldIsSecret(key) ? 'password' : 'text';
			el.value = (val == null) ? '' : String(val);
			el.style.width = '100%';
			el.style.boxSizing = 'border-box';
		}

		el.dataset.key = key;
		inputs.push(el);
		fields.appendChild(mkFieldCell(fieldLabel(key), key, el));
	});

	const save = mkButton(_('保存'), 'cbi-button-apply', function() {
		const out = {};

		Object.keys(data || {}).forEach(function(k) {
			out[k] = data[k];
		});

		inputs.forEach(function(el) {
			const k = el.dataset.key;

			if (el.type === 'checkbox')
				out[k] = el.checked;
			else if (el.type === 'number')
				out[k] = Number(el.value) || 0;
			else
				out[k] = el.value;
		});

		saveSection('settings-' + platform, out).then(function() {
			notify(_('平台参数已保存'));
		}).catch(reportError);
	});

	const advanced = document.createElement('details');
	advanced.style.marginTop = '.6em';
	advanced.appendChild(E('summary', { 'style': 'cursor:pointer;color:#666' }, _('高级：以 JSON 编辑')));
	advanced.appendChild(renderJsonEditor('settings-' + platform, data));

	return E('div', {}, [
		fields,
		E('div', { 'style': 'margin-top:.6em' }, [ save ]),
		advanced
	]);
}

function renderSettings() {
	const sel = document.createElement('select');
	sel.style.maxWidth = '100%';
	EPG_PLATFORMS.forEach(function(p) {
		const o = document.createElement('option');
		o.value = p; o.textContent = platformLabel(p);
		sel.appendChild(o);
	});
	const holder = document.createElement('div');

	function load(platform) {
		holder.innerHTML = '';
		holder.appendChild(E('p', {}, _('加载中...')));
		loadSection('settings-' + platform).then(function(data) {
			holder.innerHTML = '';
			holder.appendChild(renderPlatformForm(platform, data || {}));
		}).catch(reportError);
	}

	sel.addEventListener('change', function() { load(sel.value); });
	load(sel.value);

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' }, _('各平台的抓包参数，按字段填写即可；最上面的“启用”由「默认平台」的勾选决定。')),
		E('div', { 'style': 'margin-bottom:.6em' }, [ sel ]),
		holder
	]);
}

function splitFieldList(text) {
	return String(text || '').split(/[,，\s]+/).filter(function(x) {
		return x;
	});
}

function renderGroups(data) {
	const cfg = data || {};

	const defaultGroup = document.createElement('input');
	defaultGroup.type = 'text';
	defaultGroup.value = cfg.default_group || '';
	defaultGroup.style.width = '100%';
	defaultGroup.style.boxSizing = 'border-box';

	const autoApply = document.createElement('input');
	autoApply.type = 'checkbox';
	autoApply.checked = !!cfg.auto_apply;

	const top = document.createElement('div');
	top.style.display = 'grid';
	top.style.gridTemplateColumns = 'repeat(auto-fill, minmax(22em, 1fr))';
	top.style.gap = '.7em 1em';
	top.appendChild(mkFieldCell(_('默认分组'), 'default_group', defaultGroup));
	top.appendChild(mkFieldCell(_('自动应用'), 'auto_apply', autoApply));

	const t = mkTable([ _('分组名'), _('匹配方式'), _('关键词'), _('频道'), _('优先级'), _('启用'), '' ],
		[ '8em', '6em', null, null, '4.5em', '3.5em' ], 560);

	function addRow(rule) {
		rule = rule || {};

		const tr = document.createElement('tr');

		const td1 = document.createElement('td');
		td1.appendChild(mkInput(rule.name || '', '新闻'));

		const td2 = document.createElement('td');
		td2.appendChild(mkSelect([ 'keyword', 'channel' ], rule.match_type || 'keyword'));

		const td3 = document.createElement('td');
		td3.appendChild(mkInput((rule.keywords || []).join(', '), '新闻, 体育'));

		const td4 = document.createElement('td');
		td4.appendChild(mkInput((rule.channels || []).join(', '), 'CCTV1, CCTV2'));

		const td5 = document.createElement('td');
		td5.appendChild(mkInput(String(rule.priority == null ? 100 : rule.priority)));

		const td6 = document.createElement('td');
		const en = document.createElement('input');
		en.type = 'checkbox';
		en.checked = rule.enabled !== false;
		td6.appendChild(en);

		const td7 = document.createElement('td');
		td7.appendChild(mkButton(_('删除'), 'cbi-button-remove', function() { tr.remove(); }));

		tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3);
		tr.appendChild(td4); tr.appendChild(td5); tr.appendChild(td6); tr.appendChild(td7);

		t.tbody.appendChild(tr);
	}

	(cfg.rules || []).forEach(addRow);

	const save = mkButton(_('保存'), 'cbi-button-apply', function() {
		const out = {};

		Object.keys(cfg).forEach(function(k) {
			out[k] = cfg[k];
		});

		out.default_group = defaultGroup.value.trim();
		out.auto_apply = autoApply.checked;
		out.rules = [];

		t.tbody.querySelectorAll('tr').forEach(function(tr) {
			const ins = tr.querySelectorAll('input, select');
			const name = ins[0].value.trim();

			if (!name)
				return;

			out.rules.push({
				name: name,
				match_type: ins[1].value,
				keywords: splitFieldList(ins[2].value),
				channels: splitFieldList(ins[3].value),
				priority: Number(ins[4].value) || 0,
				enabled: ins[5].checked
			});
		});

		saveSection('groups', out).then(function() {
			notify(_('分组规则已保存'));
		}).catch(reportError);
	});

	const add = mkButton(_('添加一行'), 'cbi-button-add', function() { addRow({}); });

	const advanced = document.createElement('details');
	advanced.style.marginTop = '.6em';
	advanced.appendChild(E('summary', { 'style': 'cursor:pointer;color:#666' }, _('高级：以 JSON 编辑')));
	advanced.appendChild(renderJsonEditor('groups', data));

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' }, _('按关键词或频道名把频道归到分组；优先级数字越小越先匹配。')),
		top,
		E('div', { 'style': 'margin:.6em 0' }, [ t.table ]),
		E('div', { 'style': 'display:flex;gap:.5em' }, [ add, save ]),
		advanced
	]);
}

function renderFcc(data) {
	const cfg = data || {};

	const enabled = document.createElement('input');
	enabled.type = 'checkbox';
	enabled.checked = !!cfg.enabled;

	const proxyEnabled = document.createElement('input');
	proxyEnabled.type = 'checkbox';
	proxyEnabled.checked = !!cfg.rtp_proxy_enabled;

	const proxy = document.createElement('input');
	proxy.type = 'text';
	proxy.value = cfg.rtp_proxy || '';
	proxy.style.width = '18em';
	proxy.style.maxWidth = '100%';
	proxy.style.boxSizing = 'border-box';

	const active = document.createElement('select');
	active.style.width = 'auto';
	active.style.maxWidth = '100%';

	const t = mkTable([ _('预设名称'), _('服务器地址'), '' ], [ '10em', '18em', '5em' ], 460);

	/* 表格按内容宽度即可，不要拉满整行 */
	t.table.children[0].style.width = 'auto';

	function rows() {
		const out = [];

		t.tbody.querySelectorAll('tr').forEach(function(tr) {
			const ins = tr.querySelectorAll('input');
			const name = ins[0].value.trim();

			if (!name)
				return;

			out.push({ name: name, server: ins[1].value.trim() });
		});

		return out;
	}

	function refreshActive() {
		const cur = active.value || cfg.active || '';

		while (active.firstChild)
			active.removeChild(active.firstChild);

		const none = document.createElement('option');
		none.value = '';
		none.textContent = _('（不指定）');
		active.appendChild(none);

		rows().forEach(function(p) {
			const o = document.createElement('option');
			o.value = p.name;
			o.textContent = p.name;
			active.appendChild(o);
		});

		active.value = cur;
		if (!active.value)
			active.value = '';
	}

	function addRow(preset) {
		preset = preset || {};

		const tr = document.createElement('tr');

		const td1 = document.createElement('td');
		const nameInput = mkInput(preset.name || '', '中国电信');
		nameInput.style.width = '10em';
		td1.appendChild(nameInput);

		const td2 = document.createElement('td');
		const serverInput = mkInput(preset.server || '', '117.173.42.19:8027');
		serverInput.style.width = '18em';
		td2.appendChild(serverInput);

		const td3 = document.createElement('td');
		td3.appendChild(mkButton(_('删除'), 'cbi-button-remove', function() {
			tr.remove();
			refreshActive();
		}));

		tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3);
		t.tbody.appendChild(tr);

		refreshActive();
	}

	(cfg.presets || []).forEach(addRow);
	refreshActive();

	const add = mkButton(_('添加一行'), 'cbi-button-add', function() {
		addRow({});
		refreshActive();
	});

	const save = mkButton(_('保存'), 'cbi-button-apply', function() {
		const out = {};

		Object.keys(cfg).forEach(function(k) {
			out[k] = cfg[k];
		});

		out.enabled = enabled.checked;
		out.rtp_proxy_enabled = proxyEnabled.checked;
		out.rtp_proxy = proxy.value.trim();
		out.presets = rows();
		out.active = active.value || (out.presets[0] ? out.presets[0].name : '');

		saveSection('fcc', out).then(function() {
			notify(_('FCC 预设已保存'));
		}).catch(reportError);
	});

	const advanced = document.createElement('details');
	advanced.style.marginTop = '.6em';
	advanced.appendChild(E('summary', { 'style': 'cursor:pointer;color:#666' }, _('高级：以 JSON 编辑')));
	advanced.appendChild(renderJsonEditor('fcc', data));

	const top = document.createElement('div');
	top.style.display = 'grid';
	top.style.gridTemplateColumns = 'repeat(auto-fill, minmax(20em, 1fr))';
	top.style.gap = '.7em 1em';
	top.appendChild(mkFieldCell(_('启用 FCC'), 'enabled', enabled));
	top.appendChild(mkFieldCell(_('当前使用的预设'), 'active', active));
	top.appendChild(mkFieldCell(_('启用 RTP 代理'), 'rtp_proxy_enabled', proxyEnabled));
	top.appendChild(mkFieldCell(_('RTP 代理地址'), 'rtp_proxy', proxy));

	return E('div', {}, [
		E('p', { 'class': 'cbi-value-description' }, _('FCC（快速频道切换）服务器预设，每个运营商一条。')),
		top,
		E('div', { 'style': 'margin:.6em 0' }, [ t.table ]),
		E('div', { 'style': 'display:flex;gap:.5em' }, [ add ]),
		E('div', { 'style': 'margin-top:.6em' }, [ save ]),
		advanced
	]);
}
return view.extend({
	handleTask(ev, action) {
		if (typeof ev === 'string') {
			action = ev;
			ev = null;
		}

		notify(_('已提交任务：') + action + _('，请稍候查看日志'));

		return fs.write('/tmp/epgserver.trigger', action).then(function() {
			return new Promise(function(resolve) {
				window.setTimeout(resolve, 2500);
			});
		}).then(refreshLog).catch(function(err) {
			const message = (err && (err.message || err.toString())) || 'unknown error';

			notify(_('任务提交失败：') + action + ' — ' + message, 'error', 8000);
		});
	},

	handleApplyRoutes() {
		notify(_('已提交：重新应用路由'));

		return fs.write('/tmp/epgserver.trigger', 'routes').then(function() {
			return new Promise(function(resolve) {
				window.setTimeout(resolve, 1500);
			});
		}).catch(reportError);
	},

	render() {
		let m, s, o;
		const self = this;

		m = new form.Map('epgserver', _('EPG Server'),
			_('Fetch channel lists and EPG data from China IPTV platforms, then generate XMLTV and M3U files.'));

		s = m.section(form.NamedSection, 'main', 'main');

		s.tab('general', _('General Settings'));
		s.tab('schedule', _('Schedule'));
		s.tab('routing', _('Interface & Routing'));
		s.tab('advanced', _('高级配置'));

		o = s.taboption('general', form.Value, 'data_dir', _('Data directory'),
			_('Directory for JSON/config/cache files. Leave empty for the default.'));
		o.placeholder = '/mnt/sdb1/iptv-data';

		o = s.taboption('general', form.Value, 'web_dir', _('Web output directory'),
			_('Directory where XMLTV/M3U files are written. Leave empty for the default.'));
		o.placeholder = '/mnt/sdb1/iptv';

		o = s.taboption('general', form.Value, 'days', _('Days to fetch'),
			_('Number of days of EPG data to fetch (0 means platform default).'));
		o.datatype = 'uinteger';
		o.placeholder = '0';

		o = s.taboption('schedule', form.Flag, 'enabled', _('Enable scheduled task'));
		o.default = '0';
		o.rmempty = false;

		o = s.taboption('schedule', form.ListValue, 'schedule_mode', _('Frequency'));
		o.default = 'daily';
		o.value('daily', _('Daily'));
		o.value('weekly', _('Weekly'));
		o.depends('enabled', '1');

		o = s.taboption('schedule', form.ListValue, 'schedule_weekday', _('Weekday'));
		o.default = '1';

		for (let i = 0; i < WEEKDAYS.length; i++)
			o.value(WEEKDAYS[i][0], _(WEEKDAYS[i][1]));

		o.depends({ enabled: '1', schedule_mode: 'weekly' });

		o = s.taboption('schedule', form.DynamicList, 'schedule_times', _('执行时间'),
			_('可以添加多个时间，每个一行 HH:MM，例如 04:00 和 18:00；到点各跑一次。'));
		o.default = '04:00';
		o.placeholder = '04:00';
		o.validate = function(section_id, value) {
			if (value == null || value === '')
				return true;

			const list = Array.isArray(value) ? value : [ value ];

			for (let i = 0; i < list.length; i++)
				if (!/^([01]?[0-9]|2[0-3]):[0-5][0-9]$/.test(String(list[i])))
					return _('时间格式应为 HH:MM，例如 04:00');

			return true;
		};
		o.depends('enabled', '1');

		o = s.taboption('schedule', form.MultiValue, 'actions', _('定时执行的动作'),
			_('按勾选顺序依次执行；没勾的动作不会被定时任务执行，但页面上仍可手动点。'));
		o.default = [ 'epg', 'generate' ];
		o.value('external', _('抓取外部 EPG'));
		o.value('channels', _('抓取频道'));
		o.value('epg', _('抓取 EPG'));
		o.value('generate', _('生成 XMLTV / M3U'));
		o.value('cleanup', _('清理缓存'));
		o.depends('enabled', '1');

		o = s.taboption('routing', form.Flag, 'route_enabled', _('Enable route injection'));
		o.default = '0';
		o.rmempty = false;
		o.description = _('只应用“对应平台”属于当前默认平台（主平台 + 移动）的规则；“（不限）”的规则始终应用。默认平台变化后会自动重新应用路由。');

		o = s.taboption('routing', form.SectionValue, '_routes', form.GridSection, 'route', _('路由规则'));

		const rs = o.subsection;
		rs.anonymous = true;
		rs.addremove = true;

		let ro;

		ro = rs.option(widgets.NetworkSelect, 'iface', _('IPTV 接口'));
		ro.noaliases = true;

		ro = rs.option(form.ListValue, 'platform', _('对应平台'));
		ro.value('', _('（不限）'));
		ro.value('huawei', '华为');
		ro.value('zte', '中兴');
		ro.value('yd', '移动');

		ro = rs.option(form.DynamicList, 'prefix', _('IPTV 网段'),
			_('一行一个 CIDR，例如 182.138.3.142/32 或 222.215.145.0/24。'));
		ro.datatype = 'cidr';
		ro.placeholder = '182.138.3.142/32';

		ro = rs.option(form.Flag, 'use_gateway', _('使用接口网关'));
		ro.default = '1';

		ro = rs.option(form.Flag, 'enabled', _('启用'));
		ro.default = '1';

		o = s.taboption('advanced', form.DummyValue, '_jsoncfg');
		o.remove = function() {};
		o.renderWidget = function() {
			const wrap = E('div');
			const content = E('div');
			const tabs = [
				[ 'aliases', _('频道别名') ],
				[ 'sources', _('外部 EPG 源') ],
				[ 'groups', _('分组规则') ],
				[ 'fcc', _('FCC 预设') ],
				[ 'platform', _('默认平台') ],
				[ 'settings', _('平台参数') ]
			];
			const tabbar = E('ul', { 'class': 'cbi-tabmenu', 'style': 'margin-bottom:.6em' });
			const items = {};

			function activate(key) {
				Object.keys(items).forEach(function(k) {
					const li = items[k];

					if (k === key) {
						li.classList.add('cbi-tab');
						li.classList.remove('cbi-tab-disabled');
					}
					else {
						li.classList.remove('cbi-tab');
						li.classList.add('cbi-tab-disabled');
					}
				});
			}

			function selectTab(key) {
				activate(key);
				content.innerHTML = '';
				if (key === 'aliases') {
					loadSection('aliases').then(function(d) { content.innerHTML = ''; content.appendChild(renderAliases(d)); }).catch(reportError);
				}
				else if (key === 'sources') {
					loadSection('sources').then(function(d) { content.innerHTML = ''; content.appendChild(renderSources(d)); }).catch(reportError);
				}
				else if (key === 'platform') {
					Promise.all([
						loadSection('platform'),
						loadSection('settings-huawei'),
						loadSection('settings-zte'),
						loadSection('settings-yd')
					]).then(function(res) {
						content.innerHTML = '';
						content.appendChild(renderPlatform(res[0], res[1], res[2], res[3]));
					}).catch(reportError);
				}
				else if (key === 'settings') {
					content.appendChild(renderSettings());
				}
				else if (key === 'groups') {
					loadSection('groups').then(function(d) { content.innerHTML = ''; content.appendChild(renderGroups(d)); }).catch(reportError);
				}
				else if (key === 'fcc') {
					loadSection('fcc').then(function(d) { content.innerHTML = ''; content.appendChild(renderFcc(d)); }).catch(reportError);
				}
				else {
					loadSection(key).then(function(d) { content.innerHTML = ''; content.appendChild(renderJsonEditor(key, d)); }).catch(reportError);
				}
			}

			tabs.forEach(function(t) {
				const li = E('li', { 'class': 'cbi-tab-disabled' },
					E('a', {
						'href': '#',
						'click': function(ev) {
							ev.preventDefault();
							selectTab(t[0]);
						}
					}, [ t[1] ]));

				items[t[0]] = li;
				tabbar.appendChild(li);
			});

			wrap.appendChild(tabbar);
			wrap.appendChild(content);

			window.setTimeout(function() { selectTab('aliases'); }, 0);

			return wrap;
		};

		s = m.section(form.NamedSection, '_tasks');
		s.anonymous = true;
		s.render = function() {
			L.Poll.add(function() {
				return refreshLog();
			}, 2);

			refreshLog();

			const button = function(action, title, style, hint) {
				return E('button', {
					'class': 'cbi-button ' + (style || ''),
					'title': hint || title,
					'click': function() { return self.handleTask(action); }
				}, [ title ]);
			};

			return E('div', { 'class': 'cbi-section' }, [
				E('h3', {}, _('Tasks')),
				E('p', {}, [ _('定时任务：'), E('strong', {}, scheduleText()) ]),
				E('p', {}, [ _('路由注入：'), E('strong', {}, routeText()) ]),
				E('div', { 'style': 'display:flex;gap:.5em;flex-wrap:wrap;margin-bottom:.75em' }, [
					button('channels', _('Fetch channels'), 'cbi-button-apply',
						_('抓取当前平台（或全部平台）的频道列表，写入频道缓存，供生成 M3U 使用。')),
					button('epg', _('Fetch EPG'), 'cbi-button-apply',
						_('按“抓取天数”抓取节目单（EPG），存入缓存；生成的 XMLTV 就来自这里。')),
					button('generate', _('Generate XMLTV / M3U'),
						'',
						_('把已缓存的频道和节目单合并，生成 epg.xml 与 iptv.m3u 到 Web 输出目录。')),
					button('external', _('Fetch external EPG'),
						'',
						_('下载“高级配置 → 外部 EPG 源”里启用的源，解析后并入 EPG。')),
					button('cleanup', _('Cleanup cache'),
						'',
						_('删除旧的频道缓存和 EPG 缓存文件，不影响已生成的输出文件。')),
					button('status', _('Status'),
						'',
						_('查看各平台状态、缓存数量、输出目录和最终文件路径。')),
					E('button', {
						'class': 'cbi-button cbi-button-reset',
						'title': _('立即按“接口与路由”里的规则重新添加 IPTV 网段路由。'),
						'click': ui.createHandlerFn(self, 'handleApplyRoutes')
					}, [ _('Apply routes now') ])
				]),
				E('div', { 'style': 'display:flex;justify-content:space-between;align-items:center' }, [
					E('h3', {}, [
						_('Log'), ' ',
						E('small', {
							'id': 'epgserver_log_time',
							'style': 'font-weight:normal;color:#888'
						}, '')
					]),
					E('div', { 'style': 'display:flex;gap:.5em' }, [
						E('button', {
							'class': 'cbi-button cbi-button-reset',
							'title': _('立即读取一次日志文件（平时每 2 秒自动刷新）'),
							'click': ui.createHandlerFn(self, 'handleRefresh')
						}, [ _('刷新日志') ]),
						E('button', {
							'class': 'cbi-button cbi-button-remove',
							'title': _('清空日志文件内容，之后的任务输出会重新写入'),
							'click': ui.createHandlerFn(self, 'handleClearLog')
						}, [ _('清空日志') ])
					])
				]),
				E('pre', {
					'id': 'epgserver_log',
					'style': 'max-height:24em;overflow:auto;background:#f5f5f5;padding:.75em;border-radius:6px'
				}, _('Loading...'))
			]);
		};

		return m.render();
	},

	handleRefresh() {
		return refreshLog();
	},

	handleClearLog() {
		return fs.write('/tmp/log/epgserver.log', '').catch(function() {
			return fs.write('/tmp/epgserver.log', '');
		}).then(function() {
			notify(_('日志已清空'));
			return refreshLog();
		}).catch(reportError);
	}
});

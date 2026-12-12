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

const PLATFORMS = [ 'huawei', 'zte', 'yd' ];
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

function scheduleText() {
	if (uciGet('enabled', '0') !== '1')
		return _('Disabled');

	const hour = pad2(uciGet('schedule_hour', '4'));
	const minute = pad2(uciGet('schedule_minute', '0'));
	const time = hour + ':' + minute;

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
	const iface = uciGet('iface', '');

	if (uciGet('route_enabled', '0') !== '1' || !iface)
		return _('Disabled');

	const prefixes = uci.get('epgserver', 'main', 'route_prefix');
	const count = Array.isArray(prefixes) ? prefixes.length : (prefixes ? 1 : 0);

	return String.format('%s (%s)', iface, count);
}

function reportError(err) {
	const message = (err && (err.message || err.toString())) || 'unknown error';

	ui.addNotification(null, E('p', {}, message), 'error');
}

function refreshLog() {
	return fs.read('/var/log/epgserver.log').then(function(data) {
		const el = document.getElementById('epgserver_log');

		if (!el)
			return;

		const lines = String(data || '').split('\n');
		el.textContent = lines.slice(-200).join('\n') || _('(empty)');
	}).catch(function() {
		const el = document.getElementById('epgserver_log');

		if (el)
			el.textContent = _('(empty)');
	});
}

return view.extend({
	handleTask(ev, action) {
		return fs.exec('/usr/bin/epgserver-async', [ action ]).then(function() {
			ui.addNotification(null, E('p', {}, _('Task started, check the log below.')), 'info');

			return new Promise(function(resolve) {
				window.setTimeout(resolve, 1500);
			});
		}).then(refreshLog).catch(reportError);
	},

	handleApplyRoutes() {
		return fs.exec('/usr/sbin/epgserver-route', [ 'apply' ]).then(function() {
			ui.addNotification(null, E('p', {}, _('Routes applied.')), 'info');
		}).catch(reportError);
	},

	handleSaveApply(ev, mode) {
		return this.handleSave(ev).then(function() {
			return callUciCommit('epgserver').catch(function() {});
		}).then(function() {
			return fs.exec('/etc/init.d/epgserver', [ 'restart' ]).catch(reportError);
		}).then(function() {
			return ui.changes.apply(mode == '0');
		});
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

		o = s.taboption('general', form.Value, 'data_dir', _('Data directory'),
			_('Directory for JSON/config/cache files. Leave empty for the default.'));
		o.placeholder = '/mnt/sdb1/iptv-data';

		o = s.taboption('general', form.Value, 'web_dir', _('Web output directory'),
			_('Directory where XMLTV/M3U files are written. Leave empty for the default.'));
		o.placeholder = '/mnt/sdb1/iptv';

		o = s.taboption('general', form.ListValue, 'platform', _('Platform'));
		o.default = 'huawei';

		for (let i = 0; i < PLATFORMS.length; i++)
			o.value(PLATFORMS[i], PLATFORMS[i]);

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

		o = s.taboption('schedule', form.ListValue, 'schedule_hour', _('Hour'));
		o.default = '4';

		for (let h = 0; h < 24; h++)
			o.value(String(h), pad2(h));

		o.depends('enabled', '1');

		o = s.taboption('schedule', form.ListValue, 'schedule_minute', _('Minute'));
		o.default = '0';

		for (let mm = 0; mm < 60; mm += 5)
			o.value(String(mm), pad2(mm));

		o.depends('enabled', '1');

		o = s.taboption('routing', widgets.NetworkSelect, 'iface', _('IPTV interface'));
		o.noaliases = true;
		o.optional = true;

		o = s.taboption('routing', form.Flag, 'route_enabled', _('Enable route injection'));
		o.default = '0';
		o.rmempty = false;

		o = s.taboption('routing', form.DynamicList, 'route_prefix', _('Route prefixes'),
			_('One CIDR per entry, e.g. 182.138.3.142/32 or 222.215.145.0/24.'));
		o.datatype = 'cidr';
		o.placeholder = '182.138.3.142/32';
		o.depends('route_enabled', '1');

		o = s.taboption('routing', form.Flag, 'route_use_gateway', _('Use interface gateway'));
		o.default = '1';
		o.depends('route_enabled', '1');

		s = m.section(form.NamedSection, '_tasks');
		s.anonymous = true;
		s.render = function() {
			L.Poll.add(function() {
				return refreshLog();
			});

			refreshLog();

			const button = function(action, title, style) {
				return E('button', {
					'class': 'cbi-button ' + (style || ''),
					'click': ui.createHandlerFn(self, 'handleTask', action)
				}, [ title ]);
			};

			return E('div', { 'class': 'cbi-section' }, [
				E('h3', {}, _('Tasks')),
				E('p', {}, [ _('Schedule: '), E('strong', {}, scheduleText()) ]),
				E('p', {}, [ _('Routes: '), E('strong', {}, routeText()) ]),
				E('div', { 'style': 'display:flex;gap:.5em;flex-wrap:wrap;margin-bottom:.75em' }, [
					button('channels', _('Fetch channels'), 'cbi-button-apply'),
					button('epg', _('Fetch EPG'), 'cbi-button-apply'),
					button('generate', _('Generate XMLTV / M3U')),
					button('external', _('Fetch external EPG')),
					button('cleanup', _('Cleanup cache')),
					button('status', _('Status')),
					E('button', {
						'class': 'cbi-button cbi-button-reset',
						'click': ui.createHandlerFn(self, 'handleApplyRoutes')
					}, [ _('Apply routes now') ])
				]),
				E('div', { 'style': 'display:flex;justify-content:space-between;align-items:center' }, [
					E('h3', {}, _('Log')),
					E('button', {
						'class': 'cbi-button cbi-button-reset',
						'click': ui.createHandlerFn(self, 'handleRefresh')
					}, [ _('Refresh log') ])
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
	}
});

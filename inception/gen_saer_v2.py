#!/usr/bin/env python3
"""SAER v2 Project data generator (synthetic data only).

Reads the base tables in SRC, adds priorities, precomputes every departure option with arrival, margin and a
route risk score, precomputes the delay status of every shipment in progress, writes the Project files to OUT and
computes the expected result of the rules in 00_startup_note.md.

Usage: python3 gen_saer_v2.py SRC_DIR OUT_DIR [YYYY-MM-DD]
The date (default 2026-12-10) only changes the dates written into the files; all times stay the same.
"""
import csv, os, sys, datetime as dt

SRC, OUT = sys.argv[1], sys.argv[2]
DATE = sys.argv[3] if len(sys.argv) > 3 else '2026-12-10'
DAY = dt.date.fromisoformat(DATE)
DAYNAME = DAY.strftime('%A')
NOW = 8 * 60  # 08:00
DEPARTS = [8 * 60 + 30 * i for i in range(7)]  # 08:00 .. 11:00
LOAD = 8

PRIORITY = {'REQ-101': 'normal', 'REQ-102': 'normal', 'REQ-103': 'express', 'REQ-104': 'normal',
            'REQ-105': 'express', 'REQ-106': 'critical', 'REQ-107': 'normal'}
SHIP_PRIORITY = {'SHP-2041': 'express', 'SHP-2042': 'normal', 'SHP-2043': 'critical', 'SHP-2044': 'normal',
                 'SHP-2045': 'normal', 'SHP-2046': 'normal'}
PRI_RANK = {'critical': 0, 'express': 1, 'normal': 2}


def rd(name):
    with open(os.path.join(SRC, name), encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def wr(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in cols})


def hm(m):
    return '%02d:%02d' % (m // 60, m % 60)


def mins(s):
    s = s.strip()[-5:]
    return int(s[:2]) * 60 + int(s[3:])


hubs = {h['hub_id']: h for h in rd('hubs.csv')}
segs = {s['segment_id']: s for s in rd('road_segments.csv')}
incidents = rd('incidents.csv')
routes = rd('routes.csv')
rtimes = {}
for r in rd('route_times.csv'):
    rtimes.setdefault(r['route_id'], []).append((mins(r['depart_from']), mins(r['depart_before']), int(r['travel_minutes'])))
customers = {c['customer_id']: c for c in rd('customers.csv')}
cargo = {c['cargo_class']: c for c in rd('cargo_rules.csv')}
trucks = rd('trucks.csv')
docs = rd('documents.csv')
reqs = rd('shipment_requests.csv')
active = rd('active_shipments.csv')


def travel(route_id, t):
    for a, b, m in rtimes[route_id]:
        if a <= t < b:
            return m
    raise ValueError('no window for %s at %s' % (route_id, hm(t)))


def routes_between(a, b):
    return [r for r in routes if r['from_hub'] == a and r['to_hub'] == b]


def best_route(a, b, t):
    rs = routes_between(a, b)
    if not rs:
        return None, None
    best = min(rs, key=lambda r: (travel(r['route_id'], t), r['route_id']))
    return best['route_id'], travel(best['route_id'], t)


def route_segs(route_id):
    return next(r for r in routes if r['route_id'] == route_id)['segment_ids'].split()


def free_flow(route_id):
    return sum(int(segs[s]['free_flow_minutes']) for s in route_segs(route_id))


def risk(route_ids_times, hazmat, start):
    """Risk score 0-100 for a trip made of (route_id, start_minute, minutes) legs."""
    score, factors = 0, []
    for rid, t0, m in route_ids_times:
        if rid is None:
            continue
        ss = route_segs(rid)
        for inc in incidents:
            hit = [s for s in inc['segment_ids'].split() if s in ss]
            if hit and t0 < mins(inc['expected_end_time']):
                score += 30
                factors.append('%s %s on %s' % (inc['incident_id'], inc['incident_type'], ','.join(hit)))
        restricted = [s for s in ss if segs[s]['truck_restricted'] == 'yes']
        if restricted:
            add = (15 if hazmat else 5) * len(restricted)
            score += add
            factors.append('%s urban truck-restricted segment(s)%s' % (len(restricted), ' with hazmat' if hazmat else ''))
        ratio = m / free_flow(rid)
        if ratio > 1.1:
            add = min(25, round((ratio - 1) * 50))
            score += add
            factors.append('congestion %d%% above free flow on %s' % (round((ratio - 1) * 100), rid))
    score = min(100, score)
    level = 'high' if score >= 60 else 'medium' if score >= 30 else 'low'
    return score, level, '; '.join(factors) or 'none'


# ---------------- requests ----------------
REQ_PARSED = {  # what the Intake agent must extract (checked against the message text below)
    'REQ-101': ('CUS-01', 'steel', 14, 'HUB-IND', 'HUB-DHD', '12:20'),
    'REQ-102': ('CUS-04', 'general', 6, 'HUB-SAIF', 'HUB-KFK', '13:40'),
    'REQ-103': ('CUS-07', 'chem', 18, 'HUB-HM', 'HUB-SAJ', '11:20'),
    'REQ-104': ('CUS-09', 'chem', 9, 'HUB-IND', 'HUB-MLH', '11:50'),
    'REQ-105': ('CUS-02', 'chilled', 9, 'HUB-HM', 'HUB-KLB', '13:10'),
    'REQ-106': ('CUS-08', 'general', 5, 'HUB-SAJ', 'HUB-MLH', '09:40'),
    'REQ-107': ('CUS-05', 'container', 22, 'HUB-KFK', 'HUB-HM', '13:20'),
}
checks = []
for r in reqs:
    cus, cl, w, a, b, dl = REQ_PARSED[r['request_id']]
    txt = r['message_text']
    ok = (r['customer_id'] == cus and dl in txt and (str(w) in txt))
    checks.append(('request text matches parsed fields: ' + r['request_id'], ok))

order = sorted(reqs, key=lambda r: (PRI_RANK[PRIORITY[r['request_id']]], r['request_id']))
used, plan, options, blocked = set(), {}, [], {}
for r in order:
    rid = r['request_id']
    cus, cl, w, a, b, dl = REQ_PARSED[rid]
    rule = cargo[cl]
    haz = rule['hazmat'] == 'yes'
    d = [x for x in docs if x['request_id'] == rid]
    reasons = []
    if w > float(rule['max_weight_t']):
        reasons.append('weight %s t is above the %s t limit' % (w, rule['max_weight_t']))
    if haz and not any(x['document_type'] == 'hazmat_permit' and x['status'] == 'valid' for x in d):
        st = next((x for x in d if x['document_type'] == 'hazmat_permit'), None)
        reasons.append('hazmat permit %s' % ((st['document_id'] + ' ' + st['status']) if st else 'missing'))
    if (hubs[a]['gate_booking_required'] == 'yes' or hubs[b]['gate_booking_required'] == 'yes') and \
            not any(x['document_type'] == 'gate_booking' and x['status'] == 'confirmed' for x in d):
        reasons.append('gate booking not confirmed')
    # truck candidates (rule 6, 7), computed for every request so the options file does not reveal compliance
    cands = []
    for t in trucks:
        if t['status'] != 'available' or t['truck_type'] != rule['required_truck_type'] or float(t['capacity_t']) < w \
                or t['truck_id'] in used:
            continue
        if t['current_hub'] == a:
            cands.append((0, t['truck_id'], t))
        else:
            rr, m = best_route(t['current_hub'], a, NOW)
            if rr:
                cands.append((m, t['truck_id'], t))
    cands.sort(key=lambda x: (x[0], x[1]))
    if not cands:
        blocked[rid] = reasons + ['no available %s truck' % rule['required_truck_type']]
        continue
    tmin, tid, truck = cands[0]
    opts = []
    for dep in DEPARTS:
        if truck['current_hub'] == a:
            prid, pm = None, 0
        else:
            prid, pm = best_route(truck['current_hub'], a, dep)
        start = dep + pm + LOAD
        for mr in routes_between(a, b):
            mm = travel(mr['route_id'], start)
            arr = start + mm
            sc, lv, fx = risk([(prid, dep, pm), (mr['route_id'], start, mm)], haz, dep)
            opts.append(dict(option_id='', request_id=rid, priority=PRIORITY[rid], truck_id=tid, truck_at=truck['current_hub'],
                             depart=hm(dep), to_pickup_route=prid or 'none (truck at pickup)', to_pickup_min=pm,
                             loading_min=LOAD, main_start=hm(start), main_route_id=mr['route_id'], via=mr['via_hubs'],
                             main_min=mm, arrive=hm(arr), total_min=arr - dep, deadline=dl,
                             margin_min=mins(dl) - arr, meets_deadline='yes' if arr <= mins(dl) else 'no',
                             risk_score=sc, risk_level=lv, risk_factors=fx, _arr=arr))
    for i, o in enumerate(opts, 1):
        o['option_id'] = '%s-O%02d' % (rid.replace('REQ-', 'R'), i)
    options += opts
    if reasons:
        blocked[rid] = reasons
        continue
    used.add(tid)
    # choice rules (startup note rules 15 and 16)
    ok = [o for o in opts if o['meets_deadline'] == 'yes']
    missed = not ok
    pool = ok or opts
    if PRIORITY[rid] == 'critical' or haz:
        first = min(o['_arr'] for o in pool)
        win = [o for o in pool if o['_arr'] <= first + 15]
        pick = min(win, key=lambda o: (o['risk_score'], o['_arr'], o['option_id']))
        why = 'lowest risk score among options arriving within 15 min of the earliest arrival (%s)' % hm(first)
    else:
        short = min(o['total_min'] for o in pool)
        near = [o for o in pool if o['total_min'] <= short + 4]
        pick = min(near, key=lambda o: (mins(o['depart']), o['total_min'], o['option_id']))
        why = 'earliest departure whose total is within 4 min of the shortest total (%d min)' % short
        if pick['risk_level'] == 'high':
            alt = [o for o in pool if o['risk_score'] < pick['risk_score'] and o['_arr'] <= pick['_arr'] + 5]
            if alt:
                pick = min(alt, key=lambda o: (o['risk_score'], o['_arr'], o['option_id']))
                why = 'fastest option was high risk; lower-risk option at most 5 min later'
    esc = []
    if PRIORITY[rid] == 'critical':
        esc.append('critical order')
    if haz:
        esc.append('hazmat cargo')
    if pick['margin_min'] < 20:
        esc.append('margin under 20 min')
    if missed:
        esc.append('deadline missed')
    if pick['risk_level'] == 'high':
        esc.append('high-risk route')
    plan[rid] = dict(pick, why=why, escalate=esc, truck_reason='%s at %s, %d min from pickup at 08:00 (%d qualifying)' % (
        tid, truck['current_hub'], tmin, len(cands)))

# ---------------- shipments in progress ----------------
status = []
for s in active:
    rid = s['remaining_route_id']
    cur = travel(rid, NOW)
    exp = NOW + cur
    prom = mins(s['promised_arrival'])
    delay = exp - prom
    haz = cargo[s['cargo_class']]['hazmat'] == 'yes'
    ss = route_segs(rid)
    cause = next(('%s %s on %s' % (i['incident_id'], i['incident_type'], ','.join(x for x in i['segment_ids'].split() if x in ss))
                  for i in incidents if any(x in ss for x in i['segment_ids'].split())), 'congestion')
    rr = next(r for r in routes if r['route_id'] == rid)
    alts = [r for r in routes_between(rr['from_hub'], rr['to_hub']) if r['route_id'] != rid]
    c_sc, c_lv, c_fx = risk([(rid, NOW, cur)], haz, NOW)
    row = dict(shipment_id=s['shipment_id'], priority=SHIP_PRIORITY[s['shipment_id']], customer_id=s['customer_id'],
               cargo_class=s['cargo_class'], hazmat='yes' if haz else 'no', truck_id=s['truck_id'],
               at_hub_0800=s['last_hub_passed'], to_hub=s['to_hub'], current_route_id=rid, current_min=cur,
               promised=hm(prom), expected=hm(exp), delay_min=delay, at_risk='yes' if delay > 10 else 'no', cause=cause if delay > 10 else '',
               current_risk_score=c_sc, current_risk_level=c_lv, alt_route_id='', alt_min='', alt_arrival='',
               saving_min='', alt_risk_score='', alt_risk_level='')
    if alts:
        a = alts[0]
        am = travel(a['route_id'], NOW)
        a_sc, a_lv, a_fx = risk([(a['route_id'], NOW, am)], haz, NOW)
        row.update(alt_route_id=a['route_id'], alt_min=am, alt_arrival=hm(NOW + am), saving_min=cur - am,
                   alt_risk_score=a_sc, alt_risk_level=a_lv)
    status.append(row)

decisions = {}
for r in status:
    if r['at_risk'] != 'yes':
        continue
    sav = r['saving_min'] if r['saving_min'] != '' else 0
    rer = sav >= 4
    new_eta = r['alt_arrival'] if rer else r['expected']
    new_delay = mins(new_eta) - mins(r['promised'])
    esc = []
    if r['priority'] == 'critical':
        esc.append('critical order')
    if r['hazmat'] == 'yes':
        esc.append('hazmat cargo')
    if r['delay_min'] > 45:
        esc.append('delay over 45 min')
    decisions[r['shipment_id']] = dict(action='reroute to ' + r['alt_route_id'] if rer else 'keep route, notify customer',
                                       new_eta=new_eta, new_delay=new_delay, escalate=esc, saving=sav if rer else 0)

# ---------------- write files ----------------
os.makedirs(OUT, exist_ok=True)
REQ_COLS = ['request_id', 'priority', 'received_at', 'channel', 'customer_id', 'message_text']
wr('shipment_requests.csv', [dict(r, priority=PRIORITY[r['request_id']], received_at=DATE + r['received_at'][10:]) for r in reqs], REQ_COLS)
OPT_COLS = ['option_id', 'request_id', 'priority', 'truck_id', 'truck_at', 'depart', 'to_pickup_route', 'to_pickup_min',
            'loading_min', 'main_start', 'main_route_id', 'via', 'main_min', 'arrive', 'total_min', 'deadline',
            'margin_min', 'meets_deadline', 'risk_score', 'risk_level', 'risk_factors']
wr('request_options.csv', options, OPT_COLS)
ST_COLS = ['shipment_id', 'priority', 'customer_id', 'cargo_class', 'hazmat', 'truck_id', 'at_hub_0800', 'to_hub',
           'current_route_id', 'current_min', 'promised', 'expected', 'delay_min', 'at_risk', 'cause',
           'current_risk_score', 'current_risk_level', 'alt_route_id', 'alt_min', 'alt_arrival', 'saving_min',
           'alt_risk_score', 'alt_risk_level']
wr('shipment_status.csv', status, ST_COLS)
for name, cols in [('hubs.csv', None), ('customers.csv', None), ('cargo_rules.csv', None), ('trucks.csv', None),
                   ('documents.csv', None), ('incidents.csv', None)]:
    rows = rd(name)
    if name == 'incidents.csv':
        rows = [dict(r, start_time=DATE + r['start_time'][10:], expected_end_time=DATE + r['expected_end_time'][10:]) for r in rows]
    wr(name, rows, list(rows[0].keys()))

# ---------------- checks ----------------
checks.append(('every planned request has exactly one chosen option', all(p['option_id'] for p in plan.values())))
checks.append(('no truck used twice', len({p['truck_id'] for p in plan.values()}) == len(plan)))
checks.append(('every request is planned or blocked', set(plan) | set(blocked) == {r['request_id'] for r in reqs}))
checks.append(('option arithmetic: arrive = depart + to_pickup + 8 + main',
               all(mins(o['arrive']) == mins(o['depart']) + o['to_pickup_min'] + LOAD + o['main_min'] for o in options)))
checks.append(('margin = deadline - arrive', all(o['margin_min'] == mins(o['deadline']) - mins(o['arrive']) for o in options)))
checks.append(('old base rules reproduced for REQ-101 (TRK-01 09:30 11:04)',
               plan['REQ-101']['truck_id'] == 'TRK-01' and plan['REQ-101']['depart'] == '09:30' and plan['REQ-101']['arrive'] == '11:04'))
checks.append(('old base rules reproduced for REQ-102 (TRK-03 09:30 12:04)',
               plan['REQ-102']['depart'] == '09:30' and plan['REQ-102']['arrive'] == '12:04'))
bad = [c for c in checks if not c[1]]
for c in checks:
    print(('OK   ' if c[1] else 'FAIL ') + c[0])

# ---------------- expected result ----------------
cn = lambda c: customers[c]['name_en']
E = []
E.append('# Expected result: SAER Dispatch Report v2 (%s %s, 08:00)\n' % (DAYNAME, DAY.strftime('%d %B %Y')))
E.append('Computed by gen_saer_v2.py from the same files and rules the agents use. Do not upload this file to the Project.\n')
E.append('## Delivery plan (critical first, then express, then normal)\n')
E.append('| Request | Priority | Customer | Option | Truck | Depart | Route | ETA | Deadline | Margin | Risk | Escalate |')
E.append('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for r in order:
    rid = r['request_id']
    if rid in plan:
        p = plan[rid]
        E.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %d min | %d %s | %s |' % (
            rid, PRIORITY[rid], cn(REQ_PARSED[rid][0]), p['option_id'], p['truck_id'], p['depart'], p['main_route_id'],
            p['arrive'], p['deadline'], p['margin_min'], p['risk_score'], p['risk_level'], ', '.join(p['escalate']) or 'no'))
for r in order:
    rid = r['request_id']
    if rid in blocked:
        E.append('| %s | %s | %s | not planned | - | - | - | - | %s | - | - | %s |' % (
            rid, PRIORITY[rid], cn(REQ_PARSED[rid][0]), REQ_PARSED[rid][5], '; '.join(blocked[rid])))
E.append('\nWhy each option was chosen:')
for r in order:
    rid = r['request_id']
    if rid in plan:
        E.append('- %s: truck %s. Option %s: %s.' % (rid, plan[rid]['truck_reason'], plan[rid]['option_id'], plan[rid]['why']))
E.append('\n## Shipments in progress\n')
E.append('| Shipment | Priority | Customer | Promised | Expected | Delay | Cause | Decision | New ETA | Escalate |')
E.append('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for s in sorted(status, key=lambda s: (PRI_RANK[s['priority']], s['shipment_id'])):
    if s['at_risk'] == 'yes':
        d = decisions[s['shipment_id']]
        E.append('| %s | %s | %s | %s | %s | +%d min | %s | %s | %s | %s |' % (
            s['shipment_id'], s['priority'], cn(s['customer_id']), s['promised'], s['expected'], s['delay_min'], s['cause'],
            d['action'] + (' (saves %d min)' % d['saving'] if d['saving'] else ''), d['new_eta'], ', '.join(d['escalate']) or 'no'))
    else:
        E.append('| %s | %s | %s | %s | %s | %+d min | - | on time, no action | %s | no |' % (
            s['shipment_id'], s['priority'], cn(s['customer_id']), s['promised'], s['expected'], s['delay_min'], s['expected']))
E.append('\n## Counts\n')
esc_n = sum(1 for p in plan.values() if p['escalate']) + sum(1 for d in decisions.values() if d['escalate'])
E.append('- Requests: %d. Planned: %d. Not planned: %d.' % (len(reqs), len(plan), len(blocked)))
E.append('- Shipments in progress: %d. At risk: %d. Rerouted: %d.' % (len(status), len(decisions),
                                                                     sum(1 for d in decisions.values() if d['saving'])))
E.append('- Items escalated to the dispatcher: %d (plus %d not-planned requests listed for decision).' % (esc_n, len(blocked)))
E.append('- Customer notices: %d booking confirmations, %d delay notices, %d not-planned notices, each in English and Arabic.' % (
    len(plan), len(decisions), len(blocked)))
with open(os.path.join(OUT, '..', 'expected_results_v2.md'), 'w', encoding='utf-8-sig') as f:
    f.write('\n'.join(E) + '\n')
print('\n'.join(E))
if bad:
    sys.exit(1)

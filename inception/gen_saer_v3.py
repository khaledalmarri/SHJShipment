#!/usr/bin/env python3
"""SAER v3 Project data generator: one shift as a timeline of events (synthetic data only).

Events (event_log.csv):
  E01 08:00 start of shift: 7 requests, 6 shipments on the road, accident INC-01 on SEG-07 (already in route_times).
  E02 09:15 new accident INC-02 on SEG-15 (Al Dhaid - Khorfakkan), +40 min for any truck on that segment until 11:30.
  E03 09:40 new critical request REQ-108.
  E04 10:00 hazmat permit DOC-07 received for REQ-104.
For every event the script precomputes the options and shipment status the agents need, so the agents only apply
the rules and copy numbers. It also writes expected_results_v3.md and stops with an error if a check fails.

Usage: python3 gen_saer_v3.py SRC_DIR OUT_DIR
"""
import csv, os, sys

SRC, OUT = sys.argv[1], sys.argv[2]
DATE = '2026-12-10'
LOAD = 8
GRID = [8 * 60 + 30 * i for i in range(7)]  # 08:00 .. 11:00
INC2 = dict(incident_id='INC-02', segment='SEG-15', start=9 * 60 + 15, end=11 * 60 + 30, delay=40)

PRIORITY = {'REQ-101': 'normal', 'REQ-102': 'normal', 'REQ-103': 'express', 'REQ-104': 'normal',
            'REQ-105': 'express', 'REQ-106': 'critical', 'REQ-107': 'normal', 'REQ-108': 'critical'}
SHIP_PRIORITY = {'SHP-2041': 'express', 'SHP-2042': 'normal', 'SHP-2043': 'critical', 'SHP-2044': 'normal',
                 'SHP-2045': 'normal', 'SHP-2046': 'normal'}
PRI_RANK = {'critical': 0, 'express': 1, 'normal': 2}
REQ_PARSED = {
    'REQ-101': ('CUS-01', 'steel', 14, 'HUB-IND', 'HUB-DHD', '12:20'),
    'REQ-102': ('CUS-04', 'general', 6, 'HUB-SAIF', 'HUB-KFK', '13:40'),
    'REQ-103': ('CUS-07', 'chem', 18, 'HUB-HM', 'HUB-SAJ', '11:20'),
    'REQ-104': ('CUS-09', 'chem', 9, 'HUB-IND', 'HUB-MLH', '11:50'),
    'REQ-105': ('CUS-02', 'chilled', 9, 'HUB-HM', 'HUB-KLB', '13:10'),
    'REQ-106': ('CUS-08', 'general', 5, 'HUB-SAJ', 'HUB-MLH', '09:40'),
    'REQ-107': ('CUS-05', 'container', 22, 'HUB-KFK', 'HUB-HM', '13:20'),
    'REQ-108': ('CUS-06', 'general', 5, 'HUB-SAJ', 'HUB-HM', '11:30'),
}
NEW_REQ = dict(request_id='REQ-108', received_at=DATE + ' 09:40', channel='WhatsApp', customer_id='CUS-06',
               message_text='عاجل: نحتاج نقل 5 طن بضائع عامة من الصجعة الصناعية إلى ميناء الحمرية، التسليم قبل 11:30 اليوم. مزارع مليحة للألبان.')


def rd(name):
    with open(os.path.join(SRC, name), encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def wr(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in cols})


hm = lambda m: '%02d:%02d' % (m // 60, m % 60)
mins = lambda s: int(s.strip()[-5:-3]) * 60 + int(s.strip()[-2:])

hubs = {h['hub_id']: h for h in rd('hubs.csv')}
segs = {s['segment_id']: s for s in rd('road_segments.csv')}
inc1 = rd('incidents.csv')
routes = rd('routes.csv')
rtimes = {}
for r in rd('route_times.csv'):
    rtimes.setdefault(r['route_id'], []).append((mins(r['depart_from']), mins(r['depart_before']), int(r['travel_minutes'])))
customers = {c['customer_id']: c for c in rd('customers.csv')}
cargo = {c['cargo_class']: c for c in rd('cargo_rules.csv')}
trucks = rd('trucks.csv')
docs = rd('documents.csv')
reqs = rd('shipment_requests.csv') + [NEW_REQ]
active = rd('active_shipments.csv')
cn = lambda c: customers[c]['name_en']


def travel(rid, t):
    for a, b, m in rtimes[rid]:
        if a <= t < b:
            return m
    raise ValueError('no window for %s at %s' % (rid, hm(t)))


def rbetween(a, b):
    return [r for r in routes if r['from_hub'] == a and r['to_hub'] == b]


def rsegs(rid):
    return next(r for r in routes if r['route_id'] == rid)['segment_ids'].split()


def best(a, b, t):
    rs = rbetween(a, b)
    if not rs:
        return None, None
    r = min(rs, key=lambda r: (travel(r['route_id'], t), r['route_id']))
    return r['route_id'], travel(r['route_id'], t)


def seg_times(rid, t0, m):
    """(segment, enter, exit) with the route minutes shared by free-flow minutes."""
    ss = rsegs(rid)
    ff = [int(segs[s]['free_flow_minutes']) for s in ss]
    tot, acc, out = sum(ff), 0, []
    for s, f in zip(ss, ff):
        a = t0 + m * acc / tot
        acc += f
        out.append((s, a, t0 + m * acc / tot))
    return out


def inc2_hit(rid, t0, m, known):
    """True when INC-02 is known and the truck is on SEG-15 at any time during the incident."""
    if not known:
        return False
    return any(s == INC2['segment'] and a < INC2['end'] and b > INC2['start'] for s, a, b in seg_times(rid, t0, m))


def risk(legs, haz, known):
    score, fx = 0, []
    for rid, t0, m in legs:
        if rid is None:
            continue
        ss = rsegs(rid)
        for i in inc1:
            hit = [s for s in i['segment_ids'].split() if s in ss]
            if hit and t0 < mins(i['expected_end_time']):
                score += 30
                fx.append('%s accident on %s' % (i['incident_id'], ','.join(hit)))
        if inc2_hit(rid, t0, m, known):
            score += 30
            fx.append('INC-02 accident on SEG-15')
        rs = [s for s in ss if segs[s]['truck_restricted'] == 'yes']
        if rs:
            score += (15 if haz else 5) * len(rs)
            fx.append('%d urban truck-restricted segment(s)%s' % (len(rs), ' with hazmat' if haz else ''))
        ratio = m / sum(int(segs[s]['free_flow_minutes']) for s in ss)
        if ratio > 1.1:
            score += min(25, round((ratio - 1) * 50))
            fx.append('congestion %d%% above free flow' % round((ratio - 1) * 100))
    score = min(100, score)
    return score, ('high' if score >= 60 else 'medium' if score >= 30 else 'low'), '; '.join(fx) or 'none'


def make_options(rid, truck, departs, known, event, kind):
    cus, cl, w, a, b, dl = REQ_PARSED[rid]
    haz = cargo[cl]['hazmat'] == 'yes'
    out = []
    for dep in departs:
        prid, pm = (None, 0) if truck['current_hub'] == a else best(truck['current_hub'], a, dep)
        start = dep + pm + LOAD
        for mr in rbetween(a, b):
            mm = travel(mr['route_id'], start)
            hit = inc2_hit(mr['route_id'], start, mm, known)
            arr = start + mm + (INC2['delay'] if hit else 0)
            sc, lv, fx = risk([(prid, dep, pm), (mr['route_id'], start, mm)], haz, known)
            out.append(dict(event_id=event, option_type=kind, request_id=rid, priority=PRIORITY[rid],
                            truck_id=truck['truck_id'], truck_at=truck['current_hub'], depart=hm(dep),
                            to_pickup_min=pm, loading_min=LOAD, main_start=hm(start), main_route_id=mr['route_id'],
                            via=mr['via_hubs'], main_min=mm, incident_delay_min=INC2['delay'] if hit else 0,
                            arrive=hm(arr), total_min=arr - dep, deadline=dl, margin_min=mins(dl) - arr,
                            meets_deadline='yes' if arr <= mins(dl) else 'no', risk_score=sc, risk_level=lv,
                            risk_factors=fx, _arr=arr, _start=start, _dep=dep))
    for i, o in enumerate(out, 1):
        o['option_id'] = '%s-%s-%02d' % (event, rid.replace('REQ-', 'R'), i)
    return out


def choose(rid, opts):
    haz = cargo[REQ_PARSED[rid][1]]['hazmat'] == 'yes'
    ok = [o for o in opts if o['meets_deadline'] == 'yes']
    pool, missed = (ok, False) if ok else (opts, True)
    if PRIORITY[rid] == 'critical' or haz:
        first = min(o['_arr'] for o in pool)
        pick = min([o for o in pool if o['_arr'] <= first + 15], key=lambda o: (o['risk_score'], o['_arr'], o['option_id']))
        rule = 'rule 8'
    else:
        short = min(o['total_min'] for o in pool)
        pick = min([o for o in pool if o['total_min'] <= short + 4], key=lambda o: (o['_dep'], o['total_min'], o['option_id']))
        rule = 'rule 9'
        if pick['risk_level'] == 'high':
            alt = [o for o in pool if o['risk_score'] < pick['risk_score'] and o['_arr'] <= pick['_arr'] + 5]
            if alt:
                pick, rule = min(alt, key=lambda o: (o['risk_score'], o['_arr'], o['option_id'])), 'rule 10'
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
    return dict(pick, rule=rule, escalate=esc)


def compliance(rid, at_min):
    cus, cl, w, a, b, dl = REQ_PARSED[rid]
    rule = cargo[cl]
    d = [x for x in DOCS if x['request_id'] == rid and mins(x['received_at']) <= at_min]
    why = []
    if w > float(rule['max_weight_t']):
        why.append('weight above limit')
    if rule['hazmat'] == 'yes' and not any(x['document_type'] == 'hazmat_permit' and x['status'] == 'valid' for x in d):
        st = [x for x in d if x['document_type'] == 'hazmat_permit']
        why.append('hazmat permit %s' % ((st[-1]['document_id'] + ' ' + st[-1]['status']) if st else 'missing'))
    if (hubs[a]['gate_booking_required'] == 'yes' or hubs[b]['gate_booking_required'] == 'yes') and \
            not any(x['document_type'] == 'gate_booking' and x['status'] == 'confirmed' for x in d):
        why.append('gate booking not confirmed')
    return why


def pick_truck(rid, used, at_min):
    cus, cl, w, a, b, dl = REQ_PARSED[rid]
    c = []
    for t in trucks:
        if t['status'] != 'available' or t['truck_type'] != cargo[cl]['required_truck_type'] or float(t['capacity_t']) < w \
                or t['truck_id'] in used:
            continue
        m = 0 if t['current_hub'] == a else best(t['current_hub'], a, at_min)[1]
        if m is not None:
            c.append((m, t['truck_id'], t))
    c.sort(key=lambda x: (x[0], x[1]))
    return (c[0][2], c[0][0], len(c)) if c else (None, None, 0)


# documents with arrival times: all original documents were on file at 08:00; DOC-07 arrives at 10:00
DOCS = [dict(d, received_at=DATE + ' 07:59') for d in docs] + [
    dict(document_id='DOC-07', request_id='REQ-104', document_type='hazmat_permit', status='valid', received_at=DATE + ' 10:00')]

EVENTS = [
    dict(event_id='E01', time='08:00', event_type='start of shift', redo='all requests and all shipments',
         description='Start of shift. 7 new requests, 6 shipments on the road. Accident INC-01 on SEG-07 (Industrial Areas - SAIF Zone).'),
    dict(event_id='E02', time='09:15', event_type='new incident', redo='planned trips and shipments that use SEG-15',
         description='Accident INC-02 on SEG-15 (Al Dhaid - Khorfakkan), expected to clear at 11:30. Trucks on that segment lose 40 minutes.'),
    dict(event_id='E03', time='09:40', event_type='new request', redo='REQ-108',
         description='New critical request REQ-108 from Mleiha Dairy Farms by WhatsApp: 5 t general goods, Al Sajaa Industrial to Hamriyah Port, by 11:30.'),
    dict(event_id='E04', time='10:00', event_type='document received', redo='REQ-104',
         description='Hazmat permit DOC-07 for REQ-104 (Corniche Pharma) received with status valid.'),
]

options, status_rows, timeline, checks = [], [], [], []
state = {}      # item -> current decision dict
history = {}    # item -> list of (event, text)
used = set()

# ---------- E01 ----------
order = sorted([r for r in reqs if r['request_id'] != 'REQ-108'], key=lambda r: (PRI_RANK[PRIORITY[r['request_id']]], r['request_id']))
for r in order:
    rid = r['request_id']
    why = compliance(rid, 8 * 60)
    truck, tmin, nq = pick_truck(rid, used, 8 * 60)
    opts = make_options(rid, truck, GRID, False, 'E01', 'initial') if truck else []
    options += opts
    if not truck:
        why = why + ['no available %s truck' % cargo[REQ_PARSED[rid][1]]['required_truck_type']]
    if why:
        state[rid] = dict(kind='request', decision='not planned', reason='; '.join(why), escalate=['not planned'])
        history.setdefault(rid, []).append(('E01', 'not planned: ' + '; '.join(why)))
        continue
    p = choose(rid, opts)
    used.add(truck['truck_id'])
    state[rid] = dict(p, kind='request', decision='planned')
    history.setdefault(rid, []).append(('E01', 'planned %s %s %s, ETA %s' % (p['option_id'], p['truck_id'], p['depart'], p['arrive'])))


def ship_row(s, event, t_now, known):
    rid = s['remaining_route_id']
    cur = travel(rid, 8 * 60)
    hit = inc2_hit(rid, 8 * 60, cur, known)
    exp = 8 * 60 + cur + (INC2['delay'] if hit else 0)
    prom = mins(s['promised_arrival'])
    haz = cargo[s['cargo_class']]['hazmat'] == 'yes'
    ss = rsegs(rid)
    cause = []
    for i in inc1:
        h = [x for x in i['segment_ids'].split() if x in ss]
        if h:
            cause.append('%s accident on %s' % (i['incident_id'], ','.join(h)))
    if hit:
        cause.append('INC-02 accident on SEG-15')
    row = dict(event_id=event, shipment_id=s['shipment_id'], priority=SHIP_PRIORITY[s['shipment_id']], customer_id=s['customer_id'],
               cargo_class=s['cargo_class'], hazmat='yes' if haz else 'no', truck_id=s['truck_id'], current_route_id=rid,
               promised=hm(prom), expected=hm(exp), delay_min=exp - prom, at_risk='yes' if exp - prom > 10 else 'no',
               cause=('; '.join(cause) or 'congestion') if exp - prom > 10 else '')
    sc, lv, fx = risk([(rid, 8 * 60, cur)], haz, known)
    row.update(current_risk_score=sc, current_risk_level=lv)
    rr = next(r for r in routes if r['route_id'] == rid)
    alts = [r for r in rbetween(rr['from_hub'], rr['to_hub']) if r['route_id'] != rid]
    if event == 'E01' and alts:
        a = alts[0]
        am = travel(a['route_id'], 8 * 60)
        a_sc, a_lv, _ = risk([(a['route_id'], 8 * 60, am)], haz, known)
        row.update(alt_route_id=a['route_id'], alt_arrival=hm(8 * 60 + am), saving_min=cur - am,
                   alt_risk_score=a_sc, alt_risk_level=a_lv, reroute_possible='yes')
    elif event != 'E01':
        row.update(alt_route_id='', alt_arrival='', saving_min='', reroute_possible='no: the truck is already on SEG-15')
    else:
        row.update(reroute_possible='no: no other route')
    return row


def ship_decide(row):
    sav = row.get('saving_min')
    rer = row['at_risk'] == 'yes' and sav not in ('', None) and sav >= 4
    if row['at_risk'] != 'yes':
        dec, eta = 'on time, no action', row['expected']
    elif rer:
        dec, eta = 'reroute to ' + row['alt_route_id'], row['alt_arrival']
    else:
        dec, eta = 'keep route, notify customer', row['expected']
    esc = []
    if row['at_risk'] == 'yes':
        if row['priority'] == 'critical':
            esc.append('critical order')
        if row['hazmat'] == 'yes':
            esc.append('hazmat cargo')
        if row['delay_min'] > 45:
            esc.append('delay over 45 min')
    rs, rl = (row['alt_risk_score'], row['alt_risk_level']) if rer else (row['current_risk_score'], row['current_risk_level'])
    return dict(row, kind='shipment', decision=dec, eta=eta, escalate=esc, saving=sav if rer else 0, risk_now=rs, risk_now_level=rl)


for s in active:
    row = ship_row(s, 'E01', 8 * 60, False)
    status_rows.append(row)
    d = ship_decide(row)
    state[s['shipment_id']] = d
    history.setdefault(s['shipment_id'], []).append(('E01', '%s, ETA %s' % (d['decision'], d['eta'])))

# ---------- E02 09:15: INC-02 ----------
T = 9 * 60 + 15
e02 = []
for rid, st in list(state.items()):
    if st['kind'] == 'request' and st['decision'] == 'planned':
        if inc2_hit(st['main_route_id'], st['_start'], st['main_min'], True):
            if st['_dep'] >= T:  # not departed yet: replan with the same truck
                truck = next(t for t in trucks if t['truck_id'] == st['truck_id'])
                opts = make_options(rid, truck, [T] + [g for g in GRID if g > T], True, 'E02', 'replan after INC-02')
                options += opts
                p = choose(rid, opts)
                old = st['arrive']
                state[rid] = dict(p, kind='request', decision='planned', changed_from=old)
                e02.append(rid)
                history[rid].append(('E02', 'replanned %s %s %s, ETA %s (was %s)' % (p['option_id'], p['truck_id'], p['depart'], p['arrive'], old)))
            else:
                checks.append(('E02: in-progress planned trip on SEG-15 not modelled: ' + rid, False))
for s in active:
    st = state[s['shipment_id']]
    rid = s['remaining_route_id']
    if inc2_hit(rid, 8 * 60, travel(rid, 8 * 60), True) and mins(st['eta']) > T:
        row = ship_row(s, 'E02', T, True)
        status_rows.append(row)
        d = ship_decide(row)
        old = st['eta']
        state[s['shipment_id']] = dict(d, changed_from=old)
        e02.append(s['shipment_id'])
        history[s['shipment_id']].append(('E02', '%s, ETA %s (was %s)' % (d['decision'], d['eta'], old)))

# ---------- E03 09:40: REQ-108 ----------
T = 9 * 60 + 40
truck, tmin, nq = pick_truck('REQ-108', used, T)
opts = make_options('REQ-108', truck, [T] + [g for g in GRID if g > T], True, 'E03', 'new request')
options += opts
why = compliance('REQ-108', T)
if why:
    state['REQ-108'] = dict(kind='request', decision='not planned', reason='; '.join(why), escalate=['critical order', 'not planned'])
    history['REQ-108'] = [('E03', 'not planned: ' + '; '.join(why))]
else:
    p = choose('REQ-108', opts)
    used.add(truck['truck_id'])
    state['REQ-108'] = dict(p, kind='request', decision='planned')
    history['REQ-108'] = [('E03', 'planned %s %s %s, ETA %s' % (p['option_id'], p['truck_id'], p['depart'], p['arrive']))]

# ---------- E04 10:00: DOC-07 for REQ-104 ----------
T = 10 * 60
why = compliance('REQ-104', T)
truck, tmin, nq = pick_truck('REQ-104', used, T)
opts = make_options('REQ-104', truck, [g for g in GRID if g >= T], True, 'E04', 'permit received')
options += opts
if not why and truck:
    p = choose('REQ-104', opts)
    used.add(truck['truck_id'])
    state['REQ-104'] = dict(p, kind='request', decision='planned', changed_from='not planned')
    history['REQ-104'].append(('E04', 'planned %s %s %s, ETA %s (was not planned)' % (p['option_id'], p['truck_id'], p['depart'], p['arrive'])))
checks.append(('E04 compliance passes after DOC-07', not why))

# ---------- write files ----------
os.makedirs(OUT, exist_ok=True)
wr('event_log.csv', EVENTS, ['event_id', 'time', 'event_type', 'description', 'redo'])
wr('shipment_requests.csv', [dict(r, priority=PRIORITY[r['request_id']], event_id='E03' if r['request_id'] == 'REQ-108' else 'E01') for r in reqs],
   ['request_id', 'event_id', 'priority', 'received_at', 'channel', 'customer_id', 'message_text'])
wr('documents.csv', [dict(d, event_id='E04' if d['document_id'] == 'DOC-07' else 'E01') for d in DOCS],
   ['document_id', 'event_id', 'request_id', 'document_type', 'status', 'received_at'])
wr('incidents.csv', [
    dict(incident_id='INC-01', event_id='E01', incident_type='accident', segment_ids='SEG-07', start_time=DATE + ' 07:40',
         expected_end_time=DATE + ' 09:30', added_delay='already included in all times', description=inc1[0]['description']),
    dict(incident_id='INC-02', event_id='E02', incident_type='accident', segment_ids='SEG-15', start_time=DATE + ' 09:15',
         expected_end_time=DATE + ' 11:30', added_delay='40 min, already included in all times from event E02',
         description='Accident between Al Dhaid and Khorfakkan Port. Both lanes slowed.')],
   ['incident_id', 'event_id', 'incident_type', 'segment_ids', 'start_time', 'expected_end_time', 'added_delay', 'description'])
wr('request_options.csv', options, ['event_id', 'option_type', 'option_id', 'request_id', 'priority', 'truck_id', 'truck_at', 'depart',
                                    'to_pickup_min', 'loading_min', 'main_start', 'main_route_id', 'via', 'main_min',
                                    'incident_delay_min', 'arrive', 'total_min', 'deadline', 'margin_min', 'meets_deadline',
                                    'risk_score', 'risk_level', 'risk_factors'])
wr('shipment_status.csv', status_rows, ['event_id', 'shipment_id', 'priority', 'customer_id', 'cargo_class', 'hazmat', 'truck_id',
                                        'current_route_id', 'promised', 'expected', 'delay_min', 'at_risk', 'cause',
                                        'current_risk_score', 'current_risk_level', 'reroute_possible', 'alt_route_id',
                                        'alt_arrival', 'saving_min', 'alt_risk_score', 'alt_risk_level'])
for name in ['hubs.csv', 'customers.csv', 'cargo_rules.csv', 'trucks.csv']:
    rows = rd(name)
    wr(name, rows, list(rows[0].keys()))

# ---------- checks ----------
checks.append(('arrive = depart + to_pickup + 8 + main + incident delay',
               all(mins(o['arrive']) == mins(o['depart']) + o['to_pickup_min'] + LOAD + o['main_min'] + o['incident_delay_min'] for o in options)))
checks.append(('margin = deadline - arrive', all(o['margin_min'] == mins(o['deadline']) - mins(o['arrive']) for o in options)))
checks.append(('no truck used twice', len(used) == sum(1 for s in state.values() if s['kind'] == 'request' and s['decision'] == 'planned')))
checks.append(('E01 matches v2 for REQ-102 (09:30, 12:04)', history['REQ-102'][0][1].endswith('ETA 12:04')))
checks.append(('E02 changes something', len(e02) >= 2))
checks.append(('every option id unique', len({o['option_id'] for o in options}) == len(options)))
for c in checks:
    print(('OK   ' if c[1] else 'FAIL ') + c[0])

# ---------- expected result ----------
E = ['# Expected result: SAER Dispatch Report v3, Thursday 10 December 2026, 08:00 to 10:00\n',
     'Computed by gen_saer_v3.py from the same files and rules the agents use. Do not upload this file to the Project.\n',
     '## Timeline\n', '| Event | Time | What happened | Items decided again | New decision |', '| --- | --- | --- | --- | --- |']
for ev in EVENTS:
    items = [(k, h) for k, hs in history.items() for (e, h) in hs if e == ev['event_id']]
    items.sort(key=lambda x: (PRI_RANK[PRIORITY.get(x[0], SHIP_PRIORITY.get(x[0], 'normal'))], x[0]))
    if ev['event_id'] == 'E01':
        E.append('| E01 | 08:00 | %s | all %d requests and 6 shipments | %s |' % (ev['description'], len(order), '<br>'.join('%s: %s' % (k, h) for k, h in items)))
    else:
        E.append('| %s | %s | %s | %s | %s |' % (ev['event_id'], ev['time'], ev['description'], ', '.join(k for k, _ in items),
                                                '<br>'.join('%s: %s' % (k, h) for k, h in items)))
E += ['\n## Final state after E04 (critical first)\n',
      '| ID | Priority | Customer | Decision | Truck | Depart | Route | ETA | Deadline or promised | Margin or delay | Risk | Escalate | Changed by |',
      '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
keys = sorted(state, key=lambda k: (PRI_RANK[PRIORITY.get(k, SHIP_PRIORITY.get(k, 'normal'))], k))
for k in keys:
    s = state[k]
    chg = ', '.join(e for e, _ in history[k][1:]) or '-'
    if s['kind'] == 'request' and s['decision'] == 'planned':
        E.append('| %s | %s | %s | planned (%s) | %s | %s | %s | %s | %s | %d min | %d %s | %s | %s |' % (
            k, PRIORITY[k], cn(REQ_PARSED[k][0]), s['option_id'], s['truck_id'], s['depart'], s['main_route_id'], s['arrive'],
            s['deadline'], s['margin_min'], s['risk_score'], s['risk_level'], ', '.join(s['escalate']) or 'no', chg))
    elif s['kind'] == 'request':
        E.append('| %s | %s | %s | not planned: %s | - | - | - | - | %s | - | - | %s | %s |' % (
            k, PRIORITY[k], cn(REQ_PARSED[k][0]), s['reason'], REQ_PARSED[k][5], ', '.join(s['escalate']), chg))
    else:
        E.append('| %s | %s | %s | %s | %s | - | %s | %s | %s | %+d min | %s %s | %s | %s |' % (
            k, s['priority'], cn(s['customer_id']), s['decision'], s['truck_id'],
            s['alt_route_id'] if s['decision'].startswith('reroute') else s['current_route_id'], s['eta'], s['promised'],
            mins(s['eta']) - mins(s['promised']), s['risk_now'], s['risk_now_level'],
            ', '.join(s['escalate']) or 'no', chg))
E.append('\nCause for at-risk shipments: ' + '; '.join('%s %s' % (k, state[k]['cause']) for k in keys
                                                           if state[k]['kind'] == 'shipment' and state[k]['at_risk'] == 'yes'))
NOT = []
for k, hs in history.items():
    for e, h in hs:
        if 'on time' in h:
            continue
        typ = 'cannot be planned yet' if h.startswith('not planned') else ('booking update' if 'was ' in h and k.startswith('REQ') and 'was not planned' not in h
              else 'booking confirmation' if k.startswith('REQ') else ('delay update' if any('notify' in x or 'reroute' in x for ee, x in hs if ee < e) else 'delay notice'))
        NOT.append((e, k, typ))
NOT.sort()
E.append('\n## Customer notices (%d, each in English and Arabic)\n' % len(NOT))
E.append('| Event | ID | Type |')
E.append('| --- | --- | --- |')
for e, k, typ in NOT:
    E.append('| %s | %s | %s |' % (e, k, typ))
with open(os.path.join(OUT, '..', 'expected_results_v3.md'), 'w', encoding='utf-8-sig') as f:
    f.write('\n'.join(E) + '\n')
print('\n'.join(E))
if not all(c[1] for c in checks):
    sys.exit(1)

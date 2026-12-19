import ephem, datetime as dt, json, sys
o=ephem.Observer(); o.lat='37.34'; o.lon='127.92'; o.elevation=0; o.pressure=0; o.horizon='-0:34'
KST=dt.timezone(dt.timedelta(hours=9))
out={}
start=dt.datetime(2026,12,19,tzinfo=KST)
for i in range(int(sys.argv[1]) if len(sys.argv)>1 else 31):
  d0=start+dt.timedelta(days=i); o.date=ephem.Date(d0.astimezone(dt.timezone.utc).replace(tzinfo=None))
  row={}
  for nm,b in (('sun',ephem.Sun()),('moon',ephem.Moon())):
    for ev,f in (('rise',o.next_rising),('set',o.next_setting)):
      try:
        t=f(b).datetime().replace(tzinfo=dt.timezone.utc).astimezone(KST)
        row[nm+ev]=t.isoformat() if t<d0+dt.timedelta(days=1) else None
      except Exception: row[nm+ev]=None
  # transit
  out[d0.date().isoformat()]=row
print(json.dumps(out))

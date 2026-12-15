from datetime import date, datetime, time, timedelta
import re
import secrets

HOURS = [9,10,11,13,14,15,16]

def business_date(offset=1):
    day = date.today() + timedelta(days=offset)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day

def interpret(request):
    q = request.lower()
    day = None
    iso = re.search(r"\b\d{4}-\d{2}-\d{2}\b", q)
    if iso:
        day = date.fromisoformat(iso[0])
    elif "tomorrow" in q:
        day = date.today()+timedelta(days=1)
    else:
        for i,name in enumerate(["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]):
            if name in q:
                day = date.today()+timedelta(days=(i-date.today().weekday())%7 or 7)
                break
    period = "Afternoon" if "afternoon" in q else "Morning" if "morning" in q else "Any"
    return day, period

def available(db, day, period):
    if day <= date.today() or day.weekday()>=5:
        return []
    taken = {row[0] for row in db.execute("SELECT slot FROM bookings WHERE slot LIKE ?",(day.isoformat()+"%",))}
    return [slot for hour in HOURS if (period=="Any" or (hour<12)==(period=="Morning"))
            for slot in [datetime.combine(day,time(hour)).isoformat(timespec="minutes")] if slot not in taken]

def reserve(db, client, slot, code=None):
    when = datetime.fromisoformat(slot)
    if not client.strip() or slot not in available(db, when.date(), "Any"):
        raise ValueError("Enter a name and choose an available future slot.")
    with db:
        if code:
            cursor=db.execute("UPDATE bookings SET slot=? WHERE code=? AND client=?",(slot,code.strip().upper(),client.strip()))
            if not cursor.rowcount:
                raise ValueError("Check the confirmation code and original booking name.")
        else:
            code=secrets.token_hex(5).upper()
            db.execute("INSERT INTO bookings(code,client,slot) VALUES(?,?,?)",(code,client.strip(),slot))
    return code.strip().upper()


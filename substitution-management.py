import csv
import os
import random

TEA_CSV = "teachers.csv"
AVAIL_CSV = "availability.csv"
TT_CSV = "timetable.csv"
SUBS_CSV = "substitutions.csv"

HEADERS = {
    TEA_CSV: ["teacher_id", "name", "subjects"],
    AVAIL_CSV: ["teacher_id", "day", "period"],
    TT_CSV: ["class", "section", "day", "period", "subject", "actual_tid"],
    SUBS_CSV: ["id", "class", "section", "day", "period", "subject", "teacher_id"]
}

def read_csv(file):
    if not os.path.exists(file):
        return []
    with open(file, newline='', encoding='utf-8') as f:
        return [row for row in csv.DictReader(f)]

def write_csv(file, rows, headers=None):
    if headers is None:
        headers = HEADERS.get(file, [])
    temp = 'temp_' + file
    with open(temp, "w", newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            rec = {}
            for h in headers:
                rec[h] = row.get(h, "")
            writer.writerow(rec)
    os.replace(temp, file)

def ensure_files():
    for file, hdr in HEADERS.items():
        if not os.path.exists(file):
            write_csv(file, [], hdr)
            print("Created:", file)

def edit_data():
    files = {
        "1": TEA_CSV,
        "2": AVAIL_CSV,
        "3": TT_CSV,
        "4": SUBS_CSV
    }
    print("Which file?")
    print("1) teachers  2) availability  3) timetable  4) substitutions")
    c = input("Choose: ")
    if c not in files:
        print("Invalid choice")
        return
    file = files[c]
    rows = read_csv(file)
    show(rows, file)
    action = input("add / edit / del / delall: ").strip().lower()
    if action == "add":
        new = {}
        for h in HEADERS[file]:
            new[h] = input(h + ": ")
        rows.append(new)
        write_csv(file, rows, HEADERS[file])
    elif action == "edit":
        try:
            idx = int(input("Row index: "))
        except:
            print("Invalid index")
            return
        if idx < 0 or idx >= len(rows):
            print("Invalid index")
            return
        for h in HEADERS[file]:
            val = input(f"{h} (blank = keep): ")
            if val:
                rows[idx][h] = val
        write_csv(file, rows, HEADERS[file])
    elif action == "del":
        try:
            idx = int(input("Row index: "))
        except:
            print("Invalid index")
            return
        if idx < 0 or idx >= len(rows):
            print("Invalid index")
            return
        rows.pop(idx)
        write_csv(file, rows, HEADERS[file])
    elif action=="delall":
            file = files[c]
            confirm = input(f"Are you sure you want to clear ALL data in {file}? Type YES to confirm: ").strip()
            if confirm == "YES":
                write_csv(file, [], HEADERS[file])
                print(f"{file} cleared successfully.")
            else:
                print("Aborted. File not cleared.")
    else:
        print("Invalid action")

def available_slots(av_rows):
    aslot = {}
    for r in av_rows:
        tid = r.get("teacher_id", "").strip()
        day = r.get("day", "").strip().lower()
        try:
            per = int(r.get("period", "0"))
        except:
            continue
        if tid == "" or day == "" or per <= 0:
            continue
        if tid not in aslot:
            aslot[tid] = set()
        aslot[tid].add((day, per))
    return aslot

def subs_slot(t_rows):
    subs_map = {}
    for r in t_rows:
        tid = r.get("teacher_id", "").strip()
        subs = r.get("subjects", "") or ""
        parts = [s.strip() for s in subs.split(",") if s.strip() != ""]
        subs_map[tid] = parts
    return subs_map

def count_normal(tt, tid, day):
    n_count=0
    for r in tt:
        if r.get("actual_tid", "").strip() == tid and r.get("day", "").strip().lower() == day:
            n_count+=1
    return n_count

def count_subs_today(subs_rows, tid, day):
    s_count=0
    for r in subs_rows:
        if r.get("teacher_id", "").strip() == tid and r.get("day", "").strip().lower() == day:
            s_count+=1
    return s_count

def check_avail(subs_rows, tid, day, per):
    for r in subs_rows:
        try:
            p = int(r.get("period", "0"))
        except:
            continue
        if r.get("teacher_id", "").strip() == tid and r.get("day", "").strip().lower() == day and p == per:
            return True
    return False

def choose_teacher(cls, sec, day, per, subject=None):
    cls = cls.strip()
    sec = sec.strip().lower()
    day = day.strip().lower()
    teachers = read_csv(TEA_CSV)
    avail = read_csv(AVAIL_CSV)
    tt = read_csv(TT_CSV)
    subs_rows = read_csv(SUBS_CSV)

    aslot = available_slots(avail)
    subs_map = subs_slot(teachers)

    # Step 1: find available teachers
    avail_teachers = []
    for tid in aslot:
        if (day, per) in aslot[tid] and not check_avail(subs_rows, tid, day, per):
            avail_teachers.append(tid)
    if not avail_teachers:
        return None

    # Step 2: determine preferred subject
    if subject is not None and subject != "":
        prefer_subj = subject
    else:
        prefer_subj = None
        for row in tt:
            if (row.get("class", "").strip() == cls and
                row.get("section", "").strip().lower() == sec and
                row.get("day", "").strip().lower() == day):
                try:
                    row_per = int(row.get("period", "0"))
                except:
                    continue
                if row_per == per:
                    prefer_subj = row.get("subject", "") or None
                    break

    # Step 3: filter by subject preference
    subject_pref = []
    if prefer_subj:
        for tid in avail_teachers:
            if prefer_subj.lower() in [s.lower() for s in subs_map.get(tid, [])]:
                subject_pref.append(tid)

    # Step 4: choose candidate set
    if subject is not None and subject != "":
        use = subject_pref if subject_pref else []
        if not use:
            return None
    else:
        use = subject_pref if subject_pref else avail_teachers

    # Step 5: workload scoring
    scores = {}
    for tid in use:
        normal = count_normal(tt, tid, day)
        sd = count_subs_today(subs_rows, tid, day)
        scores[tid] = normal + sd

    min_score = min(scores[tid] for tid in use)
    best = [tid for tid in use if scores[tid] == min_score]
    return random.choice(best)

def assign_sub(cls, sec, day, per, subject=None):
    subs = read_csv(SUBS_CSV)

    for r in subs:
        if (r.get("class", "").strip() == cls and
            r.get("section", "").strip() == sec and
            r.get("day", "").strip().lower() == day):
            try:
                p = int(r.get("period", "0"))
            except:
                p = 0
            if p == per:
                return False, "This slot already has a substitution."

    sub_teacher = choose_teacher(cls, sec, day, per, subject)
    if sub_teacher is None:
        return False, "No teacher available"

    ids = []
    for r in subs:
        try:
            ids.append(int(r.get("id", "0")))
        except:
            pass
    sub_id = (max(ids) + 1) if ids else 1

    new = {"id": str(sub_id), "class": cls, "section": sec, "day": day, "period": str(per), "subject": subject or "", "teacher_id": sub_teacher}
    subs.append(new)
    write_csv(SUBS_CSV, subs, HEADERS[SUBS_CSV])
    return True, {"assignment": new, "meta": {"chosen": sub_teacher}}

def show(rows, title):
    print("----", title, "----")
    for i, r in enumerate(rows):
        print(i, r)
    if not rows:
        print("(none)")

def main():
    ensure_files()
    while True:
        print("\nSubstitution Manager")
        print("1) Modify data (add/edit/delete rows)")
        print("2) List teachers")
        print("3) List availability")
        print("4) List timetable")
        print("5) List active substitutions")
        print("6) Assign substitute")
        print("0) Exit")
        c = input("Choose: ").strip()
        if c == "1":
            edit_data()
        elif c == "2":
            show(read_csv(TEA_CSV), "Teachers")
        elif c == "3":
            show(read_csv(AVAIL_CSV), "Availability")
        elif c == "4":
            show(read_csv(TT_CSV), "Timetable")
        elif c == "5":
            show(read_csv(SUBS_CSV), "Active Substitutions")
        elif c == "6":
            cls = input("Class: ").strip()
            sec = input("Section: ").strip()
            day = input("Day (Mon/Tue/Wed/Thurs/Fri): ").strip().lower()
            try:
                per = int(input("Period: ").strip())
            except:
                print("Invalid period.")
                continue
            subject = input("Subject (optional,if not entered takes actual subject): ").strip() or None
            ok, result = assign_sub(cls, sec, day, per, subject)
            if not ok:
                print("Failed to assign:", result)
            else:
                print("Assigned substitution:", result["assignment"])
        elif c == "0":
            print("Bye.")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()

import json
import pandas as pd
from datetime import datetime

def detect_type(x: str):
    try:
        i = int(x)
        try:
            dt = datetime.fromtimestamp(i)
            return "timestamp"
        except (OverflowError, OSError, ValueError):
            return "int"
    except ValueError:
        return "str"
        
def get_date_and_time(timestamp):
    timestamp = int(timestamp)
    dt = datetime.fromtimestamp(timestamp)
    date =  dt.strftime("%Y-%m-%d")
    time = dt.strftime("%H:%M:%S")
    return date, time

def data_cleanup():
    with open("attendance_logs_1.log", "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")

    rows = []
    error_text = ""
    total_skipped = 0

    for i, line in enumerate(lines): 
        new_row = {} 
        d = line.split(" ")
        d = [x for x in d if x!= "Device"] #Removing Redundant "Device" word

        if len(d)<4:
            error_text += f"\nEnough Data is not found! at line: {i}"

        if detect_type(d[0]) not in  ["int", "timestamp"]:
            error_text += "\n Entry ID problem!\n"
            total_skipped +=1   
            continue    
        else:
            new_row["employee_id"] = int(d[0]) 
        name = ""
        cur_indx = 1
        for name_part in d[1:]:
            if detect_type(name_part) != "str":
                break
            else:
                name+= name_part
                cur_indx +=1

        if name == "":
            error_text += f"\nName not give at line : {i+1}"
            total_skipped +=1
            continue
        else:
            new_row["name"] = name
        
        if detect_type(d[cur_indx]) == "timestamp":
            date, time = get_date_and_time(d[cur_indx])
            new_row['date'] = date
            new_row['time'] = time
            cur_indx +=1
        else:
            error_text += f"Timestamp not given at line : {i+1}"
            
            total_skipped +=1
            continue
        
        if detect_type(d[cur_indx]) != "str":
            error_text += f"Device Name problem at line : {i+1}"
            total_skipped +=1
        
            continue
        else:
            new_row['device'] = d[cur_indx] 

        
        rows.append(new_row)

    return rows

def data_processing(rows):

    df = pd.DataFrame(rows)
    before_duplication = len(df)
    df = df.drop_duplicates(subset=["employee_id", "date", "time", "device"], keep="first")
    after_duplication = len(df) 

    df["datetime"] = pd.to_datetime(df["date"] + " " + df["time"])

    print("\nTotal Duplication: ", before_duplication - after_duplication)
    return df


def post_processing(df):
    summary = (
        df.groupby(["employee_id", "date"])
        .agg(
            first_punch=("datetime", "min"),
            last_punch=("datetime", "max"),
            total_punches=("datetime", "count")
        )
        .reset_index()
    )


    summary["working_hours"] = (summary["last_punch"] - summary["first_punch"]).dt.total_seconds() / 3600


    late_limit = datetime.strptime("09:30:00", "%H:%M:%S").time()
    early_limit = datetime.strptime("17:00:00", "%H:%M:%S").time()

    summary["late_entry"] = (summary["first_punch"].dt.time > late_limit).astype(int)
    summary["early_exit"] = (summary["last_punch"].dt.time < early_limit).astype(int)


    summary["first_punch"] = summary["first_punch"].dt.strftime("%H:%M")
    summary["last_punch"] = summary["last_punch"].dt.strftime("%H:%M")
    summary["working_hours"] = summary["working_hours"].apply(
        lambda x: f"{int(x):02d}:{int((x%1)*60):02d}"
    )
    summary = summary.sort_values(by=["employee_id", "date"], ascending=[True, True])

    result = {}
    for date, group in summary.groupby("date"):
        result[date] = [
            {
                "emp_code": str(row.employee_id),
                "first_punch": row.first_punch,
                "last_punch": row.last_punch,
                "total_punches": int(row.total_punches),
                "working_hours": row.working_hours,
                "late_entry": int(row.late_entry),
                "early_exit": int(row.early_exit),
            }
            for _, row in group.iterrows()
        ]

    with open("attendance_summary.json", "w") as f:
        json.dump(result, f, indent=4)


    output_file = "attendance_summary.xlsx"
    summary.to_excel(output_file, index=False)


def process_attendance():
    
    rows = data_cleanup()
    df = data_processing(rows)
    post_processing(df)





if __name__ == "__main__":
    process_attendance()
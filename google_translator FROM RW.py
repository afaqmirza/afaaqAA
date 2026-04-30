import pandas as pd
from deep_translator import GoogleTranslator
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
import json

# =========================
# TRANSLATOR CORE (RESUME + AUTOSAVE)
# =========================
def translate_files(files, log, progress, root, manual_start_row):

    translator = GoogleTranslator(source='auto', target='ur')

    total = len(files)
    progress['maximum'] = total
    progress['value'] = 0

    log.delete(1.0, tk.END)

    for file_index, file_path in enumerate(files):

        try:
            base, _ = os.path.splitext(file_path)
            output_file = base + "_translated.xlsx"
            progress_file = base + "_progress.json"

            log.insert(tk.END, f"\n📂 STARTING FILE: {os.path.basename(file_path)}\n")
            log.see(tk.END)

            df = pd.read_excel(file_path)

            if len(df.columns) < 2:
                log.insert(tk.END, f"❌ Skipped (needs 2 columns)\n")
                continue

            col1, col2 = df.columns[0], df.columns[1]
            rows = len(df)

            # =========================
            # DETERMINE START ROW
            # =========================
            start_row = 0
            eng_h, ur_h, eng_d, ur_d = [], [], [], []

            # If user manually entered a start row, use it (overrides resume)
            if manual_start_row > 0:
                start_row = manual_start_row - 1  # Convert 1-based input to 0-based index
                log.insert(tk.END, f"▶️ Starting from row {manual_start_row} (manual override)\n")

                # If output file exists, load rows before the start row to preserve them
                if os.path.exists(output_file):
                    try:
                        old_df = pd.read_excel(output_file)
                        eng_h = old_df["English Heading"].tolist()[:start_row]
                        ur_h  = old_df["Urdu Heading"].tolist()[:start_row]
                        eng_d = old_df["English Details"].tolist()[:start_row]
                        ur_d  = old_df["Urdu Details"].tolist()[:start_row]
                        log.insert(tk.END, f"📋 Preserved {start_row} already-translated rows\n")
                    except:
                        log.insert(tk.END, "⚠️ Could not read existing output, starting fresh\n")

            # Otherwise try to resume from saved progress
            elif os.path.exists(progress_file) and os.path.exists(output_file):
                try:
                    with open(progress_file, "r") as f:
                        data = json.load(f)
                        start_row = data.get("last_row", 0)

                    old_df = pd.read_excel(output_file)
                    eng_h = old_df["English Heading"].tolist()
                    ur_h  = old_df["Urdu Heading"].tolist()
                    eng_d = old_df["English Details"].tolist()
                    ur_d  = old_df["Urdu Details"].tolist()

                    log.insert(tk.END, f"🔁 Resuming from row {start_row + 1}\n")
                except:
                    log.insert(tk.END, "⚠️ Progress file corrupted, restarting file\n")
                    start_row = 0

            # Validate start row
            if start_row >= rows:
                log.insert(tk.END, f"⚠️ Start row {start_row + 1} exceeds total rows ({rows}). Skipping file.\n")
                log.see(tk.END)
                continue

            # =========================
            # PROCESS ROWS
            # =========================
            for i in range(start_row, rows):

                heading = str(df[col1].iloc[i]) if pd.notna(df[col1].iloc[i]) else ""
                detail  = str(df[col2].iloc[i]) if pd.notna(df[col2].iloc[i]) else ""

                log.insert(
                    tk.END,
                    f"   ➤ File {file_index+1}/{total} | Row {i+1}/{rows}\n"
                )
                log.see(tk.END)

                try:
                    h_tr = translator.translate(heading) if heading else ""
                    d_tr = translator.translate(detail)  if detail  else ""
                except:
                    h_tr, d_tr = heading, detail

                eng_h.append(heading)
                ur_h.append(h_tr)
                eng_d.append(detail)
                ur_d.append(d_tr)

                # =========================
                # AUTO SAVE EVERY 5 ROWS
                # =========================
                if i % 5 == 0 or i == rows - 1:

                    temp_df = pd.DataFrame({
                        "English Heading": eng_h,
                        "Urdu Heading":    ur_h,
                        "English Details": eng_d,
                        "Urdu Details":    ur_d
                    })

                    temp_df.to_excel(output_file, index=False)

                    with open(progress_file, "w") as f:
                        json.dump({"last_row": i + 1}, f)

                # UI refresh
                if i % 5 == 0:
                    root.update_idletasks()

            log.insert(tk.END, f"✅ DONE: {os.path.basename(file_path)}\n")
            log.see(tk.END)

            # DELETE progress file after completion
            if os.path.exists(progress_file):
                os.remove(progress_file)

        except Exception as e:
            log.insert(tk.END, f"❌ ERROR in file: {e}\n")
            log.see(tk.END)

        progress['value'] = file_index + 1
        root.update_idletasks()

    messagebox.showinfo("Completed", "All files translated successfully!")


# =========================
# THREAD STARTER
# =========================
def start():
    files = filedialog.askopenfilenames(filetypes=[("Excel Files", "*.xlsx")])

    if not files:
        return

    # Read and validate "Start From Row" input
    try:
        raw = start_row_var.get().strip()
        manual_start_row = int(raw) if raw else 0
        if manual_start_row < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Invalid Input", "Please enter a valid row number (e.g. 10), or leave it empty to auto-resume.")
        return

    threading.Thread(
        target=translate_files,
        args=(files, log_text, progress_bar, root, manual_start_row),
        daemon=True
    ).start()


# =========================
# GUI
# =========================
root = tk.Tk()
root.title("Ultra Fast Excel Translator (Resume Enabled)")
root.geometry("750x580")
root.resizable(False, False)

tk.Label(
    root,
    text="Batch Excel Translator (Auto Save + Resume)",
    font=("Arial", 14, "bold")
).pack(pady=10)

# --- Start From Row Frame ---
row_frame = tk.Frame(root)
row_frame.pack(pady=5)

tk.Label(
    row_frame,
    text="Start From Row:",
    font=("Arial", 11)
).pack(side=tk.LEFT, padx=(0, 8))

start_row_var = tk.StringVar()
row_entry = tk.Entry(
    row_frame,
    textvariable=start_row_var,
    width=8,
    font=("Arial", 11),
    justify="center"
)
row_entry.pack(side=tk.LEFT)

tk.Label(
    row_frame,
    text="  (leave empty to auto-resume from last saved row)",
    font=("Arial", 9),
    fg="gray"
).pack(side=tk.LEFT)

# --- Start Button ---
tk.Button(
    root,
    text="Select Excel Files & Start Translation",
    bg="green",
    fg="white",
    height=2,
    width=40,
    command=start
).pack(pady=10)

progress_bar = ttk.Progressbar(root, length=700, mode='determinate')
progress_bar.pack(pady=10)

log_text = tk.Text(root, height=22, width=90)
log_text.pack(pady=10)

root.mainloop()

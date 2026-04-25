import tkinter as tk
from tkinter import ttk, messagebox
import threading
import pymem
import pymem.process
import pymem.memory
import struct

pm = None
matches = set()

# ----------------------------
# Pack value based on type
# ----------------------------
def pack_value(value, scan_type):
    try:
        if scan_type == "Byte":
            return struct.pack("b", int(value))
        elif scan_type == "2 Bytes":
            return struct.pack("h", int(value))
        elif scan_type == "4 Bytes":
            return struct.pack("i", int(value))
        elif scan_type == "Float":
            return struct.pack("f", float(value))
        elif scan_type == "Double":
            return struct.pack("d", float(value))
    except:
        return None

# ----------------------------
# Write memory based on type
# ----------------------------
def write_memory(addr, value, scan_type):
    if scan_type == "Byte":
        pm.write_bytes(addr, struct.pack("b", int(value)), 1)
    elif scan_type == "2 Bytes":
        pm.write_bytes(addr, struct.pack("h", int(value)), 2)
    elif scan_type == "4 Bytes":
        pm.write_int(addr, int(value))
    elif scan_type == "Float":
        pm.write_float(addr, float(value))
    elif scan_type == "Double":
        pm.write_double(addr, float(value))

# ----------------------------
# Memory scan
# ----------------------------
def scan_for_value(pm, target_bytes):
    results = set()
    address = 0
    max_address = 0x7FFFFFFF

    while address < max_address:
        try:
            mbi = pymem.memory.virtual_query(pm.process_handle, address)
        except:
            break

        base = mbi.BaseAddress
        size = mbi.RegionSize

        if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x02, 0x20, 0x40):
            try:
                chunk_size = 4096
                offset = 0

                while offset < size:
                    read_size = min(chunk_size, size - offset)
                    chunk = pm.read_bytes(base + offset, read_size)

                    found = chunk.find(target_bytes)
                    while found != -1:
                        addr = base + offset + found
                        results.add(addr)
                        found = chunk.find(target_bytes, found + 1)

                    offset += read_size
            except:
                pass

        address += size

    return results

# ----------------------------
# UI Actions
# ----------------------------
def load_processes():
    processes = []
    for proc in pymem.process.list_processes():
        name = proc.szExeFile.decode() if isinstance(proc.szExeFile, bytes) else proc.szExeFile
        processes.append(name)
    process_combo['values'] = processes

def attach_process():
    global pm
    try:
        pm = pymem.Pymem(process_combo.get())
        status_label.config(text=f"Attached to {process_combo.get()}")
    except Exception as e:
        messagebox.showerror("Error", str(e))

def first_scan():
    def run():
        global matches
        try:
            value = value_entry.get()
            target_bytes = pack_value(value, scan_type.get())

            if target_bytes is None:
                messagebox.showerror("Error", "Invalid value/type")
                return

            status_label.config(text="Scanning...")
            matches = scan_for_value(pm, target_bytes)

            update_results(matches)
            status_label.config(text=f"Found {len(matches)} matches")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    threading.Thread(target=run).start()

def next_scan():
    def run():
        global matches
        try:
            value = value_entry.get()
            target_bytes = pack_value(value, scan_type.get())

            if target_bytes is None:
                messagebox.showerror("Error", "Invalid value/type")
                return

            status_label.config(text="Rescanning...")
            new_matches = scan_for_value(pm, target_bytes)

            matches = matches & new_matches
            update_results(matches)

            status_label.config(text=f"Remaining: {len(matches)}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    threading.Thread(target=run).start()

def update_results(results):
    result_list.delete(0, tk.END)
    for addr in list(results)[:100]:
        result_list.insert(tk.END, hex(addr))

def write_value():
    try:
        selection = result_list.get(result_list.curselection())
        addr = int(selection, 16)
        value = edit_entry.get()

        write_memory(addr, value, scan_type.get())
        messagebox.showinfo("Success", "Value written")
    except Exception as e:
        messagebox.showerror("Error", str(e))

# ----------------------------
# UI Setup
# ----------------------------
root = tk.Tk()
root.title("PyCE")
root.geometry("650x450")

# Menu
menu = tk.Menu(root)
root.config(menu=menu)

file_menu = tk.Menu(menu, tearoff=0)
menu.add_cascade(label="File", menu=file_menu)
file_menu.add_command(label="Exit", command=root.quit)

scan_menu = tk.Menu(menu, tearoff=0)
menu.add_cascade(label="Scan", menu=scan_menu)
scan_menu.add_command(label="First Scan", command=first_scan)
scan_menu.add_command(label="Next Scan", command=next_scan)

# Top controls
frame_top = tk.Frame(root)
frame_top.pack(fill="x", padx=5, pady=5)

process_combo = ttk.Combobox(frame_top)
process_combo.pack(side="left", padx=5)

tk.Button(frame_top, text="Load", command=load_processes).pack(side="left")
tk.Button(frame_top, text="Attach", command=attach_process).pack(side="left")

value_entry = tk.Entry(frame_top, width=10)
value_entry.pack(side="left", padx=5)
value_entry.insert(0, "100")

scan_type = tk.StringVar(value="4 Bytes")
scan_type_menu = ttk.Combobox(frame_top, textvariable=scan_type, state="readonly", width=10)
scan_type_menu['values'] = ["Byte", "2 Bytes", "4 Bytes", "Float", "Double"]
scan_type_menu.pack(side="left", padx=5)

# Scan buttons
frame_scan = tk.Frame(root)
frame_scan.pack(fill="x")

tk.Button(frame_scan, text="First Scan", command=first_scan).pack(side="left", padx=5)
tk.Button(frame_scan, text="Next Scan", command=next_scan).pack(side="left", padx=5)

# Results list
result_list = tk.Listbox(root)
result_list.pack(fill="both", expand=True, padx=5, pady=5)

# Edit section
frame_edit = tk.Frame(root)
frame_edit.pack(fill="x", pady=5)

edit_entry = tk.Entry(frame_edit)
edit_entry.pack(side="left", padx=5)

tk.Button(frame_edit, text="Write Value", command=write_value).pack(side="left")

# Status
status_label = tk.Label(root, text="Idle", anchor="w")
status_label.pack(fill="x")

root.mainloop()
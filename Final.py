import csv
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from io import BytesIO
import requests

# API.py의 기능을 가져옵니다. (같은 폴더에 API.py가 있어야 함)
import API 

# 이미지 파일들이 들어갈 폴더 설정
IMAGE_FOLDER = "images" 
if not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)

# --- GUI FUNCTIONS ---

def on_item_double_click(event):
    selected_item = tree.focus()
    if not selected_item:
        return
    
    index = int(selected_item)
    rows = load_rows()
    
    if current_sort is True:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=True)
    elif current_sort is False:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=False)
    
    item_data = rows[index]
    show_detail_window(item_data)

def show_detail_window(data):
    """상세 정보 팝업 창"""
    detail_window = tk.Toplevel(root)
    detail_window.title(f"Details: {data['title']}")
    detail_window.geometry("500x650")

    info_frame = tk.Frame(detail_window, padx=20, pady=20)
    info_frame.pack(fill="x")

    display_labels = [
        ("Title", data['title']),
        ("Media Type", data['media_type']),
        ("Rating", data['rating']),
        ("Status", data['status']),
        ("Notes", data['notes']),
        ("Created At", data['created_at']),
        ("Updated At", data['updated_at']),
    ]

    for i, (label, value) in enumerate(display_labels):
        tk.Label(info_frame, text=f"{label}:", font=("Arial", 10, "bold")).grid(row=i, column=0, sticky="w", pady=2)
        tk.Label(info_frame, text=value, wraplength=350, justify="left").grid(row=i, column=1, sticky="w", padx=10, pady=2)

    img_frame = tk.Frame(detail_window, pady=20)
    img_frame.pack()

    # 이미지 파일 경로 확인
    safe_title = "".join([c for c in data['title'] if c.isalnum() or c in (' ', '_')]).strip()
    image_path = None
    for ext in ['.jpg', '.jpeg', '.png', '.gif']:
        temp_path = os.path.join(IMAGE_FOLDER, f"{safe_title}{ext}")
        if os.path.exists(temp_path):
            image_path = temp_path
            break

    if image_path:
        try:
            img = Image.open(image_path)
            img.thumbnail((300, 300))
            photo = ImageTk.PhotoImage(img)
            img_label = tk.Label(img_frame, image=photo)
            img_label.image = photo 
            img_label.pack()
        except Exception as e:
            tk.Label(img_frame, text=f"Error loading image: {e}", fg="red").pack()
    else:
        # 이미지가 없고 Media Type이 Book인 경우 Search 버튼 표시
        if data['media_type'].lower() == "book":
            tk.Label(img_frame, text="NO IMAGE", font=("Arial", 15, "bold"), fg="gray").pack(pady=10)
            search_btn = tk.Button(img_frame, text="SEARCH COVER", bg="#e1f5fe", 
                                   command=lambda: open_search_window(data['title'], detail_window))
            search_btn.pack(pady=5)
        else:
            tk.Label(img_frame, text="NO IMAGE", font=("Arial", 20, "bold"), fg="gray", pady=50).pack()

    tk.Button(detail_window, text="Close", command=detail_window.destroy, width=10).pack(pady=10)

def open_search_window(title, parent_window):
    """이미지 검색 및 선택 창"""
    search_window = tk.Toplevel(parent_window)
    search_window.title(f"Search Results: {title}")
    search_window.geometry("600x400")

    loading_label = tk.Label(search_window, text="Searching OpenLibrary...")
    loading_label.pack(pady=20)
    search_window.update()

    cover_ids = API.search_openlibrary_covers(title)
    loading_label.destroy()

    if not cover_ids:
        tk.Label(search_window, text="No images found for this title.").pack(pady=20)
        return

    results_frame = tk.Frame(search_window)
    results_frame.pack(fill="both", expand=True, padx=10, pady=10)

    # 검색된 이미지들을 가로로 배치
    for cid in cover_ids:
        img_container = tk.Frame(results_frame, relief="ridge", borderwidth=1)
        img_container.pack(side="left", padx=5, pady=5)

        # 썸네일 가져오기
        photo = API.get_tk_image(cid, is_url=True, size=(120, 150))
        if photo:
            img_btn = tk.Button(img_container, image=photo, command=lambda c=cid: select_and_download(c, title, search_window, parent_window))
            img_btn.image = photo # 참조 유지
            img_btn.pack()
            tk.Label(img_container, text=f"ID: {cid}", font=("Arial", 8)).pack()
        else:
            tk.Label(img_container, text="Load Error").pack()

def select_and_download(cover_id, title, search_win, detail_win):
    """이미지 다운로드 후 창 닫기 및 부모 창 갱신"""
    if API.download_image(cover_id, title):
        messagebox.showinfo("Success", f"Image for '{title}' downloaded successfully!")
        search_win.destroy()
        detail_win.destroy() # 상세 창을 닫고 다시 열어서 이미지 갱신 유도
    else:
        messagebox.showerror("Error", "Failed to download image.")

# --- 기존 DATA LOGIC 및 CONFIGURATION (동일) ---

FILENAME = "data.tsv"
FIELDNAMES = ["title", "media_type", "rating", "status", "notes", "created_at", "updated_at"]
current_sort = None 

def now_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def load_rows():
    if not os.path.exists(FILENAME):
        return []
    with open(FILENAME, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        return list(reader)

def write_rows(rows):
    with open(FILENAME, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

def refresh_tree():
    for item in tree.get_children():
        tree.delete(item)
    rows = load_rows()
    if current_sort is True:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=True)
        tree.heading("rating", text="Rating (Sort ▼)")
    elif current_sort is False:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=False)
        tree.heading("rating", text="Rating (Sort ▲)")
    else:
        tree.heading("rating", text="Rating")
    for i, row in enumerate(rows):
        tree.insert("", "end", iid=i, values=(
            row["title"], row["media_type"], row["rating"],
            row["status"], row["notes"], row["created_at"], row["updated_at"],
        ))

def toggle_rating_sort():
    global current_sort
    current_sort = True if current_sort is None or current_sort is False else False
    refresh_tree()

def add_entry_gui():
    entry_window = tk.Toplevel(root)
    entry_window.title("Add New Entry")
    labels = ["Title", "Media type", "Rating", "Status", "Notes"]
    entries = {}
    for i, label in enumerate(labels):
        tk.Label(entry_window, text=label).grid(row=i, column=0, sticky="w", padx=5, pady=5)
        if label == "Status":
            status_options = ["Select Option", "In Progress", "Complete", "Planned"]
            combo = ttk.Combobox(entry_window, values=status_options, width=37, state="readonly")
            combo.set("Select Option") 
            combo.grid(row=i, column=1, padx=5, pady=5)
            entries[label] = combo
        else:
            entry = tk.Entry(entry_window, width=40)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[label] = entry
    def save():
        current_status = entries["Status"].get()
        title = entries["Title"].get().strip()
        if not title:
            messagebox.showwarning("Error", "Title cannot be empty")
            return
        if current_status == "Select Option":
            messagebox.showwarning("Error", "Please select a valid status")
            return
        rows = load_rows()
        timestamp = now_timestamp()
        new_row = {
            "title": title, "media_type": entries["Media type"].get(), "rating": entries["Rating"].get(),
            "status": current_status, "notes": entries["Notes"].get(), "created_at": timestamp, "updated_at": timestamp,
        }
        rows.append(new_row)
        write_rows(rows)
        refresh_tree()
        entry_window.destroy()
    tk.Button(entry_window, text="Save Entry", command=save, bg="#e1f5fe").grid(row=len(labels), column=0, columnspan=2, pady=10)

def update_entry_gui():
    selected = tree.focus()
    if not selected:
        messagebox.showinfo("Info", "Please select an entry first.")
        return
    
    index = int(selected)
    rows = load_rows()
    
    # 정렬 상태에 따른 인덱스 처리
    if current_sort is True:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=True)
    elif current_sort is False:
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=False)
    
    row_to_update = rows[index]
    old_title = row_to_update['title'] # 기존 타이틀 보관

    entry_window = tk.Toplevel(root)
    entry_window.title(f"Update: {old_title}")
    
    # 수정할 레이블에 'Title' 추가
    labels = ["Title", "Rating", "Status", "Notes"]
    entries = {}
    
    for i, label in enumerate(labels):
        tk.Label(entry_window, text=label).grid(row=i, column=0, sticky="w", padx=5, pady=5)
        if label == "Status":
            status_options = ["In Progress", "Complete", "Planned"]
            combo = ttk.Combobox(entry_window, values=status_options, width=37, state="readonly")
            combo.set(row_to_update["status"])
            combo.grid(row=i, column=1, padx=5, pady=5)
            entries[label] = combo
        else:
            entry = tk.Entry(entry_window, width=40)
            entry.insert(0, row_to_update[label.lower()])
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[label] = entry

    def save():
        new_title = entries["Title"].get().strip()
        if not new_title:
            messagebox.showwarning("Error", "Title cannot be empty")
            return

        # 1. 타이틀이 변경된 경우 이미지 파일 이름 변경
        if new_title != old_title:
            def get_safe_name(t):
                return "".join([c for c in t if c.isalnum() or c in (' ', '_')]).strip()
            
            old_safe = get_safe_name(old_title)
            new_safe = get_safe_name(new_title)
            
            old_img_path = os.path.join(IMAGE_FOLDER, f"{old_safe}.jpg")
            new_img_path = os.path.join(IMAGE_FOLDER, f"{new_safe}.jpg")
            
            # 기존 이미지가 존재한다면 이름 변경 실행
            if os.path.exists(old_img_path):
                try:
                    os.rename(old_img_path, new_img_path)
                except Exception as e:
                    print(f"이미지 이름 변경 실패: {e}")

        # 2. 데이터 업데이트
        row_to_update["title"] = new_title
        row_to_update["rating"] = entries["Rating"].get()
        row_to_update["status"] = entries["Status"].get()
        row_to_update["notes"] = entries["Notes"].get()
        row_to_update["updated_at"] = now_timestamp()
        
        rows[index] = row_to_update
        write_rows(rows)
        refresh_tree()
        entry_window.destroy()
        messagebox.showinfo("Success", "Entry updated successfully!")

    tk.Button(entry_window, text="Update Entry", command=save, bg="#fff9c4").grid(row=len(labels), column=0, columnspan=2, pady=10)
    
def delete_entry_gui():
    selected = tree.focus()
    if not selected:
        messagebox.showinfo("Info", "Select an entry to delete.")
        return
    index = int(selected)
    values = tree.item(selected, "values")
    title = values[0]
    if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{title}'?"):
        rows = load_rows()
        if current_sort is True: rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=True)
        elif current_sort is False: rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=False)
        rows.pop(index)
        write_rows(rows)
        refresh_tree()

def reset_view():
    global current_sort
    current_sort = None
    refresh_tree()

# --- GUI SETUP ---
root = tk.Tk()
root.title("Personal Library Tracker")
frame = tk.Frame(root)
frame.pack(padx=10, pady=10)
columns = FIELDNAMES
tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
tree.bind("<Double-1>", on_item_double_click)
for col in columns:
    if col == "rating":
        tree.heading(col, text="Rating", command=toggle_rating_sort)
    else:
        tree.heading(col, text=col.replace("_", " ").title())
    tree.column(col, width=120)
tree.pack(side="left")
scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
tree.configure(yscroll=scrollbar.set)
scrollbar.pack(side="right", fill="y")
button_frame = tk.Frame(root)
button_frame.pack(pady=10)
tk.Button(button_frame, text="Add Entry", width=15, command=add_entry_gui).pack(side="left", padx=5)
tk.Button(button_frame, text="Update Selected", width=15, command=update_entry_gui).pack(side="left", padx=5)
tk.Button(button_frame, text="Delete Selected", width=15, command=delete_entry_gui).pack(side="left", padx=5)
tk.Button(button_frame, text="Reset Sort", width=15, command=reset_view).pack(side="left", padx=5)

refresh_tree()
root.mainloop()
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
import csv
import os
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "your_secret_key"  # needed for flash messages

FIELDNAMES = [
    "title",
    "media_type",
    "rating",
    "status",
    "notes",
    "created_at",
    "updated_at",
    "image_filename",
]

# ------------------------
# Helper functions
# ------------------------

def get_folder_paths(list_id):
    folder_path = f"lists/{list_id}"
    images_path = f"{folder_path}/images"
    os.makedirs(images_path, exist_ok=True)
    return folder_path, images_path

def load_rows(list_id=None):
    if list_id:
        folder_path, _ = get_folder_paths(list_id)
        filename = f"{folder_path}/data.tsv"
    else:
        filename = "data.tsv"

    if not os.path.exists(filename):
        return []

    with open(filename, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        return list(reader)

def write_rows(rows, list_id=None):
    if list_id:
        folder_path, _ = get_folder_paths(list_id)
        filename = f"{folder_path}/data.tsv"
    else:
        filename = "data.tsv"

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

def now_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ------------------------
# Routes
# ------------------------

# Serve images from lists/<list_id>/images/
@app.route("/lists/<list_id>/images/<filename>")
def list_image(list_id, filename):
    return send_from_directory(f"lists/{list_id}/images", filename)

# Landing page to choose or create list
@app.route("/", methods=["GET", "POST"])
def landing():
    if request.method == "POST":
        list_id = request.form.get("list_id", "").strip()
        if list_id:
            return redirect(url_for("index", list_id=list_id))
    return render_template("landing.html")

# Index page for a specific list
@app.route("/list/<list_id>")
def index(list_id):
    rows = load_rows(list_id)

    sort_order = request.args.get("sort")  # can be "asc" or "desc"
    if sort_order == "asc":
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0)
    elif sort_order == "desc":
        rows.sort(key=lambda x: float(x["rating"]) if x["rating"] else 0, reverse=True)

    return render_template("index.html", rows=rows, current_sort=sort_order, list_id=list_id)

# Add entry
@app.route("/list/<list_id>/add", methods=["GET", "POST"])
def add_entry(list_id):
    _, images_path = get_folder_paths(list_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        media_type = request.form.get("media_type", "").strip()
        rating = request.form.get("rating", "").strip()
        status = request.form.get("status", "").strip()
        notes = request.form.get("notes", "").strip()

        try:
            float(rating)
        except ValueError:
            flash("Rating must be a number.", "error")
            return redirect(url_for("add_entry", list_id=list_id))

        if not title:
            flash("Title cannot be empty.", "error")
            return redirect(url_for("add_entry", list_id=list_id))

        # Handle image upload
        image_file = request.files.get("image")
        image_filename = ""
        if image_file and image_file.filename != "":
            image_filename = secure_filename(title + os.path.splitext(image_file.filename)[1])
            image_file.save(os.path.join(images_path, image_filename))

        timestamp = now_timestamp()
        rows = load_rows(list_id)
        new_row = {
            "title": title,
            "media_type": media_type,
            "rating": rating,
            "status": status,
            "notes": notes,
            "created_at": timestamp,
            "updated_at": timestamp,
            "image_filename": image_filename,
        }

        rows.append(new_row)
        write_rows(rows, list_id)
        flash(f"'{title}' added successfully!", "success")
        return redirect(url_for("index", list_id=list_id))

    return render_template("add.html", list_id=list_id)

# Update entry
@app.route("/list/<list_id>/update/<created_at>", methods=["GET", "POST"])
def update_entry(list_id, created_at):
    folder_path, images_path = get_folder_paths(list_id)
    rows = load_rows(list_id)
    row = next((r for r in rows if r["created_at"] == created_at), None)

    if not row:
        flash("Entry not found.", "error")
        return redirect(url_for("index", list_id=list_id))

    if request.method == "POST":
        rating = request.form.get("rating", "").strip()
        status = request.form.get("status", "").strip()
        notes = request.form.get("notes", "").strip()

        try:
            float(rating)
        except ValueError:
            flash("Rating must be a number.", "error")
            return redirect(url_for("update_entry", list_id=list_id, created_at=created_at))

        # Handle image upload
        image_file = request.files.get("image")
        if image_file and image_file.filename != "":
            image_filename = secure_filename(row["title"] + os.path.splitext(image_file.filename)[1])
            image_file.save(os.path.join(images_path, image_filename))
            row["image_filename"] = image_filename

        row["rating"] = rating
        row["status"] = status
        row["notes"] = notes
        row["updated_at"] = now_timestamp()

        for i, r in enumerate(rows):
            if r["created_at"] == created_at:
                rows[i] = row
                break
        write_rows(rows, list_id)
        flash(f"'{row['title']}' updated successfully!", "success")
        return redirect(url_for("index", list_id=list_id))

    return render_template("update.html", row=row, list_id=list_id)

# Delete entry
@app.route("/list/<list_id>/delete/<created_at>", methods=["POST"])
def delete_entry(list_id, created_at):
    rows = load_rows(list_id)
    row_to_delete = next((r for r in rows if r["created_at"] == created_at), None)

    if not row_to_delete:
        flash("Entry not found.", "error")
        return redirect(url_for("index", list_id=list_id))

    rows = [r for r in rows if r["created_at"] != created_at]
    write_rows(rows, list_id)
    flash(f"'{row_to_delete['title']}' has been deleted.", "success")
    return redirect(url_for("index", list_id=list_id))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

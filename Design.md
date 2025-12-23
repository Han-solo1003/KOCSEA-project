# Design Document: Book Store Data Manager

## 1. Overview
The **Book Store Data Manager** is a lightweight Python-based utility designed to manage a collection of books or media entries using a TSV (Tab-Separated Values) file as a flat-file database. It provides a programmatic way to load, modify, and store entries such as titles, ratings, and statuses.

## 2. Goals
* **Data Persistence**: Maintain a reliable record of media entries in `data.tsv`.
* **Schema Consistency**: Ensure all entries adhere to a predefined set of fields including title, media type, and rating.
* **Batch Processing**: Enable bulk updates and additions to the dataset in a single execution cycle.

---

## 3. System Architecture & Workflow
The application follows a linear **Read-Update-Write** workflow to ensure data integrity during the transformation process.



### 3.1 Step-by-Step Workflow
1.  **Initialization**: The script identifies the target file `data.tsv` and the required `FIELDNAMES` for the schema.
2.  **Data Ingestion (`load_rows`)**: 
    * The script opens the TSV file with `utf-8` encoding.
    * `csv.DictReader` parses the file, treating the first row as headers and subsequent rows as dictionaries.
3.  **In-Memory Transformation**:
    * **Update**: The script iterates through the list of dictionaries. When a `title` matches (e.g., "Dune"), it updates the corresponding keys like `rating` or `status`.
    * **Append**: A new dictionary object is created with all required keys and added to the end of the list.
4.  **Data Persistence (`write_rows`)**:
    * The script opens `data.tsv` in write mode (`"w"`), which clears the existing file.
    * `csv.DictWriter` writes the header row first to maintain schema order.
    * The entire updated list of dictionaries is written back to the file as TSV rows.

---

## 4. Technical Specification

### 4.1 Data Schema
The system enforces a strict schema using the following fields:

| Field | Description | Example |
| :--- | :--- | :--- |
| `title` | The name of the book or movie | "Dune" |
| `media_type` | The category of the entry | "movie" |
| `rating` | User score (typically 1-10) | "9" |
| `status` | Current progress | "completed" |
| `notes` | Personal comments or reviews | "Classic cyberpunk" |
| `created_at` | Timestamp of entry creation | (Empty string) |
| `updated_at` | Timestamp of last modification | (Empty string) |

---

## 5. Implementation Considerations

### 5.1 Current Limitations
* **File Overwriting**: The script overwrites the entire file on every save. If the program crashes during the write process, data may be lost.
* **Memory Usage**: Since all rows are converted to a list, very large datasets may consume significant RAM.

### 5.2 Future Improvements
* **Automatic Timestamps**: Use the `datetime` module to populate `created_at` and `updated_at` automatically.
* **Input Validation**: Add checks to ensure `rating` values are numeric and required fields are not left blank.
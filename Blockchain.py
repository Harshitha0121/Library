import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import os
import time
import traceback

# ---------- Theme Colors ----------
BG_COLOR = "#F4F6FB"
TITLE_COLOR = "#2D2A8C"
BTN_COLOR = "#5C6BC0"
BTN_TEXT = "white"
TABLE_HEADER = "#3F51B5"

# ---------- Data Structures ----------
class Book:
    def __init__(self, book_id, name, author, status="Available"):
        self.book_id = book_id
        self.name = name
        self.author = author
        self.status = status
        self.next = None


class Catalog:
    def __init__(self):
        self.head = None

    def add_book(self, book):
        book.next = self.head
        self.head = book

    def remove_book(self, book_id):
        curr = self.head
        prev = None
        while curr:
            if curr.book_id == book_id:
                if prev:
                    prev.next = curr.next
                else:
                    self.head = curr.next
                return True
            prev = curr
            curr = curr.next
        return False

    def to_list(self):
        books = []
        curr = self.head
        while curr:
            books.append(curr)
            curr = curr.next
        return books

class UserStorage:
    FILE = "users.txt"

    @staticmethod
    def authenticate(username, password):
        if not os.path.exists(UserStorage.FILE):
            return None
        with open(UserStorage.FILE, "r") as f:
            for line in f:
                u, p, role = line.strip().split(",")
                if u == username and p == password:
                    return role
        return None
# ---------- Storage Layer ----------
class BookStorage:
    FILE = "books.txt"

    @staticmethod
    def load():
        catalog = Catalog()
        if os.path.exists(BookStorage.FILE):
            with open(BookStorage.FILE, "r") as f:
                for line in f:
                    book_id, name, author, status = line.strip().split(",")
                    catalog.add_book(Book(book_id, name, author, status))
        return catalog

    @staticmethod
    def save(catalog):
        with open(BookStorage.FILE, "w") as f:
            for book in catalog.to_list():
                f.write(f"{book.book_id},{book.name},{book.author},{book.status}\n")


# ---------- Search Functions ----------
def linear_search(catalog, book_id):
    curr = catalog.head
    while curr:
        if curr.book_id == book_id:
            return curr
        curr = curr.next
    return None


def binary_search(book_list, book_id):
    low, high = 0, len(book_list) - 1
    while low <= high:
        mid = (low + high) // 2
        if book_list[mid].book_id == book_id:
            return book_list[mid]
        elif book_list[mid].book_id < book_id:
            low = mid + 1
        else:
            high = mid - 1
    return None


# ---------- Issue/Return Structures ----------
issue_queue = deque()
return_stack = []

class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Login - BookChain")
        self.root.geometry("300x220")

        tk.Label(root, text="Username").pack(pady=5)
        self.username = tk.Entry(root)
        self.username.pack()

        tk.Label(root, text="Password").pack(pady=5)
        self.password = tk.Entry(root, show="*")
        self.password.pack()

        tk.Button(root, text="Login", command=self.login).pack(pady=15)

    def login(self):
        role = UserStorage.authenticate(
            self.username.get(),
            self.password.get()
        )

        if role:
            try:
                for widget in self.root.winfo_children():
                    widget.destroy()

                BookChainApp(self.root, role)

            except Exception as e:
                print("ERROR OCCURRED:")
                traceback.print_exc()
                messagebox.showerror("Error", str(e))
        else:
                messagebox.showerror("Login Failed", "Invalid credentials")

class HistoryStorage:
    FILE = "borrow_history.txt"

    @staticmethod
    def log(book_id, book_name, student, issue_date, return_date, fine):
        with open(HistoryStorage.FILE, "a") as f:
            f.write(f"{book_id},{book_name},{student},{issue_date},{return_date},{fine}\n")

class Analytics:
    @staticmethod
    def get_stats():
        if not os.path.exists("borrow_history.txt"):
            return None

        total_fine = 0
        total_transactions = 0
        book_count = {}

        with open("borrow_history.txt", "r") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) != 6:
                    continue

                book_name = parts[1]
                fine = int(parts[5])

                total_fine += fine
                total_transactions += 1
                book_count[book_name] = book_count.get(book_name, 0) + 1

        most_borrowed = max(book_count, key=book_count.get) if book_count else "N/A"

        return total_transactions, total_fine, most_borrowed
class SearchEngine:
    @staticmethod
    def search(catalog, book_id):
        books = sorted(catalog.to_list(), key=lambda b: b.book_id)

        start = time.time()
        linear_result = linear_search(catalog, book_id)
        linear_time = (time.time() - start) * 1000

        start = time.time()
        binary_result = binary_search(books, book_id)
        binary_time = (time.time() - start) * 1000

        return linear_result or binary_result, linear_time, binary_time
from db_config import get_connection

class MySQLBookStorage:
    @staticmethod
    def load():
        catalog = Catalog()
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT book_id, book_name, author, status FROM books")

            rows = cursor.fetchall()
            print("ROWS FROM DB:", rows)

            for book_id, name, author, status in rows:
                catalog.add_book(Book(book_id, name, author, status))

            conn.close()
            print("Books loaded from MySQL")

        except Exception as e:
            print("DATABASE ERROR:", e)

        return catalog
    @staticmethod
    def add(book):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO books (book_id, book_name, author, status) VALUES (%s,%s,%s,%s)",
            (book.book_id, book.name, book.author, book.status)
        )

        conn.commit()
        conn.close()

    @staticmethod
    def remove(book_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM books WHERE book_id=%s", (book_id,))
        conn.commit()
        conn.close()
# ---------- GUI ----------
class BookChainApp:
    print("BookChainApp started")
    def __init__(self, root, role):
        self.root = root
        self.role = role
        self.root.title("📚 BookChain Library System")
        print("Window title set")
        self.root.geometry("780x540")
        self.root.configure(bg=BG_COLOR)
        print("Before loading books from MySQL")
        self.catalog = MySQLBookStorage.load()
        print("After loading books from MySQL")


        # ---------- Title ----------
        title = tk.Label(
            self.root,
            text="📚 BookChain Library Management",
            font=("Helvetica", 20, "bold"),
            bg=BG_COLOR,
            fg=TITLE_COLOR,
            pady=15
        )   
        title.pack()

        # ---------- Input Frame ----------
        self.frame = tk.Frame(self.root, bg=BG_COLOR)
        self.frame.pack(pady=10)

        tk.Label(self.frame, text="Book ID", bg=BG_COLOR).grid(row=0, column=0, padx=5, pady=5)
        self.book_id_entry = tk.Entry(self.frame)
        self.book_id_entry.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(self.frame, text="Book Name", bg=BG_COLOR).grid(row=1, column=0, padx=5, pady=5)
        self.name_entry = tk.Entry(self.frame)
        self.name_entry.grid(row=1, column=1, padx=5, pady=5)

        tk.Label(self.frame, text="Author", bg=BG_COLOR).grid(row=2, column=0, padx=5, pady=5)
        self.author_entry = tk.Entry(self.frame)
        self.author_entry.grid(row=2, column=1, padx=5, pady=5)

        tk.Label(self.frame, text="Student Name", bg=BG_COLOR).grid(row=3, column=0, padx=5, pady=5)
        self.student_entry = tk.Entry(self.frame)
        self.student_entry.grid(row=3, column=1, padx=5, pady=5)
        tk.Label(self.root, text="DEBUG: UI LOADED").pack()
        # ---------- Buttons ----------
        self.btn_frame = tk.Frame(self.root, bg=BG_COLOR)
        self.btn_frame.pack(pady=15)
        
        tk.Button(
            self.btn_frame,
            text="📊 Analytics",
            width=15,
            command=self.show_analytics
        ).grid(row=1, column=2, pady=5)

        tk.Button(
            self.btn_frame, text="➕ Add Book", width=15,
            bg=BTN_COLOR, fg=BTN_TEXT, activebackground="#7986CB",
            font=("Segoe UI", 10, "bold"),
            command=self.add_book
        ).grid(row=0, column=0, padx=5, pady=5)

        tk.Button(
            self.btn_frame, text="🗑️ Remove Book", width=15,
            bg=BTN_COLOR, fg=BTN_TEXT, activebackground="#7986CB",
            font=("Segoe UI", 10, "bold"),
            command=self.remove_book
        ).grid(row=0, column=1, padx=5, pady=5)

        tk.Button(
            self.btn_frame, text="📘 Issue Book", width=15,
            bg=BTN_COLOR, fg=BTN_TEXT, activebackground="#7986CB",
            font=("Segoe UI", 10, "bold"),
            command=self.issue_book
        ).grid(row=0, column=2, padx=5, pady=5)

        tk.Button(
            self.btn_frame, text="📗 Return Book", width=15,
            bg=BTN_COLOR, fg=BTN_TEXT, activebackground="#7986CB",
            font=("Segoe UI", 10, "bold"),
            command=self.return_book
        ).grid(row=0, column=3, padx=5, pady=5)

        tk.Button(
            self.btn_frame, text="🔍 Compare Search", width=15,
            bg=BTN_COLOR, fg=BTN_TEXT, activebackground="#7986CB",
            font=("Segoe UI", 10, "bold"),
            command=self.compare_search
        ).grid(row=0, column=4, padx=5, pady=5)
        if self.role == "Student":
            for btn in self.btn_frame.winfo_children():
                if btn["text"] in ["➕ Add Book", "🗑️ Remove Book"]:
                    btn.config(state="disabled")


        # ---------- Table Style ----------
        style = ttk.Style()
        style.theme_use("default")

        style.configure(
            "Treeview",
            background="white",
            foreground="black",
            rowheight=25,
            fieldbackground="white"
        )

        style.configure(
            "Treeview.Heading",
            background=TABLE_HEADER,
            foreground="white",
            font=("Segoe UI", 10, "bold") 
        )

        # ---------- Table ----------
        self.tree = ttk.Treeview(
            self.root,
            columns=("ID", "Name", "Author", "Status"),
            show="headings",
            height=12
        )
        self.tree.heading("ID", text="Book ID")
        self.tree.heading("Name", text="Book Name")
        self.tree.heading("Author", text="Author")
        self.tree.heading("Status", text="Status")
        self.tree.pack(fill="both", expand=True, padx=15, pady=10)

    # ---------- Functions ----------
    def update_table(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        for book in self.catalog.to_list():
            self.tree.insert(
                "",
                "end",
                values=(book.book_id, book.name, book.author, book.status)
            )
        print("Updating table with", len(self.catalog.to_list()), "books")

    def add_book(self):
        bid = self.book_id_entry.get().strip()
        name = self.name_entry.get().strip()
        author = self.author_entry.get().strip()
        if not bid or not name or not author:
            messagebox.showwarning("Input Error", "Please fill all fields!")
            return
        book = Book(bid, name, author)
        self.catalog.add_book(book)
        MySQLBookStorage.add(book)
        self.update_table()
        messagebox.showinfo("Success", f"Book '{name}' added successfully!")

    def remove_book(self):
        bid = self.book_id_entry.get().strip()
        if not bid:
            messagebox.showwarning("Input Error", "Enter Book ID!")
            return
        if self.catalog.remove_book(bid):
            MySQLBookStorage.remove(bid)   # 🔥 MySQL delete
            self.update_table()
            messagebox.showinfo("Removed", "Book removed successfully.")
        else:
            messagebox.showerror("Error", "Book not found.")
            

    def issue_book(self):
        bid = self.book_id_entry.get().strip()
        student = self.student_entry.get().strip()
        book = linear_search(self.catalog, bid)
        if book and book.status == "Available":
            issue_date = time.strftime("%Y-%m-%d")
            book.status = f"Issued to {student} on {issue_date}"
            issue_queue.append((bid, student))
            BookStorage.save(self.catalog)
            self.update_table()
            messagebox.showinfo("Issued", "Book issued successfully.")
        else:
            messagebox.showerror("Error", "Book unavailable.")

    def return_book(self):
        bid = self.book_id_entry.get().strip()
        book = linear_search(self.catalog, bid)

        if book and "Issued" in book.status:
           parts = book.status.split(" on ")
           student = parts[0].replace("Issued to ", "")
           issue_date = parts[1]

           return_date = time.strftime("%Y-%m-%d")

           issue_ts = time.mktime(time.strptime(issue_date, "%Y-%m-%d"))
           return_ts = time.mktime(time.strptime(return_date, "%Y-%m-%d"))

           days = (return_ts - issue_ts) / (60 * 60 * 24)
           fine = max(0, int(days - 7) * 10)  # ₹10 per extra day

           book.status = "Available"

           HistoryStorage.log(
               bid,
               book.name,
               student,
               issue_date,
               return_date,
               fine
           )

           BookStorage.save(self.catalog)
           self.update_table()

           messagebox.showinfo(
               "Returned",
               f"Book: {book.name}\nStudent: {student}\nDays: {int(days)}\nFine: ₹{fine}"
           )
        else:
            messagebox.showerror("Error", "Book not found or not issued.")
    def compare_search(self):
        bid = self.book_id_entry.get().strip()
        if not bid:
            messagebox.showwarning("Input Error", "Enter Book ID to search!")
            return

        result, linear_time, binary_time = SearchEngine.search(self.catalog, bid)

        if result:
            msg = (
               f"Book Found: {result.name}\n\n"
               f"Linear Search Time: {linear_time:.3f} ms\n"
               f"Binary Search Time: {binary_time:.3f} ms"
           )
        else:
            msg = (
               "Book not found.\n\n"
                f"Linear Search Time: {linear_time:.3f} ms\n"
                f"Binary Search Time: {binary_time:.3f} ms"
            )

        messagebox.showinfo("Search Performance", msg)
  
    def show_analytics(self):
        stats = Analytics.get_stats()
        if not stats:
            messagebox.showinfo("Analytics", "No data available yet.")
            return

        total_txn, total_fine, top_book = stats

        messagebox.showinfo(
            "Library Analytics",
            f"Total Transactions: {total_txn}\n"
            f"Total Fine Collected: ₹{total_fine}\n"
            f"Most Borrowed Book: {top_book}"
        )


# ---------- Run App ----------
if __name__ == "__main__":
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()

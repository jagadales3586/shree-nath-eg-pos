import csv, os, webbrowser, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import pandas as pd

APP_TITLE = "श्रीनाथ व्हेजिटेबल आणि फ्रूट्स POS"
ITEMS_FILE = "items.csv"
CUSTOMERS_FILE = "customers.csv"
REPORTS_DIR = "bills"
IMAGES_DIR = "images/vegetable_images"

os.makedirs(REPORTS_DIR, exist_ok=True)

def load_items(path):
    items = {}
    if not os.path.exists(path): return items
    with open(path, encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        for r in rdr:
            items[r["name"]] = float(r["price"])
    return items

def save_item(path, name, price):
    exists = os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        if not exists: wr.writerow(["name","price"])
        wr.writerow([name, price])

def load_customers():
    if not os.path.exists(CUSTOMERS_FILE):
        with open(CUSTOMERS_FILE, "w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f); wr.writerow(["name","mobile"])
    df = pd.read_csv(CUSTOMERS_FILE)
    return df.to_dict(orient="records")

def save_customer(name, mobile):
    with open(CUSTOMERS_FILE, "a", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow([name, mobile])

class POSApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1000x650")
        self.items = load_items(ITEMS_FILE)
        self.customers = load_customers()
        self.cart = []
        self.create_widgets()
        self.refresh_totals()

    def create_widgets(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="ग्राहक नाव:").grid(row=0, column=0)
        self.cust_name = tk.StringVar()
        self.ent_name = ttk.Entry(top, textvariable=self.cust_name, width=25)
        self.ent_name.grid(row=0, column=1, padx=4)

        ttk.Label(top, text="मोबाईल:").grid(row=0, column=2)
        self.cust_mobile = tk.StringVar()
        self.ent_mobile = ttk.Entry(top, textvariable=self.cust_mobile, width=15)
        self.ent_mobile.grid(row=0, column=3, padx=4)

        ttk.Button(top, text="नवीन ग्राहक", command=self.add_customer).grid(row=0, column=4, padx=6)
        ttk.Button(top, text="ग्राहक यादी (Manage)", command=self.manage_customers).grid(row=0, column=5, padx=6)

        ttk.Label(top, text="आयटम शोध:").grid(row=1, column=0)
        self.search_var = tk.StringVar()
        self.ent_search = ttk.Entry(top, textvariable=self.search_var, width=25)
        self.ent_search.grid(row=1, column=1, padx=4)
        self.ent_search.bind("<KeyRelease>", self.update_suggestions)

        self.suggest = tk.Listbox(top, height=5)
        self.suggest.grid(row=2, column=1, padx=4, pady=4, sticky="we")
        self.suggest.bind("<<ListboxSelect>>", self.pick_suggestion)

        ttk.Label(top, text="रेट (₹/kg):").grid(row=1, column=2)
        self.rate_var = tk.StringVar()
        self.ent_rate = ttk.Entry(top, textvariable=self.rate_var, width=10)
        self.ent_rate.grid(row=1, column=3, padx=4)

        ttk.Label(top, text="प्रमाण (Qty):").grid(row=1, column=4)
        self.qty_var = tk.StringVar(value="1")
        self.ent_qty = ttk.Entry(top, textvariable=self.qty_var, width=8)
        self.ent_qty.grid(row=1, column=5, padx=4)

        ttk.Button(top, text="कार्टमध्ये भरा", command=self.add_to_cart).grid(row=1, column=6, padx=6)

        self.image_label = ttk.Label(self, text="(फोटो उपलब्ध नाही)", anchor="center")
        self.image_label.pack(fill="x", pady=6)

        cols = ("name","rate","qty","total")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        for c, t in zip(cols, ["नाव","रेट","प्रमाण","एकूण"]):
            self.tree.heading(c, text=t)
            self.tree.column(c, anchor="center", width=150)
        self.tree.pack(fill="both", expand=True)

        bottom = ttk.Frame(self, padding=8)
        bottom.pack(fill="x")

        ttk.Button(bottom, text="काढा", command=self.remove_selected).pack(side="left", padx=5)
        ttk.Button(bottom, text="साफ करा", command=self.clear_cart).pack(side="left", padx=5)
        ttk.Button(bottom, text="बिल सेव", command=self.save_bill).pack(side="left", padx=5)
        ttk.Button(bottom, text="WhatsApp बिल", command=self.send_whatsapp).pack(side="left", padx=5)

        self.total_var = tk.StringVar(value="0.00")
        ttk.Label(bottom, text="एकूण: ₹").pack(side="right")
        ttk.Label(bottom, textvariable=self.total_var, font=("Segoe UI", 12, "bold")).pack(side="right")

    def update_suggestions(self, e=None):
        q = self.search_var.get().strip()
        self.suggest.delete(0, tk.END)
        if not q: return
        for name in self.items:
            if q in name:
                self.suggest.insert(tk.END, name)
        if q in self.items:
            self.rate_var.set(self.items[q])
            self.show_image(q)

    def pick_suggestion(self, e=None):
        sel = self.suggest.curselection()
        if not sel: return
        name = self.suggest.get(sel[0])
        self.search_var.set(name)
        self.rate_var.set(self.items.get(name, 0))
        self.show_image(name)

    def show_image(self, item):
        img_path = os.path.join(IMAGES_DIR, f"{item}.jpg")
        if os.path.exists(img_path):
            img = Image.open(img_path).resize((180,120))
            self.tk_img = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.tk_img, text="")
        else:
            self.image_label.config(text="(फोटो उपलब्ध नाही)", image="")

    def add_to_cart(self):
        name = self.search_var.get().strip()
        if not name: return
        try:
            rate = float(self.rate_var.get())
            qty = float(self.qty_var.get())
        except:
            return messagebox.showerror("त्रुटी","रेट किंवा प्रमाण चुकीचे आहे.")
        total = rate * qty
        self.cart.append({"name":name,"rate":rate,"qty":qty,"total":total})
        self.tree.insert("", tk.END, values=(name,rate,qty,total))
        self.refresh_totals()
        self.qty_var.set("1")

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel: return
        idx = self.tree.index(sel[0])
        self.tree.delete(sel[0])
        self.cart.pop(idx)
        self.refresh_totals()

    def clear_cart(self):
        self.tree.delete(*self.tree.get_children())
        self.cart.clear()
        self.refresh_totals()

    def refresh_totals(self):
        tot = sum(x["total"] for x in self.cart)
        self.total_var.set(f"{tot:.2f}")

    def add_customer(self):
        win = tk.Toplevel(self)
        win.title("नवीन ग्राहक")
        ttk.Label(win, text="नाव:").grid(row=0, column=0)
        name = tk.StringVar(); ttk.Entry(win, textvariable=name).grid(row=0, column=1)
        ttk.Label(win, text="मोबाईल:").grid(row=1, column=0)
        mob = tk.StringVar(); ttk.Entry(win, textvariable=mob).grid(row=1, column=1)
        def save():
            save_customer(name.get(), mob.get())
            messagebox.showinfo("झाले", "ग्राहक जोडला गेला.")
            win.destroy()
        ttk.Button(win, text="सेव", command=save).grid(row=2, columnspan=2, pady=5)

    def manage_customers(self):
        win = tk.Toplevel(self)
        win.title("ग्राहक यादी")
        df = pd.read_csv(CUSTOMERS_FILE)
        tree = ttk.Treeview(win, columns=("नाव","मोबाईल"), show="headings")
        tree.pack(fill="both", expand=True)
        for _,r in df.iterrows(): tree.insert("", tk.END, values=(r["name"], r["mobile"]))

    def save_bill(self):
        if not self.cart: return messagebox.showwarning("रिकामी","कार्ट रिकामी आहे.")
        cname = self.cust_name.get().strip()
        cmob = self.cust_mobile.get().strip()
        now = datetime.datetime.now()
        fname = f"{REPORTS_DIR}/Bill_{cname or 'Customer'}_{now.strftime('%Y%m%d_%H%M')}.html"
        total = sum(x["total"] for x in self.cart)
        rows = "".join(f"<tr><td>{i+1}</td><td>{x['name']}</td><td>{x['qty']}</td><td>{x['rate']}</td><td>{x['total']}</td></tr>" for i,x in enumerate(self.cart))
        html = f"""<html><meta charset='utf-8'><h2>श्रीनाथ व्हेजिटेबल अँड फ्रूट्स</h2>
        <div>ग्राहक: {cname} ({cmob})</div>
        <div>दिनांक: {now.strftime('%d-%m-%Y %H:%M')}</div>
        <table border=1><tr><th>क्र.</th><th>आयटम</th><th>प्रमाण</th><th>दर</th><th>एकूण</th></tr>{rows}
        <tr><td colspan=4 align=right><b>एकूण</b></td><td><b>{total:.2f}</b></td></tr></table>
        <p>धन्यवाद!</p></html>"""
        with open(fname,"w",encoding="utf-8") as f:f.write(html)
        webbrowser.open(f"file://{os.path.abspath(fname)}")

    def send_whatsapp(self):
        messagebox.showinfo("WhatsApp","(ही सुविधा पुढील अपडेटमध्ये सक्रिय होईल)")

if __name__ == "__main__":
    app = POSApp()
    app.mainloop()

# © 2026 Pawan Yadav. All rights reserved.
import hmac, json, math, os, queue, random, socket, sys, threading, time, uuid, webbrowser
import tkinter as tk
from http.client import HTTPConnection
from urllib.parse import quote
from tkinter import filedialog, ttk
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen

PORT, CHUNK, EMAIL = 8765, 1 << 20, "yaduvanshi2000pawan@gmail.com"
BG, FG, CYAN, PINK = "#070B1F", "#EAF0FF", "#22E4FF", "#FF3DCB"
def load_pin():
    path = os.path.join(os.path.expanduser("~"), ".neonshareit_pin")
    try:
        with open(path) as f:
            saved = f.read().strip()
        if len(saved) == 6 and saved.isdigit(): return saved
    except OSError: pass
    pin = f"{random.SystemRandom().randrange(10**6):06d}"
    with open(path, "w") as f: f.write(pin)
    return pin

PIN = load_pin()
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
CARD, DIM, VIOLET = "#121735", "#8E9AC4", "#9D6BFF"
SAVE = os.path.join(os.path.expanduser("~"), "Downloads", "NeonShareIt")
outbox, ui, bad = {}, queue.Queue(), {}
jobs, peer = queue.Queue(), None

def call(target, method, path, body=None, size=0):
    conn = HTTPConnection(target[0], PORT, timeout=60, blocksize=CHUNK)
    conn.request(method, path, body, {"X-Pin": target[1], "Content-Length": str(size)})
    r = conn.getresponse()
    if r.status != 200:
        raise OSError("Wrong PIN" if r.status == 403 else f"Error {r.status}")
    return r

def uploader():
    while True:
        target, name, extra = jobs.get()
        try:
            if "path" in extra:
                with open(extra["path"], "rb") as f:
                    call(target, "POST", "/upload?name=" + quote(name), f, os.fstat(f.fileno()).st_size).read()
            else:
                data = extra["text"].encode()
                call(target, "POST", "/text", data, len(data)).read()
            ui.put(("log", "Sent " + name))
        except Exception as e:
            ui.put(("log", f"Not sent: {name} ({e})"))

def fetch(target, item):
    if "text" in item:
        ui.put(("text", item["text"]))
        return
    os.makedirs(SAVE, exist_ok=True)
    path = free_path(item["name"])
    part = path + f".{uuid.uuid4().hex}.part"
    try:
        r = call(target, "GET", "/file?id=" + quote(item["id"]))
        size, got = int(r.headers["Content-Length"]), 0
        with open(part, "wb") as f:
            while data := r.read(CHUNK):
                f.write(data); got += len(data)
        if got != size: raise OSError("Incomplete file")
        os.replace(part, path)
    finally:
        if os.path.exists(part): os.remove(part)
    ui.put(("log", "Received " + os.path.basename(path)))

def poller():
    last = None
    while True:
        target = peer
        if target:
            try:
                for item in json.load(call(target, "GET", "/poll")):
                    fetch(target, item)
                    call(target, "POST", "/ack?id=" + quote(item["id"])).read()
                state = "Connected to " + target[0]
            except Exception as e:
                state = f"Cannot reach {target[0]}: {e}"
            if state != last:
                ui.put(("log", state)); last = state
        else: last = None
        time.sleep(1.5)

def free_path(name):
    name = os.path.basename(name.replace("\\", "/"))
    name = "".join("_" if c in '<>:"|?*' or ord(c) < 32 else c for c in name).strip(". ") or "file"
    stem, ext = os.path.splitext(name)
    path, i = os.path.join(SAVE, name), 1
    while os.path.exists(path):
        path, i = os.path.join(SAVE, f"{stem} ({i}){ext}"), i + 1
    return path

class H(BaseHTTPRequestHandler):
    timeout = 60
    def log_message(self, *a): pass

    def ok(self):
        ip = self.client_address[0]
        if bad.get(ip, 0) < 10 and hmac.compare_digest(self.headers.get("X-Pin", "").encode(), PIN.encode()):
            bad.pop(ip, None); return True
        bad[ip] = bad.get(ip, 0) + 1
        self.send_error(403); return False

    def reply(self, data):
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers(); self.wfile.write(raw)

    def query(self, key):
        return parse_qs(urlparse(self.path).query).get(key, [""])[0]

    def do_GET(self):
        if not self.ok(): return
        if self.path == "/poll":
            return self.reply([{k: v for k, v in i.items() if k != "path"} for i in list(outbox.values())])
        item = outbox.get(self.query("id"))
        if not item or "path" not in item: return self.send_error(404)
        with open(item["path"], "rb") as f:
            self.send_response(200)
            self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
            self.end_headers()
            while data := f.read(CHUNK): self.wfile.write(data)

    def do_POST(self):
        if not self.ok(): return
        route = urlparse(self.path).path
        size = int(self.headers.get("Content-Length") or 0)
        if route == "/ack":
            item = outbox.pop(self.query("id"), None)
            if item: ui.put(("log", "Delivered: " + item["name"]))
        elif route == "/text":
            ui.put(("text", self.rfile.read(size).decode("utf-8", "replace")))
        elif route == "/upload":
            os.makedirs(SAVE, exist_ok=True)
            path, left, start = free_path(self.query("name")), size, time.time()
            part = path + f".{uuid.uuid4().hex}.part"
            try:
                with open(part, "wb") as f:
                    while left:
                        data = self.rfile.read(min(CHUNK, left))
                        if not data: raise ConnectionError("Transfer stopped")
                        f.write(data); left -= len(data)
                os.replace(part, path)
            finally:
                if os.path.exists(part): os.remove(part)
            speed = size / 1e6 / max(time.time() - start, .001)
            ui.put(("log", f"Received {os.path.basename(path)} ({speed:.1f} MB/s)"))
        self.reply({"ok": True})

def addresses():
    found = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80)); found.append(s.getsockname()[0])
    except OSError: pass
    try: found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: pass
    return [a for a in dict.fromkeys(found) if not a.startswith("127.")]

def push(name, **extra):
    if peer:
        jobs.put((peer, name, extra))
        return log("Sending: " + name)
    key = uuid.uuid4().hex
    outbox[key] = {"id": key, "name": name, **extra}
    log("Waiting for the other device: " + name)

def log(line):
    box.insert(0, line)

def send_files():
    for p in filedialog.askopenfilenames():
        push(os.path.basename(p), path=p)

def send_text():
    t = entry.get("1.0", "end-1c")
    if t:
        push("text", text=t); entry.delete("1.0", "end")

def send_clipboard():
    try: push("clipboard text", text=root.clipboard_get())
    except tk.TclError: log("Clipboard has no text")

def open_folder():
    os.makedirs(SAVE, exist_ok=True)
    os.startfile(SAVE) if os.name == "nt" else webbrowser.open("file://" + SAVE)

def pump():
    while not ui.empty():
        kind, value = ui.get()
        if kind == "text":
            root.clipboard_clear(); root.clipboard_append(value)
            entry.delete("1.0", "end"); entry.insert("1.0", value)
            log("Text received and copied to clipboard")
        else: log(value)
    root.after(200, pump)

def button(parent, label, cmd, color=CYAN):
    b = tk.Button(parent, text=label, command=cmd, bg=color, fg=BG, activebackground=FG, relief="flat",
                  bd=0, padx=14, pady=8, cursor="hand2", font=("Segoe UI Semibold", 10))
    b.bind("<Enter>", lambda e: b.config(bg=FG)); b.bind("<Leave>", lambda e: b.config(bg=color))
    b.pack(side="left", padx=4, pady=4)

def bits(s):
    return " ".join(f"{b:08b}" for b in s.encode())

ABOUT = f"""Pawan Yadav
Senior AI/ML Engineer at Virenxia
I build LLM, RAG and agentic AI systems, from multi-tenant knowledge search to farmer-facing assistants.

ABOUT MYSELF
I am Pawan Yadav, based in Noida, Uttar Pradesh. I did my B.Tech in Shimla and my master’s at Gautam Buddha University (GBU), Greater Noida. I love coding and I am curious about exploring space.

Cricket: I like playing cricket as much as watching it. My idols are MS Dhoni and Mitchell Starc.
Coding and space: Building things with code is what I enjoy, and space is what I want to keep exploring.

My love
“Voyager 1 is so far away, and so are you. Still, I keep listening for your signal.”
“Some stars are too far to touch, never too far to love.”
“Distance is only space, and I have always loved exploring space.”
{bits("I love you Palak")}
{bits("❤️Pawan love Palak❤️")}

EXPERIENCE
Senior AI/ML Engineer, Virenxia: Nov 2026 to present. AI chatbot for farmers in AgriTMS and backend for a disaster early warning system.
Junior AI/ML Engineer, In2IT Global Services: Jun 2025 to Nov 2026. Multi-tenant RAG platform, a chatbot for HSRC (South Africa) supporting 500+ concurrent users, and a multi-agent ITSM Copilot.
Junior Data Scientist, Westin Infocom: Oct 2023 to Dec 2024. EDA, machine learning models, dashboards and a face recognition prototype.
Data Science and ML Intern, Ducat India: Mar 2023 to Oct 2023. End-to-end machine learning projects.

RESEARCH PAPER
Prompt-Driven Tool-Calling for Lightweight Open-Source LLMs: AIS2C2, June 2026, pp. 493–497. About 80–85% tool-calling success without fine-tuning.

PROJECTS
AgriTMS agricultural intelligence: Ongoing. LLM and RAG assistant with disaster alerts.
ITSM Copilot: Multi-agent incident management on Llama 8B.
Multi-VM knowledge retrieval: FAISS, Hugging Face and FastAPI with admin approval.
Cybersecurity threat classification: Random Forest and SVM on CICIDS2017.
Smart face recognition attendance: OpenCV, PCA, Logistic Regression and Tkinter.

SKILLS AND EDUCATION
Python, SQL, Java, PyTorch, TensorFlow, LangChain, LangGraph, FastAPI, FAISS, ChromaDB, Docker, AWS
M.Tech, AI and Robotics: Gautam Buddha University, 2024 to 2026, 83.1%
B.Tech, Computer Science: APG Shimla University, 2019 to 2023, CGPA 8.45

© 2026 All rights reserved by Pawan Yadav"""

LINKS = {"GitHub": "https://github.com/2000pawan/2000pawan", "Twitter": "https://twitter.com/2000pawanyadav",
 "LinkedIn": "https://linkedin.com/in/2000pawanyadav", "Instagram": "https://instagram.com/vayu_pawan22",
 "HackerRank": "https://www.hackerrank.com/profile/yaduvanshi2000", "LeetCode": "https://www.leetcode.com/2000pawan",
 "Linktree": "https://linktr.ee/2000yadav22", "Medium": "https://medium.com/@2000pawan", "DEV": "https://dev.to/2000pawan",
 "GeeksforGeeks": "https://www.geeksforgeeks.org/profile/2000pawanyadav",
 "Paper": "https://www.aiscindia.co.in/wp-content/uploads/2026/06/ilovepdf_merged-4.pdf",
 "Crop Predictions": "https://github.com/2000pawan/Crop-Predictions",
 "RAG LLM": "https://github.com/2000pawan/Rag_Based_LLM_Model",
 "Twitter sentiment": "https://github.com/2000pawan/twitter-sentiment"}

def contact(page):
    items = list(LINKS.items())
    for i in range(0, len(items), 5):
        row = tk.Frame(page, bg=BG); row.pack()
        for label, url in items[i:i + 5]:
            button(row, label, lambda u=url: webbrowser.open(u), PINK)
    form = tk.Frame(page, bg=BG); form.pack(fill="x", padx=8)
    fields = []
    for i, label in enumerate(("Your name", "Your email", "Message")):
        tk.Label(form, text=label, bg=BG, fg=FG).grid(row=i, column=0, sticky="w")
        e = tk.Entry(form); e.grid(row=i, column=1, sticky="ew", pady=2); fields.append(e)
    form.columnconfigure(1, weight=1)
    status = tk.Label(page, bg=BG, fg=CYAN)
    def send():
        name, mail, msg = (f.get().strip() for f in fields)
        if not (name and "@" in mail and msg):
            return status.config(text="Enter your name, a valid email and a message")
        status.config(text="Sending…")
        def work():
            body = json.dumps({"name": name, "email": mail, "message": msg, "_subject": "NeonShareIt message"}).encode()
            req = Request(f"https://formsubmit.co/ajax/{EMAIL}", body, {"Content-Type": "application/json",
                "Accept": "application/json", "Origin": "https://github.com",
                "Referer": "https://github.com/2000pawan/NeonShareIt", "User-Agent": "NeonShareIt"})
            try:
                with urlopen(req, timeout=15) as r: done = str(json.load(r).get("success")) == "true"
            except Exception: done = False
            ui.put(("log", "Message sent" if done else "Could not send message. Use Email me directly."))
            ui.put(("log", "Contact form finished"))
        threading.Thread(target=work, daemon=True).start()
        status.config(text="Result appears in the Share tab")
    row = tk.Frame(page, bg=BG); row.pack()
    button(row, "Send message", send)
    button(row, "Email me directly", lambda: webbrowser.open("mailto:" + EMAIL), PINK)
    status.pack()

def load_photo():
    try:
        from PIL import Image, ImageDraw, ImageOps, ImageTk
        img = ImageOps.exif_transpose(Image.open(os.path.join(HERE, "me.jpg"))).convert("RGB")
        img = ImageOps.fit(img, (160, 160), centering=(0.5, 0.35))
        mask = Image.new("L", (640, 640), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 639, 639), fill=255)
        img.putalpha(mask.resize((160, 160)))
        return ImageTk.PhotoImage(img)
    except Exception:
        return None

def about(page):
    c = tk.Canvas(page, bg=BG, highlightthickness=0)
    scroll = ttk.Scrollbar(page, command=c.yview)
    c.config(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y"); c.pack(side="left", fill="both", expand=True)
    photo = load_photo()
    form = tk.Frame(c, bg=CARD, padx=8, pady=8)
    contact(form)
    for w in form.winfo_children():
        w.config(bg=CARD)
        for child in w.winfo_children():
            if isinstance(child, tk.Label): child.config(bg=CARD)
    state = {"w": 0, "angle": 0.0, "stars": []}

    def draw(event):
        if event.width == state["w"]: return
        w = state["w"] = event.width
        c.delete("all")
        mid = w // 2
        rnd = random.Random(7)
        state["stars"] = []
        for i in range(420):
            x, y, r = rnd.randrange(w), rnd.randrange(3200), rnd.choice((1, 1, 1, 2))
            state["stars"].append(c.create_oval(x, y, x + r, y + r, outline="", fill=rnd.choice((FG, DIM, CYAN))))
        for i in range(72):
            c.create_arc(mid - 105, 25, mid + 105, 235, start=i * 5, extent=6, style="arc", width=3,
                         outline=(CYAN, VIOLET, PINK)[i // 24])
        if photo: c.create_image(mid, 130, image=photo)
        else: c.create_text(mid, 130, text="PY", fill=VIOLET, font=("Segoe UI", 40, "bold"))
        c.create_oval(0, 0, 14, 14, fill="#FFD166", outline="", tags="planet")
        parts = ABOUT.split("\n")
        c.create_text(mid, 265, text=parts[0], fill=CYAN, font=("Segoe UI", 26, "bold"))
        c.create_text(mid, 300, text=parts[1], fill=PINK, font=("Segoe UI Semibold", 12))
        c.create_text(mid, 340, text=parts[2], fill=DIM, width=w - 80, justify="center", font=("Segoe UI", 10))
        heads = ("ABOUT MYSELF", "My love", "EXPERIENCE", "RESEARCH PAPER", "PROJECTS", "SKILLS AND EDUCATION")
        cards = []
        for line in parts[3:-1]:
            if line in heads: cards.append([line.capitalize(), []])
            elif cards: cards[-1][1].append(line)
        y = 380
        for n, (head, lines) in enumerate(cards):
            color = (CYAN, PINK, VIOLET, "#7CFFB2", "#FFD166")[n % 5]
            title = c.create_text(40, y + 18, text=head, anchor="nw", fill=color, font=("Segoe UI", 15, "bold"))
            body = c.create_text(40, y + 52, text="\n".join(lines).strip(), anchor="nw", width=w - 80,
                                 fill=FG, font=("Segoe UI", 10))
            bottom = c.bbox(body)[3] + 18
            box = c.create_rectangle(20, y, w - 20, bottom, fill="#0C1028", outline=color)
            c.tag_lower(box, title)
            y = bottom + 16
        c.create_window(mid, y, window=form, anchor="n", width=w - 40)
        form.update_idletasks()
        end = y + form.winfo_reqheight() + 20
        c.create_text(mid, end, text=parts[-1], fill=DIM)
        c.config(scrollregion=(0, 0, w, end + 30))

    def animate():
        if c.winfo_viewable() and state["stars"]:
            state["angle"] += 0.04
            x = state["w"] // 2 + 105 * math.cos(state["angle"])
            y = 130 + 105 * math.sin(state["angle"])
            c.coords("planet", x - 7, y - 7, x + 7, y + 7)
            for star in random.sample(state["stars"], 12):
                c.itemconfig(star, fill=random.choice((FG, DIM, BG, CYAN)))
        c.after(50, animate)

    def wheel(e):
        c.yview_scroll(-1 if (e.delta > 0 or e.num == 4) else 1, "units")
    c.bind("<Configure>", draw)
    c.bind("<Enter>", lambda e: [c.bind_all(k, wheel) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
    c.bind("<Leave>", lambda e: [c.unbind_all(k) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
    c.config(yscrollincrement=30)
    animate()

root = tk.Tk()
root.title("NeonShareIt"); root.geometry("760x760"); root.minsize(640, 600); root.configure(bg=BG)
try: root.iconbitmap(os.path.join(HERE, "neon.ico"))
except tk.TclError: pass
style = ttk.Style(); style.theme_use("clam")
style.configure("TNotebook", background=BG, borderwidth=0)
style.configure("TNotebook.Tab", background=CARD, foreground=DIM, padding=(24, 9), font=("Segoe UI Semibold", 11), borderwidth=0)
style.map("TNotebook.Tab", background=[("selected", VIOLET)], foreground=[("selected", BG)])
tabs = ttk.Notebook(root); tabs.pack(fill="both", expand=True)
share, info = tk.Frame(tabs, bg=BG), tk.Frame(tabs, bg=BG)
tabs.add(share, text="Share"); tabs.add(info, text="About me")
top = tk.Frame(share, bg=CARD, pady=14); top.pack(fill="x", padx=16, pady=14)
for title, value, color in (("Laptop IP", ", ".join(addresses()) or "Connect to Wi-Fi", CYAN), ("PIN", PIN, PINK)):
    col = tk.Frame(top, bg=CARD); col.pack(side="left", expand=True)
    tk.Label(col, text=title, bg=CARD, fg=DIM).pack()
    tk.Label(col, text=value, bg=CARD, fg=color, font=("Segoe UI", 20, "bold")).pack()
join = tk.Frame(share, bg=BG); join.pack(pady=(0, 10))
fields = []
for title, width in (("Other device IP", 16), ("PIN", 8)):
    tk.Label(join, text=title, bg=BG, fg=DIM).pack(side="left", padx=4)
    e = tk.Entry(join, width=width, bg=CARD, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 12))
    e.pack(side="left", padx=4, ipady=4); fields.append(e)
def connect():
    global peer
    ip, code = (f.get().strip() for f in fields)
    peer = (ip, code) if ip and code else None
    log("Connecting…" if peer else "Enter the IP and PIN")
def disconnect():
    global peer
    peer = None; log("Disconnected. Others can connect to this laptop.")
button(join, "Connect", connect); button(join, "Disconnect", disconnect, DIM)
hero = tk.Button(share, text="↑  Send files", command=send_files, bg=VIOLET, fg=BG, activebackground=PINK,
                 relief="flat", cursor="hand2", font=("Segoe UI", 20, "bold"), pady=18)
hero.pack(fill="x", padx=16)
entry = tk.Text(share, height=5, wrap="word", bg=CARD, fg=FG, insertbackground=FG, relief="flat", padx=12, pady=10,
                font=("Segoe UI", 11)); entry.pack(fill="x", padx=16, pady=(14, 4))
row = tk.Frame(share, bg=BG); row.pack()
button(row, "Send text", send_text, PINK); button(row, "Send clipboard", send_clipboard)
button(row, "Open folder", open_folder, VIOLET); button(row, "Exit app", root.destroy, DIM)
tk.Label(share, text="© 2026 All rights reserved by Pawan Yadav", bg=BG, fg=DIM).pack(side="bottom", pady=6)
box = tk.Listbox(share, bg=CARD, fg=FG, bd=0, highlightthickness=0, font=("Segoe UI", 10)); box.pack(fill="both", expand=True, padx=16, pady=8)
root.protocol("WM_DELETE_WINDOW", root.iconify)
about(info)
try:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
except OSError:
    log(f"Port {PORT} is busy. Close the other NeonShareIt window and reopen.")
for worker in (uploader, poller): threading.Thread(target=worker, daemon=True).start()
pump(); root.mainloop()

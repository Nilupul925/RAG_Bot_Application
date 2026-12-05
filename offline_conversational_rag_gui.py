import ctypes
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

from PIL import Image, ImageDraw, ImageTk

# Sets the folder containing the file as the Working Directory (to locate doc.pdf & RAG module)
BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Windows High-DPI Setting
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def apply_dark_title_bar(window: tk.Tk) -> None:
    """
    The Windows High-DPI setting controls how Windows and individual apps resize text, icons,
    and interface elements on high-resolution or dense displays so they stay readable instead of appearing tiny
    """

    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:
        pass


# Initialize main window
root = tk.Tk()

# The section for loading and resizing images (Pillow)
IMAGES_DIR = BASE_DIR / "images"
IMAGES: dict[str, ImageTk.PhotoImage] = (
    {}
)  # Prevent the image from being erased from memory


def load_image(
    key: str,
    filename: str,
    size: tuple[int, int],
    make_circle: bool = False,
) -> ImageTk.PhotoImage | None:
    """It resizes the image, crops it into a circle if necessary, and stores it in the IMAGES dictionary."""

    path = IMAGES_DIR / filename
    if not path.exists():
        return None  # If the image is missing, the app skips it without crashing.

    img = Image.open(path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)

    if make_circle:
        # Creating a mask that rounds a square shape.
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size[0], size[1]), fill=255)
        img.putalpha(mask)

    photo = ImageTk.PhotoImage(img)
    IMAGES[key] = photo
    return photo


# Load the images
load_image("logo", "logo.jpg", (36, 36), make_circle=True)
load_image("bot", "bot.jpg", (34, 34), make_circle=True)
load_image("user", "user.jpg", (34, 34), make_circle=True)
load_image("banner", "banner.jpg", (460, 150), make_circle=False)

# Logo icon
if IMAGES.get("logo"):
    root.iconphoto(True, IMAGES["logo"])

root.title("Conversational RAG System")
root.geometry("900x600")
root.configure(bg="#0B0F19")

apply_dark_title_bar(root)

# Left sidebar
sidebar = tk.Frame(root, bg="#111726", width=240)
sidebar.pack(side="left", fill="y")
# pack_propagate(False) avoid the changing of sidebar
sidebar.pack_propagate(False)

brand_frame = tk.Frame(sidebar, bg="#111726")
brand_frame.pack(fill="x", padx=15, pady=(20, 10))

if IMAGES.get("logo"):
    tk.Label(brand_frame, image=IMAGES["logo"], bg="#111726", bd=0).pack(
        side="left", padx=(0, 10)
    )

tk.Label(
    brand_frame,
    text="RAG-BOT",
    font=("Segoe UI", 13, "bold"),
    fg="#22D3EE",
    bg="#111726",
).pack(side="left")

# Status shower (Ready / Thinking...)
status_label = tk.Label(
    sidebar,
    text="● Loading RAG Model...",
    font=("Segoe UI", 9, "bold"),
    fg="#10B981",
    bg="#111726",
)
status_label.pack(pady=(0, 15), padx=15, anchor="w")

# "New Session" Button
new_session_btn = tk.Button(
    sidebar,
    text="New Session",
    command=lambda: create_new_session(),
    bg="#4F46E5",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    bd=0,
    pady=8,
    cursor="hand2",
)
new_session_btn.pack(fill="x", padx=15, pady=(0, 12))

# The frame that displays the session buttons
tk.Label(
    sidebar,
    text="ACTIVE SESSIONS",
    font=("Segoe UI", 8, "bold"),
    fg="#64748B",
    bg="#111726",
).pack(anchor="w", padx=15, pady=(5, 4))

session_list_frame = tk.Frame(sidebar, bg="#111726")
session_list_frame.pack(fill="both", expand=True, padx=15)

# Right side belong to main panel
tk.Frame(root, bg="#243049", width=1).pack(side="left", fill="y")
main_pane = tk.Frame(root, bg="#0E1320")
main_pane.pack(side="left", fill="both", expand=True)

# Chat Box and Message sending part
# chat Bubble area
chat_viewport = tk.Frame(main_pane, bg="#0E1320")
chat_viewport.pack(fill="both", expand=True)

chat_canvas = tk.Canvas(chat_viewport, bg="#0E1320", bd=0, highlightthickness=0)
scrollbar = ttk.Scrollbar(chat_viewport, orient="vertical", command=chat_canvas.yview)
chat_canvas.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
chat_canvas.pack(side="left", fill="both", expand=True)

# All message bubbles are packed inside this `chat_inner` frame.
chat_inner = tk.Frame(chat_canvas, bg="#0E1320")
chat_window_id = chat_canvas.create_window((0, 0), window=chat_inner, anchor="nw")


def on_inner_configure(_event) -> None:
    """When a new message arrives, it updates the scrollable height (scrollregion)."""

    chat_canvas.configure(scrollregion=chat_canvas.bbox("all"))


def on_canvas_configure(event) -> None:
    """When the window width changes, `chat_inner` will also adjust to that same width."""

    chat_canvas.itemconfigure(chat_window_id, width=event.width)


def on_mousewheel(event) -> None:
    """Scrolling the chat using the mouse wheel."""

    chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


chat_inner.bind("<Configure>", on_inner_configure)
chat_canvas.bind("<Configure>", on_canvas_configure)
chat_canvas.bind_all("<MouseWheel>", on_mousewheel)

# Input composer (Used to send messages)
tk.Frame(main_pane, bg="#243049", height=1).pack(fill="x")

input_outer = tk.Frame(main_pane, bg="#111726", pady=12, padx=16)
input_outer.pack(fill="x")

input_border = tk.Frame(input_outer, bg="#2E3D5C", padx=1, pady=1)
input_border.pack(side="left", fill="x", expand=True, padx=(0, 10))

user_entry = tk.Entry(
    input_border,
    bg="#172033",
    fg="#F1F5F9",
    insertbackground="#22D3EE",
    font=("Segoe UI", 11),
    bd=0,
)
user_entry.pack(fill="both", ipady=8, ipadx=10)

user_entry.bind("<FocusIn>", lambda _e: input_border.configure(bg="#22D3EE"))
user_entry.bind("<FocusOut>", lambda _e: input_border.configure(bg="#2E3D5C"))

# Dummy thread of Queues and Background Worker
task_queue: queue.Queue[str] = queue.Queue()  # User -> Worker (send the question)
answer_queue: queue.Queue[str] = queue.Queue()  # Worker -> User (received the answer)

rag_backend = None
backend_ready = False

current_session_id = "001"
session_order = ["001"]

# The place where messages are stored for every session
session_records: dict[str, list[dict]] = {"001": []}


def worker_loop() -> None:
    """An AI Worker that runs continuously on a separate background thread."""

    global rag_backend
    while True:
        # waits until a new task arrives in the task_queue.
        task = task_queue.get()
        kind = task[0]

        # 1. As soon as the app starts, it imports the RAG script.
        if kind == "init":
            try:
                import offline_conversational_rag_application as backend

                rag_backend = backend
                device = getattr(backend, "DEVICE", "CPU").upper()
                answer_queue.put(("init_ok", device))
            except Exception:
                answer_queue.put(("init_err", traceback.format_exc()))

        # 2. When a user asks a question, the RAG chain is invoked.
        elif kind == "query":
            sid, question = task[1], task[2]
            try:
                response = rag_backend.conversational_rag_chain.invoke(
                    {"input": question},
                    config={"configurable": {"session_id": sid}},
                )
                answer = str(
                    response.get("answer", "An answer could not be found.")
                ).strip()

                # Extracting sources (page numbers and text) from the context
                sources = []
                for doc in response.get("context", []) or []:
                    meta = getattr(doc, "metadata", {}) or {}
                    # Since the page number starts from 0, we add 1.
                    raw_page = meta.get("page", 0)
                    page_num = (
                        str(int(raw_page) + 1)
                        if isinstance(raw_page, int)
                        else str(raw_page)
                    )
                    sources.append(
                        {
                            "page": page_num,
                            "source": os.path.basename(
                                str(meta.get("source", "doc.pdf"))
                            ),
                            "content": str(getattr(doc, "page_content", "")).strip(),
                        }
                    )

                # The list of sources is being sent to the UI along with the answer.
                answer_queue.put(("query_ok", sid, answer, sources))
            except Exception:
                answer_queue.put(("query_err", traceback.format_exc()))


# Starting the background thread (since `daemon=True`, the thread also closes when the window is closed)
worker_thread = threading.Thread(target=worker_loop, daemon=True)
worker_thread.start()


def poll_answer_queue() -> None:
    """It checks the `answer_queue` every 50ms to see if a response has arrived."""

    global backend_ready
    try:
        while True:
            msg = answer_queue.get_nowait()
            kind = msg[0]

            if kind == "init_ok":
                device = msg[1]
                backend_ready = True
                status_label.configure(text=f"● Ready ({device})", fg="#10B981")
                send_btn.configure(state="normal", text="Send", bg="#4F46E5")
                add_bubble(
                    "RAG-BOT",
                    "I am an inteligent chatbot. How can i assists you ☺️",
                    is_user=False,
                )

            elif kind == "init_err":
                status_label.configure(text="● Load Failed", fg="#EF4444")
                add_bubble(
                    "System Error",
                    f"The RAG backend failed to load :\n{msg[1][-400:]}",
                    is_user=False,
                )

            elif kind == "query_ok":
                sid, answer, sources = msg[1], msg[2], msg[3]
                session_records.setdefault(sid, []).append(
                    {
                        "sender": "RAG-BOT",
                        "text": answer,
                        "is_user": False,
                        "sources": sources,
                    }
                )
                if sid == current_session_id:
                    add_bubble("RAG-BOT", answer, is_user=False, sources=sources)
                render_session_list()
                send_btn.configure(state="normal", text="Send", bg="#4F46E5")
                status_label.configure(text="● Ready", fg="#10B981")

            elif kind == "query_err":
                add_bubble(
                    "System Error",
                    f"An error occurred while generating the response:\n{msg[1][-300:]}",
                    is_user=False,
                )
                send_btn.configure(state="normal", text="Send", bg="#4F46E5")
                status_label.configure(text="● Error", fg="#EF4444")
    except queue.Empty:
        pass  # If there is a `queue.Empty` error occurs, pass it.

    # call this function again after in 50ms.
    root.after(50, poll_answer_queue)


# Popup window for showing the source pages
def open_sources_modal(sources: list[dict[str, str]]) -> None:
    """A popup window displaying the retrieved PDF chunks."""

    modal = tk.Toplevel(root)
    modal.title("Retrieved PDF Sources")
    modal.geometry("650x480")
    modal.configure(bg="#0B0F19")
    apply_dark_title_bar(modal)

    tk.Label(
        modal,
        text=f"Excerpts taken from the PDF ({len(sources)} chunks)",
        font=("Segoe UI", 11, "bold"),
        fg="#22D3EE",
        bg="#0B0F19",
    ).pack(anchor="w", padx=16, pady=(14, 8))

    # Text Box + Scrollbar
    frame = tk.Frame(modal, bg="#0B0F19")
    frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    txt = tk.Text(
        frame,
        wrap="word",
        bg="#151D2F",
        fg="#E2E8F0",
        font=("Segoe UI", 9),
        bd=0,
        padx=12,
        pady=12,
    )
    sb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    txt.pack(side="left", fill="both", expand=True)

    txt.tag_configure("hdr", foreground="#38BDF8", font=("Segoe UI", 10, "bold"))

    for i, src in enumerate(sources, start=1):
        if i > 1:
            txt.insert("end", "\n" + "─" * 55 + "\n\n")
        txt.insert(
            "end", f"Chunk #{i}  •  {src['source']}  •  Page {src['page']}\n", "hdr"
        )
        txt.insert("end", src["content"] + "\n")

    txt.configure(state="disabled")


# It allow to copy the AI answer
def copy_to_clipboard(text: str, btn: tk.Button) -> None:
    """It copies the bot's response to the clipboard and temporarily changes the button's text."""

    root.clipboard_clear()
    root.clipboard_append(text)
    root.update()

    # Change copy button
    btn.configure(text="Copied ✓", fg="#10B981")
    root.after(
        1500, lambda: btn.winfo_exists() and btn.configure(text="Copy", fg="#E2E8F0")
    )


# Chat Bubbles function
def add_bubble(
    sender: str,
    text: str,
    is_user: bool,
    sources: list[dict[str, str]] | None = None,
) -> None:
    """Creates a separate chat bubble for the user or bot."""

    time_now = datetime.now().strftime("%H:%M")

    # Total raw frame
    row = tk.Frame(chat_inner, bg="#0E1320")
    row.pack(fill="x", padx=20, pady=8)

    # "Right" for User, "Left" for Bot
    align = "right" if is_user else "left"
    anchor = "e" if is_user else "w"
    bubble_bg = "#2D3A8C" if is_user else "#171F32"
    border_col = "#4F46E5" if is_user else "#263554"

    group = tk.Frame(row, bg="#0E1320")
    group.pack(side=align, anchor=anchor)

    # If it's a user, the avatar is on the right; if it's a bot, the avatar is on the left.
    avatar_key = "user" if is_user else "bot"
    if IMAGES.get(avatar_key):
        tk.Label(
            group,
            image=IMAGES[avatar_key],
            bg="#0E1320",
            bd=0,
        ).pack(
            side=align,
            anchor="n",
            padx=(10, 0) if is_user else (0, 10),
            pady=(16, 0),
        )

    col = tk.Frame(group, bg="#0E1320")
    col.pack(side=align, anchor=anchor)

    tk.Label(
        col,
        text=f"{sender}  •  {time_now}",
        font=("Segoe UI", 8),
        fg="#64748B",
        bg="#0E1320",
    ).pack(anchor=anchor, padx=4, pady=(0, 3))

    # Bubble with border
    bubble = tk.Frame(
        col,
        bg=bubble_bg,
        highlightbackground=border_col,
        highlightthickness=1,
        padx=14,
        pady=10,
    )
    bubble.pack(anchor=anchor)

    # wrap message
    tk.Label(
        bubble,
        text=text,
        font=("Segoe UI", 10),
        fg="#F1F5F9",
        bg=bubble_bg,
        justify="left",
        wraplength=460,
    ).pack(anchor="w")

    if not is_user:
        footer = tk.Frame(col, bg="#0E1320")
        footer.pack(anchor="w", pady=(5, 0), padx=4)

        # 1. If sources are available, the page numbers and the 'View Sources' button are displayed.
        if sources:
            pages = list(dict.fromkeys(s["page"] for s in sources))
            page_text = ", ".join(f"p.{p}" for p in pages)

            tk.Label(
                footer,
                text=f"📄 {sources[0]['source']} ({page_text})",
                font=("Segoe UI", 8, "bold"),
                fg="#38BDF8",
                bg="#0E1320",
            ).pack(side="left", padx=(0, 10))

            tk.Button(
                footer,
                text="View Sources",
                command=lambda s=sources: open_sources_modal(s),
                bg="#1E293B",
                fg="#E2E8F0",
                font=("Segoe UI", 8),
                bd=0,
                padx=8,
                pady=2,
                cursor="hand2",
            ).pack(side="left", padx=(0, 6))

        # 2. A 'Copy' button is displayed for every bot response.
        copy_btn = tk.Button(
            footer,
            text="Copy",
            bg="#1E293B",
            fg="#E2E8F0",
            font=("Segoe UI", 8),
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
        )
        copy_btn.configure(command=lambda t=text, b=copy_btn: copy_to_clipboard(t, b))
        copy_btn.pack(side="left")

    # scrolling
    root.update_idletasks()
    chat_canvas.yview_moveto(1.0)


# Button handlings
def send_message(_event=None) -> None:
    """work when click the send_btn"""

    # If an answer is already being prepared, it will not be allowed to send another one.
    if not backend_ready or send_btn.cget("state") == "disabled":
        return

    question = user_entry.get().strip()

    if not question:
        return  # btn not work with empty input

    user_entry.delete(0, "end")  # Clear the input after btn click

    # Remove welcome banner when first msg
    if len(session_records[current_session_id]) == 0:
        for child in chat_inner.winfo_children():
            child.destroy()

    session_records[current_session_id].append(
        {"sender": "You", "text": question, "is_user": True, "sources": None}
    )
    add_bubble("You", question, is_user=True)
    render_session_list()

    # 1. Set the status to "Thinking..." so the user can see it, and disable the Send button.
    send_btn.configure(state="disabled", text="Wait...", bg="#334155")
    status_label.configure(text="● Thinking...", fg="#F59E0B")
    task_queue.put(("query", current_session_id, question))

    # 2. Instead of calling the AI ​​directly, the question is added to the task_queue.
    task_queue.put(question)


def clear_chat() -> None:
    session_records[current_session_id] = []
    if rag_backend is not None:
        rag_backend.get_session_history(current_session_id).clear()
    render_current_session()
    render_session_list()


# Message Export function
def export_chat() -> None:
    """It will save the messages from the current session as an .md file."""

    records = session_records.get(current_session_id, [])
    if not records:
        status_label.configure(text="● Nothing to export", fg="#F59E0B")
        return

    # Opens the Windows dialog to select the save location.
    file_path = filedialog.asksaveasfilename(
        parent=root,
        title="Export Conversation",
        defaultextension=".md",
        initialfile=f"rag_session_{current_session_id}.md",
        filetypes=[("Markdown Files", "*.md"), ("Text Files", "*.txt")],
    )
    if not file_path:
        return

    # Constructing Markdown text
    lines = [
        f"# RAG Chat-Bot — Session : {current_session_id}",
        f"_Exported on {datetime.now().strftime('%Y-%m-%d %H:%M')}_",
        "",
    ]

    for rec in records:
        lines.append(f"### {rec['sender']}")
        lines.append(rec["text"])

        # If there are sources (with page numbers), I will add those below as well.
        sources = rec.get("sources")
        if sources:
            pages = ", ".join(dict.fromkeys(f"p.{s['page']}" for s in sources))
            lines.append(f"\n> Sources: {sources[0]['source']} ({pages})")

        lines.append("")

    # Save using UTF-8
    Path(file_path).write_text("\n".join(lines), encoding="utf-8")
    status_label.configure(text="● Exported Complete", fg="#22D3EE")


# Message send button
send_btn = tk.Button(
    input_outer,
    text="Loading...",
    command=send_message,
    bg="#334155",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    bd=0,
    padx=20,
    pady=8,
    state="disabled",
    cursor="hand2",
)
send_btn.pack(side="right")
# Bind message sending to when Enter press
user_entry.bind("<Return>", send_message)


def render_session_list() -> None:
    """It redraws the Session buttons and Delete (✕) buttons in the sidebar."""

    for child in session_list_frame.winfo_children():
        child.destroy()

    for sid in session_order:
        is_active = sid == current_session_id
        msg_count = len(session_records.get(sid, []))
        row_bg = "#1B2742" if is_active else "#111726"

        row = tk.Frame(session_list_frame, bg=row_bg)
        row.pack(fill="x", pady=2)

        # session btn
        btn = tk.Button(
            row,
            text=f"Session : {sid}  ({msg_count})",
            command=lambda s=sid: switch_session(s),
            bg=row_bg,
            fg="#22D3EE" if is_active else "#CBD5E1",
            activebackground="#1B2742",
            activeforeground="#22D3EE",
            font=("Segoe UI", 9, "bold" if is_active else "normal"),
            anchor="w",
            bd=0,
            padx=10,
            pady=7,
            cursor="hand2",
        )
        btn.pack(side="left", fill="x", expand=True)

        # delete btn
        del_btn = tk.Button(
            row,
            text="✕",
            command=lambda s=sid: delete_session(s),
            bg=row_bg,
            fg="#64748B",
            activebackground="#EF4444",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            bd=0,
            padx=8,
            pady=7,
            cursor="hand2",
        )
        del_btn.pack(side="right")


def render_current_session() -> None:
    """If the messages in the currently selected session are empty, the welcome banner is displayed."""

    for child in chat_inner.winfo_children():
        child.destroy()

    records = session_records.get(current_session_id, [])
    if not records:
        # If there are no messages, the Welcome Banner is displayed in the center.
        welcome = tk.Frame(chat_inner, bg="#0E1320")
        welcome.pack(expand=True, pady=50)

        if IMAGES.get("banner"):
            tk.Label(welcome, image=IMAGES["banner"], bg="#0E1320", bd=0).pack(
                pady=(0, 16)
            )

        tk.Label(
            welcome,
            text="Welcome to RAG Chat-Bot",
            font=("Segoe UI", 16, "bold"),
            fg="#F1F5F9",
            bg="#0E1320",
        ).pack()

        tk.Label(
            welcome,
            text="Ask any question about given data source.\nBelow to start the conversation.💬",
            font=("Segoe UI", 10),
            fg="#94A3B8",
            bg="#0E1320",
        ).pack(pady=(6, 0))
        return

    for rec in records:
        add_bubble(
            rec["sender"],
            rec["text"],
            is_user=rec["is_user"],
            sources=rec.get("sources"),
        )


def switch_session(sid: str) -> None:
    """
    Switching to another session.
    It doesn't let you switch while you are in the middle of formulating an answer.
    """

    global current_session_id
    if send_btn.cget("state") == "disabled" and backend_ready:
        return

    current_session_id = sid
    if rag_backend is not None:
        rag_backend.get_session_history(sid)
    render_session_list()
    render_current_session()


def create_new_session() -> None:
    """Creating a new session number (002, 003...) and switching to it."""

    idx = 1
    while f"{idx:03d}" in session_order:
        idx += 1
    new_sid = f"{idx:03d}"
    session_order.append(new_sid)
    session_records[new_sid] = []
    switch_session(new_sid)


def delete_session(sid: str) -> None:
    """Deletes the selected session from the UI and the RAG backend."""

    global current_session_id
    if send_btn.cget("state") == "disabled" and backend_ready:
        return

    # If only one session remains, it is cleared rather than deleted.
    if len(session_order) == 1:
        clear_chat()
        return

    # 1. Removing from the UI list and messages
    if sid in session_order:
        session_order.remove(sid)
    session_records.pop(sid, None)

    # 2. Removing it from the memory store in the RAG backend as well
    if rag_backend is not None and hasattr(rag_backend, "store"):
        rag_backend.store.pop(sid, None)

    # 3. If the deleted item was the currently open session, it switches to the first remaining one.
    if current_session_id == sid:
        current_session_id = session_order[0]

    render_session_list()
    render_current_session()


# Message export btn
export_btn = tk.Button(
    sidebar,
    text="Export",
    command=export_chat,
    bg="#1E293B",
    fg="#22D3EE",
    font=("Segoe UI", 10),
    bd=0,
    pady=8,
    cursor="hand2",
)
export_btn.pack(fill="x", padx=15, pady=(10, 4))

# Clear btn in sidebar
clear_btn = tk.Button(
    sidebar,
    text="Clear Chat",
    command=clear_chat,
    bg="#1E293B",
    fg="#F1F5F9",
    font=("Segoe UI", 10),
    bd=0,
    pady=8,
    cursor="hand2",
)
clear_btn.pack(fill="x", padx=15, pady=10)

# As soon as the app starts, it instructs the worker thread to load the RAG.
task_queue.put(("init",))

# Starting the loop that checks the answer_queue and call the sessions
root.after(50, poll_answer_queue)
render_current_session()
render_session_list()

root.mainloop()

import queue
import threading
import time
import tkinter as tk
from datetime import datetime

# Initialize main window
root = tk.Tk()
root.title("RAG Chat-Bot")
root.geometry("900x600")
root.configure(bg="#0B0F19")

# Left sidebar
sidebar = tk.Frame(root, bg="#111726", width=240)
sidebar.pack(side="left", fill="y")
# pack_propagate(False) avoid the changing of sidebar
sidebar.pack_propagate(False)

sidebar_title_label = tk.Label(
    sidebar,
    text="Sub Panel",
    font=("Segoe UI", 13, "bold"),
    fg="#22D3EE",
    bg="#111726",
)
sidebar_title_label.pack(pady=(20, 10), padx=15, anchor="w")

# Status shower (Ready / Thinking...)
status_label = tk.Label(
    sidebar,
    text="● Ready",
    font=("Segoe UI", 9, "bold"),
    fg="#10B981",
    bg="#111726",
)
status_label.pack(pady=(0, 15), padx=15, anchor="w")

# Right side belong to main panel
main_pane = tk.Frame(root, bg="#0E1320")
main_pane.pack(side="left", fill="both", expand=True)

# Chat Box and Message sending part
# Chat Display Area
chat_frame = tk.Frame(main_pane, bg="#0E1320")
chat_frame.pack(fill="both", expand=True, padx=15, pady=(15, 10))

# Add an Scrollbar
scrollbar = tk.Scrollbar(chat_frame)
scrollbar.pack(side="right", fill="y")

# Text widget and disable user typing state
chat_box = tk.Text(
    chat_frame,
    bg="#151D2F",
    fg="#E2E8F0",
    font=("Segoe UI", 10),
    wrap="word",  # wrap the words
    bd=0,
    padx=12,
    pady=12,
    state="disabled",
    yscrollcommand=scrollbar.set,
)
chat_box.pack(side="left", fill="both", expand=True)
scrollbar.config(command=chat_box.yview)

# Create tags for both user, sys and bot
chat_box.tag_configure("user_tag", foreground="#38BDF8", font=("Segoe UI", 10, "bold"))
chat_box.tag_configure("bot_tag", foreground="#10B981", font=("Segoe UI", 10, "bold"))
chat_box.tag_configure("sys_tag", foreground="#F59E0B", font=("Segoe UI", 9, "italic"))

# Input area (Used to send messages)
input_frame = tk.Frame(main_pane, bg="#111726", pady=10, padx=15)
input_frame.pack(fill="x")

user_entry = tk.Entry(
    input_frame,
    bg="#172033",
    fg="#F1F5F9",
    insertbackground="#22D3EE",  # Cursor color
    font=("Segoe UI", 11),
    bd=0,
)
user_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))

# Dummy thread of Queues and Background Worker
task_queue: queue.Queue[str] = queue.Queue()  # User -> Worker (send the question)
answer_queue: queue.Queue[str] = queue.Queue()  # Worker -> User (received the answer)


def worker_loop() -> None:
    """An AI Worker that runs continuously on a separate background thread."""

    while True:
        # waits until a new task arrives in the task_queue.
        question = task_queue.get()

        # response = rag_chain.invoke({"input": question})
        time.sleep(3)

        answer = f"(Background Thread answer) : '{question}'"

        # The generated response is added to the `ui_queue` (the `chat_box` itself is not modified directly!).
        answer_queue.put(answer)


# Starting the background thread (since `daemon=True`, the thread also closes when the window is closed)
worker_thread = threading.Thread(target=worker_loop, daemon=True)
worker_thread.start()


def poll_answer_queue() -> None:
    """It checks the `answer_queue` every 50ms to see if a response has arrived."""

    try:
        while True:
            # If there is an answer, it retrieves it; otherwise, a `queue.Empty` error occurs.
            answer = answer_queue.get_nowait()

            # The answer is displayed in the chat box, and the 'Send' button is re-enabled.
            add_message("Bot", answer, "bot_tag")
            send_btn.configure(state="normal", text="Send", bg="#4F46E5")
            status_label.configure(text="● Ready", fg="#10B981")
    except queue.Empty:
        pass  # If there is a `queue.Empty` error occurs, pass it.

    # call this function again after in 50ms.
    root.after(50, poll_answer_queue)


# Button handlings
def send_message(_event=None) -> None:
    """work when click the send_btn"""

    # If an answer is already being prepared, it will not be allowed to send another one.
    if send_btn.cget("state") == "disabled":
        return

    question = user_entry.get().strip()

    if not question:
        return  # btn not work with empty input

    user_entry.delete(0, "end")  # Clear the input after btn click
    add_message("You", question, "user_tag")

    # 1. Set the status to "Thinking..." so the user can see it, and disable the Send button.
    send_btn.configure(state="disabled", text="Wait...", bg="#334155")
    status_label.configure(text="● Thinking...", fg="#F59E0B")

    # 2. Instead of calling the AI ​​directly, the question is added to the task_queue.
    task_queue.put(question)


def add_message(sender: str, text: str, tag: str) -> None:
    """The function that adds a new message to the chat box."""

    time_now = datetime.now().strftime("%H:%M")

    # Set it to 'normal' before writing, and set it back to 'disabled' once finished writing.
    chat_box.configure(state="normal")
    chat_box.insert("end", f"{sender} ({time_now}):\n", tag)
    chat_box.insert("end", f"{text}\n\n")
    chat_box.configure(state="disabled")

    # scrolling all the way to the bottom to see the latest message.
    chat_box.see("end")


def clear_chat() -> None:
    """clearing everything in the chat box."""

    chat_box.configure(state="normal")
    chat_box.delete("1.0", "end")
    chat_box.configure(state="disabled")


# Message send button
send_btn = tk.Button(
    input_frame,
    text="Send",
    command=send_message,
    bg="#4F46E5",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    bd=0,
    padx=18,
    pady=6,
    cursor="hand2",
)
send_btn.pack(side="right")
# Bind message sending to when Enter press
user_entry.bind("<Return>", send_message)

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

add_message("Bot", "Welcome message!", "bot_tag")

# Starting the loop that checks the answer_queue
root.after(50, poll_answer_queue)

root.mainloop()

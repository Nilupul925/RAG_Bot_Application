import tkinter as tk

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

# Create tags for both user and bot
chat_box.tag_configure("user_tag", foreground="#38BDF8", font=("Segoe UI", 10, "bold"))
chat_box.tag_configure("bot_tag", foreground="#10B981", font=("Segoe UI", 10, "bold"))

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


# Button handlings
def send_message(_event=None) -> None:
    """work when click the send_btn"""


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

root.mainloop()

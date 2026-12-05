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

root.mainloop()

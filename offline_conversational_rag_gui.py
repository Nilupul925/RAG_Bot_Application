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

root.mainloop()

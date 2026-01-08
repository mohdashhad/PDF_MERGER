"""
PDF Merger GUI using Tkinter and PyPDF2

Requirements:
    pip install PyPDF2

Usage:
    python pdf_merger_tkinter.py

Features:
    - Add multiple PDF files
    - Reorder (Move Up / Move Down)
    - Remove / Clear selection
    - Choose output filename and merge PDFs
    - Progress bar and status messages

"""
import sys
import os
import threading
from tkinter import Tk, Listbox, Button, Frame, Label, filedialog, messagebox, END, SINGLE, Scrollbar, VERTICAL, RIGHT, Y, LEFT, BOTH
from tkinter import ttk
from PyPDF2 import PdfMerger, PdfReader


class PDFMergerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Merger — Simple & Clean")
        self.root.geometry("700x420")
        self.root.minsize(600, 350)

        self.files = []  # list of absolute filepaths

        self._build_ui()

    def _build_ui(self):
        # Top frame for controls
        top_frame = Frame(self.root, padx=10, pady=10)
        top_frame.pack(fill="x")

        add_btn = Button(top_frame, text="Add PDF(s)", width=14, command=self.add_files)
        add_btn.pack(side=LEFT, padx=(0, 6))

        remove_btn = Button(top_frame, text="Remove Selected", width=14, command=self.remove_selected)
        remove_btn.pack(side=LEFT, padx=(0, 6))

        up_btn = Button(top_frame, text="Move Up", width=12, command=self.move_up)
        up_btn.pack(side=LEFT, padx=(0, 6))

        down_btn = Button(top_frame, text="Move Down", width=12, command=self.move_down)
        down_btn.pack(side=LEFT, padx=(0, 6))

        clear_btn = Button(top_frame, text="Clear All", width=12, command=self.clear_all)
        clear_btn.pack(side=LEFT, padx=(0, 6))

        # Middle frame for listbox
        mid_frame = Frame(self.root, padx=10)
        mid_frame.pack(fill="both", expand=True)

        lbl = Label(mid_frame, text="Files to merge (top → bottom order):")
        lbl.pack(anchor="w")

        list_frame = Frame(mid_frame)
        list_frame.pack(fill="both", expand=True, pady=(6, 0))

        self.scrollbar = Scrollbar(list_frame, orient=VERTICAL)
        self.listbox = Listbox(list_frame, selectmode=SINGLE, yscrollcommand=self.scrollbar.set)
        self.scrollbar.config(command=self.listbox.yview)
        self.scrollbar.pack(side=RIGHT, fill=Y)
        self.listbox.pack(side=LEFT, fill=BOTH, expand=True)

        # Bottom frame for merge controls
        bottom_frame = Frame(self.root, padx=10, pady=10)
        bottom_frame.pack(fill="x")

        out_btn = Button(bottom_frame, text="Select Output File", width=18, command=self.select_output)
        out_btn.pack(side=LEFT)

        self.out_label = Label(bottom_frame, text="No output file selected", anchor="w")
        self.out_label.pack(side=LEFT, padx=(8, 0), fill="x", expand=True)

        merge_btn = Button(bottom_frame, text="Merge PDFs", width=14, command=self._merge_thread)
        merge_btn.pack(side=RIGHT)

        # Progress bar and status
        status_frame = Frame(self.root, padx=10, pady=10)
        status_frame.pack(fill="x")

        self.progress = ttk.Progressbar(status_frame, orient='horizontal', mode='determinate')
        self.progress.pack(fill="x", side="left", expand=True)

        self.status = Label(status_frame, text="Ready", width=22, anchor='e')
        self.status.pack(side="right")

        # store output path
        self.output_path = None

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Select PDF files to merge", filetypes=[("PDF files", "*.pdf")])
        if not paths:
            return
        added = 0
        for p in paths:
            p = os.path.abspath(p)
            if p not in self.files:
                self.files.append(p)
                self.listbox.insert(END, os.path.basename(p))
                added += 1
        self._set_status(f"Added {added} file(s)")

    def remove_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Remove", "Please select a file to remove.")
            return
        idx = sel[0]
        removed = self.files.pop(idx)
        self.listbox.delete(idx)
        self._set_status(f"Removed: {os.path.basename(removed)}")

    def move_up(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx == 0:
            return
        # swap in list
        self.files[idx - 1], self.files[idx] = self.files[idx], self.files[idx - 1]
        # update listbox
        name = self.listbox.get(idx)
        self.listbox.delete(idx)
        self.listbox.insert(idx - 1, name)
        self.listbox.select_set(idx - 1)
        self._set_status("Moved up")

    def move_down(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx == len(self.files) - 1:
            return
        self.files[idx + 1], self.files[idx] = self.files[idx], self.files[idx + 1]
        name = self.listbox.get(idx)
        self.listbox.delete(idx)
        self.listbox.insert(idx + 1, name)
        self.listbox.select_set(idx + 1)
        self._set_status("Moved down")

    def clear_all(self):
        if not self.files:
            return
        if messagebox.askyesno("Clear All", "Clear all selected files?"):
            self.files.clear()
            self.listbox.delete(0, END)
            self._set_status("Cleared all files")

    def select_output(self):
        p = filedialog.asksaveasfilename(defaultextension='.pdf', filetypes=[('PDF file', '*.pdf')], title='Save merged PDF as...')
        if not p:
            return
        if not p.lower().endswith('.pdf'):
            p += '.pdf'
        self.output_path = os.path.abspath(p)
        self.out_label.config(text=os.path.basename(self.output_path))
        self._set_status(f"Output set: {os.path.basename(self.output_path)}")

    def _merge_thread(self):
        # run merge in background thread to keep UI responsive
        if not self.files:
            messagebox.showwarning("No files", "Please add PDF files to merge.")
            return
        if not self.output_path:
            messagebox.showwarning("Output not set", "Please choose an output filename.")
            return
        t = threading.Thread(target=self.merge_pdfs, daemon=True)
        t.start()

    def merge_pdfs(self):
        try:
            total = len(self.files)
            self.progress['maximum'] = total
            self.progress['value'] = 0
            self._set_status('Merging...')

            merger = PdfMerger()

            for i, fpath in enumerate(self.files, start=1):
                # check file exists
                if not os.path.exists(fpath):
                    raise FileNotFoundError(f"File not found: {fpath}")

                # check if PDF is readable and not encrypted
                try:
                    reader = PdfReader(fpath)
                    if reader.is_encrypted:
                        messagebox.showwarning("Encrypted PDF", f"File is encrypted and will be skipped: {os.path.basename(fpath)}")
                        self._set_status(f"Skipped encrypted: {os.path.basename(fpath)}")
                        continue
                except Exception as e:
                    # still try to append; PyPDF2 may still handle some PDFs
                    self._set_status(f"Warning reading {os.path.basename(fpath)}")

                merger.append(fpath)
                self.progress['value'] = i

            # write out
            out_dir = os.path.dirname(self.output_path)
            if out_dir and not os.path.exists(out_dir):
                os.makedirs(out_dir, exist_ok=True)

            with open(self.output_path, 'wb') as fout:
                merger.write(fout)

            merger.close()
            self._set_status('Done')
            messagebox.showinfo("Success", f"Merged PDF saved to:\n{self.output_path}")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
            self._set_status('Error')
        finally:
            # reset progress slowly to allow user to see completion
            try:
                self.progress['value'] = 0
            except Exception:
                pass

    def _set_status(self, txt: str):
        # update status label in thread-safe manner
        def _upd():
            self.status.config(text=txt)
        try:
            self.root.after(0, _upd)
        except Exception:
            pass


def main():
    root = Tk()
    app = PDFMergerApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()

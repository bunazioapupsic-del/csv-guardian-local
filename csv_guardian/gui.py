"""Tkinter desktop app: file inspection and safe local report export."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .options import DELIMITER_LABELS, resolve_delimiter
from .report import write_report
from .schema import load_schema
from .workbook import audit_file


class GuardianApp:
    def __init__(self, root):
        self.root = root
        root.title('CSV Guardian Local')
        root.geometry('920x620')
        root.minsize(650, 470)
        self.style = ttk.Style(root)
        self.style.theme_use('clam')
        self.dark = tk.BooleanVar(value=True)
        self.path, self.schema, self.sheet = (tk.StringVar() for _ in range(3))
        self.status = tk.StringVar(value='Choose a CSV or XLSX file to get started.')
        self.delimiter = tk.StringVar(value='Auto')
        self.context_mode = tk.StringVar(value='private')
        self.context_columns = tk.StringVar()
        self.result = None
        self.events = queue.Queue()
        panel = ttk.Frame(root, padding=20)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='CSV GUARDIAN / LOCAL', font=('TkDefaultFont', 22, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='Private, offline spreadsheet quality checks').pack(anchor='w', pady=(0, 16))
        for name, var, patterns in [('Data file', self.path, [('CSV and Excel', '*.csv *.xlsx'), ('All files', '*')]),
                                    ('Optional JSON schema', self.schema, [('JSON', '*.json')])]:
            row = ttk.Frame(panel)
            row.pack(fill='x', pady=4)
            ttk.Label(row, text=name, width=23).pack(side='left')
            ttk.Entry(row, textvariable=var).pack(side='left', fill='x', expand=True)
            ttk.Button(row, text='Browse', command=lambda v=var, p=patterns: self.choose(v, p)).pack(side='left', padx=6)
        row = ttk.Frame(panel)
        row.pack(fill='x', pady=5)
        ttk.Label(row, text='Excel sheet (optional)', width=23).pack(side='left')
        ttk.Entry(row, textvariable=self.sheet).pack(side='left', fill='x', expand=True)
        row = ttk.Frame(panel)
        row.pack(fill='x', pady=5)
        ttk.Label(row, text='CSV delimiter', width=23).pack(side='left')
        ttk.Combobox(row, textvariable=self.delimiter, values=tuple(DELIMITER_LABELS),
                     state='readonly', width=16).pack(side='left')
        ttk.Label(row, text='Auto detects comma, semicolon, tab or pipe.').pack(side='left', padx=8)
        privacy = ttk.Frame(panel)
        privacy.pack(fill='x', pady=5)
        ttk.Label(privacy, text='Report context', width=23).pack(side='left')
        ttk.Combobox(privacy, textvariable=self.context_mode, values=('private', 'masked', 'full'),
                     state='readonly', width=10).pack(side='left')
        ttk.Entry(privacy, textvariable=self.context_columns).pack(side='left', fill='x', expand=True, padx=6)
        ttk.Label(panel, text='Optional context: enter selected headers separated by commas. Private is the default.',
                  wraplength=650).pack(anchor='w')
        controls = ttk.Frame(panel)
        controls.pack(fill='x', pady=12)
        self.run_button = ttk.Button(controls, text='Analyze file', command=self.run)
        self.run_button.pack(side='left')
        self.clear_button = ttk.Button(controls, text='Clear results', command=self.clear, state='disabled')
        self.clear_button.pack(side='left', padx=6)
        self.save_buttons = []
        for fmt in ('html', 'json'):
            button = ttk.Button(controls, text='Save ' + fmt.upper(), command=lambda f=fmt: self.save(f), state='disabled')
            button.pack(side='left', padx=6)
            self.save_buttons.append(button)
        ttk.Checkbutton(controls, text='Dark mode', variable=self.dark, command=self.theme).pack(side='right')
        ttk.Label(panel, textvariable=self.status, wraplength=600).pack(anchor='w', pady=5)
        table = ttk.Frame(panel)
        table.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(table, columns=('record', 'issue', 'details'), show='headings')
        for col, title, width in [('record','Record',80),('issue','Issue',200),('details','Details',350)]:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width)
        scroll = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.theme()
        root.bind('<Control-Return>', lambda event: self.run() if not self.run_button.instate(['disabled']) else None)
        root.bind('<Control-l>', lambda event: self.clear() if not self.clear_button.instate(['disabled']) else None)
        root.after(100, self.poll)

    def theme(self):
        bg, fg, field, accent = ('#17212c','#edf3f9','#243448','#215a9e') if self.dark.get() else ('#f3f6fa','#182737','#ffffff','#215a9e')
        self.root.configure(bg=bg)
        self.style.configure('.', background=bg, foreground=fg, fieldbackground=field, bordercolor=field)
        self.style.configure('TEntry', fieldbackground=field, foreground=fg, insertcolor=fg)
        self.style.configure('TButton', background=field, foreground=fg, padding=8)
        self.style.configure('Treeview', background=field, fieldbackground=field, foreground=fg, rowheight=28)
        self.style.configure('Treeview.Heading', background=bg, foreground=fg)
        self.style.map('Treeview', background=[('selected', accent)], foreground=[('selected','#ffffff')])

    def choose(self, var, patterns):
        path = filedialog.askopenfilename(filetypes=patterns)
        if path:
            var.set(path)

    def run(self):
        path, schema_path, sheet = self.path.get(), self.schema.get(), self.sheet.get().strip() or None
        if not path:
            messagebox.showwarning('Select a file', 'Choose a CSV or XLSX file first.')
            return
        try:
            delimiter = resolve_delimiter(self.delimiter.get(), path)
        except ValueError as exc:
            messagebox.showwarning('Check the delimiter', str(exc))
            return
        mode = self.context_mode.get()
        columns = [name.strip() for name in self.context_columns.get().split(',') if name.strip()]
        if mode != 'private':
            warning = ('Full context exposes actual selected cell values in the preview and exported reports.'
                       if mode == 'full' else
                       'Masked context exposes equality patterns and blank/missing states, not actual values.')
            if not messagebox.askyesno('Confirm report context', warning + '\nReview reports before sharing. Continue?'):
                return
        self.result = None
        for button in self.save_buttons:
            button.configure(state='disabled')
        self.run_button.configure(state='disabled')
        self.clear_button.configure(state='disabled')
        self.tree.delete(*self.tree.get_children())
        self.status.set('Analyzing locally...')
        def worker():
            try:
                schema = load_schema(schema_path) if schema_path else None
                self.events.put(('ok', audit_file(path, delimiter=delimiter, schema=schema, sheet=sheet, context_mode=mode, context_columns=columns)))
            except Exception as exc:
                self.events.put(('error', str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            kind, result = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.run_button.configure(state='normal')
            if kind == 'error':
                self.status.set('Analysis failed.')
                messagebox.showerror('Cannot inspect file', result)
            else:
                self.result = result
                self.clear_button.configure(state='normal')
                issues = result['issues']
                self.status.set(f"Records: {result['rows']} | Columns: {len(result['columns'])} | Issues: {len(issues)}"
                                + (' | Showing first 2,000 issues; export for all.' if len(issues) > 2000 else ''))
                for issue in issues[:2000]:
                    detail = ', '.join(f'{k}={v}' for k,v in issue.items() if k not in ('record','type'))
                    self.tree.insert('', 'end', values=(issue['record'], issue['type'], detail))
                for button in self.save_buttons:
                    button.configure(state='normal')
        self.root.after(100, self.poll)

    def clear(self):
        """Release the active report without deleting any source or export files."""
        if self.run_button.instate(['disabled']):
            return
        self.result = None
        self.tree.delete(*self.tree.get_children())
        for button in self.save_buttons:
            button.configure(state='disabled')
        self.clear_button.configure(state='disabled')
        self.status.set('Results cleared. Existing files are unchanged.')
        self.run_button.focus_set()

    def save(self, fmt):
        if self.result is None:
            return
        if self.result.get('context_policy', {}).get('mode') == 'full':
            if not messagebox.askyesno('Sensitive report', 'This report includes selected raw cell values. Save anyway?'):
                return
        path = filedialog.asksaveasfilename(defaultextension='.'+fmt, filetypes=[(fmt.upper(), '*.'+fmt)])
        if not path:
            return
        try:
            write_report(path, self.result, format=fmt)
        except (OSError, ValueError) as exc:
            messagebox.showerror('Cannot save', str(exc))
        else:
            messagebox.showinfo('Report saved', path)


def main():
    root = tk.Tk()
    GuardianApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()

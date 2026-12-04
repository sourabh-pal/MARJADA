"""
Created by Sourabh Pal
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import types
import traceback
#import os
from model import FeatureModel
from config import Configuration
from adaptation import AdaptationEngine
from propagation import adapt
from model_diagram import ModelDiagram

# GUI
class MARJADAGUI:
    
    def __init__(self, root):
        self.root = root
        # The feature model is loaded through File -> Open Feature Model.
        self.fm = None
        self.configuration = None
        self.engine = None
        self.root_feature = None
        self.invocation_features = set()
        self.barebone_features = set()
        self.data_file = None
        self.root.title("MARJADA - Model-based Adaptive Reconstruction "
                "for Just-in-time Activation and Deactivation")
        self.root.geometry("1400x800")
        self.root.minsize(1000, 560)
        self.create_menu()
        self.create_styles()
        self.create_layout()
       
        
    def create_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open Feature Model...", 
                              command=self.open_feature_model)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=file_menu)
       
        self.root.config(menu=menubar)
        
    
    
    
    # Open file from the local folder
    # file is in .txt format
    # file must contain root_feature, feature_model, barebone_feature;
    # the feature_model must be in the dictionary format
    
    def open_feature_model(self):
        
        # select the file from the local folder.
        # it is in .txt format
        file_path = filedialog.askopenfilename(
            parent=self.root,
            title="Select feature model",
            filetypes=[("Feature model", "*.txt")]
            )
        
        
        # stop if no file is selected
        if not file_path:
            return

        try:
            data = {}
            # Load the data
            with open(file_path, encoding="utf-8") as file:
                exec(compile(file.read(), file_path, "exec"), data)
                
            # check whether feature model, barebone model and root feature exist
            # check whether feature modle is in appropriate format.
            for name, kind in (("root_feature", str), ("feature_model", dict), ("barebone_features", set)):
                if name not in data:
                    raise ValueError(f"Missing variable: {name}")
                if not isinstance(data[name], kind):
                    raise ValueError(f"{name} must be {kind.__name__}")


            
            self.fm = FeatureModel(data["feature_model"])
            self.barebone_features = set(data["barebone_features"])
            self.root_feature = data["root_feature"]
            
            # invocation features selected by user from GUI,
            # So, empty invocation feature passed by set()
            self.invocation_features = set()
            
            self.configuration = Configuration(self.fm, self.barebone_features)
            self.engine = AdaptationEngine(self.fm, self.configuration, self.root_feature, self.invocation_features)

            self.data_file = file_path
            self.refresh_all()
            self.result_text.delete("1.0", tk.END)
            self.result_text.insert(tk.END, "Feature model loaded successfully.\n")

        except Exception as error:
            messagebox.showerror("Feature Model Load Error", str(error), parent=self.root)
    
    
    
   
        
    # STYLES
    def create_styles(self):
        style = ttk.Style(self.root)
        # Keep Cocoa widgets on Tk's native Aqua theme. Do not force the
        # cross-platform clam renderer on a macOS window.
        try:
            window_system = self.root.tk.call("tk", "windowingsystem")
            available = style.theme_names()
            preferred = "aqua" if window_system == "aqua" else "clam"
            if preferred in available and style.theme_use() != preferred:
                style.theme_use(preferred)
        except tk.TclError:
            # Retain the working platform theme if a theme is unavailable.
            pass
        style.configure("Title.TLabel", font=("Arial", 22, "bold"))
        style.configure("Section.TLabel", font=("Arial", 13, "bold"))
    
    
    # MAIN GUI LAYOUT
    def create_layout(self):
        # Keep all three panels allocated during resize. Every scrolling view
        # has its own container; labels never compete with side-packed views.
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.main_panes = tk.PanedWindow(
            self.root, orient=tk.HORIZONTAL, sashwidth=7,
            sashrelief=tk.RAISED, borderwidth=0, opaqueresize=True)
        self.main_panes.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        left = ttk.Frame(self.main_panes, padding=4)
        middle = ttk.Frame(self.main_panes, padding=4)
        right = ttk.Frame(self.main_panes, padding=4)
        self.main_panes.add(left, minsize=280, width=430, stretch="always")
        self.main_panes.add(middle, minsize=220, width=280, stretch="always")
        self.main_panes.add(right, minsize=420, width=620, stretch="always")
        self.layout_panels = (left, middle, right)



        def scroll_view(parent, widget_class, **options):
            frame = ttk.Frame(parent)
            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)
            view = widget_class(frame, **options)
            vertical = ttk.Scrollbar(frame, orient=tk.VERTICAL, 
                                     command=view.yview)
            horizontal = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, 
                                       command=view.xview)
            view.configure(yscrollcommand=vertical.set, 
                           xscrollcommand=horizontal.set)
            view.grid(row=0, column=0, sticky="nsew")
            vertical.grid(row=0, column=1, sticky="ns")
            horizontal.grid(row=1, column=0, sticky="ew")
            return frame, view



        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        
        ttk.Label(left, text="Feature Model", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        
        frame, self.tree = scroll_view(
            left, ttk.Treeview, columns=("relation", "state"), 
            show="tree headings")
        
        frame.grid(row=1, column=0, sticky="nsew")
        
        for column, label, width in (("#0", "Feature", 260),
                                      ("relation", "Relation", 110),
                                      ("state", "State", 85)):
            self.tree.heading(column, text=label)
            self.tree.column(column, width=width, minwidth=75, stretch=False)

        middle.columnconfigure(0, weight=1)
        middle.rowconfigure(1, weight=1, uniform="feature_lists")
        middle.rowconfigure(3, weight=1, uniform="feature_lists")
        
        
        for row, label, attribute in ((0, "Active Configuration", "active_list"),
                                      (2, "Inactive Features", "inactive_list")):
            ttk.Label(middle, text=label, style="Section.TLabel").grid(
                row=row, column=0, sticky="w", pady=(4, 5))
            frame, view = scroll_view(middle, tk.Listbox, height=5, width=1,
                                      exportselection=False)
            frame.grid(row=row+1, column=0, sticky="nsew", pady=(0, 8))
            setattr(self, attribute, view)

        right.columnconfigure(0, weight=1)
        right.rowconfigure(4, weight=1)
        header = ttk.Frame(right)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        
        ttk.Label(header, text="Adaptation Request", style="Section.TLabel").grid(
            row=0, column=0, sticky="w")
        
        self.invocation_button = ttk.Button(header, text="Invocation Features", command=self.open_invocation_dropdown)
        
        self.invocation_button.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.invocation_popup = None
        request_frame = ttk.Frame(right)
        request_frame.grid(row=1, column=0, sticky="ew")
        request_frame.columnconfigure(1, weight=1)
        
        ttk.Label(request_frame, text="Operation:").grid(row=0, column=0, 
                                                         sticky="w")
        
        self.operation = ttk.Combobox(request_frame, values=["ADD", "REMOVE"],
                                      state="readonly", width=12)
        
        self.operation.current(0)
        self.operation.grid(row=0, column=1, sticky="w", padx=8, pady=4)
        ttk.Label(request_frame, text="Feature:").grid(row=1, column=0, sticky="w")
        self.feature_combo = ttk.Combobox(request_frame, state="readonly", width=18)
        self.feature_combo.grid(row=1, column=1, sticky="ew", padx=8, pady=4)
        self.operation.bind("<<ComboboxSelected>>", 
                            lambda event: self.refresh_feature_combo())
        self.apply_button = ttk.Button(right, text="Apply Adaptation", command=self.apply_adaptation)
        self.apply_button.grid(row=2, column=0, sticky="ew", pady=8)
        
        
        ttk.Label(right, text="Verification Result", style="Section.TLabel").grid(
            row=3, column=0, sticky="w", pady=(6, 5))
        frame, self.result_text = scroll_view(
            right, tk.Text, height=5, width=1, wrap=tk.WORD, font=("Courier New", 10))
        frame.grid(row=4, column=0, sticky="nsew")

        bottom = ttk.Frame(self.root)
        bottom.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        for column, (label, command) in enumerate((
                ("Reset Configuration", self.reset_configuration),
                #("Show Active Graph", self.show_graph),
                ("Verify Configuration", self.verify_current_configuration),
                ("Show Model", self.open_model_selector))):
            ttk.Button(bottom, text=label, command=command).grid(
                row=0, column=column, sticky="w", padx=(0, 10))



    def open_model_selector(self):
        
        if self.fm is None:
            messagebox.showwarning("No Feature Model", 
                                   "Load a feature model first.", 
                                   parent=self.root)
            return
        
        popup = tk.Toplevel(self.root)
        popup.title("Show Model")
        popup.transient(self.root)
        popup.resizable(False, False)
        
        ttk.Label(popup, 
                  text="Choose a model diagram:").pack(anchor="w", 
                                                       padx=16, 
                                                       pady=(16, 8))
                  
        choice = ttk.Combobox(popup, 
                              state="readonly", 
                              values=["Feature Model", 
                                      "Barebone", 
                                      "Active Configuration"], 
                              width=28)
        choice.current(0)
        choice.pack(fill=tk.X, padx=16)
        
        
        
        def apply():
            
            label = choice.get()
            mode = {"Feature Model":"whole", 
                    "Barebone":"barebone",
                    "Active Configuration":"current"}[label]
                    
            selected = (set(self.barebone_features) 
                        if mode == "barebone" else
                        set(self.configuration.active) 
                        if mode == "current" else None)
            
            config = self.configuration
            
            ModelDiagram(self.root, self.fm, self.root_feature, 
                         selected, mode=mode,
                         baseline=set(self.barebone_features),
                         current_provider=lambda: set(config.active),
                         invocation_provider=lambda engine=self.engine: set(
                             engine.invocation_features))
            popup.destroy()
            
        buttons = ttk.Frame(popup)
        buttons.pack(fill=tk.X, padx=16, pady=(4, 16))
        ttk.Button(buttons, text="Cancel", 
                   command=popup.destroy).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Apply", 
                   command=apply).pack(side=tk.RIGHT)
        popup.grab_set()



    def verify_current_configuration(self):
        if self.engine is None or self.configuration is None:
            messagebox.showwarning(
                "No Feature Model",
                "Load a feature model first.",
                parent=self.root
            )
            return
        # Use only the selection committed through Apply.
        self.engine.invocation_features = set(
            self.invocation_features
        )
        valid, messages = self.engine.verify_configuration()
        status = (
            "REALISABLE"
            if valid
            else "NOT REALISABLE"
        )
        report = (
            f"CURRENT CONFIGURATION: {status}\n\n"
            + "\n".join(messages)
        )
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, report)
        
        
        
        
    def close_invocation_dropdown(self):
        popup = self.invocation_popup
        if popup is not None and popup.winfo_exists():
            popup.destroy()
        self.invocation_popup = None
        
        
        
    def refresh_invocation_selection(self):
        
        #Keep invocation features limited to active features.
        if self.configuration is None or self.engine is None:
            self.invocation_features = set()
            self.invocation_button.configure(
                text="Invocation Features",
                state="disabled"
            )
            return
        self.invocation_features.intersection_update(
            self.configuration.active
        )
        self.engine.invocation_features = set(
            self.invocation_features
        )
        self.invocation_button.configure(
            text=(
                f"Invocation Features "
                f"({len(self.invocation_features)}) ▼"
            ),
            state="normal"
        )
        
        
        
    def open_invocation_dropdown(self):
        
        # first load the model from the directory
        if self.configuration is None or self.engine is None:
            messagebox.showwarning("No Feature Model", "Load a feature model first.", parent=self.root)
            return
        
        
        # Clicking the button again closes the dropdown.
        if (self.invocation_popup is not None and self.invocation_popup.winfo_exists()):
            self.close_invocation_dropdown()
            return
        
        
        
        active_features = sorted(self.configuration.active)
        popup = tk.Toplevel(self.root)
        self.invocation_popup = popup
        popup.withdraw()
        popup.overrideredirect(True)
        popup.transient(self.root)
        frame = ttk.Frame(
            popup,
            padding=10,
            relief="solid",
            borderwidth=1
        )
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            frame,
            text="Choose active invocation features:"
        ).pack(anchor="w", pady=(0, 8))
        # Scrollable checkbox list.
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(
            list_frame,
            width=280,
            height=min(260, max(60, len(active_features) * 28)),
            highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=canvas.yview
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        choices_frame = ttk.Frame(canvas)
        window_id = canvas.create_window(
            (0, 0),
            window=choices_frame,
            anchor="nw"
        )
        choices_frame.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                window_id,
                width=event.width
            )
        )
        # These are draft choices until Apply is pressed.
        variables = {}
        for feature in active_features:
            variable = tk.BooleanVar(
                master=popup,
                value=feature in self.invocation_features
            )
            variables[feature] = variable
            ttk.Checkbutton(
                choices_frame,
                text=feature,
                variable=variable
            ).pack(anchor="w", padx=4, pady=3)
            
            
            
            
            
        def apply_selection():
            selected = {
                feature
                for feature, variable in variables.items()
                if variable.get()
            }
            # Recheck against the current active configuration.
            selected.intersection_update(
                self.configuration.active
            )
            if not selected:
                messagebox.showwarning(
                    "Invocation Features",
                    "Choose at least one active feature.",
                    parent=popup
                )
                return
            self.invocation_features = set(selected)
            self.engine.invocation_features = set(selected)
            self.refresh_invocation_selection()
            self.close_invocation_dropdown()
        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X, pady=(10, 0))
        
        # close invocation feature dropdown clicking cancel
        ttk.Button(buttons, text="Cancel", command=self.close_invocation_dropdown).pack(side=tk.RIGHT)
        
        # Choose invocation features and close the dropdown
        ttk.Button(buttons, text="Apply", command=apply_selection).pack(side=tk.RIGHT, padx=(0, 8))
        popup.bind("<Escape>", lambda event: self.close_invocation_dropdown())
        
        popup.update_idletasks()
        x = self.invocation_button.winfo_rootx()
        y = (
            self.invocation_button.winfo_rooty()
            + self.invocation_button.winfo_height()
        )
        # Keep the dropdown within the screen.
        x = max(
            0,
            min(x, popup.winfo_screenwidth() - popup.winfo_reqwidth())
        )
        y = max(
            0,
            min(y, popup.winfo_screenheight() - popup.winfo_reqheight())
        )
        popup.geometry(f"+{x}+{y}")
        popup.deiconify()
        popup.focus_set()
        
        
        
    # REFRESH EVERYTHING
    def refresh_all(self):
        self.close_invocation_dropdown()
        if self.fm is None or self.configuration is None:
            self.active_list.delete(0, tk.END)
            self.inactive_list.delete(0, tk.END)
            self.feature_combo["values"] = []
            self.feature_combo.set("No model loaded")
            self.refresh_invocation_selection()
            self.refresh_tree()
            return
        # Read the configuration updated by ADD/REMOVE.
        self.refresh_configuration()
        # REMOVE shows active features; ADD shows inactive features.
        self.refresh_feature_combo()
        self.refresh_invocation_selection()
        # Rebuild feature tree with current active/inactive states.
        self.refresh_tree()
        self.root.update_idletasks()
        
        
        
        
    # REFRESH CONFIGURATION
    # After Adaptation It refresh the active and inactive 
    # features and show in the GUI
    def refresh_configuration(self):
        
        # Active
        self.active_list.delete(0,tk.END)
        for feature in sorted(self.configuration.active):
            self.active_list.insert(tk.END, feature)
            
        # Inactive
        self.inactive_list.delete(0,tk.END)
        for feature in sorted(self.configuration.inactive):
            self.inactive_list.insert(tk.END,feature)
    
    
    
    # REFRESH FEATURE COMBOBOX
    def refresh_feature_combo(self):
        if self.configuration is None:
            self.feature_combo["values"] = []
            self.feature_combo.set("No model loaded")
            return

        if self.operation.get() == "ADD":
            values = sorted(self.configuration.inactive)
        else:
            values = sorted(self.configuration.active)

        self.feature_combo["values"] = values
        self.feature_combo.set("Select Feature")

    # REFRESH FEATURE TREE
    def refresh_tree(self):
        items = self.tree.get_children()
        if items:
            self.tree.delete(*items)
        if self.fm is None or self.root_feature is None:
            return
        seen = set()
        self._insert_feature_branch(self.root_feature, None, "root", seen)
        for feature in sorted(self.fm.features - seen):
            self._insert_feature_branch(feature, None, "unattached", seen)

    def _insert_feature_branch(self, feature, parent_id, relation, seen):
        # Iterative traversal also handles deep models and shared/cyclic links.
        stack = [(feature, parent_id or "", relation)]
        while stack:
            name, parent, kind = stack.pop()
            repeated = name in seen
            state = "ACTIVE" if name in self.configuration.active else "INACTIVE"
            node = self.tree.insert(parent, tk.END, text=name,
                                    values=(kind + (" (reference)" if repeated else ""), state),
                                    open=True)
            if repeated:
                continue
            seen.add(name)
            descendants = []
            for key, label in (("mandatory", "mandatory"), ("optional", "optional"),
                               ("xor", "XOR"), ("or", "OR")):
                descendants.extend((child, node, label)
                                   for child in sorted(self.fm_children(key, name)))
            stack.extend(reversed(descendants))

    def insert_feature(self, feature, parent_id, relation):
        self._insert_feature_branch(feature, parent_id, relation, set())

    def insert_relation(self, parent_node, feature, relation):
        self._insert_feature_branch(feature, parent_node, relation, set())
    # GET CHILDREN
    def fm_children(
        self,
        relation_type,
        feature
    ):
        return (
            self.fm.structural.get(relation_type, {}).get(
                feature,
                []
            )
        )
    @staticmethod
    def insert_colored_invocation_path(widget, path, active):
        """Tag complete missing feature names, never matching substrings."""
        widget.tag_configure("missing_feature", foreground="#d32f2f")
        for index, feature in enumerate(path):
            if index:
                widget.insert(tk.END, " -> ")
            tags = ("missing_feature",) if feature not in active else ()
            widget.insert(tk.END, feature, tags)

    def choose_invocation_paths(self, target, path_iterator, active, structural, cross_tree, operation):
        """Browse shortest-first paths, preview their union, confirm or return."""
        popup = tk.Toplevel(self.root)
        popup.title("Choose invocation paths")
        popup.transient(self.root)
        popup.geometry("1000x650")
        result = None
        paths = []
        chosen_indices = []
        exhausted = False
        busy = False
        labels = []

        ttk.Label(
            popup, text=f"Invocation paths to {target}", font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 5))
        ttk.Label(
            popup, wraplength=950,
            text="Paths are ordered by size (edge count). Select a path and add it to "
                 "the list below. You may select several paths. Load more to browse "
                 "longer alternatives; the displayed count is not a total until search ends."
        ).pack(anchor="w", padx=15, pady=5)
        row = ttk.Frame(popup)
        row.pack(fill=tk.X, padx=15, pady=8)
        combo = ttk.Combobox(row, state="readonly", width=85)
        combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        status = tk.StringVar(master=popup, value="Loading paths...")
        ttk.Label(popup, textvariable=status).pack(anchor="w", padx=15)
        path_text = tk.Text(popup, height=6, wrap=tk.WORD)
        path_text.pack(fill=tk.X, padx=15, pady=8)

        ttk.Label(popup, text="Red feature names are missing from the current configuration.").pack(
            anchor="w", padx=15)

        def display_path(event=None):
            index = combo.current()
            path_text.configure(state="normal")
            path_text.delete("1.0", tk.END)
            if 0 <= index < len(paths):
                self.insert_colored_invocation_path(path_text, paths[index], active)
            path_text.configure(state="disabled")

        combo.bind("<<ComboboxSelected>>", display_path)
        ttk.Label(popup, text="Paths selected for confirmation:").pack(anchor="w", padx=15)
        list_frame = ttk.Frame(popup)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        selection = tk.Listbox(list_frame, selectmode=tk.EXTENDED, exportselection=False)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=selection.yview)
        selection.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        selection.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        def add_path():
            index = combo.current()
            if index >= 0 and index not in chosen_indices:
                chosen_indices.append(index)
                selection.insert(tk.END, labels[index])

        def remove_selected():
            for index in reversed(selection.curselection()):
                del chosen_indices[index]
                selection.delete(index)

        ttk.Button(row, text="Add path", command=add_path).pack(side=tk.LEFT, padx=8)
        controls = ttk.Frame(popup)
        controls.pack(fill=tk.X, padx=15, pady=10)
        ttk.Button(controls, text="Remove selected paths", command=remove_selected).pack(side=tk.LEFT)

        def load_more():
            nonlocal busy
            if busy or exhausted:
                return
            busy = True
            load_button.configure(state="disabled")
            status.set(f"Loading more paths... {len(paths)} loaded")

            def step(remaining):
                nonlocal busy, exhausted
                if not popup.winfo_exists():
                    return
                try:
                    path = next(path_iterator)
                except StopIteration:
                    exhausted = True
                except Exception as error:
                    busy = False
                    load_button.configure(state="normal")
                    status.set(f"Search error; {len(paths)} paths loaded")
                    messagebox.showerror("Path search", str(error), parent=popup)
                    return
                else:
                    paths.append(tuple(path))
                    missing = set(path) - active
                    labels.append(
                        f"Path {len(paths)} | {len(path)-1} edges | "
                        f"{len(path)} features | {len(missing)} missing"
                    )
                    combo["values"] = labels
                    if combo.current() < 0:
                        combo.current(0)
                        display_path()
                if not exhausted and remaining > 1:
                    popup.after(1, lambda: step(remaining - 1))
                    return
                busy = False
                load_button.configure(state="disabled" if exhausted else "normal")
                status.set(
                    f"{len(paths)} total paths. Search complete." if exhausted else
                    f"{len(paths)} paths loaded. More may exist; click Load 20 more."
                )
            popup.after(1, lambda: step(20))

        load_button = ttk.Button(controls, text="Load 20 more", command=load_more)
        load_button.pack(side=tk.LEFT, padx=10)

        def show_preview():
            nonlocal result
            # Show implicitly adds the currently displayed path, if none selected.
            if not chosen_indices:
                add_path()
            if not chosen_indices:
                messagebox.showwarning("No paths", "Choose a path first.", parent=popup)
                return
            selected_paths = [paths[i] for i in chosen_indices]
            union = set().union(*(set(path) for path in selected_paths))
            # Reject conflicting path unions before committing any choices.
            required = set(union)
            while True:
                before = set(required)
                for relation in ("mandatory", "optional", "xor", "or"):
                    for parent, children in structural.get(relation, {}).items():
                        children = set(children)
                        if children & required:
                            required.add(parent)
                        if relation == "mandatory" and parent in required:
                            required.update(children)
                for source, targets in cross_tree.get("requires", {}).items():
                    if source in required:
                        required.update(targets)
                if before == required:
                    break
            errors = []
            for parent, children in structural.get("xor", {}).items():
                conflict = required & set(children)
                if len(conflict) > 1:
                    errors.append(f"XOR {parent}: " + ", ".join(sorted(conflict)))
            for source, targets in cross_tree.get("excludes", {}).items():
                if source in required and required & set(targets):
                    errors.append(f"Excludes conflict: {source} / " + ", ".join(sorted(required & set(targets))))
            if errors:
                messagebox.showerror(
                    "Incompatible paths", "These paths cannot be combined:\n\n" + "\n".join(errors),
                    parent=popup
                )
                return
            preview = tk.Toplevel(popup)
            preview.title("Confirm missing invocation-path features")
            preview.transient(popup)
            preview.geometry("950x600")
            text = tk.Text(preview, wrap=tk.WORD)
            text.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
            text.insert(tk.END, "SELECTED PATHS\n\n")
            for position, index in enumerate(chosen_indices):
                if position:
                    text.insert(tk.END, "\n\n")
                text.insert(tk.END, f"Path {index+1}: ")
                self.insert_colored_invocation_path(text, paths[index], active)
            details = ""
            missing = sorted(union - active)
            dependency_missing = sorted(required - active - union)
            details += f"\n\nMISSING ON-PATH FEATURES ({len(missing)})\n"
            details += "\n".join(missing) or "(none; already active)"
            details += f"\n\nADDITIONAL REQUIRED DEPENDENCIES ({len(dependency_missing)})\n"
            details += "\n".join(dependency_missing) or "(none)"
            details += (
                "\n\nConfirm these paths? Remaining XOR/OR choices and full validation "
                "run next. No configuration changes are committed by this preview."
            )
            text.insert(tk.END, details)
            text.configure(state="disabled")
            buttons = ttk.Frame(preview)
            buttons.pack(fill=tk.X, padx=15, pady=(0, 15))

            def no():
                preview.destroy()
                popup.grab_set()

            def yes():
                nonlocal result
                result = selected_paths
                preview.destroy()
                popup.destroy()

            ttk.Button(buttons, text="No - choose another path", command=no).pack(side=tk.LEFT)
            ttk.Button(buttons, text="Yes - use these paths", command=yes).pack(side=tk.RIGHT)
            preview.protocol("WM_DELETE_WINDOW", no)
            preview.bind("<Escape>", lambda event: no())
            preview.grab_set()

        ttk.Button(controls, text="Show", command=show_preview).pack(side=tk.RIGHT)
        ttk.Button(controls, text=f"Cancel {operation}", command=popup.destroy).pack(side=tk.RIGHT, padx=8)
        popup.bind("<Escape>", lambda event: popup.destroy())
        popup.grab_set()
        load_more()
        self.root.wait_window(popup)
        return result

    def choose_add_features(
        self,
        title,
        options,
        multiple,
        selected
    ):
        popup = tk.Toplevel(self.root)
        popup.title("Adaptation: Feature choice")
        popup.transient(self.root)
        popup.geometry("650x480")
        result = None
        ttk.Label(
            popup,
            text=title,
            wraplength=610
        ).pack(
            anchor="w",
            padx=15,
            pady=15
        )
        container = ttk.Frame(popup)
        container.pack(
            fill=tk.BOTH,
            expand=True,
            padx=15
        )
        canvas = tk.Canvas(
            container,
            highlightthickness=0
        )
        scroll = ttk.Scrollbar(
            container,
            command=canvas.yview
        )
        canvas.configure(
            yscrollcommand=scroll.set
        )
        scroll.pack(
            side=tk.RIGHT,
            fill=tk.Y
        )
        canvas.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True
        )
        choices = ttk.Frame(canvas)
        item = canvas.create_window(
            (0, 0),
            window=choices,
            anchor="nw"
        )
        choices.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                item,
                width=event.width
            )
        )
        variables = {}
        radio = tk.StringVar(
            master=popup,
            value=""
        )
        if not multiple and len(selected) == 1:
            radio.set(next(iter(selected)))
        for option in options:
            if multiple:
                variable = tk.BooleanVar(
                    master=popup,
                    value=option in selected
                )
                variables[option] = variable
                ttk.Checkbutton(
                    choices,
                    text=option,
                    variable=variable
                ).pack(
                    anchor="w",
                    pady=4
                )
            else:
                ttk.Radiobutton(
                    choices,
                    text=option,
                    variable=radio,
                    value=option
                ).pack(
                    anchor="w",
                    pady=4
                )
        def apply():
            nonlocal result
            if multiple:
                chosen = {
                    name
                    for name, value in variables.items()
                    if value.get()
                }
            else:
                chosen = (
                    {radio.get()}
                    if radio.get()
                    else set()
                )
            if not chosen:
                messagebox.showwarning(
                    "Selection required",
                    "Choose at least one option.",
                    parent=popup
                )
                return
            result = chosen
            popup.destroy()
        buttons = ttk.Frame(popup)
        buttons.pack(
            fill=tk.X,
            padx=15,
            pady=15
        )
        ttk.Button(
            buttons,
            text="Cancel",
            command=popup.destroy
        ).pack(side=tk.RIGHT)
        ttk.Button(
            buttons,
            text="Apply choice",
            command=apply
        ).pack(
            side=tk.RIGHT,
            padx=8
        )
        popup.bind(
            "<Escape>",
            lambda event: popup.destroy()
        )
        popup.grab_set()
        self.root.wait_window(popup)
        return result
    
    
    
   
    # APPLY ADAPTATION
    def apply_adaptation(self):
        
        if self.engine is None or self.configuration is None:
            messagebox.showwarning("No Feature Model", "Load a feature model first.", parent=self.root)
            return
        
        
        #operation = self.operation.get()
        #if operation not in ("ADD", "REMOVE"):
        #    messagebox.showwarning("Operation required", "Choose ADD or REMOVE.", parent=self.root)
        #    return
        
        operation = self.operation.get()
        feature = self.feature_combo.get()
        
        if feature not in self.fm.features:
            messagebox.showwarning("Feature required", "Choose a feature first.", parent=self.root)
            return

        self.engine.invocation_features = set(self.invocation_features)
        original = set(self.configuration.active)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, f"Processing {operation}: {feature}...\n")
        self.root.update_idletasks()
        try:
            success, messages = adapt(
                self.engine,
                operation,
                feature,
                self.choose_add_features,
                choose_paths=self.choose_invocation_paths
            )
        except Exception as error:
            # Unexpected callback/runtime errors must be visible in the GUI.
            self.configuration.update(original)
            details = traceback.format_exc()
            self.result_text.delete("1.0", tk.END)
            self.result_text.insert(tk.END, details + "\nADAPTATION NOT APPLIED. Configuration unchanged.")
            self.refresh_all()
            messagebox.showerror(
                "Adaptation error",
                f"{type(error).__name__}: {error}\n\nDetails are shown in Verification Result.",
                parent=self.root
            )
            return

        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, "\n\n".join(messages))
        if not success and not any("ADAPTATION NOT APPLIED" in message for message in messages):
            self.result_text.insert(tk.END, "\n\nADAPTATION NOT APPLIED. Configuration unchanged.\n")
        self.refresh_all()

    # ========================================================
    # RESET CONFIGURATION
    # ========================================================
    def reset_configuration(self):
        if self.configuration is None:
            return
        self.configuration.update(
            self.barebone_features
        )
        self.result_text.delete(
            "1.0",
            tk.END
        )
        self.result_text.insert(
            tk.END,
            "Configuration reset to initial state.\n"
        )
        self.refresh_all()
        
        
    # # ========================================================
    # # SHOW ACTIVE GRAPH
    # # ========================================================
    # def show_graph(self):
    #     if self.engine is None:
    #         messagebox.showwarning("No Feature Model", "Load a feature model first.")
    #         return
    #     active = (
    #         self.configuration.active
    #     )
    #     graph = (
    #         self.engine.build_graph(
    #             active
    #         )
    #     )
    #     window = tk.Toplevel(
    #         self.root
    #     )
    #     window.title(
    #         "Active Feature Graph"
    #     )
    #     window.geometry(
    #         "950x700"
    #     )
    #     text = tk.Text(
    #         window,
    #         wrap=tk.WORD,
    #         font=(
    #             "Courier New",
    #             11
    #         )
    #     )
    #     text.pack(
    #         fill=tk.BOTH,
    #         expand=True,
    #         padx=10,
    #         pady=10
    #     )
    #     text.insert(
    #         tk.END,
    #         "ACTIVE FEATURE GRAPH\n"
    #     )
    #     text.insert(
    #         tk.END,
    #         "====================\n\n"
    #     )
    #     for source in sorted(
    #         graph
    #     ):
    #         if not graph[source]:
    #             continue
    #         text.insert(
    #             tk.END,
    #             f"{source}\n"
    #         )
    #         for (
    #             target,
    #             relation
    #         ) in graph[source]:
    #             text.insert(
    #                 tk.END,
    #                 f"    --{relation}--> "
    #                 f"{target}\n"
    #             )
    #         text.insert(
    #             tk.END,
    #             "\n"
    #         )
  
    # # SHOW INVOCATION PATH 
    # def show_invocation_path(self):
    #     if self.engine is None:
    #         messagebox.showwarning("No Feature Model", 
    #                                "Load a feature model first.")
    #         return
    #     active = (self.configuration.active)
    #     #invocation_features = (
    #     #    self.engine.find_invocation_features(
    #     #        active
    #     #    )
    #     #)
    #     window = tk.Toplevel(self.root)
    #     window.title("Invocation Paths")
    #     window.geometry("900x650")
    #     text = tk.Text(window, wrap=tk.WORD,font=("Courier New", 11))
    #     text.pack(fill=tk.BOTH,expand=True,padx=10,pady=10)
    #     text.insert(tk.END, "INVOCATION FEATURES\n")
    #     text.insert(tk.END, "===================\n\n")
    #
    #     for feature in sorted(self.invocation_features):
    #         text.insert(tk.END,f"* {feature}\n")
    #     text.insert(tk.END,"\n\nPATHS TO ACTIVE FEATURES\n")
    #     text.insert(tk.END,"========================\n\n")
    #
    #     for feature in sorted(active):
    #         # Invocation feature itself
    #         # is not shown as py path to itself.
    #         if feature in self.invocation_features:
    #             continue
    #         path, _ = self.engine.find_invocation_path(active, feature)
    #         if path is None:
    #             text.insert(tk.END, f"{feature}\n" 
    #                         f"  NO INVOCATION PATH\n\n")
    #         else:
    #             text.insert(tk.END, f"{feature}\n")
    #             text.insert(tk.END, "    " + self.engine.format_path(path)
    #                         + "\n\n")

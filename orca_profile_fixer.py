#!/usr/bin/env python3
"""
OrcaSlicer Profile Fixer v1.1
Fixes user profiles so they persist after restart.
"""

import os
import sys
import json
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from pathlib import Path
from datetime import datetime


class OrcaProfileFixer:
    def __init__(self, root):
        self.root = root
        self.root.title("OrcaSlicer Profile Fixer v1.1")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Variables
        self.orca_path = tk.StringVar()
        self.profiles = []
        
        # Find default OrcaSlicer path
        self.find_orca_path()
        
        # Build UI
        self.create_widgets()
        
        # Initial scan
        if self.orca_path.get():
            self.scan_profiles()
    
    def find_orca_path(self):
        """Find the OrcaSlicer user profile directory."""
        possible_paths = []
        
        # Windows - try multiple locations
        if os.name == 'nt':
            appdata = os.environ.get('APPDATA', '')
            if appdata:
                # Main user folder
                possible_paths.append(os.path.join(appdata, 'OrcaSlicer', 'user'))
                # Also try the root OrcaSlicer folder
                possible_paths.append(os.path.join(appdata, 'OrcaSlicer'))
            
            localappdata = os.environ.get('LOCALAPPDATA', '')
            if localappdata:
                possible_paths.append(os.path.join(localappdata, 'OrcaSlicer', 'user'))
                possible_paths.append(os.path.join(localappdata, 'OrcaSlicer'))
        
        # macOS
        elif sys.platform == 'darwin':
            home = os.path.expanduser('~')
            possible_paths.append(os.path.join(home, 'Library', 'Application Support', 'OrcaSlicer', 'user'))
            possible_paths.append(os.path.join(home, 'Library', 'Application Support', 'OrcaSlicer'))
        
        # Linux
        else:
            home = os.path.expanduser('~')
            possible_paths.append(os.path.join(home, '.config', 'OrcaSlicer', 'user'))
            possible_paths.append(os.path.join(home, '.config', 'OrcaSlicer'))
        
        # Find first existing path
        for path in possible_paths:
            if os.path.isdir(path):
                self.orca_path.set(path)
                return
        
        if possible_paths:
            self.orca_path.set(possible_paths[0])
    
    def create_widgets(self):
        """Create the main UI."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # === Header ===
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(header_frame, text="OrcaSlicer Profile Fixer", font=('Helvetica', 16, 'bold')).pack(side=tk.LEFT)
        ttk.Label(header_frame, text="Fix profiles that disappear after restart", font=('Helvetica', 10)).pack(side=tk.LEFT, padx=(10, 0))
        
        # === Path Selection ===
        path_frame = ttk.LabelFrame(main_frame, text="Profile Directory", padding="5")
        path_frame.pack(fill=tk.X, pady=(0, 10))
        
        path_entry = ttk.Entry(path_frame, textvariable=self.orca_path, width=70)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(path_frame, text="Browse...", command=self.browse_path).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(path_frame, text="🔍 Scan", command=self.scan_profiles).pack(side=tk.LEFT)
        
        # === Profile List ===
        list_frame = ttk.LabelFrame(main_frame, text="Found Profiles", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Treeview
        tree_container = ttk.Frame(list_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        columns = ('name', 'folder', 'status', 'issues')
        self.tree = ttk.Treeview(tree_container, columns=columns, show='headings', selectmode='extended')
        
        self.tree.heading('name', text='Profile Name')
        self.tree.heading('folder', text='Location')
        self.tree.heading('status', text='Status')
        self.tree.heading('issues', text='Issues Found')
        
        self.tree.column('name', width=200, minwidth=150)
        self.tree.column('folder', width=150, minwidth=100)
        self.tree.column('status', width=80, minwidth=60)
        self.tree.column('issues', width=350, minwidth=200)
        
        yscroll = ttk.Scrollbar(tree_container, orient=tk.VERTICAL, command=self.tree.yview)
        xscroll = ttk.Scrollbar(tree_container, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        yscroll.grid(row=0, column=1, sticky='ns')
        xscroll.grid(row=1, column=0, sticky='ew')
        
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)
        
        # Selection buttons
        select_frame = ttk.Frame(list_frame)
        select_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Button(select_frame, text="Select All", command=self.select_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(select_frame, text="Select Broken Only", command=self.select_broken).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(select_frame, text="Deselect All", command=self.deselect_all).pack(side=tk.LEFT)
        
        self.stats_label = ttk.Label(select_frame, text="")
        self.stats_label.pack(side=tk.RIGHT)
        
        # === Action Buttons ===
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.fix_button = ttk.Button(action_frame, text="🔧 Fix Selected Profiles", command=self.fix_selected)
        self.fix_button.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(action_frame, text="📋 View JSON", command=self.view_details).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(action_frame, text="📁 Open Folder", command=self.open_folder).pack(side=tk.LEFT)
        
        # === Debug Log ===
        log_frame = ttk.LabelFrame(main_frame, text="Scan Log (for troubleshooting)", padding="5")
        log_frame.pack(fill=tk.X)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=6, font=('Consolas', 9))
        self.log_text.pack(fill=tk.X)
    
    def log(self, message):
        """Add message to debug log."""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def browse_path(self):
        """Browse for directory."""
        initial = self.orca_path.get() if os.path.isdir(self.orca_path.get()) else os.path.expanduser('~')
        path = filedialog.askdirectory(title="Select folder containing OrcaSlicer profiles", initialdir=initial)
        if path:
            self.orca_path.set(path)
            self.scan_profiles()
    
    def scan_profiles(self):
        """Scan for ALL .json files recursively."""
        self.profiles = []
        self.tree.delete(*self.tree.get_children())
        self.log_text.delete('1.0', tk.END)
        
        base_path = self.orca_path.get()
        
        self.log(f"Scanning: {base_path}")
        
        if not os.path.isdir(base_path):
            self.log(f"ERROR: Directory does not exist!")
            messagebox.showerror("Error", f"Directory not found:\n{base_path}")
            return
        
        # List what's in the directory
        self.log(f"Contents of directory:")
        try:
            for item in os.listdir(base_path):
                item_path = os.path.join(base_path, item)
                if os.path.isdir(item_path):
                    self.log(f"  [FOLDER] {item}")
                else:
                    self.log(f"  [FILE]   {item}")
        except Exception as e:
            self.log(f"ERROR listing directory: {e}")
        
        self.log("")
        self.log("Searching for .json files...")
        
        total_found = 0
        broken_count = 0
        json_files_found = []
        
        # Walk through ALL subdirectories
        for root, dirs, files in os.walk(base_path):
            # Skip backup folders
            dirs[:] = [d for d in dirs if not d.startswith('_backup') and not d.startswith('.')]
            
            for filename in files:
                if filename.endswith('.json'):
                    filepath = os.path.join(root, filename)
                    json_files_found.append(filepath)
        
        self.log(f"Found {len(json_files_found)} .json files total")
        
        for filepath in json_files_found:
            # Get relative path for display
            rel_path = os.path.relpath(filepath, base_path)
            folder = os.path.dirname(rel_path) if os.path.dirname(rel_path) else "(root)"
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Try to parse JSON
                try:
                    data = json.loads(content)
                except json.JSONDecodeError as e:
                    self.log(f"  SKIP (invalid JSON): {rel_path}")
                    continue
                
                # Check if this looks like an OrcaSlicer profile
                # Profiles typically have 'name' field or specific profile fields
                if not isinstance(data, dict):
                    self.log(f"  SKIP (not a dict): {rel_path}")
                    continue
                
                # Check for profile-like fields
                profile_indicators = ['name', 'filament_type', 'layer_height', 'nozzle_diameter', 
                                     'bed_temperature', 'nozzle_temperature', 'print_settings_id',
                                     'filament_settings_id', 'printer_settings_id', 'wall_loops',
                                     'sparse_infill_density', 'machine_start_gcode']
                
                has_profile_fields = any(field in data for field in profile_indicators)
                
                if not has_profile_fields:
                    self.log(f"  SKIP (not a profile): {rel_path}")
                    continue
                
                # This looks like a profile!
                name = data.get('name', os.path.basename(filepath))
                issues = self.check_profile(data)
                status = "⚠️ Broken" if issues else "✅ OK"
                
                if issues:
                    broken_count += 1
                    self.log(f"  BROKEN: {rel_path} - {', '.join(issues)}")
                else:
                    self.log(f"  OK: {rel_path}")
                
                self.profiles.append({
                    'path': filepath,
                    'name': name,
                    'folder': folder,
                    'status': status,
                    'issues': issues,
                    'data': data
                })
                
                # Add to tree
                item_id = self.tree.insert('', tk.END, values=(
                    name,
                    folder,
                    status,
                    ', '.join(issues) if issues else 'None'
                ))
                
                if issues:
                    self.tree.item(item_id, tags=('broken',))
                
                total_found += 1
                
            except Exception as e:
                self.log(f"  ERROR reading {rel_path}: {e}")
        
        # Configure tag colors
        self.tree.tag_configure('broken', foreground='#cc0000')
        
        # Update stats
        self.stats_label.config(text=f"Found {total_found} profiles ({broken_count} need fixing)")
        
        self.log("")
        self.log(f"=== SCAN COMPLETE: {total_found} profiles found, {broken_count} need fixing ===")
        
        if total_found == 0:
            self.log("")
            self.log("TIP: If you expected profiles here, try:")
            self.log("  1. Navigate to the 'user' subfolder")
            self.log("  2. Or try a subfolder like 'filament', 'process', or 'machine'")
            self.log("  3. Make sure files end with .json")
    
    def check_profile(self, data):
        """Check a profile for issues."""
        issues = []
        
        # Check inherits field
        inherits = data.get('inherits', None)
        if inherits is None:
            issues.append('Missing "inherits"')
        elif inherits != "":
            issues.append(f'Has inheritance: "{inherits[:30]}..."' if len(str(inherits)) > 30 else f'Has inheritance: "{inherits}"')
        
        # Check from field
        from_field = data.get('from', '')
        if from_field.lower() != 'user':
            if from_field:
                issues.append(f'"from": "{from_field}"')
            else:
                issues.append('Missing "from"')
        
        # Check version field
        if 'version' not in data:
            issues.append('Missing "version"')
        
        # Check instantiation field
        if 'instantiation' not in data:
            issues.append('Missing "instantiation"')
        
        return issues
    
    def select_all(self):
        for item in self.tree.get_children():
            self.tree.selection_add(item)
    
    def select_broken(self):
        self.tree.selection_remove(*self.tree.selection())
        for i, item in enumerate(self.tree.get_children()):
            if self.profiles[i]['issues']:
                self.tree.selection_add(item)
    
    def deselect_all(self):
        self.tree.selection_remove(*self.tree.selection())
    
    def view_details(self):
        """View details of selected profile."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Info", "Please select a profile to view.")
            return
        
        item = selection[0]
        idx = self.tree.index(item)
        profile = self.profiles[idx]
        
        details_win = tk.Toplevel(self.root)
        details_win.title(f"Profile: {profile['name']}")
        details_win.geometry("700x500")
        
        text = scrolledtext.ScrolledText(details_win, wrap=tk.WORD, font=('Consolas', 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text.insert(tk.END, f"File: {profile['path']}\n")
        text.insert(tk.END, f"Status: {profile['status']}\n")
        text.insert(tk.END, f"Issues: {', '.join(profile['issues']) if profile['issues'] else 'None'}\n")
        text.insert(tk.END, "\n" + "="*60 + "\n\n")
        
        if profile['data']:
            # Show the critical fields at the top
            text.insert(tk.END, "=== CRITICAL FIELDS ===\n")
            text.insert(tk.END, f'  "name": "{profile["data"].get("name", "MISSING")}"\n')
            text.insert(tk.END, f'  "inherits": "{profile["data"].get("inherits", "MISSING")}"\n')
            text.insert(tk.END, f'  "from": "{profile["data"].get("from", "MISSING")}"\n')
            text.insert(tk.END, f'  "version": "{profile["data"].get("version", "MISSING")}"\n')
            text.insert(tk.END, f'  "instantiation": "{profile["data"].get("instantiation", "MISSING")}"\n')
            text.insert(tk.END, "\n=== FULL JSON ===\n\n")
            text.insert(tk.END, json.dumps(profile['data'], indent=2))
        else:
            text.insert(tk.END, "Error: Could not read profile data")
    
    def open_folder(self):
        """Open the folder."""
        path = self.orca_path.get()
        if os.path.isdir(path):
            if os.name == 'nt':
                os.startfile(path)
            elif sys.platform == 'darwin':
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        else:
            messagebox.showerror("Error", f"Directory not found:\n{path}")
    
    def fix_selected(self):
        """Fix all selected profiles."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Info", "Please select profiles to fix.")
            return
        
        to_fix = []
        for item in selection:
            idx = self.tree.index(item)
            profile = self.profiles[idx]
            if profile['data'] and profile['issues']:
                to_fix.append((idx, profile))
        
        if not to_fix:
            messagebox.showinfo("Info", "No broken profiles selected.\nOnly profiles with issues need fixing.")
            return
        
        msg = f"Fix {len(to_fix)} profile(s)?\n\nThis will:\n"
        msg += '• Set "inherits" to "" (empty)\n'
        msg += '• Set "from" to "User"\n'
        msg += '• Add "version" if missing\n'
        msg += '• Add "instantiation" if missing\n\n'
        msg += "Backups will be created automatically."
        
        if not messagebox.askyesno("Confirm Fix", msg):
            return
        
        # Create backup folder
        backup_dir = os.path.join(self.orca_path.get(), '_backups', datetime.now().strftime('%Y%m%d_%H%M%S'))
        os.makedirs(backup_dir, exist_ok=True)
        
        self.log("")
        self.log(f"=== FIXING {len(to_fix)} PROFILES ===")
        self.log(f"Backup folder: {backup_dir}")
        
        fixed = 0
        errors = []
        
        for idx, profile in to_fix:
            try:
                # Create backup (preserve folder structure)
                rel_path = os.path.relpath(profile['path'], self.orca_path.get())
                backup_path = os.path.join(backup_dir, rel_path)
                os.makedirs(os.path.dirname(backup_path), exist_ok=True)
                shutil.copy2(profile['path'], backup_path)
                
                # Fix the profile
                data = profile['data'].copy()
                
                changes = []
                
                # Apply fixes
                if data.get('inherits', None) != "":
                    old_val = data.get('inherits', 'MISSING')
                    data['inherits'] = ""
                    changes.append(f'inherits: "{old_val}" -> ""')
                
                if data.get('from', '').lower() != 'user':
                    old_val = data.get('from', 'MISSING')
                    data['from'] = "User"
                    changes.append(f'from: "{old_val}" -> "User"')
                
                if 'version' not in data:
                    data['version'] = "1.10.0.1"
                    changes.append('Added version: "1.10.0.1"')
                
                if 'instantiation' not in data:
                    data['instantiation'] = "true"
                    changes.append('Added instantiation: "true"')
                
                # Write back
                with open(profile['path'], 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4)
                
                self.log(f"  FIXED: {profile['name']}")
                for change in changes:
                    self.log(f"    - {change}")
                
                fixed += 1
                
                # Update stored data
                self.profiles[idx]['data'] = data
                self.profiles[idx]['issues'] = []
                self.profiles[idx]['status'] = "✅ Fixed"
                
                # Update tree
                item = self.tree.get_children()[idx]
                self.tree.item(item, values=(
                    profile['name'],
                    profile['folder'],
                    "✅ Fixed",
                    "None"
                ))
                self.tree.item(item, tags=())
                
            except Exception as e:
                self.log(f"  ERROR: {profile['name']} - {str(e)}")
                errors.append(f"{profile['name']}: {str(e)}")
        
        self.log("")
        self.log(f"=== COMPLETE: Fixed {fixed}/{len(to_fix)} profiles ===")
        
        # Show results
        msg = f"✅ Fixed {fixed} profile(s)!\n\nBackups saved to:\n{backup_dir}"
        if errors:
            msg += f"\n\n⚠️ Errors ({len(errors)}):\n" + "\n".join(errors[:5])
        
        msg += "\n\n⚠️ IMPORTANT: Restart OrcaSlicer to verify profiles persist!"
        
        messagebox.showinfo("Complete", msg)
        
        # Update stats
        broken_count = sum(1 for p in self.profiles if p['issues'])
        total = len(self.profiles)
        self.stats_label.config(text=f"Found {total} profiles ({broken_count} need fixing)")


def main():
    root = tk.Tk()
    
    # Better theme
    try:
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        # Make buttons slightly larger
        style.configure('TButton', padding=5)
    except:
        pass
    
    app = OrcaProfileFixer(root)
    root.mainloop()


if __name__ == '__main__':
    main()

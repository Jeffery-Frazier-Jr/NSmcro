import sys
import os
import json
import time
import shutil
import threading
import re
import pygetwindow as gw
import pydirectinput
import pyautogui
import keyboard
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QComboBox, QLabel, 
                             QListWidget, QDoubleSpinBox, QLineEdit, QFileDialog, 
                             QInputDialog, QMessageBox, QDialog, QSpinBox, 
                             QFormLayout, QDialogButtonBox, QCheckBox, QListWidgetItem,
                             QGroupBox, QSplitter, QScrollArea, QTextEdit, QSizePolicy)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QPalette, QColor

# --- DIRECTORY SETUP ---
CONFIG_DIR = "config"
MACRO_DIR = "macros"
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")

for directory in [CONFIG_DIR, MACRO_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

def load_settings():
    default_settings = {
        "toggle_hotkey": "f9",
        "mouse_hotkey": "f8",
        "overwrite_on_import": False,
        "color_key": "#e6f7ff",       # Light blue
        "color_delay": "#fffbe6",     # Light yellow
        "color_click": "#f6ffed",     # Light green
        "color_move": "#f9f0ff",      # Light purple
        "color_scroll": "#fff0f6"     # Light pink
    }
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                loaded = json.load(f)
                return {**default_settings, **loaded}
        except:
            return default_settings
    else:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(default_settings, f, indent=4)
        return default_settings

def save_settings(settings_dict):
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings_dict, f, indent=4)

def get_pydirectinput_keys():
    return set(pydirectinput.KEYBOARD_MAPPING.keys())

# --- DIALOGS ---
class SettingsDialog(QDialog):
    def __init__(self, current_settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(350)
        self.settings = current_settings

        layout = QFormLayout(self)

        self.toggle_input = QLineEdit(self.settings["toggle_hotkey"])
        layout.addRow("Toggle Macro Hotkey:", self.toggle_input)

        self.mouse_input = QLineEdit(self.settings["mouse_hotkey"])
        layout.addRow("Grab Mouse Hotkey:", self.mouse_input)

        self.overwrite_check = QCheckBox()
        self.overwrite_check.setChecked(self.settings.get("overwrite_on_import", False))
        layout.addRow("Overwrite on Import:", self.overwrite_check)

        layout.addRow(QLabel("<b>Action Colors (Hex Codes):</b>"), QLabel(""))

        self.color_key = QLineEdit(self.settings.get("color_key", "#e6f7ff"))
        layout.addRow("Keyboard Color:", self.color_key)

        self.color_delay = QLineEdit(self.settings.get("color_delay", "#fffbe6"))
        layout.addRow("Delay Color:", self.color_delay)

        self.color_click = QLineEdit(self.settings.get("color_click", "#f6ffed"))
        layout.addRow("Mouse Click Color:", self.color_click)

        self.color_move = QLineEdit(self.settings.get("color_move", "#f9f0ff"))
        layout.addRow("Mouse Move Color:", self.color_move)

        self.color_scroll = QLineEdit(self.settings.get("color_scroll", "#fff0f6"))
        layout.addRow("Mouse Scroll Color:", self.color_scroll)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_new_settings(self):
        import keyboard # Ensure this is accessible
        
        # Test toggle hotkey
        toggle_val = self.toggle_input.text().lower().strip()
        try:
            keyboard.parse_hotkey(toggle_val)
            self.settings["toggle_hotkey"] = toggle_val
        except ValueError:
            QMessageBox.warning(self, "Invalid Hotkey", f"'{toggle_val}' is invalid. Reverting to 'f9'.")
            self.settings["toggle_hotkey"] = "f9"

        # Test mouse grab hotkey
        mouse_val = self.mouse_input.text().lower().strip()
        try:
            keyboard.parse_hotkey(mouse_val)
            self.settings["mouse_hotkey"] = mouse_val
        except ValueError:
            QMessageBox.warning(self, "Invalid Hotkey", f"'{mouse_val}' is invalid. Reverting to 'f8'.")
            self.settings["mouse_hotkey"] = "f8"

        self.settings["overwrite_on_import"] = self.overwrite_check.isChecked()
        self.settings["color_key"] = self.color_key.text()
        self.settings["color_delay"] = self.color_delay.text()
        self.settings["color_click"] = self.color_click.text()
        self.settings["color_move"] = self.color_move.text()
        self.settings["color_scroll"] = self.color_scroll.text()
        
        return self.settings
        
class SaveMacroDialog(QDialog):
    def __init__(self, current_target, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Save Macro")
        self.setMinimumWidth(300)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Macro Name:"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        self.save_target_check = QCheckBox(f"Save Target Application ({current_target})")
        self.save_target_check.setChecked(False) # Default to off per your request
        
        # Disable the checkbox if they haven't actually selected a real application
        if current_target in ["--- SELECT TARGET ---", "Desktop (Background)"]:
            self.save_target_check.setEnabled(False)
            self.save_target_check.setText("Save Target Application (None selected)")

        layout.addWidget(self.save_target_check)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_data(self):
        return self.name_input.text().strip(), self.save_target_check.isChecked()

class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Supported Keys Reference")
        self.resize(400, 500)
        layout = QVBoxLayout(self)
        
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        help_text = """<h3>Supported pydirectinput Keys</h3>
        <p><b>Letters & Numbers:</b> a-z, 0-9</p>
        <p><b>Modifiers:</b> shift, shiftleft, shiftright, ctrl, ctrlleft, ctrlright, alt, altleft, altright, win, winleft, winright</p>
        <p><b>Navigation:</b> space, enter, tab, backspace, escape (or esc), up, down, left, right, home, end, pageup, pagedown</p>
        <p><b>Function Keys:</b> f1 through f24</p>
        <p><b>Punctuation:</b> ` - = [ ] \\ ; ' , . /</p>
        <p><b>System:</b> capslock, numlock, scrolllock, insert, delete, printscreen, pause, apps</p>
        <p><b>Numpad:</b> num0-num9, num-, num+, num., num/, num*, numenter</p>
        <p><b>Media:</b> volumeup, volumedown, volumemute, nexttrack, prevtrack, playpause, stop</p>
        """
        text_edit.setHtml(help_text)
        layout.addWidget(text_edit)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

class NoScrollComboBox(QComboBox):
    def wheelEvent(self, event):
        # Ignore the scroll wheel event so it passes through to the scroll area
        event.ignore()

# --- BACKGROUND WORKER ---
class MacroWorker(QThread):
    status_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.is_running = False
        self.target_window_title = ""
        self.macro_tracks = [[]] 
        self.held_inputs = set() 

    def is_valid_focus(self):
        if not self.require_focus:
                return True
    
        active_window = gw.getActiveWindow()
        active_title = active_window.title if active_window else ""
        
        if self.target_window_title == "Desktop (Background)":
            return active_title in ["", "Program Manager"]
        else:
            return active_window and active_title == self.target_window_title

    def run(self):
        while True:
            if self.is_running and self.target_window_title and any(self.macro_tracks):
                if self.is_valid_focus():
                    self.status_signal.emit(f"Running macro in: {self.target_window_title}")
                    self.execute_macro()
                else:
                    self.status_signal.emit("Target window not focused. Paused...")
                    time.sleep(1)
            else:
                time.sleep(0.1)

    def execute_macro(self):
        threads = []
        self.held_inputs.clear() 

        for track in self.macro_tracks:
            if track: 
                t = threading.Thread(target=self.run_track, args=(track,))
                threads.append(t)
                t.start()
        
        for t in threads:
            while t.is_alive():
                t.join(0.05)
                if not self.is_running:
                    break

    def perform_release(self, input_type, input_name):
        try:
            if input_type == 'key':
                pydirectinput.keyUp(input_name)
            else:
                pydirectinput.mouseUp(button=input_name)
            
            held_key = (input_type, input_name)
            if held_key in self.held_inputs:
                self.held_inputs.remove(held_key)
        except: pass

    def perform_press(self, input_type, input_name):
        if not self.is_running or not self.is_valid_focus(): return
        try:
            if input_type == 'key':
                pydirectinput.keyDown(input_name)
            else:
                pydirectinput.mouseDown(button=input_name)
            self.held_inputs.add((input_type, input_name))
        except: pass

    def release_track_held_inputs(self, track_held_set):
        for input_type, input_name in list(track_held_set):
            self.perform_release(input_type, input_name)

    def run_track(self, track_steps):
        track_held_inputs = set() 
        
        for action, details in track_steps:
            if not self.is_running or not self.is_valid_focus():
                break

            if action == 'key':
                keys = [k.strip() for k in details['key'].split(',')]
                duration = details['duration']
                
                for key in keys:
                    self.perform_press('key', key)
                    track_held_inputs.add(('key', key))
                
                time.sleep(duration)
                
                for key in reversed(keys):
                    self.perform_release('key', key)
                    track_held_inputs.discard(('key', key))
            
            elif action == 'delay':
                time.sleep(details['duration'])
            
            elif action == 'mouse_click':
                btn = details['button']
                self.perform_press('mouse', btn)
                track_held_inputs.add(('mouse', btn))
                time.sleep(details['duration'])
                self.perform_release('mouse', btn)
                track_held_inputs.discard(('mouse', btn))
            
            elif action == 'mouse_move':
                target_x, target_y = details['x'], details['y']
                duration = details['duration']
                is_drag = details.get('drag', False)
                drag_button = details.get('drag_button', 'left') 
                drag_type = details.get('drag_type', 'mouse') 
                
                if is_drag:
                    self.perform_press(drag_type, drag_button)
                    track_held_inputs.add((drag_type, drag_button))
                    time.sleep(0.01) 
                
                if duration <= 0:
                    pydirectinput.moveTo(target_x, target_y)
                else:
                    start_x, start_y = pyautogui.position()
                    start_time = time.perf_counter() 
                    
                    while True:
                        if not self.is_running or not self.is_valid_focus(): 
                            break
                            
                        current_time = time.perf_counter()
                        elapsed = current_time - start_time
                        progress = elapsed / duration
                        
                        if progress >= 1.0:
                            pydirectinput.moveTo(target_x, target_y)
                            break
                        
                        current_x = int(start_x + (target_x - start_x) * progress)
                        current_y = int(start_y + (target_y - start_y) * progress)
                        
                        pydirectinput.moveTo(current_x, current_y)
                        time.sleep(0.005)

                if is_drag:
                    self.perform_release(drag_type, drag_button)
                    track_held_inputs.discard((drag_type, drag_button))

            elif action == 'mouse_scroll':
                pyautogui.scroll(details['amount'])
                
            time.sleep(0.05)

        self.release_track_held_inputs(track_held_inputs)

# --- MAIN WINDOW ---
class MainWindow(QMainWindow):
    hotkey_toggle_signal = pyqtSignal()
    hotkey_mouse_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NSmcro")
        self.setMinimumSize(700, 450) 

        self.settings = load_settings()
        self.macro_tracks = [[]] 
        self.track_lists = [] 

        self.hotkey_toggle_signal.connect(self.toggle_macro)
        self.hotkey_mouse_signal.connect(self.grab_mouse_position)

        main_layout = QVBoxLayout()
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        # --- MENU BAR / TOP CONTROLS ---
        top_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save Macro")
        self.save_btn.clicked.connect(self.save_macro)
        self.import_btn = QPushButton("Import Macro")
        self.import_btn.clicked.connect(self.import_macro)
        self.help_btn = QPushButton("❓ Help / Keys")
        self.help_btn.clicked.connect(self.open_help)
        self.settings_btn = QPushButton("⚙️ Settings")
        self.settings_btn.clicked.connect(self.open_settings)
        
        top_layout.addWidget(self.save_btn)
        top_layout.addWidget(self.import_btn)
        top_layout.addStretch()
        top_layout.addWidget(self.help_btn)        
        top_layout.addWidget(self.settings_btn)
        main_layout.addLayout(top_layout)

        # --- HORIZONTAL SPLITTER SETUP ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        # == LEFT PANEL (Action categorized controls) ==
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        
        # Lowered minimum so the 700px window minimum isn't violated
        left_scroll.setMinimumWidth(280) 
        
        # Removed setMaximumWidth to allow scaling, and set policy to prefer its ideal size
        left_scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # Target Config
        target_group = QGroupBox("Target Configuration")
        target_layout = QVBoxLayout(target_group)
        self.window_dropdown = NoScrollComboBox()
        self.refresh_windows()
        self.refresh_btn = QPushButton("Refresh Apps")
        self.refresh_btn.clicked.connect(self.refresh_windows)
        
        self.require_focus_check = QCheckBox("Require Window Focus (Targeted)")
        self.require_focus_check.setChecked(True) # Default to ON for safety
        
        target_layout.addWidget(QLabel("Target Application:"))
        target_layout.addWidget(self.window_dropdown)
        target_layout.addWidget(self.refresh_btn)
        target_layout.addWidget(self.require_focus_check)
        left_layout.addWidget(target_group)

        # Track Routing
        route_layout = QHBoxLayout()
        route_layout.addWidget(QLabel("<b>Add actions to sequence:</b>"))
        self.track_selector = NoScrollComboBox()
        route_layout.addWidget(self.track_selector)
        left_layout.addLayout(route_layout)

        # 1. Keyboard
        key_group = QGroupBox("Keyboard Action")
        key_layout = QVBoxLayout(key_group)
        row1 = QHBoxLayout()
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("Key (e.g., w, space, enter)")
        self.key_duration = QDoubleSpinBox()
        self.key_duration.setPrefix("Hold duration: "); self.key_duration.setSuffix("s"); self.key_duration.setValue(0.1)
        row1.addWidget(self.key_input); row1.addWidget(self.key_duration)
        self.add_key_btn = QPushButton("Add Key Step")
        self.add_key_btn.clicked.connect(self.add_key_step)
        key_layout.addLayout(row1); key_layout.addWidget(self.add_key_btn)
        left_layout.addWidget(key_group)

        # 2. Mouse Click
        click_group = QGroupBox("Mouse Click")
        click_layout = QVBoxLayout(click_group)
        row2 = QHBoxLayout()
        self.mouse_btn_dropdown = NoScrollComboBox(); self.mouse_btn_dropdown.addItems(["left", "right", "middle"])
        self.mouse_click_duration = QDoubleSpinBox()
        self.mouse_click_duration.setPrefix("Click duration: "); self.mouse_click_duration.setSuffix("s"); self.mouse_click_duration.setValue(0.1)
        row2.addWidget(self.mouse_btn_dropdown); row2.addWidget(self.mouse_click_duration)
        self.add_mouse_click_btn = QPushButton("Add Click Step")
        self.add_mouse_click_btn.clicked.connect(self.add_mouse_click)
        click_layout.addLayout(row2); click_layout.addWidget(self.add_mouse_click_btn)
        left_layout.addWidget(click_group)

        # 3. Mouse Move
        move_group = QGroupBox("Mouse Movement")
        move_layout = QVBoxLayout(move_group)
        row3 = QHBoxLayout()
        self.mouse_x = QSpinBox(); self.mouse_x.setRange(-9999, 9999); self.mouse_x.setPrefix("X: ")
        self.mouse_y = QSpinBox(); self.mouse_y.setRange(-9999, 9999); self.mouse_y.setPrefix("Y: ")
        self.mouse_move_duration = QDoubleSpinBox()
        self.mouse_move_duration.setPrefix("Travel Time: "); self.mouse_move_duration.setSuffix("s")
        row3.addWidget(self.mouse_x); row3.addWidget(self.mouse_y); row3.addWidget(self.mouse_move_duration)
        
        drag_config_layout = QHBoxLayout()
        self.mouse_drag_check = QCheckBox("Drag Functionality")
        self.drag_button_type_dropdown = NoScrollComboBox()
        self.drag_button_type_dropdown.addItems(["Mouse Click", "Keyboard Key"])
        self.drag_input_field = QLineEdit("left") 
        
        drag_config_layout.addWidget(self.mouse_drag_check)
        drag_config_layout.addWidget(self.drag_button_type_dropdown)
        drag_config_layout.addWidget(self.drag_input_field)
        
        move_layout.addLayout(row3)
        move_layout.addLayout(drag_config_layout)
        
        self.add_mouse_move_btn = QPushButton("Add Movement Step")
        self.add_mouse_move_btn.clicked.connect(self.add_mouse_move)
        move_layout.addWidget(self.add_mouse_move_btn)
        left_layout.addWidget(move_group)

        # 4. Misc
        misc_group = QGroupBox("Sequence Delays / Scroll")
        misc_layout = QVBoxLayout(misc_group)
        row4 = QHBoxLayout()
        self.delay_input = QDoubleSpinBox(); self.delay_input.setSuffix("s delay"); self.delay_input.setValue(1.0)
        self.add_delay_btn = QPushButton("Add Delay Step")
        self.add_delay_btn.clicked.connect(self.add_delay_step)
        row4.addWidget(self.delay_input); row4.addWidget(self.add_delay_btn)
        
        row5 = QHBoxLayout()
        self.scroll_input = QSpinBox(); self.scroll_input.setRange(-1000, 1000); self.scroll_input.setSuffix(" clicks"); self.scroll_input.setValue(100)
        self.add_scroll_btn = QPushButton("Add Scroll Step")
        self.add_scroll_btn.clicked.connect(self.add_scroll)
        row5.addWidget(self.scroll_input); row5.addWidget(self.add_scroll_btn)
        
        misc_layout.addLayout(row4); misc_layout.addLayout(row5)
        left_layout.addWidget(misc_group)
        
        left_layout.addStretch()
        left_scroll.setWidget(left_panel)

        # == RIGHT PANEL (Timeline View) ==
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        timeline_header = QHBoxLayout()
        timeline_header.addWidget(QLabel("<b>Sequences</b>"))
        
        self.add_track_btn = QPushButton("➕ Add New track")
        self.add_track_btn.clicked.connect(self.add_track)
        timeline_header.addWidget(self.add_track_btn)
        
        self.clear_all_btn = QPushButton("Clear All Sequences")
        self.clear_all_btn.clicked.connect(self.clear_all_tracks)
        timeline_header.addWidget(self.clear_all_btn)
        right_layout.addLayout(timeline_header)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.tracks_container = QWidget()
        self.tracks_layout = QHBoxLayout(self.tracks_container)
        # FIX: Restore left alignment for the track containers
        self.tracks_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.scroll_area.setWidget(self.tracks_container)
        right_layout.addWidget(self.scroll_area)

        splitter.addWidget(left_scroll)
        splitter.addWidget(right_panel)
        
        # Set the "ideal" target sizes (Left ~430, Right ~450). 
        # The splitter will try to satisfy these numbers as the window expands.
        splitter.setSizes([430, 450])
        
        # Make BOTH panels stretchable so they scale up proportionally on large monitors
        splitter.setStretchFactor(0, 1) 
        splitter.setStretchFactor(1, 1) 
        
        # Prevent users from accidentally hiding either panel completely
        splitter.setCollapsible(0, False) 
        splitter.setCollapsible(1, False)

        # --- EXECUTION AREA ---
        exec_layout = QHBoxLayout()
        self.toggle_btn = QPushButton("Start/Execute Timeline Macro")
        self.toggle_btn.setMinimumHeight(50) 
        self.toggle_btn.clicked.connect(self.toggle_macro)
        exec_layout.addWidget(self.toggle_btn)
        main_layout.addLayout(exec_layout)

        self.status_label = QLabel("Status: Idle")
        main_layout.addWidget(self.status_label)

        self.worker = MacroWorker()
        self.worker.status_signal.connect(self.update_status)
        self.worker.start()

        self.hook_hotkeys()
        self.update_toggle_btn_text()
        self.render_all_tracks()

    # --- HOTKEYS & SETTINGS ---
    def hook_hotkeys(self):
        keyboard.unhook_all()
        keyboard.add_hotkey(self.settings["toggle_hotkey"], lambda: self.hotkey_toggle_signal.emit())
        keyboard.add_hotkey(self.settings["mouse_hotkey"], lambda: self.hotkey_mouse_signal.emit())

    def grab_mouse_position(self):
        x, y = pyautogui.position()
        self.mouse_x.setValue(x)
        self.mouse_y.setValue(y)
        self.update_status(f"Grabbed Mouse Coords: ({x}, {y})")

    def open_settings(self):
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            self.settings = dialog.get_new_settings()
            save_settings(self.settings)
            self.hook_hotkeys()
            self.update_toggle_btn_text()
            self.render_all_tracks()
            self.update_status("Settings Updated!")
    
    def open_help(self):
        dialog = HelpDialog(self)
        dialog.exec()

    def update_toggle_btn_text(self):
        state = "Stop" if self.worker.is_running else "Start"
        toggle_txt = f"{state} Timeline Execution"
        color = "#f8d3d3" if self.worker.is_running else "#d3f8d3"
        self.toggle_btn.setText(f"{toggle_txt} ({self.settings['toggle_hotkey'].upper()})")
        self.toggle_btn.setStyleSheet(f"font-size: 16px; font-weight: bold; background-color: {color};")

    def refresh_windows(self):
        self.window_dropdown.clear()
        
        valid_targets = []
        valid_targets.append("--- SELECT TARGET ---") 
        valid_targets.append("Desktop (Background)") 
        valid_targets.extend(sorted([w.title for w in gw.getWindowsWithTitle('') if w.title]))
        
        self.window_dropdown.addItems(valid_targets)
        self.window_dropdown.setCurrentIndex(0)

    # ==========================================================
    # == TIMELINE TRACK MANAGEMENT & UI RENDERING ==
    # ==========================================================
    def add_track(self):
        self.macro_tracks.append([])
        self.render_all_tracks()

    def delete_track(self, index):
        if len(self.macro_tracks) > 1:
            self.macro_tracks.pop(index)
            self.render_all_tracks()

    def clear_all_tracks(self):
        self.macro_tracks = [[]]
        self.render_all_tracks()

    def get_selected_track_idx(self):
        idx = self.track_selector.currentIndex()
        return idx if idx >= 0 else 0

    def render_all_tracks(self):
        # 1. Capture State
        current_selection_cache = self.track_selector.currentIndex()
        
        h_scroll = self.scroll_area.horizontalScrollBar().value()
        v_scroll = self.scroll_area.verticalScrollBar().value()
        
        list_scrolls = []
        for lw in self.track_lists:
            list_scrolls.append({
                'v': lw.verticalScrollBar().value(),
                'h': lw.horizontalScrollBar().value()
            })

        # 2. Clear UI
        self.track_selector.clear()
        
        for i in reversed(range(self.tracks_layout.count())): 
            widget = self.tracks_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
                
        self.track_lists = [] 
        total_time_on_macro = 0.0

        # 3. Rebuild UI
        for idx, track_steps in enumerate(self.macro_tracks):
            self.track_selector.addItem(f"Sequence {idx + 1}")
            
            track_container = QWidget()
            track_container.setMinimumWidth(450)
            
            # FIX: Force vertical expansion to solve the "cursed" height issue
            track_container.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
            
            track_layout = QVBoxLayout(track_container)
            track_layout.setContentsMargins(0, 0, 5, 0)
            
            header_layout = QHBoxLayout()
            header_layout.addWidget(QLabel(f"<b>Sequence {idx + 1}</b>"))
            if len(self.macro_tracks) > 1:
                del_btn = QPushButton("❌")
                del_btn.setFixedWidth(30)
                del_btn.clicked.connect(lambda _, i=idx: self.delete_track(i))
                header_layout.addWidget(del_btn)
            track_layout.addLayout(header_layout)
            
            list_widget = QListWidget()
            list_widget.setSelectionMode(QListWidget.SelectionMode.NoSelection)
            self.track_lists.append(list_widget)
            track_layout.addWidget(list_widget)
            self.tracks_layout.addWidget(track_container)
            
            current_time = 0.0
            for step_idx, (action, details) in enumerate(track_steps):
                duration = details.get('duration', 0.0)
                if action == 'mouse_scroll':
                    duration = 0.0

                step_start_time = current_time
                step_end_time = current_time + duration + 0.05 
                time_block_str = f"[{step_start_time:.2f}s - {step_end_time:.2f}s]"
                
                self.add_timeline_row(idx, list_widget, action, details, time_block_str, step_idx)
                current_time = step_end_time

            if current_time > total_time_on_macro:
                total_time_on_macro = current_time

        if 0 <= current_selection_cache < self.track_selector.count():
            self.track_selector.setCurrentIndex(current_selection_cache)

        self.update_macro_summary(total_time_on_macro)

        # 4. Deferred State Restoration (Solves the snapping bug)
        def apply_scrolls():
            self.scroll_area.horizontalScrollBar().setValue(h_scroll)
            self.scroll_area.verticalScrollBar().setValue(v_scroll)
            for i, lw in enumerate(self.track_lists):
                if i < len(list_scrolls):
                    lw.verticalScrollBar().setValue(list_scrolls[i]['v'])
                    lw.horizontalScrollBar().setValue(list_scrolls[i]['h'])
                    
        # Apply the scrollbar positions immediately after UI finishes painting
        QTimer.singleShot(0, apply_scrolls)

    def update_macro_summary(self, total_time):
        total_steps = sum(len(track) for track in self.macro_tracks)
        num_tracks = len(self.macro_tracks)
        summary = f"Timeline Summary: {total_time:.2f}s duration | {total_steps} total steps across {num_tracks} sequence(s)"
        self.update_status(summary)

    def add_timeline_row(self, track_idx, list_widget, action, details, time_block, step_idx):
        item = QListWidgetItem(list_widget)
        
        row_widget = QWidget()
        row_widget.setObjectName("RowWidget")
        
        color_map = {
            'key': self.settings.get('color_key', '#e6f7ff'),
            'delay': self.settings.get('color_delay', '#fffbe6'),
            'mouse_click': self.settings.get('color_click', '#f6ffed'),
            'mouse_move': self.settings.get('color_move', '#f9f0ff'),
            'mouse_scroll': self.settings.get('color_scroll', '#fff0f6')
        }
        bg_color = color_map.get(action, '#ffffff')
        row_widget.setStyleSheet(f"#RowWidget {{ background-color: {bg_color}; border-radius: 4px; border: 1px solid #d9d9d9; }}")

        # Create the main vertical layout for the entire row (allows expandable content below)
        main_row_layout = QVBoxLayout(row_widget)
        main_row_layout.setContentsMargins(0, 0, 0, 0)
        
        # Top layout for the standard visible controls
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(5, 5, 5, 5)

        time_label = QLabel(f"<span style='color: gray; font-size: 11px;'>{time_block}</span>")
        time_label.setFixedWidth(90)
        top_layout.addWidget(time_label)

        action_label_str = action.replace('_', ' ').title()
        action_label = QLabel(f"<b>{action_label_str}</b>:")
        action_label.setFixedWidth(90)
        top_layout.addWidget(action_label)

        if action == 'key':
            key_edit = QLineEdit(details['key']); key_edit.setFixedWidth(60)
            
            def validate_and_update_timeline_key():
                text = key_edit.text().lower().strip()
                if not text: text = "space" # Fallback if they just clear it
                
                keys = [k.strip() for k in text.split(',')]
                is_valid = True
                for k in keys:
                    if not self.validate_pydirectinput_key(k):
                        is_valid = False
                        break
                
                if is_valid:
                    details['key'] = text # Safe to update dictionary
                else:
                    # Invalid! Revert the UI to the dictionary's last known safe value
                    bad_input = text
                    key_edit.setText(details['key']) 
                    prev_status = self.status_label.text()
                    self.update_status(f"⚠️ Error: '{bad_input}' is invalid. Reverted.")
                    QTimer.singleShot(3000, lambda s=prev_status: self.update_status(s))

            # IMPORTANT: Uses editingFinished instead of textChanged
            key_edit.editingFinished.connect(validate_and_update_timeline_key)
            
            dur_spin = QDoubleSpinBox(); dur_spin.setSuffix("s"); dur_spin.setValue(details['duration'])
            dur_spin.valueChanged.connect(lambda val, d=details, lw=list_widget: self.update_step_and_refresh(val, d, 'duration', lw))
            top_layout.addWidget(QLabel("Key:")); top_layout.addWidget(key_edit)
            top_layout.addWidget(QLabel("Hold:")); top_layout.addWidget(dur_spin)

        elif action == 'delay':
            dur_spin = QDoubleSpinBox(); dur_spin.setSuffix("s"); dur_spin.setValue(details['duration'])
            dur_spin.valueChanged.connect(lambda val, d=details, lw=list_widget: self.update_step_and_refresh(val, d, 'duration', lw))
            top_layout.addWidget(QLabel("Wait:")); top_layout.addWidget(dur_spin)

        elif action == 'mouse_click':
            btn_drop = NoScrollComboBox(); btn_drop.addItems(["left", "right", "middle"]); btn_drop.setCurrentText(details['button'])
            btn_drop.currentTextChanged.connect(lambda text, d=details: d.update({'button': text}))
            dur_spin = QDoubleSpinBox(); dur_spin.setSuffix("s"); dur_spin.setValue(details['duration'])
            dur_spin.valueChanged.connect(lambda val, d=details, lw=list_widget: self.update_step_and_refresh(val, d, 'duration', lw))
            top_layout.addWidget(btn_drop); top_layout.addWidget(QLabel("Hold:")); top_layout.addWidget(dur_spin)

        elif action == 'mouse_move':
            dur_spin = QDoubleSpinBox(); dur_spin.setSuffix("s travel"); dur_spin.setValue(details['duration'])
            dur_spin.valueChanged.connect(lambda val, d=details, lw=list_widget: self.update_step_and_refresh(val, d, 'duration', lw))
            top_layout.addWidget(dur_spin)

            expand_btn = QPushButton("▼ Edit details"); expand_btn.setFixedWidth(90)
            top_layout.addWidget(expand_btn)

            expandable_panel = QWidget()
            expandable_panel.setObjectName("MoveExpandablePanel")
            expandable_panel.setStyleSheet("#MoveExpandablePanel { background-color: rgba(255,255,255,0.5); border-top: 1px solid #e0e0e0; }")
            panel_layout = QFormLayout(expandable_panel)
            panel_layout.setContentsMargins(10, 5, 10, 10)
            
            coords_row = QHBoxLayout()
            x_spin = QSpinBox(); x_spin.setRange(-9999, 9999); x_spin.setValue(details['x'])
            y_spin = QSpinBox(); y_spin.setRange(-9999, 9999); y_spin.setValue(details['y'])
            coords_row.addWidget(QLabel("X:")); coords_row.addWidget(x_spin)
            coords_row.addWidget(QLabel("Y:")); coords_row.addWidget(y_spin)
            panel_layout.addRow("Coords:", coords_row)

            drag_enabled = details.get('drag', False)
            drag_check = QCheckBox("Enable Custom Drag"); drag_check.setChecked(drag_enabled)
            
            drag_type = details.get('drag_type', 'mouse') 
            drag_button_current = details.get('drag_button', 'left') 
            
            drag_controls_widget = QWidget()
            drag_layout = QHBoxLayout(drag_controls_widget); drag_layout.setContentsMargins(0, 0, 0, 0)
            
            drag_button_type_dropdown = NoScrollComboBox()
            drag_button_type_dropdown.addItems(["Mouse Click", "Keyboard Key"])
            drag_input_field = QLineEdit(drag_button_current)

            def toggle_drag_features(state):
                details['drag'] = bool(state)
                drag_controls_widget.setEnabled(details['drag'])
            
            drag_check.stateChanged.connect(toggle_drag_features)
            
            def update_drag_type(txt, input_f, dur_field):
                new_type = 'key' if txt == "Keyboard Key" else 'mouse'
                details['drag_type'] = new_type
                
                if new_type == 'mouse':
                    input_f.setPlaceholderText("left, right, etc.")
                    if input_f.text().lower() not in ['left', 'right', 'middle']:
                        input_f.setText('left')
                else: 
                    input_f.setPlaceholderText("w, ctrl, a")
                    if input_f.text().lower().strip() in ['', 'left', 'right', 'middle']:
                        input_f.setText('space')

            drag_button_type_dropdown.currentIndexChanged.connect(lambda i, input_f=drag_input_field, dur_f=dur_spin: update_drag_type(drag_button_type_dropdown.currentText(), input_f, dur_f))
            def validate_and_update_timeline_drag():
                txt = drag_input_field.text().lower().strip()
                d_type = details.get('drag_type', 'mouse')
                is_valid = True
                
                if d_type == 'key':
                    if not txt or not self.validate_pydirectinput_key(txt):
                        is_valid = False
                else:
                    if txt not in ['left', 'right', 'middle']:
                        is_valid = False

                if is_valid:
                    details['drag_button'] = txt # Safe to update
                else:
                    # Invalid! Revert UI to the dictionary's safe value
                    bad_input = txt
                    safe_fallback = 'left' if d_type == 'mouse' else 'space'
                    drag_input_field.setText(details.get('drag_button', safe_fallback))
                    
                    prev_status = self.status_label.text()
                    self.update_status(f"⚠️ Error: '{bad_input}' is invalid for drag. Reverted.")
                    QTimer.singleShot(3000, lambda s=prev_status: self.update_status(s))

            drag_input_field.editingFinished.connect(validate_and_update_timeline_drag)
            
            if drag_type == 'key': drag_button_type_dropdown.setCurrentText("Keyboard Key")
            drag_controls_widget.setEnabled(drag_enabled)
            
            drag_layout.addWidget(drag_button_type_dropdown)
            drag_layout.addWidget(drag_input_field)

            panel_layout.addRow("", drag_check)
            panel_layout.addRow("Hold:", drag_controls_widget)

            x_spin.valueChanged.connect(lambda val, d=details: d.update({'x': val}))
            y_spin.valueChanged.connect(lambda val, d=details: d.update({'y': val}))
            
            expandable_panel.setVisible(False)
            
            def toggle_panel():
                if expandable_panel.isVisible():
                    expandable_panel.setVisible(False)
                    expand_btn.setText("▼ Edit details")
                    item.setSizeHint(row_widget.sizeHint())
                else:
                    expandable_panel.setVisible(True)
                    expand_btn.setText("▲ Collapse details")
                    item.setSizeHint(row_widget.sizeHint())
            
            expand_btn.clicked.connect(toggle_panel)

        elif action == 'mouse_scroll':
            amt_spin = QSpinBox(); amt_spin.setRange(-1000, 1000); amt_spin.setValue(details['amount'])
            amt_spin.valueChanged.connect(lambda val, d=details: d.update({'amount': val}))
            top_layout.addWidget(QLabel("Clicks:")); top_layout.addWidget(amt_spin)

        top_layout.addStretch()

        up_btn = QPushButton("↑"); up_btn.setFixedWidth(25)
        up_btn.clicked.connect(lambda _, t_idx=track_idx, ref=item: self.move_item_up(t_idx, ref))
        top_layout.addWidget(up_btn)

        down_btn = QPushButton("↓"); down_btn.setFixedWidth(25)
        down_btn.clicked.connect(lambda _, t_idx=track_idx, ref=item: self.move_item_down(t_idx, ref))
        top_layout.addWidget(down_btn)

        delete_btn = QPushButton("❌"); delete_btn.setFixedWidth(30); delete_btn.setStyleSheet("color: red; font-weight: bold;")
        delete_btn.clicked.connect(lambda _, t_idx=track_idx, ref=item: self.remove_sequence_item(t_idx, ref))
        top_layout.addWidget(delete_btn)

        # Assemble row
        main_row_layout.addLayout(top_layout)
        if action == 'mouse_move':
            main_row_layout.addWidget(expandable_panel)

        item.setSizeHint(row_widget.sizeHint())
        list_widget.setItemWidget(item, row_widget)

    def update_step_and_refresh(self, val, details_dict, key, list_widget):
        details_dict[key] = val
        track_widget = list_widget.parentWidget() 
        if track_widget:
            track_name = track_widget.findChild(QLabel).text() 
            match = re.search(r'Sequence (\d+)', track_name)
            if match:
                track_num = int(match.group(1))
                current_time = 0.0
                track_steps = self.macro_tracks[track_num-1]
                for s_idx, (act, dets) in enumerate(track_steps):
                    dur = dets.get('duration', 0.0)
                    if act == 'mouse_scroll': dur = 0.0
                    start = current_time
                    end = current_time + dur + 0.05
                    new_block = f"[{start:.2f}s - {end:.2f}s]"
                    
                    item_ref = list_widget.item(s_idx)
                    row_w = list_widget.itemWidget(item_ref)
                    if row_w:
                        main_layout = row_w.layout()
                        top_l = main_layout.itemAt(0).layout()
                        time_w = top_l.itemAt(0).widget()
                        if isinstance(time_w, QLabel):
                            time_w.setText(f"<span style='color: gray; font-size: 11px;'>{new_block}</span>")

                    current_time = end

    # ==========================================================
    # == REORDER / MOVE FUNCTIONS ==
    # ==========================================================
    def move_item_up(self, track_idx, item_reference):
        list_widget = self.track_lists[track_idx]
        row = list_widget.row(item_reference)
        if row > 0:
            track = self.macro_tracks[track_idx]
            track[row], track[row-1] = track[row-1], track[row]
            self.render_all_tracks()
            self.track_lists[track_idx].setCurrentRow(row-1)

    def move_item_down(self, track_idx, item_reference):
        list_widget = self.track_lists[track_idx]
        row = list_widget.row(item_reference)
        track = self.macro_tracks[track_idx]
        if row < len(track) - 1:
            track[row], track[row+1] = track[row+1], track[row]
            self.render_all_tracks()
            self.track_lists[track_idx].setCurrentRow(row+1)

    def remove_sequence_item(self, track_idx, item_reference):
        list_widget = self.track_lists[track_idx]
        row = list_widget.row(item_reference)
        if row >= 0:
            self.macro_tracks[track_idx].pop(row)
            self.render_all_tracks()

    # ==========================================================
    # == ACTION INPUT EDITING FUNCTIONS ==
    # ==========================================================
    def add_key_step(self):
        keys_text = self.key_input.text().lower().strip()
        if keys_text:
            keys = [k.strip() for k in keys_text.split(',')]
            valid_mappings = get_pydirectinput_keys()
            
            for k in keys:
                is_valid = k in valid_mappings
                
                # Wrap in a try-except so a completely malformed key doesn't crash the checker
                if not is_valid:
                    try:
                        if hasattr(pydirectinput, 'isValidKey'):
                            is_valid = pydirectinput.isValidKey(k)
                    except Exception:
                        is_valid = False

                if not is_valid:
                    # 1. Clear the box immediately so they can re-type
                    self.key_input.clear()
                    
                    # 2. Grab the current status message so we can restore it later
                    previous_status = self.status_label.text()
                    
                    # 3. Warn the user in the status bar
                    self.update_status(f"⚠️ Error: '{k}' is not a valid key. Try again.")
                    
                    # 4. Revert the status label back to normal after 3000ms (3 seconds)
                    QTimer.singleShot(3000, lambda: self.update_status(previous_status))
                    
                    # Stop execution so the bad key isn't added
                    return

            # If it passes validation, add the step normally
            idx = self.get_selected_track_idx()
            self.macro_tracks[idx].append(('key', {'key': keys_text, 'duration': self.key_duration.value()}))
            self.render_all_tracks()
            self.key_input.clear()

    def add_delay_step(self):
        idx = self.get_selected_track_idx()
        self.macro_tracks[idx].append(('delay', {'duration': self.delay_input.value()}))
        self.render_all_tracks()

    def add_mouse_click(self):
        idx = self.get_selected_track_idx()
        self.macro_tracks[idx].append(('mouse_click', {'button': self.mouse_btn_dropdown.currentText(), 'duration': self.mouse_click_duration.value()}))
        self.render_all_tracks()

    def add_mouse_move(self):
        idx = self.get_selected_track_idx()
        
        move_details = {
            'x': self.mouse_x.value(), 
            'y': self.mouse_y.value(), 
            'duration': self.mouse_move_duration.value()
        }
        
        if self.mouse_drag_check.isChecked():
            drag_type = self.drag_button_type_dropdown.currentText()
            drag_input = self.drag_input_field.text().lower().strip()
            
            is_valid = True
            if drag_type == "Keyboard Key":
                if not drag_input: 
                    drag_input = "space"
                if not self.validate_pydirectinput_key(drag_input):
                    is_valid = False
            else: 
                if drag_input not in ['left', 'right', 'middle']:
                    is_valid = False

            if not is_valid:
                self.drag_input_field.clear()
                prev_status = self.status_label.text()
                self.update_status(f"⚠️ Error: '{drag_input}' is invalid for drag. Step not added.")
                QTimer.singleShot(3000, lambda s=prev_status: self.update_status(s))
                return # Stop execution so we don't add the bad step

            move_details['drag'] = True
            move_details['drag_type'] = 'key' if drag_type == "Keyboard Key" else 'mouse'
            move_details['drag_button'] = drag_input

        self.macro_tracks[idx].append(('mouse_move', move_details))
        self.mouse_drag_check.setChecked(False) 
        self.render_all_tracks()

    def add_scroll(self):
        idx = self.get_selected_track_idx()
        self.macro_tracks[idx].append(('mouse_scroll', {'amount': self.scroll_input.value()}))
        self.render_all_tracks()

    # ==========================================================
    # == SAVE / LOAD LOGIC ==
    # ==========================================================
    def get_unique_filename(self, base_name):
        filename = f"{base_name}.nsmcro"
        filepath = os.path.join(MACRO_DIR, filename)
        if self.settings.get("overwrite_on_import", False) or not os.path.exists(filepath):
            return filepath
        n = 1
        while True:
            filename = f"{base_name} ({n}).nsmcro"
            filepath = os.path.join(MACRO_DIR, filename)
            if not os.path.exists(filepath):
                return filepath
            n += 1

    def save_macro(self):
        if not any(self.macro_tracks):
            QMessageBox.warning(self, "Error", "All your sequences are empty!")
            return
            
        current_target = self.window_dropdown.currentText()
        dialog = SaveMacroDialog(current_target, self)
        
        if dialog.exec():
            name, save_target = dialog.get_data()
            if name:
                filepath = self.get_unique_filename(name)
                
                # Wrap the tracks in a dictionary to support metadata
                save_data = {
                    "version": "1.1",
                    "tracks": self.macro_tracks
                }
                
                # Add the target app if the checkbox was checked
                if save_target and current_target not in ["--- SELECT TARGET ---", "Desktop (Background)"]:
                    save_data["target_app"] = current_target

                with open(filepath, 'w') as f:
                    json.dump(save_data, f, indent=4)
                    
                self.update_status(f"Saved to {os.path.basename(filepath)}")

    def import_macro(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Import Macro", MACRO_DIR, "Macro Files (*.nsmcro)")
        if filepath:
            if os.path.dirname(os.path.abspath(filepath)) != os.path.abspath(MACRO_DIR):
                base_name = os.path.splitext(os.path.basename(filepath))[0]
                new_filepath = self.get_unique_filename(base_name)
                shutil.copy(filepath, new_filepath)
                filepath = new_filepath
            try:
                with open(filepath, 'r') as f:
                    imported_data = json.load(f)
                
                target_app_to_set = None

                # --- 1. PARSE DATA (Handles both new dict format and old legacy formats) ---
                if isinstance(imported_data, dict) and "tracks" in imported_data:
                    self.macro_tracks = imported_data["tracks"]
                    target_app_to_set = imported_data.get("target_app")
                elif imported_data and isinstance(imported_data[0], list):
                    if len(imported_data[0]) > 0 and isinstance(imported_data[0][0], str): 
                        self.macro_tracks = [imported_data]
                    else:
                        self.macro_tracks = imported_data
                elif not imported_data:
                    self.macro_tracks = [[]]
                else:
                    self.macro_tracks = [imported_data]
                    
                # --- 2. SANITIZE KEYS (Keep your existing sanitization logic here) ---
                valid_mappings = get_pydirectinput_keys()
                for track in self.macro_tracks:
                    for step in track:
                        action, details = step
                        
                        if action == 'key':
                            keys_text = details.get('key', 'space').lower().strip()
                            is_valid = True
                            if keys_text:
                                for k in keys_text.split(','):
                                    if k.strip() not in valid_mappings and not pydirectinput.isValidKey(k.strip()):
                                        is_valid = False
                                        break
                            else:
                                is_valid = False
                                
                            if not is_valid:
                                details['key'] = 'space' 
                                
                        elif action == 'mouse_move' and details.get('drag', False):
                            if details.get('drag_type') == 'key':
                                drag_key = details.get('drag_button', 'space').lower().strip()
                                if drag_key not in valid_mappings and not pydirectinput.isValidKey(drag_key):
                                    details['drag_button'] = 'space'
                            elif details.get('drag_type') == 'mouse':
                                drag_btn = details.get('drag_button', 'left').lower().strip()
                                if drag_btn not in ['left', 'right', 'middle']:
                                    details['drag_button'] = 'left'

                self.render_all_tracks()
                
                # --- 3. HANDLE TARGET APPLICATION ---
                status_msg = f"Loaded {os.path.basename(filepath)}"
                
                if target_app_to_set:
                    self.refresh_windows() # Make sure our active window list is fresh
                    idx = self.window_dropdown.findText(target_app_to_set)
                    
                    if idx >= 0:
                        self.window_dropdown.setCurrentIndex(idx)
                        status_msg += f" | Auto-targeted: {target_app_to_set}"
                    else:
                        status_msg += f" | ⚠️ Target '{target_app_to_set}' is not currently open."
                        
                self.update_status(status_msg)

            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load macro: {e}")

    # --- TOGGLE ---
    def toggle_macro(self):
        if not self.worker.is_running:
            target = self.window_dropdown.currentText()
            if target == "--- SELECT TARGET ---" or not any(self.macro_tracks):
                self.update_status("Missing valid target window or all tracks are empty!")
                return
            
            self.worker.target_window_title = target
            self.worker.macro_tracks = self.macro_tracks 
            self.worker.is_running = True
            self.update_toggle_btn_text()
            self.update_status("Macro Armed. Waiting for window focus...")
        else:
            self.worker.is_running = False
            self.update_toggle_btn_text()
            self.update_status("Status: Idle")

    def toggle_macro(self):
        if not self.worker.is_running:
            target = self.window_dropdown.currentText()
            require_focus = self.require_focus_check.isChecked()
            
            # Check if tracks are empty first
            if not any(self.macro_tracks):
                self.update_status("All tracks are empty!")
                return
                
            # Only mandate a valid target if focus is required
            if require_focus and target == "--- SELECT TARGET ---":
                self.update_status("Missing target window! (Or uncheck 'Require Focus')")
                return
            
            self.worker.target_window_title = target
            self.worker.macro_tracks = self.macro_tracks 
            self.worker.require_focus = require_focus # Pass state to worker
            self.worker.is_running = True
            self.update_toggle_btn_text()
            
            # Update status dynamically based on mode
            if require_focus:
                self.update_status("Macro Armed. Waiting for window focus...")
            else:
                self.update_status("Macro Armed (Global Mode). Running immediately!")
        else:
            self.worker.is_running = False
            self.update_toggle_btn_text()
            self.update_status("Status: Idle")

    def update_status(self, message):
        self.status_label.setText(message)
    
    def validate_pydirectinput_key(self, key_str):
        valid_mappings = get_pydirectinput_keys()
        is_valid = key_str in valid_mappings
        if not is_valid:
            try:
                if hasattr(pydirectinput, 'isValidKey'):
                    is_valid = pydirectinput.isValidKey(key_str)
            except Exception:
                is_valid = False
        return is_valid

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Force the cross-platform Fusion style 
    app.setStyle("Fusion")
    
    # Hardcode a light palette to override OS dark modes
    light_palette = QPalette()
    light_palette.setColor(QPalette.ColorRole.Window, QColor(240, 240, 240))
    light_palette.setColor(QPalette.ColorRole.WindowText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
    light_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(245, 245, 245))
    light_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 220))
    light_palette.setColor(QPalette.ColorRole.ToolTipText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.ColorRole.Text, QColor(0, 0, 0))
    light_palette.setColor(QPalette.ColorRole.Button, QColor(240, 240, 240))
    light_palette.setColor(QPalette.ColorRole.ButtonText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    light_palette.setColor(QPalette.ColorRole.Highlight, QColor(0, 120, 215))
    light_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    
    app.setPalette(light_palette)
    
    window = MainWindow()
    window.show()
    app.aboutToQuit.connect(keyboard.unhook_all)
    sys.exit(app.exec())
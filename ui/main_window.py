import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import sys
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import db_manager
from database.db_init import reset_progress


class DetectiveGame:
    def __init__(self, root):
        self.root = root
        self.root.title("侦探推理游戏 - 书房疑云")
        self.root.geometry("1300x850")
        self.root.minsize(1100, 750)
        
        self.current_case_id = 1
        self.current_scene_id = None
        self.current_suspect = None
        self.dialogue_history = []
        self.collected_clues = []
        self.animation_items = {}
        self.dialogue_cache = {}
        self._is_closing = False
        
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        self.images_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'images')
        self.notes_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'notes.txt')
        
        self.setup_styles()
        self.create_menu()
        self.create_main_layout()
        self.load_game_data()
        self.load_notes()
    
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei', 14, 'bold'))
        style.configure('Header.TLabel', font=('Microsoft YaHei', 11, 'bold'))
        style.configure('Info.TLabel', font=('Microsoft YaHei', 10))
        style.configure('Accent.TButton', font=('Microsoft YaHei', 10))
        
        style.configure('Scene.TFrame', background='#f0f0f0')
        style.configure('Evidence.TFrame', background='#e8f4e8')
        style.configure('Dialogue.TFrame', background='#f4e8e8')
        style.configure('Notes.TFrame', background='#e8e8f4')
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="保存调查记录", command=self.save_notes)
        file_menu.add_command(label="加载调查记录", command=self.load_notes_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="重新调查", command=self.reset_game_confirm)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        investigation_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="调查", menu=investigation_menu)
        investigation_menu.add_command(label="查看案件卷宗", command=self.show_case_info)
        investigation_menu.add_command(label="查看时间线", command=self.show_timeline)
        investigation_menu.add_separator()
        investigation_menu.add_command(label="提交结案报告", command=self.show_accusation_dialog)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="调查指南", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_main_layout(self):
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        left_frame = ttk.Frame(main_paned, width=700)
        main_paned.add(left_frame, weight=2)
        
        right_frame = ttk.Frame(main_paned, width=450)
        main_paned.add(right_frame, weight=1)
        
        self.create_scene_area(left_frame)
        self.create_right_panel(right_frame)
    
    def create_scene_area(self, parent):
        scene_container = ttk.LabelFrame(parent, text="案发现场", padding=10)
        scene_container.pack(fill=tk.BOTH, expand=True)
        
        header_frame = ttk.Frame(scene_container)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.scene_name_label = ttk.Label(header_frame, text="", style='Title.TLabel')
        self.scene_name_label.pack(side=tk.LEFT)
        
        ttk.Label(header_frame, text="【点击闪烁的红点或高亮区域收集线索】", 
                  style='Info.TLabel', foreground='#B22222').pack(side=tk.RIGHT)
        
        self.scene_desc_label = ttk.Label(scene_container, text="", style='Info.TLabel', wraplength=650)
        self.scene_desc_label.pack(fill=tk.X, pady=(0, 10))
        
        self.scene_canvas = tk.Canvas(scene_container, bg='#2F4F4F', highlightthickness=3, highlightbackground='#696969')
        self.scene_canvas.pack(fill=tk.BOTH, expand=True)
        self.scene_canvas.bind('<Button-1>', self.on_scene_click)
        
        nav_frame = ttk.LabelFrame(scene_container, text="前往地点", padding=10)
        nav_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.nav_buttons_frame = ttk.Frame(nav_frame)
        self.nav_buttons_frame.pack(fill=tk.X)
        
        self.interrogate_button = ttk.Button(
            nav_frame, 
            text="审讯嫌疑人", 
            command=self.show_dialogue_options, 
            style='Accent.TButton'
        )
        self.interrogate_button.pack(side=tk.RIGHT, padx=(20, 0))
    
    def create_right_panel(self, parent):
        right_paned = ttk.PanedWindow(parent, orient=tk.VERTICAL)
        right_paned.pack(fill=tk.BOTH, expand=True)
        
        evidence_frame = ttk.LabelFrame(right_paned, text="证物袋", padding=5)
        right_paned.add(evidence_frame, weight=1)
        
        self.evidence_listbox = tk.Listbox(evidence_frame, font=('Microsoft YaHei', 10), height=6)
        self.evidence_listbox.pack(fill=tk.BOTH, expand=True)
        self.evidence_listbox.bind('<<ListboxSelect>>', self.on_evidence_select)
        
        self.evidence_detail = ttk.Label(evidence_frame, text="", style='Info.TLabel', wraplength=400)
        self.evidence_detail.pack(fill=tk.X, pady=5)
        
        dialogue_frame = ttk.LabelFrame(right_paned, text="审讯笔录", padding=5)
        right_paned.add(dialogue_frame, weight=1)
        
        self.dialogue_text = tk.Text(dialogue_frame, font=('Microsoft YaHei', 9), wrap=tk.WORD, state=tk.DISABLED)
        self.dialogue_text.pack(fill=tk.BOTH, expand=True)
        
        dialogue_scroll = ttk.Scrollbar(self.dialogue_text, command=self.dialogue_text.yview)
        dialogue_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.dialogue_text.configure(yscrollcommand=dialogue_scroll.set)
        
        notes_frame = ttk.LabelFrame(right_paned, text="侦探笔记（支持关键词：凶手、动机、时间线、证据）", padding=5)
        right_paned.add(notes_frame, weight=2)
        
        notes_button_frame = ttk.Frame(notes_frame)
        notes_button_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(notes_button_frame, text="存档", command=self.save_notes).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(notes_button_frame, text="读取", command=self.load_notes_dialog).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(notes_button_frame, text="分析笔记", command=self.analyze_notes).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(notes_button_frame, text="清空", command=self.clear_notes).pack(side=tk.LEFT)
        
        self.notes_text = tk.Text(notes_frame, font=('Microsoft YaHei', 10), wrap=tk.WORD)
        self.notes_text.pack(fill=tk.BOTH, expand=True)
        
        hint_label = ttk.Label(
            notes_frame, 
            text="提示：在笔记中写下你的推理，系统会分析你的调查方向",
            style='Info.TLabel',
            foreground='#666666'
        )
        hint_label.pack(fill=tk.X, pady=(5, 0))
    
    def _on_closing(self):
        self._is_closing = True
        self._cancel_all_animations()
        self.root.destroy()
    
    def _cancel_all_animations(self):
        for clue_id, animation_ids in list(self.animation_items.items()):
            for anim_id in animation_ids:
                try:
                    self.root.after_cancel(anim_id)
                except:
                    pass
        self.animation_items.clear()
    
    def _cancel_animation_for_clue(self, clue_id):
        if clue_id in self.animation_items:
            for anim_id in self.animation_items[clue_id]:
                try:
                    self.root.after_cancel(anim_id)
                except:
                    pass
            del self.animation_items[clue_id]
    
    def load_game_data(self):
        progress = db_manager.get_game_progress(self.current_case_id)
        if progress:
            self.current_scene_id = progress['current_scene_id']
            self.collected_clues = progress['collected_clue_ids']
            self.dialogue_history = progress['dialogue_history']
        else:
            scenes = db_manager.get_all_scenes(self.current_case_id)
            if scenes:
                self.current_scene_id = scenes[0]['scene_id']
        
        self.refresh_scene()
        self.refresh_evidence_list()
        self.refresh_dialogue_history()
    
    def refresh_scene(self):
        if self.current_scene_id:
            scene = db_manager.get_scene_by_id(self.current_scene_id)
            if scene:
                self.scene_name_label.config(text=scene['scene_name'])
                self.scene_desc_label.config(text=scene['scene_description'])
                
                self.update_navigation_buttons()
                self.update_scene_canvas()
                self.update_interrogate_button()
    
    def update_navigation_buttons(self):
        for widget in self.nav_buttons_frame.winfo_children():
            widget.destroy()
        
        all_scenes = db_manager.get_all_scenes(self.current_case_id)
        
        for scene in all_scenes:
            if scene['scene_id'] != self.current_scene_id and scene['is_accessible']:
                btn = ttk.Button(
                    self.nav_buttons_frame, 
                    text=scene['scene_name'],
                    command=lambda sid=scene['scene_id']: self.change_scene(sid)
                )
                btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def update_scene_canvas(self):
        self._cancel_all_animations()
        self.dialogue_cache.clear()
        
        self.scene_canvas.delete('all')
        
        canvas_width = self.scene_canvas.winfo_width()
        canvas_height = self.scene_canvas.winfo_height()
        
        if canvas_width < 10:
            canvas_width = 650
            canvas_height = 400
        
        scene = db_manager.get_scene_by_id(self.current_scene_id)
        
        bg_colors = {
            '书房': '#3D2914',
            '走廊': '#8B7355',
            '客厅': '#CD853F',
            '客房': '#B8860B',
            '厨房': '#DAA520',
            '秘书室': '#8FBC8F',
            '车库': '#4A4A4A',
            '佣人房': '#A0522D',
            '阳台': '#4682B4'
        }
        
        bg_color = bg_colors.get(scene['scene_name'], '#556B2F')
        self.scene_canvas.create_rectangle(0, 0, canvas_width, canvas_height, fill=bg_color, outline='')
        
        self.draw_scene_decoration(scene['scene_name'], canvas_width, canvas_height)
        
        self.scene_canvas.create_text(
            canvas_width // 2, 25,
            text="【" + scene['scene_name'] + "】",
            font=('Microsoft YaHei', 18, 'bold'),
            fill='#FFD700'
        )
        
        clues = db_manager.get_clues_by_scene(self.current_scene_id)
        
        if any(clue['clue_id'] not in self.collected_clues for clue in clues):
            self.scene_canvas.create_text(
                canvas_width // 2, 55,
                text="🔴 此场景还有未发现的线索！点击闪烁的红点调查",
                font=('Microsoft YaHei', 11, 'bold'),
                fill='#FF4500'
            )
        
        clue_count = 0
        for clue in clues:
            if clue['clue_id'] not in self.collected_clues:
                clue_count += 1
                x = clue['click_x'] if clue['click_x'] else 100 + (clue_count - 1) * 120
                y = clue['click_y'] if clue['click_y'] else 150
                w = clue['click_width'] if clue['click_width'] else 90
                h = clue['click_height'] if clue['click_height'] else 70
                
                x = min(max(x, 80), canvas_width - 150)
                y = min(max(y, 120), canvas_height - 180)
                
                self.create_flashing_clue(clue, x, y, w, h, clue_count)
    
    def draw_scene_decoration(self, scene_name, width, height):
        decorations = {
            '书房': [
                {'type': 'rect', 'x1': 50, 'y1': 80, 'x2': 250, 'y2': 180, 'fill': '#5D3A1A', 'outline': '#3D2010'},
                {'type': 'rect', 'x1': 300, 'y1': 100, 'x2': width-50, 'y2': 180, 'fill': '#8B4513', 'outline': '#5D2906'},
                {'type': 'text', 'x': 150, 'y': 130, 'text': '书架', 'fill': '#D2B48C', 'size': 14},
                {'type': 'text', 'x': width//2 + 50, 'y': 140, 'text': '红木书桌', 'fill': '#D2B48C', 'size': 14},
            ],
            '走廊': [
                {'type': 'rect', 'x1': 50, 'y1': 80, 'x2': width-50, 'y2': 120, 'fill': '#8B7355', 'outline': '#6B5344'},
                {'type': 'oval', 'x1': 150, 'y1': 85, 'x2': 220, 'y2': 115, 'fill': '#4A3728', 'outline': '#2A1708'},
                {'type': 'oval', 'x1': 400, 'y1': 85, 'x2': 470, 'y2': 115, 'fill': '#4A3728', 'outline': '#2A1708'},
                {'type': 'text', 'x': width//2, 'y': 200, 'text': '长长的走廊，墙上挂着肖像画', 'fill': '#D2B48C', 'size': 12},
            ],
            '客厅': [
                {'type': 'rect', 'x1': 100, 'y1': 100, 'x2': 350, 'y2': 200, 'fill': '#8B0000', 'outline': '#5C0000'},
                {'type': 'rect', 'x1': width-200, 'y1': 80, 'x2': width-80, 'y2': 220, 'fill': '#2F1810', 'outline': '#1F0800'},
                {'type': 'text', 'x': 225, 'y': 150, 'text': '真皮沙发', 'fill': '#FFD700', 'size': 14},
                {'type': 'text', 'x': width-140, 'y': 150, 'text': '壁炉', 'fill': '#FFD700', 'size': 14},
            ],
            '车库': [
                {'type': 'rect', 'x1': 50, 'y1': 120, 'x2': 280, 'y2': 250, 'fill': '#1C1C1C', 'outline': '#FFD700'},
                {'type': 'rect', 'x1': width-200, 'y1': 100, 'x2': width-50, 'y2': 200, 'fill': '#4A4A4A', 'outline': '#6A6A6A'},
                {'type': 'text', 'x': 165, 'y': 185, 'text': '豪车', 'fill': '#C0C0C0', 'size': 14},
                {'type': 'text', 'x': width-125, 'y': 150, 'text': '工具箱', 'fill': '#C0C0C0', 'size': 14},
            ],
            '阳台': [
                {'type': 'rect', 'x1': 50, 'y1': 180, 'x2': width-50, 'y2': 250, 'fill': '#4682B4', 'outline': '#266294'},
                {'type': 'rect', 'x1': 50, 'y1': 100, 'x2': 70, 'y2': 180, 'fill': '#708090', 'outline': '#506070'},
                {'type': 'rect', 'x1': width-70, 'y1': 100, 'x2': width-50, 'y2': 180, 'fill': '#708090', 'outline': '#506070'},
                {'type': 'text', 'x': width//2, 'y': 215, 'text': '石质栏杆，可俯瞰花园', 'fill': '#E0FFFF', 'size': 12},
            ],
        }
        
        default_decor = [
            {'type': 'rect', 'x1': 100, 'y1': 100, 'x2': width-100, 'y2': 200, 'fill': '#4A4A4A', 'outline': '#6A6A6A'},
            {'type': 'text', 'x': width//2, 'y': 150, 'text': scene_name, 'fill': '#FFFFFF', 'size': 16},
        ]
        
        decor_list = decorations.get(scene_name, default_decor)
        
        for decor in decor_list:
            if decor['type'] == 'rect':
                self.scene_canvas.create_rectangle(
                    decor['x1'], decor['y1'], decor['x2'], decor['y2'],
                    fill=decor['fill'], outline=decor['outline'], width=2
                )
            elif decor['type'] == 'oval':
                self.scene_canvas.create_oval(
                    decor['x1'], decor['y1'], decor['x2'], decor['y2'],
                    fill=decor['fill'], outline=decor['outline'], width=2
                )
            elif decor['type'] == 'text':
                self.scene_canvas.create_text(
                    decor['x'], decor['y'],
                    text=decor['text'],
                    font=('Microsoft YaHei', decor['size'], 'bold'),
                    fill=decor['fill']
                )
    
    def create_flashing_clue(self, clue, x, y, w, h, index):
        clue_id = clue['clue_id']
        
        glow_rect = self.scene_canvas.create_rectangle(
            x - 5, y - 5, x + w + 5, y + h + 5,
            fill='',
            outline='#FFFF00',
            width=4,
            tags=('glow', f'glow_{clue_id}')
        )
        
        main_rect = self.scene_canvas.create_rectangle(
            x, y, x + w, y + h,
            fill='#8B0000',
            outline='#FF4500',
            width=3,
            tags=('clue', f'clue_{clue_id}')
        )
        
        dot_radius = 12
        dot_x = x + w // 2
        dot_y = y + h // 2
        
        flash_dot = self.scene_canvas.create_oval(
            dot_x - dot_radius, dot_y - dot_radius,
            dot_x + dot_radius, dot_y + dot_radius,
            fill='#FF0000',
            outline='#FFD700',
            width=2,
            tags=('flash_dot', f'dot_{clue_id}')
        )
        
        self.scene_canvas.create_text(
            dot_x, dot_y,
            text="?",
            font=('Microsoft YaHei', 14, 'bold'),
            fill='#FFFFFF',
            tags=('clue_text', f'clue_{clue_id}')
        )
        
        label_y = y + h + 15
        self.scene_canvas.create_text(
            x + w // 2, label_y,
            text=f"【可疑区域 {index}】",
            font=('Microsoft YaHei', 10, 'bold'),
            fill='#FFD700',
            tags=('clue_label', f'label_{clue_id}')
        )
        
        self.animation_items[clue_id] = []
        self.animate_flash(clue_id, flash_dot, glow_rect, True)
    
    def animate_flash(self, clue_id, dot_id, glow_id, show):
        if self._is_closing:
            return
        
        try:
            if show:
                self.scene_canvas.itemconfig(dot_id, fill='#FF0000')
                self.scene_canvas.itemconfig(glow_id, outline='#FFFF00')
            else:
                self.scene_canvas.itemconfig(dot_id, fill='#FF6347')
                self.scene_canvas.itemconfig(glow_id, outline='#FF4500')
            
            animation_id = self.root.after(300, lambda: self.animate_flash(clue_id, dot_id, glow_id, not show))
            
            if clue_id in self.animation_items:
                self.animation_items[clue_id].append(animation_id)
        except:
            pass
    
    def update_interrogate_button(self):
        suspects = db_manager.get_suspects_by_scene(self.current_scene_id)
        if suspects:
            self.interrogate_button.config(state=tk.NORMAL, text=f"审讯 {suspects[0]['name']}")
        else:
            self.interrogate_button.config(state=tk.DISABLED, text="此处无嫌疑人")
    
    def change_scene(self, scene_id):
        self.current_scene_id = scene_id
        db_manager.set_current_scene(scene_id, self.current_case_id)
        self.refresh_scene()
        
        scene = db_manager.get_scene_by_id(scene_id)
        suspects = db_manager.get_suspects_by_scene(scene_id)
        
        if suspects:
            messagebox.showinfo(
                "到达地点",
                f"你来到了【{scene['scene_name']}】\n\n这里有：{suspects[0]['name']}\n\n可以对其进行审讯。"
            )
        else:
            messagebox.showinfo(
                "到达地点",
                f"你来到了【{scene['scene_name']}】\n\n{scene['scene_description']}\n\n仔细搜索，也许能发现什么线索。"
            )
    
    def on_scene_click(self, event):
        items = self.scene_canvas.find_overlapping(event.x, event.y, event.x, event.y)
        
        for item in items:
            tags = self.scene_canvas.gettags(item)
            for tag in tags:
                if tag.startswith('clue_'):
                    clue_id = int(tag.split('_')[1])
                    self.collect_clue(clue_id)
                    return
                elif tag.startswith('dot_'):
                    clue_id = int(tag.split('_')[1])
                    self.collect_clue(clue_id)
                    return
                elif tag.startswith('label_'):
                    clue_id = int(tag.split('_')[1])
                    self.collect_clue(clue_id)
                    return
                elif tag.startswith('glow_'):
                    clue_id = int(tag.split('_')[1])
                    self.collect_clue(clue_id)
                    return
    
    def collect_clue(self, clue_id):
        if clue_id in self.collected_clues:
            return
        
        clue = db_manager.get_clue_by_id(clue_id)
        if clue:
            if db_manager.add_collected_clue(clue_id, self.current_case_id):
                self.collected_clues.append(clue_id)
                
                key_text = "【重要发现！】" if clue['is_key_evidence'] else "【发现线索】"
                
                messagebox.showinfo(
                    key_text,
                    f"你仔细检查了可疑区域...\n\n发现了：{clue['clue_name']}\n\n━━━ 详细信息 ━━━\n{clue['clue_description']}\n\n{'★ 这可能是关键证据！' if clue['is_key_evidence'] else ''}"
                )
                
                self.refresh_evidence_list()
                
                self._remove_clue_from_canvas(clue_id)
                
                if clue['is_key_evidence']:
                    self.auto_note(f"重要发现：{clue['clue_name']} - {clue['clue_description'][:50]}...")
                
                key_evidence = db_manager.get_key_evidence(self.current_case_id)
                collected_key = [c for c in key_evidence if c['clue_id'] in self.collected_clues]
                
                if len(collected_key) >= len(key_evidence):
                    messagebox.showinfo(
                        "调查提示",
                        f"你已经收集了所有关键证据（{len(collected_key)}/{len(key_evidence)}）！\n\n现在可以【提交结案报告】了。\n\n菜单：调查 -> 提交结案报告"
                    )
    
    def _remove_clue_from_canvas(self, clue_id):
        self._cancel_animation_for_clue(clue_id)
        
        tags_to_remove = [
            f'glow_{clue_id}',
            f'clue_{clue_id}',
            f'dot_{clue_id}',
            f'label_{clue_id}'
        ]
        
        for tag in tags_to_remove:
            try:
                self.scene_canvas.delete(tag)
            except:
                pass
        
        clues = db_manager.get_clues_by_scene(self.current_scene_id)
        remaining = [c for c in clues if c['clue_id'] not in self.collected_clues]
        
        if not remaining:
            try:
                self.scene_canvas.delete('scene_hint')
            except:
                pass
    
    def auto_note(self, text):
        current_content = self.notes_text.get(1.0, tk.END)
        timestamp = "━━━ 系统记录 ━━━\n" if not current_content.strip() else "\n━━━ 系统记录 ━━━\n"
        self.notes_text.insert(tk.END, timestamp + text + "\n")
        self.notes_text.see(tk.END)
    
    def refresh_evidence_list(self):
        self.evidence_listbox.delete(0, tk.END)
        
        if not self.collected_clues:
            self.evidence_listbox.insert(tk.END, "  （暂无证物）")
            return
        
        for clue_id in self.collected_clues:
            clue = db_manager.get_clue_by_id(clue_id)
            if clue:
                prefix = "★ " if clue['is_key_evidence'] else "  "
                self.evidence_listbox.insert(tk.END, f"{prefix}{clue['clue_name']}")
    
    def on_evidence_select(self, event):
        selection = self.evidence_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(self.collected_clues):
                clue_id = self.collected_clues[index]
                clue = db_manager.get_clue_by_id(clue_id)
                if clue:
                    key_text = "【关键证物】" if clue['is_key_evidence'] else "【证物】"
                    self.evidence_detail.config(
                        text=f"{key_text}\n━━━\n{clue['clue_description']}"
                    )
    
    def show_dialogue_options(self):
        suspects = db_manager.get_suspects_by_scene(self.current_scene_id)
        if not suspects:
            messagebox.showinfo("提示", "当前地点没有嫌疑人。")
            return
        
        self.current_suspect = suspects[0]
        self.show_dialogue_window()
    
    def show_dialogue_window(self):
        if not self.current_suspect:
            return
        
        dialogue_window = tk.Toplevel(self.root)
        dialogue_window.title(f"审讯室 - {self.current_suspect['name']}")
        dialogue_window.geometry("650x550")
        dialogue_window.transient(self.root)
        dialogue_window.grab_set()
        
        info_frame = ttk.LabelFrame(dialogue_window, text="嫌疑人信息", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        info_text = f"姓名：{self.current_suspect['name']}  |  性别：{self.current_suspect['gender']}  |  年龄：{self.current_suspect['age']}\n"
        info_text += f"职业：{self.current_suspect['occupation']}\n"
        info_text += f"备注：{self.current_suspect['description']}"
        
        ttk.Label(info_frame, text=info_text, style='Info.TLabel', wraplength=600).pack(anchor=tk.W)
        
        ttk.Separator(dialogue_window, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        history_frame = ttk.LabelFrame(dialogue_window, text="审讯记录", padding=10)
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.current_dialogue_text = tk.Text(history_frame, font=('Microsoft YaHei', 10), wrap=tk.WORD, state=tk.DISABLED)
        self.current_dialogue_text.pack(fill=tk.BOTH, expand=True)
        
        ttk.Separator(dialogue_window, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        questions_frame = ttk.LabelFrame(dialogue_window, text="选择问题（点击提问）", padding=10)
        questions_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.questions_listbox = tk.Listbox(questions_frame, font=('Microsoft YaHei', 10), height=4)
        self.questions_listbox.pack(fill=tk.X)
        
        btn_frame = ttk.Frame(dialogue_window, padding=10)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(btn_frame, text="提问", command=lambda: self.ask_question(dialogue_window)).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="结束审讯", command=dialogue_window.destroy).pack(side=tk.RIGHT)
        
        self.current_dialogue_history = []
        self.current_dialogue_node = None
        self.load_available_questions()
    
    def load_available_questions(self, parent_node_id=None):
        self.questions_listbox.delete(0, tk.END)
        self.available_nodes = []
        
        suspect_id = self.current_suspect['suspect_id']
        cache_key = (suspect_id, parent_node_id)
        
        if cache_key in self.dialogue_cache:
            nodes = self.dialogue_cache[cache_key]
        else:
            nodes = db_manager.get_dialogue_nodes(suspect_id, parent_node_id)
            self.dialogue_cache[cache_key] = nodes
        
        available_count = 0
        for node in nodes:
            if node['required_clue_id']:
                if node['required_clue_id'] not in self.collected_clues:
                    continue
            
            if node['question_text']:
                self.available_nodes.append(node)
                self.questions_listbox.insert(tk.END, f"  {node['question_text']}")
                available_count += 1
        
        if available_count == 0:
            self.questions_listbox.insert(tk.END, "  （没有更多问题了）")
    
    def ask_question(self, dialogue_window):
        selection = self.questions_listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个问题。")
            return
        
        index = selection[0]
        if index >= len(self.available_nodes):
            return
        
        selected_node = self.available_nodes[index]
        
        self.add_to_current_dialogue(f"【侦探】：{selected_node['question_text']}\n\n")
        self.add_to_current_dialogue(f"【{self.current_suspect['name']}】：{selected_node['response_text']}\n\n")
        self.add_to_current_dialogue("━━━\n")
        
        db_manager.add_dialogue_to_history(
            self.current_suspect['name'],
            selected_node['question_text'],
            selected_node['response_text'],
            self.current_case_id
        )
        
        self.dialogue_history.append({
            'suspect': self.current_suspect['name'],
            'question': selected_node['question_text'],
            'response': selected_node['response_text']
        })
        
        self.refresh_dialogue_history()
        self.load_available_questions(selected_node['node_id'])
    
    def add_to_current_dialogue(self, text):
        if hasattr(self, 'current_dialogue_text'):
            self.current_dialogue_text.config(state=tk.NORMAL)
            self.current_dialogue_text.insert(tk.END, text)
            self.current_dialogue_text.see(tk.END)
            self.current_dialogue_text.config(state=tk.DISABLED)
    
    def refresh_dialogue_history(self):
        self.dialogue_text.config(state=tk.NORMAL)
        self.dialogue_text.delete(1.0, tk.END)
        
        if not self.dialogue_history:
            self.dialogue_text.insert(tk.END, "（暂无审讯记录）\n")
            self.dialogue_text.config(state=tk.DISABLED)
            return
        
        for entry in self.dialogue_history:
            self.dialogue_text.insert(tk.END, f"═══════════════════════════\n")
            self.dialogue_text.insert(tk.END, f"【审讯对象】：{entry['suspect']}\n\n")
            self.dialogue_text.insert(tk.END, f"问：{entry['question']}\n\n")
            self.dialogue_text.insert(tk.END, f"答：{entry['response']}\n")
        
        self.dialogue_text.config(state=tk.DISABLED)
    
    def save_notes(self):
        try:
            content = self.notes_text.get(1.0, tk.END)
            with open(self.notes_file, 'w', encoding='utf-8') as f:
                f.write(content)
            messagebox.showinfo("存档成功", f"调查记录已保存到：{self.notes_file}")
        except Exception as e:
            messagebox.showerror("存档失败", f"无法保存记录：{str(e)}")
    
    def load_notes(self):
        try:
            if os.path.exists(self.notes_file):
                with open(self.notes_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.notes_text.delete(1.0, tk.END)
                self.notes_text.insert(tk.END, content)
        except Exception as e:
            print(f"加载记录失败：{str(e)}")
    
    def load_notes_dialog(self):
        file_path = filedialog.askopenfilename(
            title="选择调查记录",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.notes_text.delete(1.0, tk.END)
                self.notes_text.insert(tk.END, content)
                self.notes_file = file_path
                messagebox.showinfo("读取成功", "调查记录已加载。")
            except Exception as e:
                messagebox.showerror("读取失败", f"无法加载记录：{str(e)}")
    
    def analyze_notes(self):
        content = self.notes_text.get(1.0, tk.END).lower()
        
        suspects = db_manager.get_all_suspects(self.current_case_id)
        suspect_names = [s['name'] for s in suspects]
        
        analysis = []
        
        for name in suspect_names:
            if name.lower() in content:
                count = content.count(name.lower())
                analysis.append(f"✓ 你多次提到【{name}】，共{count}次")
        
        keywords = {
            '凶手': '你在思考谁是凶手',
            '动机': '你在分析作案动机',
            '时间线': '你在梳理时间线',
            '证据': '你在整理证据',
            '李明': '你重点怀疑李明',
            '王芳': '你重点怀疑王芳',
            '赵强': '你重点怀疑赵强',
            '陈雪': '你重点怀疑陈雪',
            '合同': '你注意到了合同问题',
            '账本': '你注意到了账本问题',
            '酒杯': '你注意到了酒杯问题',
        }
        
        found_keywords = []
        for keyword, meaning in keywords.items():
            if keyword in content:
                found_keywords.append(f"• {meaning}")
        
        if found_keywords:
            analysis.append("\n【调查方向分析】")
            analysis.extend(found_keywords)
        
        if not analysis:
            analysis = [
                "你的笔记中还没有明确的调查方向。",
                "",
                "建议：",
                "• 写下你怀疑的人的名字",
                "• 记录你认为重要的证据",
                "• 分析每个人的动机和时间线",
                "",
                "支持的关键词：凶手、动机、时间线、证据、嫌疑人姓名等"
            ]
        
        messagebox.showinfo(
            "笔记分析结果",
            "\n".join(analysis)
        )
    
    def clear_notes(self):
        if messagebox.askyesno("确认", "确定要清空调查记录吗？"):
            self.notes_text.delete(1.0, tk.END)
    
    def show_case_info(self):
        case = db_manager.get_case_info(self.current_case_id)
        if case:
            info_text = f"""
╔══════════════════════════════════════╗
║           案 件 宗 卷                 ║
╠══════════════════════════════════════╣
║ 案件编号：{case['case_id']:04d}                       ║
║ 案件名称：{case['case_name']}                 ║
╠══════════════════════════════════════╣
║ 受害者：{case['victim_name']}                       ║
║ 地点：{case['location']}                       ║
║ 死亡时间：{case['time_of_death']}           ║
╠══════════════════════════════════════╣
║ 案件描述：                              ║
║ {case['case_description'][:60]}...        ║
╠══════════════════════════════════════╣
║ 已收集关键证据：{len([c for c in db_manager.get_key_evidence() if c['clue_id'] in self.collected_clues])}/{len(db_manager.get_key_evidence())}                    ║
╚══════════════════════════════════════╝
"""
            messagebox.showinfo("案件卷宗", info_text)
    
    def show_timeline(self):
        timeline = db_manager.get_witness_timeline(self.current_case_id)
        
        timeline_window = tk.Toplevel(self.root)
        timeline_window.title("时间线分析")
        timeline_window.geometry("550x450")
        timeline_window.transient(self.root)
        
        text = tk.Text(timeline_window, font=('Microsoft YaHei', 10), wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text.insert(tk.END, "╔════════════════════════════════════════╗\n")
        text.insert(tk.END, "║           证 人 证 词 时 间 线           ║\n")
        text.insert(tk.END, "╚════════════════════════════════════════╝\n\n")
        
        for entry in timeline:
            text.insert(tk.END, f"【{entry['time_point']}】 {entry['witness_name']}\n")
            text.insert(tk.END, f"    『{entry['testimony']}』\n\n")
        
        text.insert(tk.END, "══════════════════════════════════════════\n")
        text.insert(tk.END, "提示：仔细对比每个人的时间线，找出矛盾点\n")
        
        text.config(state=tk.DISABLED)
    
    def show_accusation_dialog(self):
        key_evidence = db_manager.get_key_evidence(self.current_case_id)
        collected_key = [c for c in key_evidence if c['clue_id'] in self.collected_clues]
        
        if len(collected_key) < len(key_evidence):
            missing = len(key_evidence) - len(collected_key)
            if not messagebox.askyesno(
                "证据不足",
                f"你还缺少 {missing} 个关键证据。\n\n已收集：{len(collected_key)}/{len(key_evidence)}\n\n确定要现在提交结案报告吗？（可能导致错误判断）"
            ):
                return
        
        self.show_accusation_window()
    
    def show_accusation_window(self):
        accusation_window = tk.Toplevel(self.root)
        accusation_window.title("结案报告")
        accusation_window.geometry("550x500")
        accusation_window.transient(self.root)
        accusation_window.grab_set()
        
        ttk.Label(
            accusation_window, 
            text="═══ 指 定 嫌 疑 人 ═══", 
            style='Title.TLabel'
        ).pack(pady=20)
        
        ttk.Label(
            accusation_window,
            text="根据你收集的证据，你认为谁是真凶？",
            style='Info.TLabel'
        ).pack(pady=(0, 20))
        
        suspects = db_manager.get_all_suspects(self.current_case_id)
        self.accusation_var = tk.StringVar()
        
        for suspect in suspects:
            radio = ttk.Radiobutton(
                accusation_window,
                text=f"{suspect['name']}  ({suspect['occupation']})",
                value=suspect['suspect_id'],
                variable=self.accusation_var
            )
            radio.pack(anchor=tk.W, padx=80, pady=8)
        
        self.accusation_var.set(str(suspects[0]['suspect_id']))
        
        key_count = len([c for c in db_manager.get_key_evidence() if c['clue_id'] in self.collected_clues])
        total_key = len(db_manager.get_key_evidence())
        
        ttk.Label(
            accusation_window,
            text=f"\n已收集关键证据：{key_count}/{total_key}",
            style='Info.TLabel',
            foreground='#B22222'
        ).pack(pady=10)
        
        btn_frame = ttk.Frame(accusation_window)
        btn_frame.pack(pady=20)
        
        ttk.Button(
            btn_frame,
            text="提交结案报告",
            command=lambda: self.submit_accusation(accusation_window),
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=15)
        
        ttk.Button(
            btn_frame,
            text="继续调查",
            command=accusation_window.destroy
        ).pack(side=tk.LEFT, padx=15)
    
    def submit_accusation(self, accusation_window):
        suspect_id = int(self.accusation_var.get())
        suspect = db_manager.get_suspect_by_id(suspect_id)
        
        notes_content = self.notes_text.get(1.0, tk.END).lower()
        
        notes_analysis = self._analyze_notes_for_accusation(notes_content)
        
        if suspect['name'].lower() in notes_content:
            messagebox.showinfo(
                "调查分析",
                f"你在笔记中多次提到【{suspect['name']}】，\n看来你对这个人有深入的分析。\n\n系统正在比对你的推理与证据链..."
            )
        
        ending = db_manager.check_ending_conditions(
            suspect_id, 
            self.collected_clues, 
            self.current_case_id,
            notes_analysis
        )
        
        if ending:
            accusation_window.destroy()
            self.show_ending(ending)
        else:
            all_endings = db_manager.get_all_endings(self.current_case_id)
            for e in all_endings:
                if e['required_suspect_id'] == suspect_id:
                    accusation_window.destroy()
                    self.show_ending(e)
                    return
            
            messagebox.showinfo("提示", "调查还不充分，继续寻找线索吧！")
    
    def _analyze_notes_for_accusation(self, notes_content):
        suspects = db_manager.get_all_suspects(self.current_case_id)
        
        analysis = {
            'mentioned_suspects': {},
            'keywords': [],
            'mention_count': {}
        }
        
        for suspect in suspects:
            name_lower = suspect['name'].lower()
            count = notes_content.count(name_lower)
            if count > 0:
                analysis['mentioned_suspects'][suspect['suspect_id']] = count
                analysis['mention_count'][suspect['name']] = count
        
        keywords = ['凶手', '真凶', '犯人', '罪犯', '动机', '作案', '时间线', '证据']
        for kw in keywords:
            if kw in notes_content:
                analysis['keywords'].append(kw)
        
        return analysis
    
    def show_ending(self, ending):
        ending_window = tk.Toplevel(self.root)
        ending_window.title("案件结论")
        ending_window.geometry("650x550")
        ending_window.transient(self.root)
        ending_window.grab_set()
        
        if ending['is_true_ending']:
            title_label = ttk.Label(
                ending_window,
                text="🎉 案件告破 - " + ending['ending_name'],
                style='Title.TLabel',
                foreground='#006400'
            )
            title_label.pack(pady=20)
        else:
            title_label = ttk.Label(
                ending_window,
                text="❌ 误判 - " + ending['ending_name'],
                style='Title.TLabel',
                foreground='#8B0000'
            )
            title_label.pack(pady=20)
        
        text_frame = ttk.Frame(ending_window, padding=20)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        text = tk.Text(text_frame, font=('Microsoft YaHei', 11), wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True)
        text.insert(tk.END, ending['ending_description'])
        text.config(state=tk.DISABLED)
        
        btn_frame = ttk.Frame(ending_window, padding=20)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(
            btn_frame,
            text="重新调查",
            command=lambda: self.reset_game_from_ending(ending_window)
        ).pack(side=tk.LEFT, padx=10)
        
        ttk.Button(
            btn_frame,
            text="关闭",
            command=ending_window.destroy
        ).pack(side=tk.RIGHT, padx=10)
        
        if ending['is_true_ending']:
            db_manager.complete_game(ending['ending_id'], self.current_case_id)
    
    def reset_game_from_ending(self, ending_window):
        ending_window.destroy()
        self.reset_game()
    
    def reset_game_confirm(self):
        if messagebox.askyesno("确认", "确定要重新开始调查吗？\n\n所有已收集的证据和审讯记录都将被清除。"):
            self.reset_game()
    
    def reset_game(self):
        reset_progress(self.current_case_id)
        self.collected_clues = []
        self.dialogue_history = []
        self.notes_text.delete(1.0, tk.END)
        
        self.load_game_data()
        
        messagebox.showinfo("重新开始", "案件已重置。\n\n侦探，这是一个新的案件，仔细调查吧！")
    
    def show_help(self):
        help_text = """
╔══════════════════════════════════════════╗
║           侦 探 调 查 指 南                 ║
╠══════════════════════════════════════════╣
║                                              ║
║ 【调查方法】                                ║
║                                              ║
║ 1. 搜索现场                                  ║
║    • 点击场景中闪烁的【红点】或高亮区域    ║
║    • 每个场景可能藏有多个线索              ║
║    • 带★标记的是关键证据                   ║
║                                              ║
║ 2. 审讯嫌疑人                                ║
║    • 在有嫌疑人的场景中点击【审讯】按钮    ║
║    • 选择问题进行提问                       ║
║    • 某些问题需要先收集特定证据才会出现    ║
║                                              ║
║ 3. 记录笔记                                  ║
║    • 写下你的推理过程                       ║
║    • 支持关键词分析（凶手、动机、时间线等） ║
║    • 笔记内容会影响调查提示                 ║
║                                              ║
║ 4. 提交结案报告                              ║
║    • 收集所有关键证据后可以指控凶手         ║
║    • 证据不足可能导致错误判断               ║
║                                              ║
╠══════════════════════════════════════════╣
║  提示：仔细阅读每个人的证词，找出矛盾点！   ║
╚══════════════════════════════════════════╝
"""
        messagebox.showinfo("调查指南", help_text)
    
    def show_about(self):
        about_text = """
侦探推理游戏 - 书房疑云
版本 1.0

一款基于Python tkinter的推理冒险游戏。

特色功能：
• 多场景探索（9个地点）
• 动态审讯系统
• 智能笔记分析
• 多重结局分支
• 完整时间线呈现

祝你调查顺利，侦探！
"""
        messagebox.showinfo("关于", about_text)


def main():
    from database.db_init import init_database
    from data.default_case import create_default_case
    
    init_database()
    create_default_case()
    
    root = tk.Tk()
    app = DetectiveGame(root)
    root.mainloop()


if __name__ == '__main__':
    main()

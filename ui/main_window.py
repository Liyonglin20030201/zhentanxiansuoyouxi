import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import db_manager
from database.db_init import reset_progress


class DetectiveGame:
    def __init__(self, root):
        self.root = root
        self.root.title("侦探线索推理谜题游戏")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        self.current_case_id = 1
        self.current_scene_id = None
        self.current_suspect = None
        self.dialogue_history = []
        self.collected_clues = []
        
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
        file_menu.add_command(label="保存笔记", command=self.save_notes)
        file_menu.add_command(label="加载笔记", command=self.load_notes_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="重置游戏", command=self.reset_game_confirm)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="游戏", menu=game_menu)
        game_menu.add_command(label="查看案件信息", command=self.show_case_info)
        game_menu.add_command(label="查看证人时间线", command=self.show_timeline)
        game_menu.add_separator()
        game_menu.add_command(label="提出指控", command=self.show_accusation_dialog)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="游戏说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_main_layout(self):
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        left_frame = ttk.Frame(main_paned, width=600)
        main_paned.add(left_frame, weight=1)
        
        right_frame = ttk.Frame(main_paned, width=400)
        main_paned.add(right_frame, weight=0)
        
        self.create_scene_area(left_frame)
        self.create_right_panel(right_frame)
    
    def create_scene_area(self, parent):
        scene_container = ttk.LabelFrame(parent, text="当前场景", padding=10)
        scene_container.pack(fill=tk.BOTH, expand=True)
        
        self.scene_name_label = ttk.Label(scene_container, text="", style='Title.TLabel')
        self.scene_name_label.pack(pady=(0, 5))
        
        self.scene_desc_label = ttk.Label(scene_container, text="", style='Info.TLabel', wraplength=550)
        self.scene_desc_label.pack(pady=(0, 10))
        
        self.scene_canvas = tk.Canvas(scene_container, bg='#d0d0d0', highlightthickness=2, highlightbackground='#888')
        self.scene_canvas.pack(fill=tk.BOTH, expand=True)
        self.scene_canvas.bind('<Button-1>', self.on_scene_click)
        
        nav_frame = ttk.Frame(scene_container)
        nav_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(nav_frame, text="前往: ", style='Header.TLabel').pack(side=tk.LEFT, padx=(0, 10))
        
        self.nav_buttons_frame = ttk.Frame(nav_frame)
        self.nav_buttons_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.talk_button = ttk.Button(nav_frame, text="与嫌疑人对话", command=self.show_dialogue_options, style='Accent.TButton')
        self.talk_button.pack(side=tk.RIGHT, padx=(10, 0))
    
    def create_right_panel(self, parent):
        right_paned = ttk.PanedWindow(parent, orient=tk.VERTICAL)
        right_paned.pack(fill=tk.BOTH, expand=True)
        
        evidence_frame = ttk.LabelFrame(right_paned, text="已收集证据", padding=5)
        right_paned.add(evidence_frame, weight=1)
        
        self.evidence_listbox = tk.Listbox(evidence_frame, font=('Microsoft YaHei', 10), height=8)
        self.evidence_listbox.pack(fill=tk.BOTH, expand=True)
        self.evidence_listbox.bind('<<ListboxSelect>>', self.on_evidence_select)
        
        self.evidence_detail = ttk.Label(evidence_frame, text="", style='Info.TLabel', wraplength=350)
        self.evidence_detail.pack(fill=tk.X, pady=5)
        
        dialogue_frame = ttk.LabelFrame(right_paned, text="对话历史", padding=5)
        right_paned.add(dialogue_frame, weight=1)
        
        self.dialogue_text = tk.Text(dialogue_frame, font=('Microsoft YaHei', 9), wrap=tk.WORD, state=tk.DISABLED)
        self.dialogue_text.pack(fill=tk.BOTH, expand=True)
        
        dialogue_scroll = ttk.Scrollbar(self.dialogue_text, command=self.dialogue_text.yview)
        dialogue_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.dialogue_text.configure(yscrollcommand=dialogue_scroll.set)
        
        notes_frame = ttk.LabelFrame(right_paned, text="推理笔记", padding=5)
        right_paned.add(notes_frame, weight=1)
        
        notes_button_frame = ttk.Frame(notes_frame)
        notes_button_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(notes_button_frame, text="保存", command=self.save_notes).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(notes_button_frame, text="清空", command=self.clear_notes).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(notes_button_frame, text="加载", command=self.load_notes_dialog).pack(side=tk.LEFT)
        
        self.notes_text = tk.Text(notes_frame, font=('Microsoft YaHei', 10), wrap=tk.WORD)
        self.notes_text.pack(fill=tk.BOTH, expand=True)
    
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
                self.update_talk_button()
    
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
                btn.pack(side=tk.LEFT, padx=(0, 5))
    
    def update_scene_canvas(self):
        self.scene_canvas.delete('all')
        
        canvas_width = self.scene_canvas.winfo_width()
        canvas_height = self.scene_canvas.winfo_height()
        
        if canvas_width < 10:
            canvas_width = 500
            canvas_height = 400
        
        scene = db_manager.get_scene_by_id(self.current_scene_id)
        
        bg_colors = {
            '案发现场': '#8B4513',
            '走廊': '#D2B48C',
            '客厅': '#F5DEB3',
            '客房': '#E6E6FA',
            '厨房': '#FFFACD',
            '书房旁小房间': '#B0C4DE'
        }
        
        bg_color = bg_colors.get(scene['scene_name'], '#D0D0D0')
        self.scene_canvas.create_rectangle(0, 0, canvas_width, canvas_height, fill=bg_color, outline='')
        
        self.scene_canvas.create_text(
            canvas_width // 2, 30,
            text=scene['scene_name'],
            font=('Microsoft YaHei', 16, 'bold'),
            fill='#333'
        )
        
        self.scene_canvas.create_text(
            canvas_width // 2, 55,
            text="(点击场景中闪烁的区域收集线索)",
            font=('Microsoft YaHei', 9),
            fill='#666'
        )
        
        clues = db_manager.get_clues_by_scene(self.current_scene_id)
        
        for clue in clues:
            if clue['clue_id'] not in self.collected_clues:
                x = clue['click_x'] if clue['click_x'] else 100
                y = clue['click_y'] if clue['click_y'] else 100
                w = clue['click_width'] if clue['click_width'] else 80
                h = clue['click_height'] if clue['click_height'] else 60
                
                x = min(max(x, 50), canvas_width - 100)
                y = min(max(y, 100), canvas_height - 150)
                
                rect = self.scene_canvas.create_rectangle(
                    x, y, x + w, y + h,
                    fill='#FFD700',
                    outline='#FF8C00',
                    width=2,
                    tags=('clue', f'clue_{clue["clue_id"]}')
                )
                
                self.scene_canvas.create_text(
                    x + w // 2, y + h // 2,
                    text=clue['clue_name'],
                    font=('Microsoft YaHei', 9, 'bold'),
                    fill='#8B0000',
                    tags=('clue_text', f'clue_{clue["clue_id"]}')
                )
                
                self.animate_clue(rect, x, y, w, h)
    
    def animate_clue(self, rect_id, x, y, w, h):
        current_color = self.scene_canvas.itemcget(rect_id, 'fill')
        if current_color == '#FFD700':
            self.scene_canvas.itemconfig(rect_id, fill='#FFA500')
        else:
            self.scene_canvas.itemconfig(rect_id, fill='#FFD700')
        
        self.root.after(500, lambda: self.animate_clue(rect_id, x, y, w, h))
    
    def update_talk_button(self):
        suspects = db_manager.get_suspects_by_scene(self.current_scene_id)
        if suspects:
            self.talk_button.config(state=tk.NORMAL, text=f"与{suspects[0]['name']}对话")
        else:
            self.talk_button.config(state=tk.DISABLED, text="与嫌疑人对话")
    
    def change_scene(self, scene_id):
        self.current_scene_id = scene_id
        db_manager.set_current_scene(scene_id, self.current_case_id)
        self.refresh_scene()
    
    def on_scene_click(self, event):
        items = self.scene_canvas.find_overlapping(event.x, event.y, event.x, event.y)
        
        for item in items:
            tags = self.scene_canvas.gettags(item)
            for tag in tags:
                if tag.startswith('clue_'):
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
                
                messagebox.showinfo(
                    "获得线索！",
                    f"你发现了：{clue['clue_name']}\n\n{clue['clue_description']}"
                )
                
                self.refresh_evidence_list()
                self.update_scene_canvas()
                
                key_evidence = db_manager.get_key_evidence(self.current_case_id)
                collected_key = [c for c in key_evidence if c['clue_id'] in self.collected_clues]
                
                if len(collected_key) >= len(key_evidence):
                    messagebox.showinfo(
                        "提示",
                        "你已经收集了所有关键证据！现在可以提出指控了。\n\n点击菜单：游戏 -> 提出指控"
                    )
    
    def refresh_evidence_list(self):
        self.evidence_listbox.delete(0, tk.END)
        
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
                    key_text = "【关键证据】" if clue['is_key_evidence'] else ""
                    self.evidence_detail.config(
                        text=f"{key_text}\n{clue['clue_description']}"
                    )
    
    def show_dialogue_options(self):
        suspects = db_manager.get_suspects_by_scene(self.current_scene_id)
        if not suspects:
            messagebox.showinfo("提示", "当前场景没有嫌疑人。")
            return
        
        self.current_suspect = suspects[0]
        self.show_dialogue_window()
    
    def show_dialogue_window(self):
        if not self.current_suspect:
            return
        
        dialogue_window = tk.Toplevel(self.root)
        dialogue_window.title(f"与 {self.current_suspect['name']} 对话")
        dialogue_window.geometry("600x500")
        dialogue_window.transient(self.root)
        dialogue_window.grab_set()
        
        info_frame = ttk.Frame(dialogue_window, padding=10)
        info_frame.pack(fill=tk.X)
        
        ttk.Label(info_frame, text=f"姓名：{self.current_suspect['name']}", style='Header.TLabel').pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"职业：{self.current_suspect['occupation']}", style='Info.TLabel').pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"描述：{self.current_suspect['description']}", style='Info.TLabel', wraplength=550).pack(anchor=tk.W)
        
        ttk.Separator(dialogue_window, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        history_frame = ttk.LabelFrame(dialogue_window, text="本次对话记录", padding=10)
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.current_dialogue_text = tk.Text(history_frame, font=('Microsoft YaHei', 10), wrap=tk.WORD, state=tk.DISABLED)
        self.current_dialogue_text.pack(fill=tk.BOTH, expand=True)
        
        ttk.Separator(dialogue_window, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        questions_frame = ttk.LabelFrame(dialogue_window, text="选择问题", padding=10)
        questions_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.questions_listbox = tk.Listbox(questions_frame, font=('Microsoft YaHei', 10), height=4)
        self.questions_listbox.pack(fill=tk.X)
        
        btn_frame = ttk.Frame(dialogue_window, padding=10)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(btn_frame, text="提问", command=lambda: self.ask_question(dialogue_window)).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="结束对话", command=dialogue_window.destroy).pack(side=tk.RIGHT)
        
        self.current_dialogue_history = []
        self.current_dialogue_node = None
        self.load_available_questions()
    
    def load_available_questions(self, parent_node_id=None):
        self.questions_listbox.delete(0, tk.END)
        self.available_nodes = []
        
        nodes = db_manager.get_dialogue_nodes(self.current_suspect['suspect_id'], parent_node_id)
        
        for node in nodes:
            if node['required_clue_id']:
                if node['required_clue_id'] not in self.collected_clues:
                    continue
            
            if node['question_text']:
                self.available_nodes.append(node)
                self.questions_listbox.insert(tk.END, node['question_text'])
    
    def ask_question(self, dialogue_window):
        selection = self.questions_listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个问题。")
            return
        
        index = selection[0]
        if index >= len(self.available_nodes):
            return
        
        selected_node = self.available_nodes[index]
        
        self.add_to_current_dialogue(f"【侦探】：{selected_node['question_text']}\n")
        self.add_to_current_dialogue(f"【{self.current_suspect['name']}】：{selected_node['response_text']}\n\n")
        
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
        
        for entry in self.dialogue_history:
            self.dialogue_text.insert(tk.END, f"━━━ 与 {entry['suspect']} 的对话 ━━━\n")
            self.dialogue_text.insert(tk.END, f"侦探：{entry['question']}\n")
            self.dialogue_text.insert(tk.END, f"{entry['suspect']}：{entry['response']}\n\n")
        
        self.dialogue_text.config(state=tk.DISABLED)
    
    def save_notes(self):
        try:
            content = self.notes_text.get(1.0, tk.END)
            with open(self.notes_file, 'w', encoding='utf-8') as f:
                f.write(content)
            messagebox.showinfo("保存成功", f"笔记已保存到：{self.notes_file}")
        except Exception as e:
            messagebox.showerror("保存失败", f"无法保存笔记：{str(e)}")
    
    def load_notes(self):
        try:
            if os.path.exists(self.notes_file):
                with open(self.notes_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.notes_text.delete(1.0, tk.END)
                self.notes_text.insert(tk.END, content)
        except Exception as e:
            print(f"加载笔记失败：{str(e)}")
    
    def load_notes_dialog(self):
        file_path = filedialog.askopenfilename(
            title="选择笔记文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.notes_text.delete(1.0, tk.END)
                self.notes_text.insert(tk.END, content)
                self.notes_file = file_path
                messagebox.showinfo("加载成功", "笔记已加载。")
            except Exception as e:
                messagebox.showerror("加载失败", f"无法加载笔记：{str(e)}")
    
    def clear_notes(self):
        if messagebox.askyesno("确认", "确定要清空笔记吗？"):
            self.notes_text.delete(1.0, tk.END)
    
    def show_case_info(self):
        case = db_manager.get_case_info(self.current_case_id)
        if case:
            info_text = f"""
案件名称：{case['case_name']}

案件描述：{case['case_description']}

受害者：{case['victim_name']}
凶器：{case['murder_weapon']}
死亡时间：{case['time_of_death']}
地点：{case['location']}
"""
            messagebox.showinfo("案件信息", info_text)
    
    def show_timeline(self):
        timeline = db_manager.get_witness_timeline(self.current_case_id)
        
        timeline_window = tk.Toplevel(self.root)
        timeline_window.title("证人证词时间线")
        timeline_window.geometry("500x400")
        timeline_window.transient(self.root)
        
        text = tk.Text(timeline_window, font=('Microsoft YaHei', 10), wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        for entry in timeline:
            text.insert(tk.END, f"【{entry['time_point']}】 {entry['witness_name']}\n")
            text.insert(tk.END, f"    {entry['testimony']}\n\n")
        
        text.config(state=tk.DISABLED)
    
    def show_accusation_dialog(self):
        key_evidence = db_manager.get_key_evidence(self.current_case_id)
        collected_key = [c for c in key_evidence if c['clue_id'] in self.collected_clues]
        
        if len(collected_key) < len(key_evidence):
            missing = len(key_evidence) - len(collected_key)
            if not messagebox.askyesno(
                "证据不足",
                f"你还缺少 {missing} 个关键证据。\n\n确定要现在提出指控吗？（可能会导致错误结局）"
            ):
                return
        
        self.show_accusation_window()
    
    def show_accusation_window(self):
        accusation_window = tk.Toplevel(self.root)
        accusation_window.title("提出指控")
        accusation_window.geometry("500x400")
        accusation_window.transient(self.root)
        accusation_window.grab_set()
        
        ttk.Label(
            accusation_window, 
            text="选择你要指控的嫌疑人：", 
            style='Title.TLabel'
        ).pack(pady=20)
        
        suspects = db_manager.get_all_suspects(self.current_case_id)
        self.accusation_var = tk.StringVar()
        
        for suspect in suspects:
            radio = ttk.Radiobutton(
                accusation_window,
                text=f"{suspect['name']} - {suspect['occupation']}",
                value=suspect['suspect_id'],
                variable=self.accusation_var
            )
            radio.pack(anchor=tk.W, padx=50, pady=5)
        
        self.accusation_var.set(str(suspects[0]['suspect_id']))
        
        ttk.Label(
            accusation_window,
            text=f"\n已收集关键证据：{len([c for c in db_manager.get_key_evidence() if c['clue_id'] in self.collected_clues])}/{len(db_manager.get_key_evidence())}",
            style='Info.TLabel'
        ).pack(pady=10)
        
        btn_frame = ttk.Frame(accusation_window)
        btn_frame.pack(pady=20)
        
        ttk.Button(
            btn_frame,
            text="确认指控",
            command=lambda: self.submit_accusation(accusation_window),
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)
        
        ttk.Button(
            btn_frame,
            text="取消",
            command=accusation_window.destroy
        ).pack(side=tk.LEFT, padx=10)
    
    def submit_accusation(self, accusation_window):
        suspect_id = int(self.accusation_var.get())
        suspect = db_manager.get_suspect_by_id(suspect_id)
        
        ending = db_manager.check_ending_conditions(suspect_id, self.collected_clues, self.current_case_id)
        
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
            
            messagebox.showinfo("提示", "没有找到对应的结局。继续调查吧！")
    
    def show_ending(self, ending):
        ending_window = tk.Toplevel(self.root)
        ending_window.title("案件结局")
        ending_window.geometry("600x500")
        ending_window.transient(self.root)
        ending_window.grab_set()
        
        if ending['is_true_ending']:
            title_label = ttk.Label(
                ending_window,
                text="🎉 " + ending['ending_name'],
                style='Title.TLabel'
            )
            title_label.pack(pady=20)
        else:
            title_label = ttk.Label(
                ending_window,
                text="❌ " + ending['ending_name'],
                style='Title.TLabel'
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
            text="重新开始",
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
        if messagebox.askyesno("确认重置", "确定要重置游戏进度吗？所有收集的线索和对话记录都将被清除。"):
            self.reset_game()
    
    def reset_game(self):
        reset_progress(self.current_case_id)
        self.collected_clues = []
        self.dialogue_history = []
        self.notes_text.delete(1.0, tk.END)
        
        self.load_game_data()
        
        messagebox.showinfo("重置完成", "游戏进度已重置，从头开始调查吧！")
    
    def show_help(self):
        help_text = """
【游戏说明】

你是一名侦探，负责调查一起谋杀案。

【操作指南】
1. 场景切换：使用底部的按钮在不同场景之间移动
2. 收集证据：点击场景中闪烁的金色区域收集线索
3. 对话询问：在有嫌疑人的场景中，点击"与嫌疑人对话"按钮
4. 记录笔记：在右侧的推理笔记区域记录你的想法
5. 提出指控：收集足够证据后，从菜单选择"提出指控"

【关键提示】
- 带★标记的证据是关键证据
- 某些对话选项需要先收集特定证据才会出现
- 仔细阅读对话和证词，找出矛盾点
- 只有集齐所有关键证据才能触发真结局

祝你好运，侦探！
"""
        messagebox.showinfo("游戏说明", help_text)
    
    def show_about(self):
        about_text = """
侦探线索推理谜题游戏 v1.0

一款基于Python tkinter的推理冒险游戏。

玩家通过在不同场景中收集证据、
与嫌疑人对话、分析证词来找出真凶。

特色功能：
- 多场景探索
- 多层对话树
- SQLite数据存储
- 多重结局系统
- 推理笔记记录

祝你游戏愉快！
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

import sqlite3
import json
import os
from .db_init import get_connection, DB_PATH


class DatabaseManager:
    def __init__(self):
        self.db_path = DB_PATH
    
    def get_case_info(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cases WHERE case_id = ?', (case_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all_scenes(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scenes WHERE case_id = ? ORDER BY scene_id', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_scene_by_id(self, scene_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scenes WHERE scene_id = ?', (scene_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_scene_by_name(self, scene_name, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scenes WHERE case_id = ? AND scene_name = ?', (case_id, scene_name))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all_suspects(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM suspects WHERE case_id = ? ORDER BY suspect_id', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_suspect_by_id(self, suspect_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM suspects WHERE suspect_id = ?', (suspect_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_suspects_by_scene(self, scene_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM suspects WHERE scene_id = ?', (scene_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_clues_by_scene(self, scene_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clues WHERE scene_id = ?', (scene_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_clue_by_id(self, clue_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clues WHERE clue_id = ?', (clue_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all_clues(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clues WHERE case_id = ? ORDER BY clue_id', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_key_evidence(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clues WHERE case_id = ? AND is_key_evidence = 1', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_dialogue_nodes(self, suspect_id, parent_node_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        if parent_node_id is None:
            cursor.execute('''
                SELECT * FROM dialogue_nodes 
                WHERE suspect_id = ? AND parent_node_id IS NULL 
                ORDER BY node_order
            ''', (suspect_id,))
        else:
            cursor.execute('''
                SELECT * FROM dialogue_nodes 
                WHERE suspect_id = ? AND parent_node_id = ? 
                ORDER BY node_order
            ''', (suspect_id, parent_node_id))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_dialogue_node_by_id(self, node_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM dialogue_nodes WHERE node_id = ?', (node_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_clue_relations(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clue_relations WHERE case_id = ?', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_witness_timeline(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM witness_timeline WHERE case_id = ? ORDER BY timeline_order', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_all_endings(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM endings WHERE case_id = ?', (case_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_ending_by_id(self, ending_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM endings WHERE ending_id = ?', (ending_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_true_ending(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM endings WHERE case_id = ? AND is_true_ending = 1', (case_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_game_progress(self, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM game_progress WHERE case_id = ?', (case_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            progress = dict(row)
            progress['collected_clue_ids'] = json.loads(progress['collected_clue_ids'])
            progress['unlocked_dialogue_node_ids'] = json.loads(progress['unlocked_dialogue_node_ids'])
            progress['dialogue_history'] = json.loads(progress['dialogue_history'])
            return progress
        return None
    
    def save_game_progress(self, progress, case_id=1):
        conn = get_connection()
        cursor = conn.cursor()
        
        collected_json = json.dumps(progress.get('collected_clue_ids', []))
        unlocked_json = json.dumps(progress.get('unlocked_dialogue_node_ids', []))
        history_json = json.dumps(progress.get('dialogue_history', []))
        
        cursor.execute('''
            UPDATE game_progress SET
                current_scene_id = ?,
                collected_clue_ids = ?,
                unlocked_dialogue_node_ids = ?,
                dialogue_history = ?,
                is_complete = ?,
                achieved_ending_id = ?,
                last_updated = CURRENT_TIMESTAMP
            WHERE case_id = ?
        ''', (
            progress.get('current_scene_id'),
            collected_json,
            unlocked_json,
            history_json,
            progress.get('is_complete', 0),
            progress.get('achieved_ending_id'),
            case_id
        ))
        
        conn.commit()
        conn.close()
    
    def add_collected_clue(self, clue_id, case_id=1):
        progress = self.get_game_progress(case_id)
        if progress and clue_id not in progress['collected_clue_ids']:
            progress['collected_clue_ids'].append(clue_id)
            self.save_game_progress(progress, case_id)
            return True
        return False
    
    def is_clue_collected(self, clue_id, case_id=1):
        progress = self.get_game_progress(case_id)
        return progress and clue_id in progress['collected_clue_ids']
    
    def add_dialogue_to_history(self, suspect_name, question, response, case_id=1):
        progress = self.get_game_progress(case_id)
        if progress:
            entry = {
                'suspect': suspect_name,
                'question': question,
                'response': response
            }
            progress['dialogue_history'].append(entry)
            self.save_game_progress(progress, case_id)
            return True
        return False
    
    def unlock_dialogue_node(self, node_id, case_id=1):
        progress = self.get_game_progress(case_id)
        if progress and node_id not in progress['unlocked_dialogue_node_ids']:
            progress['unlocked_dialogue_node_ids'].append(node_id)
            self.save_game_progress(progress, case_id)
            return True
        return False
    
    def set_current_scene(self, scene_id, case_id=1):
        progress = self.get_game_progress(case_id)
        if progress:
            progress['current_scene_id'] = scene_id
            self.save_game_progress(progress, case_id)
            return True
        return False
    
    def check_ending_conditions(self, suspect_id, collected_clue_ids, case_id=1):
        endings = self.get_all_endings(case_id)
        for ending in endings:
            if ending['required_suspect_id'] == suspect_id:
                required_clues = json.loads(ending['required_clue_ids']) if ending['required_clue_ids'] else []
                if all(clue in collected_clue_ids for clue in required_clues):
                    return ending
        return None
    
    def complete_game(self, ending_id, case_id=1):
        progress = self.get_game_progress(case_id)
        if progress:
            progress['is_complete'] = 1
            progress['achieved_ending_id'] = ending_id
            self.save_game_progress(progress, case_id)
            return True
        return False


db_manager = DatabaseManager()

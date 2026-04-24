import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'game_database.db')


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            case_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_name TEXT NOT NULL,
            case_description TEXT,
            victim_name TEXT,
            murder_weapon TEXT,
            time_of_death TEXT,
            location TEXT,
            true_murderer_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scenes (
            scene_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            scene_name TEXT NOT NULL,
            scene_description TEXT,
            background_image_path TEXT,
            is_accessible INTEGER DEFAULT 1,
            FOREIGN KEY (case_id) REFERENCES cases(case_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS suspects (
            suspect_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            occupation TEXT,
            description TEXT,
            scene_id INTEGER,
            is_murderer INTEGER DEFAULT 0,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (scene_id) REFERENCES scenes(scene_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clues (
            clue_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            clue_name TEXT NOT NULL,
            clue_description TEXT,
            scene_id INTEGER,
            is_key_evidence INTEGER DEFAULT 0,
            click_x INTEGER,
            click_y INTEGER,
            click_width INTEGER,
            click_height INTEGER,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (scene_id) REFERENCES scenes(scene_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dialogue_nodes (
            node_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            suspect_id INTEGER,
            node_name TEXT NOT NULL,
            question_text TEXT,
            response_text TEXT,
            required_clue_id INTEGER,
            parent_node_id INTEGER,
            node_order INTEGER,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (suspect_id) REFERENCES suspects(suspect_id),
            FOREIGN KEY (required_clue_id) REFERENCES clues(clue_id),
            FOREIGN KEY (parent_node_id) REFERENCES dialogue_nodes(node_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clue_relations (
            relation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            clue_id_1 INTEGER,
            clue_id_2 INTEGER,
            relation_type TEXT,
            description TEXT,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (clue_id_1) REFERENCES clues(clue_id),
            FOREIGN KEY (clue_id_2) REFERENCES clues(clue_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS witness_timeline (
            timeline_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            time_point TEXT,
            witness_name TEXT,
            testimony TEXT,
            scene_id INTEGER,
            timeline_order INTEGER,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (scene_id) REFERENCES scenes(scene_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS endings (
            ending_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            ending_name TEXT,
            ending_description TEXT,
            required_suspect_id INTEGER,
            required_clue_ids TEXT,
            is_true_ending INTEGER DEFAULT 0,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (required_suspect_id) REFERENCES suspects(suspect_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_progress (
            progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER,
            current_scene_id INTEGER,
            collected_clue_ids TEXT,
            unlocked_dialogue_node_ids TEXT,
            dialogue_history TEXT,
            is_complete INTEGER DEFAULT 0,
            achieved_ending_id INTEGER,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (current_scene_id) REFERENCES scenes(scene_id),
            FOREIGN KEY (achieved_ending_id) REFERENCES endings(ending_id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("数据库初始化完成！")


def reset_progress(case_id=1):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        DELETE FROM game_progress WHERE case_id = ?
    ''', (case_id,))
    
    cursor.execute('''
        INSERT INTO game_progress (case_id, current_scene_id, collected_clue_ids, 
                                    unlocked_dialogue_node_ids, dialogue_history, is_complete)
        SELECT ?, scene_id, '[]', '[]', '[]', 0
        FROM scenes WHERE case_id = ? AND scene_name = '案发现场'
    ''', (case_id, case_id))
    
    conn.commit()
    conn.close()
    print("游戏进度已重置！")


if __name__ == '__main__':
    init_database()

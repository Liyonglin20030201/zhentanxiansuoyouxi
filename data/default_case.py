import sqlite3
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_init import get_connection, init_database


def get_image_path(image_name):
    images_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'images')
    return os.path.join(images_dir, image_name)


def create_default_case():
    init_database()
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM cases WHERE case_id = 1')
    if cursor.fetchone()[0] > 0:
        cursor.execute('DELETE FROM cases WHERE case_id = 1')
        cursor.execute('DELETE FROM scenes WHERE case_id = 1')
        cursor.execute('DELETE FROM suspects WHERE case_id = 1')
        cursor.execute('DELETE FROM clues WHERE case_id = 1')
        cursor.execute('DELETE FROM dialogue_nodes WHERE case_id = 1')
        cursor.execute('DELETE FROM clue_relations WHERE case_id = 1')
        cursor.execute('DELETE FROM witness_timeline WHERE case_id = 1')
        cursor.execute('DELETE FROM endings WHERE case_id = 1')
        cursor.execute('DELETE FROM game_progress WHERE case_id = 1')
        print("旧数据已清除，重新创建案件...")
    
    cursor.execute('''
        INSERT INTO cases (case_name, case_description, victim_name, 
                           murder_weapon, time_of_death, location, true_murderer_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        '书房疑云',
        '深夜，富商张先生被发现死于自家书房。现场一片狼藉，但真正的线索隐藏在细节之中。你需要通过仔细调查，找出隐藏在迷雾背后的真凶。',
        '张先生',
        '未知',
        '2024年4月23日 22:00 - 次日00:00',
        '张家别墅',
        2
    ))
    
    scenes = [
        (1, '书房', '案发现场，张先生的书房。红木书桌上散落着文件，空气中弥漫着淡淡的雪茄味。', 'study.png', 1),
        (1, '走廊', '连接各房间的长廊，墙上挂着张家的家族肖像。地板上铺着厚厚的波斯地毯。', 'hallway.png', 1),
        (1, '客厅', '宽敞明亮的客厅，真皮沙发和水晶吊灯显示着主人的财富。', 'living_room.png', 1),
        (1, '客房', '一间布置精致的客房，李明正在这里接受询问。', 'guest_room.png', 1),
        (1, '厨房', '现代化的厨房，佣人们正在忙碌。', 'kitchen.png', 1),
        (1, '秘书室', '陈雪的工作间，堆满了文件和日程本。', 'secretary_room.png', 1),
        (1, '车库', '别墅的地下车库，停着几辆豪车，角落有一个工具箱。', 'garage.png', 1),
        (1, '佣人房', '位于别墅后侧的佣人居住区，简朴但整洁。', 'servant_room.png', 1),
        (1, '阳台', '书房外的小阳台，可以俯瞰花园。栏杆上有些奇怪的痕迹。', 'balcony.png', 1),
    ]
    cursor.executemany('''
        INSERT INTO scenes (case_id, scene_name, scene_description, background_image_path, is_accessible)
        VALUES (?, ?, ?, ?, ?)
    ''', scenes)
    
    suspects = [
        (1, '王芳', 42, '女', '女主人', '张先生的妻子，表面优雅端庄，但眼神中似乎藏着秘密。', 3, 0),
        (1, '李明', 45, '男', '商人', '张先生的生意伙伴，据说是多年好友。但最近两人似乎在钱的问题上有分歧。', 4, 1),
        (1, '赵强', 38, '男', '司机', '为张家工作了十年的老司机，话不多但眼神锐利。', 5, 0),
        (1, '陈雪', 28, '女', '秘书', '年轻漂亮的秘书，工作能力强，但似乎和张先生关系不简单。', 6, 0),
    ]
    cursor.executemany('''
        INSERT INTO suspects (case_id, name, age, gender, occupation, description, scene_id, is_murderer)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', suspects)
    
    clues = [
        (1, '金属物件', '书桌上一个沉重的铜制烟灰缸，边缘有些异常的磨损。仔细观察，缝隙中似乎有些褐色的痕迹。', 1, 1, 100, 150, 80, 80),
        (1, '私人账本', '抽屉里发现的一本私人账本，记录着一些不明收入和支出。最后一页写着："贪婪之人终将付出代价。"', 1, 1, 350, 100, 100, 80),
        (1, '对折纸片', '在书房角落发现的一张被揉皱又展平的纸条，上面只写着一个时间："23:00"。字迹颤抖，似乎在恐惧中写下。', 1, 0, 450, 250, 80, 50),
        (1, '透明容器', '书桌上一个精致的水晶酒杯，杯口有淡淡的唇印。杯中残留的液体已经干涸，散发着奇异的甜香。', 1, 1, 150, 300, 70, 70),
        (1, '文件纸张', '散落在地上的一份合同，乙方签名处有明显的涂改痕迹。甲方是张先生，乙方签名模糊不清，但能辨认出一个"李"字。', 1, 1, 400, 150, 120, 90),
        (1, '监控录像', '保安室的监控录像显示：王芳21:30进入书房，21:50离开；李明22:10进入，22:40离开；陈雪22:50进入，23:05离开；赵强23:20在走廊徘徊。', 2, 1, 200, 150, 100, 100),
        (1, '工具痕迹', '车库工具箱中的扳手少了一把，工具箱边缘有新鲜的划痕。', 7, 0, 150, 200, 80, 80),
        (1, '可疑衣物', '佣人房的洗衣篮里有一件沾有污渍的衬衫，是赵强的。', 8, 0, 150, 200, 80, 80),
        (1, '栏杆痕迹', '阳台栏杆上有奇怪的摩擦痕迹，像是绳子或布条留下的。', 9, 0, 150, 200, 80, 80),
    ]
    cursor.executemany('''
        INSERT INTO clues (case_id, clue_name, clue_description, scene_id, is_key_evidence, 
                           click_x, click_y, click_width, click_height)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', clues)
    
    dialogue_nodes = [
        (1, 1, 'greeting', None, '侦探先生，您好。我是王芳，张先生的妻子。发生了这样的事，我现在心情很乱...', None, None, 1),
        (1, 1, 'relationship', '你和张先生的关系怎么样？', '我们...我们结婚20年了。在外人看来是模范夫妻，但实际上...近年来确实有些矛盾。', None, 1, 1),
        (1, 1, 'last_see', '你最后一次见到张先生是什么时候？', '大概晚上9点半左右，我去书房给他送了一杯参茶。他当时在看文件，没说几句话我就离开了。', None, 1, 2),
        (1, 1, 'alibi', '案发时你在哪里？', '我从9点50分开始一直在卧室里休息，直到管家发现尸体才出来。', None, 1, 3),
        (1, 1, 'about_li', '你觉得李明这个人怎么样？', '李明是我丈夫的生意伙伴，也是多年的朋友。但最近他们经常吵架，好像是因为钱的问题。', None, 1, 4),
        (1, 1, 'wine_question', '书桌上那个水晶酒杯，是你用过的吗？', '那个...是的，是我送参茶的时候喝了一口。但我真的什么都没做！', 4, 1, 5),
        
        (1, 2, 'greeting', None, '侦探先生，我是李明。我知道你们怀疑我，但请相信我，我是无辜的。', None, None, 1),
        (1, 2, 'business', '听说你和张先生有生意上的纠纷？', '是有些...分歧。我们合作了一个项目，在利润分配上有不同意见。但这只是生意上的事！', None, 1, 1),
        (1, 2, 'last_see', '你最后一次见到张先生是什么时候？', '晚上10点10分左右，我去书房找他谈生意的事。谈了大约半小时，没谈拢，我就离开了。', None, 1, 2),
        (1, 2, 'alibi', '离开后你去了哪里？', '我直接回客房了，心情不太好，想一个人静一静。', None, 1, 3),
        (1, 2, 'contract_question', '那份有涂改的合同是怎么回事？', '那是...张先生想修改一些条款，对我不利的条款。我虽然不满，但也没办法。', 5, 1, 4),
        (1, 2, 'ledger_question', '张先生的私人账本你见过吗？', '账本？我...我听说过，但没见过。那是他的私人财物。', 2, 1, 5),
        
        (1, 3, 'greeting', None, '侦探同志，我是赵强，张家的司机。我知道您想问什么，我会如实回答的。', None, None, 1),
        (1, 3, 'job', '你为张先生工作多久了？', '快10年了。张家人对我不薄，虽然张先生脾气不太好，但我一直很感激这份工作。', None, 1, 1),
        (1, 3, 'last_see', '你最后一次见到张先生是什么时候？', '我...我没有直接见到他。当晚我开车送王芳的朋友回家，回来时已经11点多了。', None, 1, 2),
        (1, 3, 'alibi', '11点20分左右你为什么在走廊徘徊？', '我...我想去书房问问张先生第二天的行程安排，但走到门口又不敢进去。他最近心情很差。', None, 1, 3),
        (1, 3, 'clothes_question', '你那件沾有污渍的衬衫是怎么回事？', '衬衫？哦，是昨天修车的时候弄上的机油。我正准备洗呢。', 8, 1, 4),
        
        (1, 4, 'greeting', None, '侦探先生，您好。我是陈雪，张先生的秘书。有什么我可以帮助的吗？', None, None, 1),
        (1, 4, 'job', '你作为秘书主要负责什么？', '主要是安排张先生的日程、处理文件、陪同参加会议。工作虽然忙，但很充实。', None, 1, 1),
        (1, 4, 'last_see', '你最后一次见到张先生是什么时候？', '晚上10点50分左右，我去书房送一些紧急文件。待了大约15分钟就离开了。', None, 1, 2),
        (1, 4, 'mood', '张先生当时的状态如何？', '他看起来很生气，在打电话。我听到他说"你别太过分"、"大不了鱼死网破"之类的话。', None, 1, 3),
        (1, 4, 'alibi', '离开后你去了哪里？', '我回秘书室整理了一些文件，然后就下班回家了。', None, 1, 4),
        (1, 4, 'about_wang', '你觉得王芳和张先生的关系如何？', '他们...表面上很和谐。但我偶尔能听到他们吵架，吵得很凶。有一次王芳还说"你会后悔的"。', None, 1, 5),
    ]
    cursor.executemany('''
        INSERT INTO dialogue_nodes (case_id, suspect_id, node_name, question_text, response_text, 
                                    required_clue_id, parent_node_id, node_order)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', dialogue_nodes)
    
    clue_relations = [
        (1, 1, 5, '物证指向', '金属物件的磨损与合同上的争执暗示了作案动机。'),
        (1, 2, 5, '动机线索', '私人账本上的记载与有争议的合同形成了完整的动机链条。'),
        (1, 3, 6, '时间之谜', '纸条上的"23:00"与监控录像中的时间线存在矛盾，需要仔细核对。'),
        (1, 4, 1, '现场关联', '透明容器中的液体与金属物件上的痕迹，或许能揭示案发经过。'),
    ]
    cursor.executemany('''
        INSERT INTO clue_relations (case_id, clue_id_1, clue_id_2, relation_type, description)
        VALUES (?, ?, ?, ?, ?)
    ''', clue_relations)
    
    witness_timeline = [
        (1, '21:30', '管家', '我看到王芳端着茶杯进入书房。', 1, 1),
        (1, '21:50', '管家', '王芳从书房出来，神色有些慌张。', 2, 2),
        (1, '22:10', '佣人', '李明进入书房，似乎有些紧张。', 1, 3),
        (1, '22:30', '佣人', '书房里传来争吵声，好像是在说钱的事。', 2, 4),
        (1, '22:40', '佣人', '李明从书房出来，脸色很难看。', 2, 5),
        (1, '22:50', '保安', '陈雪进入书房，手里拿着文件。', 1, 6),
        (1, '23:05', '保安', '陈雪离开书房，走得很快。', 2, 7),
        (1, '23:20', '保安', '赵强在走廊徘徊，似乎在犹豫什么。', 2, 8),
        (1, '00:00', '管家', '我按惯例检查书房，发现门反锁着。', 1, 9),
        (1, '00:15', '管家', '我撞开书房门，发现张先生倒在地上。', 1, 10),
    ]
    cursor.executemany('''
        INSERT INTO witness_timeline (case_id, time_point, witness_name, testimony, scene_id, timeline_order)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', witness_timeline)
    
    endings = [
        (1, '真凶落网', 
         '''恭喜你，侦探！你揭开了案件的真相。

真凶是李明。

案发当晚，李明因为合同纠纷与张先生发生激烈争执。在争吵中，李明失去理智，抓起桌上的铜制烟灰缸砸向张先生。

作案后，李明试图清理现场，但匆忙中留下了蛛丝马迹：
1. 金属物件（烟灰缸）上虽然被擦拭过，但仍有微量痕迹
2. 有争议的合同（文件纸张）证明了两人的矛盾
3. 私人账本上的记载揭示了李明的真实动机
4. 监控录像显示李明在现场的时间与案发时间吻合
5. 透明容器（酒杯）中的安眠药是李明事先准备的

李明试图嫁祸给他人，但伪造的不在场证明存在漏洞。在确凿的证据面前，他终于承认了罪行。

正义得到了伸张！''',
         2, json.dumps([1, 2, 4, 5, 6]), 1),
        
        (1, '替罪羔羊',
         '''很遗憾，侦探。你指控了王芳，但她不是真凶。

王芳确实与张先生有矛盾，也确实在案发当晚去过书房。但她只是想和丈夫谈谈，却被冷淡地赶了出来。

真正的凶手李明利用了王芳与张先生的矛盾，故意将一些证据指向她。那杯加了安眠药的酒确实是王芳带来的，但她只是想让张先生好好休息，方便谈判。

你需要更仔细地分析时间线和动机，找出真正的凶手。

建议：重新查看监控录像，注意每个人进出的时间和顺序。''',
         1, json.dumps([1, 3, 4, 6]), 0),
        
        (1, '错失真凶',
         '''很遗憾，侦探。你指控了赵强，但他是无辜的。

赵强确实在走廊徘徊过，也确实对张先生有不满。但他只是想请求张先生不要解雇他，最终还是没有勇气敲门。

真正的凶手李明利用了赵强被解雇的传闻，故意将车库中的工具伪造成作案工具。

赵强衬衫上的污渍确实是修车时弄上的，与案件无关。

你需要重新审视证据，不要被表面现象迷惑。

建议：仔细阅读私人账本上的内容，找出隐藏的线索。''',
         3, json.dumps([1, 6, 7, 8]), 0),
        
        (1, '被误导',
         '''很遗憾，侦探。你指控了陈雪，但她是无辜的。

陈雪确实在案发当晚见过张先生，也确实听到了争吵。但她只是一个旁观者。

真正的凶手利用了陈雪作为秘书经常出现在张先生身边这一点，试图转移视线。

陈雪离开时张先生还活着，她的证言反而帮助缩小了案发时间范围（23:05之后）。

你需要重新分析时间线，找出真正的作案时间。

建议：对比纸条上的时间和监控录像中的时间，找出矛盾点。''',
         4, json.dumps([2, 3, 5, 6]), 0),
    ]
    cursor.executemany('''
        INSERT INTO endings (case_id, ending_name, ending_description, required_suspect_id, required_clue_ids, is_true_ending)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', endings)
    
    cursor.execute('SELECT scene_id FROM scenes WHERE case_id = 1 AND scene_name = "书房"')
    start_scene_id = cursor.fetchone()[0]
    
    cursor.execute('''
        INSERT INTO game_progress (case_id, current_scene_id, collected_clue_ids, 
                                    unlocked_dialogue_node_ids, dialogue_history, is_complete)
        VALUES (?, ?, '[]', '[]', '[]', 0)
    ''', (1, start_scene_id))
    
    conn.commit()
    conn.close()
    print("默认案件数据创建完成！")


if __name__ == '__main__':
    create_default_case()

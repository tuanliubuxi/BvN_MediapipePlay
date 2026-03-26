import math
import skill_long

# ========== 核心配置（新增：动作判断阈值，统一管理） ==========
ACTION_THRESHOLD = {
    "angle_straight": 120,      # 直臂角度阈值（>=120度为直臂，符合动作.md要求）
    "angle_bend": 90,           # 曲臂角度阈值（<=90度为曲臂，符合动作.md要求）
    "height_jump": 0.1,         # 跳跃高度阈值（脚掌高于膝盖0.1，降低阈值提高触发灵敏度）
    "squat_threshold": 0.03,    # 下蹲阈值（髋低于膝盖0.03，降低阈值提高触发灵敏度）
    "cross_chest_threshold": 0.15,  # 胸前交叉动作阈值（增大阈值提高触发灵敏度）
    "cross_head_threshold": 0.2,     # 头上交叉动作阈值
    "cross_hip_threshold": 0.15,     # 髋部交叉动作阈值
    "stance_distance": 0.2,     # 叉腰距离阈值（增大阈值提高触发灵敏度）
    "hand_knee_distance": 0.15, # 手膝距离阈值（双手放在膝盖上，增大阈值提高触发灵敏度）
    "move_threshold": 0.01,     # 移动动作的手掌位置阈值（进一步降低阈值使触发更容易）
    "move_angle_threshold": 80,  # 移动动作的手臂角度阈值（进一步降低角度要求，使触发更容易）
}

# ========== 帧确认机制配置 ==========
# 连续 N 帧确认后触发执行
CONFIRM_FRAMES = 5
# 连续帧计数器（运行时填充）
confirm_counters = {}

def _ensure_counter(name):
    if name not in confirm_counters:
        confirm_counters[name] = 0

def confirm_action(name, detected, execute_fn):
    """帧确认：若 detected 为 True，则计数+1，达到 CONFIRM_FRAMES 时执行 execute_fn 并重置计数。
    返回 True 表示已执行动作（供调度器使用以中断后续检测）。
    """
    _ensure_counter(name)
    if detected:
        confirm_counters[name] += 1
    else:
        confirm_counters[name] = 0
        return False

    if confirm_counters[name] >= CONFIRM_FRAMES:
        try:
            execute_fn()
        except Exception:
            pass
        # 触发后重置所有计数，避免连续冲突
        for k in list(confirm_counters.keys()):
            confirm_counters[k] = 0
        return True
    return False

# ========== 核心工具函数（保留+优化） ==========
def angle(v1, v2):
    """计算两条线段的夹角（返回0~180度）
    v1/v2格式：[起点x, 起点y, 终点x, 终点y]
    注意：这里计算的是手肘处的内角，即手掌-手肘-肩膀的角度
    """
    # 计算向量：手肘到手掌，手肘到肩膀
    # v1: palm -> elbow, v2: shoulder -> elbow
    dx1 = v1[0] - v1[2]  # palm.x - elbow.x
    dy1 = v1[1] - v1[3]  # palm.y - elbow.y
    dx2 = v2[2] - v2[0]  # elbow.x - shoulder.x
    dy2 = v2[3] - v2[1]  # elbow.y - shoulder.y

    # 向量长度很小时视为无效，返回180以避免误判为伸直/弯曲
    len1_sq = dx1 * dx1 + dy1 * dy1
    len2_sq = dx2 * dx2 + dy2 * dy2
    if len1_sq < 1e-8 or len2_sq < 1e-8:
        return 180.0

    # 计算点积
    dot_product = dx1 * dx2 + dy1 * dy2

    # 计算夹角的余弦值
    cos_angle = dot_product / math.sqrt(len1_sq * len2_sq)
    
    # 确保余弦值在有效范围内
    cos_angle = max(-1.0, min(1.0, cos_angle))

    # 计算角度并转换为度
    angle_degrees = math.degrees(math.acos(cos_angle))
    
    return angle_degrees

def line_intersection(line1, line2):
    """计算两条线段交点（无交点返回(0,0)，避免崩溃）"""
    xdiff = (line1[0][0] - line1[1][0], line2[0][0] - line2[1][0])
    ydiff = (line1[0][1] - line1[1][1], line2[0][1] - line2[1][1])
    
    def det(a, b):
        return a[0] * b[1] - a[1] * b[0]
    
    div = det(xdiff, ydiff)
    if div == 0:
        return (0, 0)  # 无交点返回无效坐标
    
    d = (det(*line1), det(*line2))
    x = det(d, xdiff) / div
    y = det(d, ydiff) / div
    return x, y

def calculate_distance(point1, point2):
    """计算两点之间的距离"""
    return math.sqrt((point1[0] - point2[0]) ** 2 + (point1[1] - point2[1]) ** 2)

def calculate_vertical_angle(point1, point2):
    """计算两点连线与垂直方向的夹角（返回0~180度）
    point1: 起点坐标[x, y]
    point2: 终点坐标[x, y]
    返回: 连线与垂直方向（向上为正方向）的夹角（度）
    """
    # 计算向量：point1 -> point2
    dx = point2[0] - point1[0]
    dy = point2[1] - point1[1]  # y值越小表示位置越高
    
    # 向量长度很小时视为无效
    len_sq = dx * dx + dy * dy
    if len_sq < 1e-8:
        return 90.0  # 向量过短，默认返回90度（水平）
    
    # 计算向量与垂直方向（向上，即dy为负方向）的夹角
    # 垂直向量为[0, -1]（向上）
    vertical_dot_product = dy * (-1)  # 与[0, -1]的点积
    len_vec = math.sqrt(len_sq)
    
    # 计算余弦值
    cos_angle = vertical_dot_product / len_vec
    
    # 确保余弦值在有效范围内
    cos_angle = max(-1.0, min(1.0, cos_angle))
    
    # 计算角度并转换为度
    angle_degrees = math.degrees(math.acos(cos_angle))
    
    return angle_degrees

# ========== 基础动作判断函数（根据动作.md重新实现） ==========
def attack_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    """攻击 (近攻) J：一只手向一侧水平伸直，另一只手向胸前弯肘（手臂和手肘夹角<=90°）"""
    def check_arm_angle(palm, elbow, shoulder):
        if palm[2] < 0.5 or elbow[2] < 0.5 or shoulder[2] < 0.5:
            return None
        temp_palm_elbow = [palm[0], palm[1], elbow[0], elbow[1]]
        temp_elbow_shoulder = [elbow[0], elbow[1], shoulder[0], shoulder[1]]
        return angle(temp_palm_elbow, temp_elbow_shoulder)
    
    left_angle = check_arm_angle(palm_left, elbow_left, shoulder_left)
    right_angle = check_arm_angle(palm_right, elbow_right, shoulder_right)
    
    # 一只手直臂，另一只手曲臂
    if left_angle is not None and right_angle is not None:
        is_left_straight = left_angle >= ACTION_THRESHOLD["angle_straight"]
        is_right_straight = right_angle >= ACTION_THRESHOLD["angle_straight"]
        is_left_bend = left_angle <= ACTION_THRESHOLD["angle_bend"]
        is_right_bend = right_angle <= ACTION_THRESHOLD["angle_bend"]
        
        return (is_left_straight and is_right_bend) or (is_right_straight and is_left_bend)
    
    return False

def attack_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    return attack_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right)

def jump_action(foot_left, foot_right, knee_left, knee_right):
    """跳跃 K：单脚抬起（一只脚的位置高于另一只脚一定距离）"""
    # foot_left = points[0][31]，foot_right = points[0][32]
    if foot_left[2] < 0.5 or foot_right[2] < 0.5:
        return False
    
    # 在MediaPipe中，y值越小表示位置越高
    # 检查两只脚的y坐标差异，一只脚高于另一只脚一定距离即判定为抬腿
    foot_y_diff = abs(foot_left[1] - foot_right[1])
    is_left_foot_up = foot_left[1] < foot_right[1] - ACTION_THRESHOLD["height_jump"]
    is_right_foot_up = foot_right[1] < foot_left[1] - ACTION_THRESHOLD["height_jump"]
    
    # 一只脚明显高于另一只脚即判定为抬腿
    return foot_y_diff >= ACTION_THRESHOLD["height_jump"] and (is_left_foot_up or is_right_foot_up)

def jump_detect(foot_left, foot_right, knee_left, knee_right):
    return jump_action(foot_left, foot_right, knee_left, knee_right)

def jump_down_action(hip_left, hip_right, knee_left, knee_right, foot_left, foot_right):
    """从台阶上/下台 S+K：下蹲（使用大腿和小腿夹角判定）"""
    if hip_left[2] < 0.5 or hip_right[2] < 0.5 or knee_left[2] < 0.5 or knee_right[2] < 0.5 or \
       foot_left[2] < 0.5 or foot_right[2] < 0.5:
        return False
    
    # 计算左腿的大腿和小腿夹角
    left_hip_knee = [hip_left[0], hip_left[1], knee_left[0], knee_left[1]]
    left_knee_foot = [knee_left[0], knee_left[1], foot_left[0], foot_left[1]]
    left_leg_angle = angle(left_hip_knee, left_knee_foot)
    
    # 计算右腿的大腿和小腿夹角
    right_hip_knee = [hip_right[0], hip_right[1], knee_right[0], knee_right[1]]
    right_knee_foot = [knee_right[0], knee_right[1], foot_right[0], foot_right[1]]
    right_leg_angle = angle(right_hip_knee, right_knee_foot)
    
    # 下蹲时，大腿和小腿的夹角会小于站立时的夹角（站立时约170-180度，下蹲时约90-140度）
    # 使用130度作为阈值，小于该值判定为下蹲
    return left_leg_angle < 130 and right_leg_angle < 130

def jump_down_detect(hip_left, hip_right, knee_left, knee_right, foot_left, foot_right):
    """检测下蹲动作"""
    return jump_down_action(hip_left, hip_right, knee_left, knee_right, foot_left, foot_right)

def defend_action(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right):
    """防御 S：双手交叉在胸前"""
    # 降低可见度阈值，使动作更容易被识别
    if palm_left[2] < 0.3 or palm_right[2] < 0.3 or elbow_left[2] < 0.3 or elbow_right[2] < 0.3:
        return False
    
    # 简化检查：双手在胸前区域且相互靠近
    chest_area_y = (shoulder_left[1] + shoulder_right[1]) / 2
    
    # 检查双手是否在胸前区域（Y坐标在肩膀下方）
    is_hands_in_chest = palm_left[1] > chest_area_y and palm_right[1] > chest_area_y
    
    # 检查双手是否相互靠近（X坐标差距较小）
    is_hands_close = abs(palm_left[0] - palm_right[0]) < 0.15
    
    # 检查双手是否在肩膀之间的水平区域
    min_shoulder_x = min(shoulder_left[0], shoulder_right[0])
    max_shoulder_x = max(shoulder_left[0], shoulder_right[0])
    is_hands_between_shoulders = min_shoulder_x < palm_left[0] < max_shoulder_x and \
                                min_shoulder_x < palm_right[0] < max_shoulder_x
    
    # 使用更简单的逻辑，只要双手在胸前靠近即可
    return is_hands_in_chest and is_hands_close and is_hands_between_shoulders

def defend_detect(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right):
    return defend_action(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right)

def dash_action(palm_left, palm_right, knee_left, knee_right, hip_left, hip_right):
    """冲刺 L：双手分别放在各自方向的膝盖上（仅站立时有效）"""
    if palm_left[2] < 0.5 or palm_right[2] < 0.5 or knee_left[2] < 0.5 or knee_right[2] < 0.5 or \
       hip_left[2] < 0.5 or hip_right[2] < 0.5:
        return False
    
    # 检查是否处于站立姿势（髋部高于膝盖），避免与下蹲动作冲突
    left_hip_height = hip_left[1] - knee_left[1]
    right_hip_height = hip_right[1] - knee_right[1]
    is_standing = left_hip_height <= ACTION_THRESHOLD["squat_threshold"] and right_hip_height <= ACTION_THRESHOLD["squat_threshold"]
    
    # 检查左手与左膝的距离，右手与右膝的距离
    left_distance = calculate_distance(palm_left, knee_left)
    right_distance = calculate_distance(palm_right, knee_right)
    
    return is_standing and left_distance < ACTION_THRESHOLD["hand_knee_distance"] and right_distance < ACTION_THRESHOLD["hand_knee_distance"]

def dash_detect(palm_left, palm_right, knee_left, knee_right, hip_left, hip_right):
    """检测冲刺动作：双手分别放在各自方向的膝盖上（仅站立时有效）"""
    return dash_action(palm_left, palm_right, knee_left, knee_right, hip_left, hip_right)
def skill1_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    """远攻 U：左手和右手同时向两侧水平伸直（手臂和手肘夹角>=160°）"""
    # 降低可见度要求，提高识别率
    if palm_left[2] < 0.3 or palm_right[2] < 0.3 or shoulder_left[2] < 0.3 or shoulder_right[2] < 0.3:
        return False
    
    # 纠正坐标系统：x轴从右到左递增
    # 左移：手掌x坐标 > 肩膀x坐标
    # 右移：手掌x坐标 < 肩膀x坐标
    
    # 检查双手是否分别向两侧明显伸展
    is_left_hand_outstretched = palm_left[0] > shoulder_left[0] + 0.15  # 左手明显在左肩左侧
    is_right_hand_outstretched = palm_right[0] < shoulder_right[0] - 0.15  # 右手明显在右肩右侧
    
    # 检查双手是否在肩膀高度附近
    is_left_near_shoulder = abs(palm_left[1] - shoulder_left[1]) < 0.2
    is_right_near_shoulder = abs(palm_right[1] - shoulder_right[1]) < 0.2
    
    # 检查手臂角度是否伸直
    def check_straight_arm(palm, elbow, shoulder):
        temp_palm_elbow = [palm[0], palm[1], elbow[0], elbow[1]]
        temp_elbow_shoulder = [elbow[0], elbow[1], shoulder[0], shoulder[1]]
        arm_angle = angle(temp_palm_elbow, temp_elbow_shoulder)
        return arm_angle >= 160
    
    is_left_arm_straight = check_straight_arm(palm_left, elbow_left, shoulder_left)
    is_right_arm_straight = check_straight_arm(palm_right, elbow_right, shoulder_right)
    
    return is_left_hand_outstretched and is_right_hand_outstretched and \
           is_left_near_shoulder and is_right_near_shoulder and \
           is_left_arm_straight and is_right_arm_straight

def skill1_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    return skill1_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right)

def skill2_action(nose, palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right):
    """必杀/大招 I：左手和右手分别在两侧向上弯曲（手臂和手肘夹角<=90°）"""
    def check_bend_arm(palm, elbow, shoulder):
        if palm[2] < 0.5 or elbow[2] < 0.5 or shoulder[2] < 0.5:
            return False
        temp_palm_elbow = [palm[0], palm[1], elbow[0], elbow[1]]
        temp_elbow_shoulder = [elbow[0], elbow[1], shoulder[0], shoulder[1]]
        arm_angle = angle(temp_palm_elbow, temp_elbow_shoulder)
        # 检查手臂是否向上弯曲（手掌高于肘部）
        is_up = palm[1] < elbow[1]
        return arm_angle <= ACTION_THRESHOLD["angle_bend"] and is_up
    
    return check_bend_arm(palm_left, elbow_left, shoulder_left) and check_bend_arm(palm_right, elbow_right, shoulder_right)

def skill2_detect(nose, palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right):
    return skill2_action(nose, palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right)

def stance_action(nose, palm_left, palm_right, shoulder_left, shoulder_right):
    """召唤援助 O：单臂高举另一臂平举（简化版）"""
    # 降低可见度要求，提高识别率
    if palm_left[2] < 0.3 or palm_right[2] < 0.3 or shoulder_left[2] < 0.3 or shoulder_right[2] < 0.3:
        return False
    
    # 简化判定逻辑：
    # 1. 一只手高过鼻子（手掌y坐标小于鼻子y坐标）
    # 2. 另一只手向一侧水平伸直（手掌高度在肩膀附近，且向外侧伸展足够远）
    
    # 左臂高举，右臂向右侧伸展
    is_left_raised_right_extended = (
        palm_left[1] < nose[1] and  # 左臂高过鼻子
        abs(palm_right[1] - shoulder_right[1]) < 0.2 and  # 右臂在肩膀高度附近
        palm_right[0] < shoulder_right[0] - 0.1  # 右臂向右侧伸展
    )
    
    # 右臂高举，左臂向左侧伸展
    is_right_raised_left_extended = (
        palm_right[1] < nose[1] and  # 右臂高过鼻子
        abs(palm_left[1] - shoulder_left[1]) < 0.2 and  # 左臂在肩膀高度附近
        palm_left[0] > shoulder_left[0] + 0.1  # 左臂向左侧伸展
    )
    
    return is_left_raised_right_extended or is_right_raised_left_extended

def stance_detect(nose, palm_left, palm_right, shoulder_left, shoulder_right):
    """检测召唤援助动作：单臂高举另一臂平举（简化版）"""
    return stance_action(nose, palm_left, palm_right, shoulder_left, shoulder_right)

def move_left_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    """左移 A：左手臂向左抬起并伸展"""
    # 降低可见度要求，使动作更容易被识别
    if palm_left[2] < 0.3 or shoulder_left[2] < 0.3:
        return False
    
    # 纠正坐标系统：x轴从右到左递增，所以手掌x坐标大于肩膀x坐标表示在左侧
    # 改进的判定逻辑：
    # 1. 手掌在肩膀的左侧（x坐标更大）
    # 2. 手掌与肩膀的水平距离足够大
    # 3. 手掌的高度在肩膀附近
    is_left = palm_left[0] > shoulder_left[0] + 0.05  # 手掌明显在肩膀左侧（x坐标更大）
    height_diff = abs(palm_left[1] - shoulder_left[1])  # 手掌与肩膀的垂直距离
    is_near_shoulder_level = height_diff < 0.2  # 手掌在肩膀上下0.2范围内
    

    
    return is_left and is_near_shoulder_level

def move_left_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right):
    return move_left_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right)

def move_right_action(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left):
    """右移 D：右手臂向右抬起并伸展"""
    # 降低可见度要求，使动作更容易被识别
    if palm_right[2] < 0.3 or shoulder_right[2] < 0.3:
        return False
    
    # 纠正坐标系统：x轴从右到左递增，所以手掌x坐标小于肩膀x坐标表示在右侧
    # 改进的判定逻辑：
    # 1. 手掌在肩膀的右侧（x坐标更小）
    # 2. 手掌与肩膀的水平距离足够大
    # 3. 手掌的高度在肩膀附近
    is_right = palm_right[0] < shoulder_right[0] - 0.05  # 手掌明显在肩膀右侧（x坐标更小）
    height_diff = abs(palm_right[1] - shoulder_right[1])  # 手掌与肩膀的垂直距离
    is_near_shoulder_level = height_diff < 0.2  # 手掌在肩膀上下0.2范围内
    

    
    return is_right and is_near_shoulder_level

def move_right_detect(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left):
    return move_right_action(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left)

# ========== 组合按键（出招）判断函数（根据动作.md重新实现） ==========
def skill3_action(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right):
    """组合按键 W+J（↑+J）：左手向左侧水平伸直且右脚抬起 → 技能2"""
    # 检查左手是否向左侧水平伸直
    is_left_arm_straight = move_left_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right)
    
    # 检查右脚是否抬起（与左脚比较，高于一定距离）
    if foot_left[2] < 0.5 or foot_right[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_right_foot_up = foot_right[1] < foot_left[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_left_arm_straight and is_right_foot_up

def skill3_detect(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right):
    """检测组合按键 W+J（↑+J）的动作"""
    return skill3_action(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right)

def skill4_action(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left):
    """组合按键 S+J（↓+J）：右手向右侧水平伸直且左脚抬起 → 技能3"""
    # 检查右手是否向右侧水平伸直
    is_right_arm_straight = move_right_action(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left)
    
    # 检查左脚是否抬起（与右脚比较，高于一定距离）
    if foot_right[2] < 0.5 or foot_left[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_left_foot_up = foot_left[1] < foot_right[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_right_arm_straight and is_left_foot_up

def skill4_detect(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left):
    """检测组合按键 S+J（↓+J）的动作"""
    return skill4_action(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left)

def skill7_action(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right):
    """组合按键 A+K（←+K）：左手向左侧水平伸直且左脚抬起 → 技能7"""
    # 检查左手是否向左侧水平伸直
    is_left_arm_straight = move_left_action(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right)
    
    # 检查左脚是否抬起（与右脚比较，高于一定距离）
    if foot_left[2] < 0.5 or foot_right[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_left_foot_up = foot_left[1] < foot_right[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_left_arm_straight and is_left_foot_up

def skill7_detect(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right):
    """检测组合按键 A+K（←+K）的动作"""
    return skill7_action(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right)

def skill8_action(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left):
    """组合按键 D+K（→+K）：右手向右侧水平伸直且右脚抬起 → 技能8"""
    # 检查右手是否向右侧水平伸直
    is_right_arm_straight = move_right_action(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left)
    
    # 检查右脚是否抬起（与左脚比较，高于一定距离）
    if foot_right[2] < 0.5 or foot_left[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_right_foot_up = foot_right[1] < foot_left[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_right_arm_straight and is_right_foot_up

def skill8_detect(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left):
    """检测组合按键 D+K（→+K）的动作"""
    return skill8_action(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left)

def skill5_action(palm_left, elbow_left, shoulder_left, foot_right, foot_left):
    """组合按键 W+U（↑+U）：左手向上举且右脚抬起 → 技能4"""
    def check_left_arm_up(palm, elbow, shoulder):
        if palm[2] < 0.5 or elbow[2] < 0.5 or shoulder[2] < 0.5:
            return False
        # 检查左手是否向上举（手掌高于肩膀）
        is_up = palm[1] < shoulder[1]
        # 检查手臂是否伸直或弯曲
        temp_palm_elbow = [palm[0], palm[1], elbow[0], elbow[1]]
        temp_elbow_shoulder = [elbow[0], elbow[1], shoulder[0], shoulder[1]]
        arm_angle = angle(temp_palm_elbow, temp_elbow_shoulder)
        return is_up and (arm_angle <= ACTION_THRESHOLD["angle_bend"] or arm_angle >= ACTION_THRESHOLD["angle_straight"])
    
    is_left_arm_up = check_left_arm_up(palm_left, elbow_left, shoulder_left)
    
    # 检查右脚是否抬起（与左脚比较，高于一定距离）
    if foot_right[2] < 0.5 or foot_left[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_right_foot_up = foot_right[1] < foot_left[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_left_arm_up and is_right_foot_up

def skill5_detect(palm_left, elbow_left, shoulder_left, foot_right, foot_left):
    return skill5_action(palm_left, elbow_left, shoulder_left, foot_right, foot_left)

def skill6_action(palm_right, elbow_right, shoulder_right, foot_left, foot_right):
    """组合按键 S+U（↓+U）：右手向上举且左脚抬起 → 技能5"""
    def check_right_arm_up(palm, elbow, shoulder):
        if palm[2] < 0.5 or elbow[2] < 0.5 or shoulder[2] < 0.5:
            return False
        # 检查右手是否向上举（手掌高于肩膀）
        is_up = palm[1] < shoulder[1]
        # 检查手臂是否伸直或弯曲
        temp_palm_elbow = [palm[0], palm[1], elbow[0], elbow[1]]
        temp_elbow_shoulder = [elbow[0], elbow[1], shoulder[0], shoulder[1]]
        arm_angle = angle(temp_palm_elbow, temp_elbow_shoulder)
        return is_up and (arm_angle <= ACTION_THRESHOLD["angle_bend"] or arm_angle >= ACTION_THRESHOLD["angle_straight"])
    
    is_right_arm_up = check_right_arm_up(palm_right, elbow_right, shoulder_right)
    
    # 检查左脚是否抬起（与右脚比较，高于一定距离）
    if foot_left[2] < 0.5 or foot_right[2] < 0.5:
        return False
    # 在MediaPipe中，y值越小表示位置越高
    is_left_foot_up = foot_left[1] < foot_right[1] - ACTION_THRESHOLD["height_jump"]
    
    return is_right_arm_up and is_left_foot_up

def skill6_detect(palm_right, elbow_right, shoulder_right, foot_left, foot_right):
    return skill6_action(palm_right, elbow_right, shoulder_right, foot_left, foot_right)

def sp_skill2_action(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right, nose):
    """组合按键 W+I（↑+I）：双手高举过头并交叉 → 大招2"""
    if palm_left[2] < 0.5 or palm_right[2] < 0.5 or elbow_left[2] < 0.5 or elbow_right[2] < 0.5 or \
       shoulder_left[2] < 0.5 or shoulder_right[2] < 0.5 or nose[2] < 0.5:
        return False
    
    # 检查双手是否高举过头顶（使用鼻子作为参考点）
    is_hands_over_head = palm_left[1] < nose[1] and palm_right[1] < nose[1]
    
    # 检查双手是否交叉
    line_left = [[palm_left[0], palm_left[1]], [elbow_left[0], elbow_left[1]]]
    line_right = [[palm_right[0], palm_right[1]], [elbow_right[0], elbow_right[1]]]
    
    try:
        intersection = line_intersection(line_left, line_right)
        if intersection != (0, 0):  # 确保有实际交点
            # 检查交点是否在双手之间
            min_x = min(palm_left[0], palm_right[0], elbow_left[0], elbow_right[0])
            max_x = max(palm_left[0], palm_right[0], elbow_left[0], elbow_right[0])
            min_y = min(palm_left[1], palm_right[1], elbow_left[1], elbow_right[1])
            max_y = max(palm_left[1], palm_right[1], elbow_left[1], elbow_right[1])
            
            return is_hands_over_head and \
                   min_x < intersection[0] < max_x and min_y < intersection[1] < max_y
    except:
        return False

def sp_skill2_detect(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right, nose):
    return sp_skill2_action(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right, nose)

def sp_skill3_action(palm_left, palm_right, elbow_left, elbow_right, hip_left, hip_right):
    """组合按键 S+I（↓+I）：双手在腹部交叉 → 大招3"""
    if palm_left[2] < 0.5 or palm_right[2] < 0.5 or elbow_left[2] < 0.5 or elbow_right[2] < 0.5 or \
       hip_left[2] < 0.5 or hip_right[2] < 0.5:
        return False
    
    # 计算髋部中心（腹部区域）
    hip_center = [(hip_left[0] + hip_right[0]) / 2, (hip_left[1] + hip_right[1]) / 2, 1.0]
    
    # 检查双手是否在腹部区域
    left_distance = calculate_distance(palm_left, hip_center)
    right_distance = calculate_distance(palm_right, hip_center)
    is_hands_in_abdomen = left_distance < ACTION_THRESHOLD["cross_hip_threshold"] and \
                         right_distance < ACTION_THRESHOLD["cross_hip_threshold"]
    
    # 检查双手是否交叉
    line_left = [[palm_left[0], palm_left[1]], [elbow_left[0], elbow_left[1]]]
    line_right = [[palm_right[0], palm_right[1]], [elbow_right[0], elbow_right[1]]]
    
    try:
        intersection = line_intersection(line_left, line_right)
        if intersection:
            # 检查交点是否在双手之间
            min_x = min(palm_left[0], palm_right[0], elbow_left[0], elbow_right[0])
            max_x = max(palm_left[0], palm_right[0], elbow_left[0], elbow_right[0])
            min_y = min(palm_left[1], palm_right[1], elbow_left[1], elbow_right[1])
            max_y = max(palm_left[1], palm_right[1], elbow_left[1], elbow_right[1])
            
            return is_hands_in_abdomen and \
                   min_x < intersection[0] < max_x and min_y < intersection[1] < max_y
    except:
        return False

def sp_skill3_detect(palm_left, palm_right, elbow_left, elbow_right, hip_left, hip_right):
    return sp_skill3_action(palm_left, palm_right, elbow_left, elbow_right, hip_left, hip_right)

# ========== 主动作调度函数（根据动作.md重新实现） ==========
def operation(points):
    """核心调度：按优先级识别动作（大招>技能>基础动作>移动）"""
    if len(points) == 0 or len(points[0]) == 0:
        return

    # 1. 基础关节点定义（MediaPipe编号）
    nose = points[0][0]
    shoulder_right = points[0][12]
    shoulder_left = points[0][11]
    elbow_right = points[0][14]
    elbow_left = points[0][13]
    palm_right = points[0][16]
    palm_left = points[0][15]
    hip_right = points[0][24]
    hip_left = points[0][23]
    knee_right = points[0][26]
    knee_left = points[0][25]
    foot_right = points[0][32] if len(points[0]) > 32 else [0, 0, 0]
    foot_left = points[0][31] if len(points[0]) > 31 else [0, 0, 0]

    # 2. 复合关节点（胸骨/裆部）
    core = [(shoulder_left[0]+shoulder_right[0])/2, (shoulder_left[1]+shoulder_right[1])/2, 1.0]

    # ========== 动作优先级 ==========
    # 3. 组合技能（最高优先级）
    if confirm_action('sp_skill2', sp_skill2_detect(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right, nose), lambda: skill_long.sp_skill2()):
        return
    if confirm_action('sp_skill3', sp_skill3_detect(palm_left, palm_right, elbow_left, elbow_right, hip_left, hip_right), lambda: skill_long.sp_skill3()):
        return
    if confirm_action('skill3', skill3_detect(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right), lambda: skill_long.skill2()):
        return
    if confirm_action('skill4', skill4_detect(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left), lambda: skill_long.skill3()):
        return
    if confirm_action('skill5', skill5_detect(palm_left, elbow_left, shoulder_left, foot_right, foot_left), lambda: skill_long.skill4()):
        return
    if confirm_action('skill6', skill6_detect(palm_right, elbow_right, shoulder_right, foot_left, foot_right), lambda: skill_long.skill5()):
        return
    if confirm_action('skill7', skill7_detect(palm_left, elbow_left, shoulder_left, foot_left, knee_left, palm_right, elbow_right, shoulder_right, foot_right), lambda: skill_long.skill7()):
        return
    if confirm_action('skill8', skill8_detect(palm_right, elbow_right, shoulder_right, foot_right, knee_right, palm_left, elbow_left, shoulder_left, foot_left), lambda: skill_long.skill8()):
        return

    # 4. 基础技能
    if confirm_action('attack', attack_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right), lambda: skill_long.attack()):
        return
    if confirm_action('jump', jump_detect(foot_left, foot_right, knee_left, knee_right), lambda: skill_long.jump()):
        return
    if confirm_action('jump_down', jump_down_detect(hip_left, hip_right, knee_left, knee_right, foot_left, foot_right), lambda: skill_long.jump_down()):
        return
    if confirm_action('defend', defend_detect(palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right), lambda: skill_long.defend()):
        return
    if confirm_action('dash', dash_detect(palm_left, palm_right, knee_left, knee_right, hip_left, hip_right), lambda: skill_long.dash()):
        return
    if confirm_action('skill1', skill1_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right), lambda: skill_long.skill1()):
        return
    if confirm_action('sp_skill1', skill2_detect(nose, palm_left, palm_right, elbow_left, elbow_right, shoulder_left, shoulder_right), lambda: skill_long.sp_skill1()):
        return
    if confirm_action('stance', stance_detect(nose, palm_left, palm_right, shoulder_left, shoulder_right), lambda: skill_long.stance()):
        return

    # 5. 移动（最低优先级）
    if confirm_action('move_left', move_left_detect(palm_left, elbow_left, shoulder_left, palm_right, elbow_right, shoulder_right), lambda: skill_long.left()):
        return
    if confirm_action('move_right', move_right_detect(palm_right, elbow_right, shoulder_right, palm_left, elbow_left, shoulder_left), lambda: skill_long.right()):
        return

    return
import pyautogui
import time


class KeyMappings:
    """
    按键映射类，定义所有游戏技能的按键和组合键
    """
    # 单个按键定义 - 使用小键盘数字键
    KEY_ATTACK = 'num1'         # 攻击
    KEY_JUMP = 'num2'           # 跳跃
    KEY_DEFEND = 'down'         # 防御
    KEY_DASH = 'num3'           # 冲刺
    KEY_SKILL1 = 'num4'         # 技能1
    KEY_ULTIMATE = 'num5'       # 大招
    KEY_STANCE = 'num6'         # 姿态切换
    KEY_MOVE_LEFT = 'left'      # 左移
    KEY_MOVE_RIGHT = 'right'    # 右移
    KEY_MOVE_UP = 'up'          # 上移
    KEY_MOVE_DOWN = 'down'      # 下移
    
    # 组合按键定义 - 使用小键盘数字键
    COMBO_W_J = ('up', 'num1')  # ↑+1 (技能2)
    COMBO_S_J = ('down', 'num1')  # ↓+1 (技能3)
    COMBO_W_U = ('up', 'num4')  # ↑+4 (技能4)
    COMBO_S_U = ('down', 'num4')  # ↓+4 (技能5)
    COMBO_W_I = ('up', 'num5')  # ↑+5 (大招2)
    COMBO_S_I = ('down', 'num5')  # ↓+5 (大招3)
    COMBO_S_K = ('down', 'num2')  # 下+2 (往下跳)
    COMBO_A_J = ('left', 'num1')  # 左+1 (左侧冲击波)
    COMBO_D_J = ('right', 'num1')  # 右+1 (右侧冲击波)
    COMBO_A_K = ('left', 'num2')  # 左+2 (向左跳跃)
    COMBO_D_K = ('right', 'num2')  # 右+2 (向右跳跃)
    

class SkillController:
    """
    技能控制器类，管理技能的冷却时间和触发逻辑
    """
    # 核心配置
    FAILSAFE = True          # 故障安全机制
    CD_DURATION = 0.5        # 技能冷却时间（秒）
    
    def __init__(self):
        """初始化技能控制器"""
        pyautogui.FAILSAFE = self.FAILSAFE
        # 记录每个技能最后一次触发时间（冷却字典）
        self.skill_cd = {
            # 基础攻击/移动/翻滚
            "attack": 0,          # J（攻击）
            "jump": 0,            # K（跳跃）
            "jump_down": 0,       # S+K（往下跳）
            "left": 0,            # A（左移）
            "right": 0,           # D（右移）
            
            # 出招表技能（SKILL系列）
            "skill1": 0,          # U（技能1）
            "skill2": 0,          # ↑+J（W+J）
            "skill3": 0,          # ↓+J（S+J）
            "skill4": 0,          # ↑+U（W+U）
            "skill5": 0,          # ↓+U（S+U）
            "skill7": 0,          # ←+K（A+K）
            "skill8": 0,          # →+K（D+K）
            # 出招表技能（SP大招系列）
            "sp_skill1": 0,       # I（大招1）
            "sp_skill2": 0,       # ↑+I（W+I）
            "sp_skill3": 0,       # ↓+I（S+I）
            # 原有冲击波技能（保留）
            "shock_wave_left": 0,
            "shock_wave_right": 0,
            # 姿态/姿势切换（O键）
            "stance": 0,
            # 冲刺（L键）
            "dash": 0,
            # 防御（S键，独立防御按键）
            "defend": 0,
        }
    
    def move_mouse_to_center(self):
        """将鼠标移到屏幕中央，避免触发PyAutoGUI故障安全"""
        screen_width, screen_height = pyautogui.size()
        center_x = screen_width // 2
        center_y = screen_height // 2
        pyautogui.moveTo(center_x, center_y, duration=0.05)
    
    def check_cd(self, skill_name):
        """检查技能是否冷却完成，返回True=可触发"""
        current_time = time.time()
        if current_time - self.skill_cd[skill_name] > self.CD_DURATION:
            self.skill_cd[skill_name] = current_time  # 更新最后触发时间
            return True
        return False
    
    def press_single_key(self, key, duration=0.1):
        """按下单个按键"""
        pyautogui.keyDown(key)
        time.sleep(duration)
        pyautogui.keyUp(key)
        time.sleep(0.05)  # 额外延迟确保按键事件被检测到
    
    def press_combo_keys(self, combo_keys, duration=0.05):
        """按下组合按键（先按第一个键不放，再按第二个键，然后释放所有键）"""
        if len(combo_keys) != 2:
            return
        
        try:
            pyautogui.keyDown(combo_keys[0])
            time.sleep(0.02)
            pyautogui.keyDown(combo_keys[1])
            time.sleep(duration)
            pyautogui.keyUp(combo_keys[1])
        finally:
            pyautogui.keyUp(combo_keys[0])
    
    # ========== 基础移动/翻滚技能 ==========
    def left(self):
        """左移（A键）"""
        if self.check_cd("left"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_MOVE_LEFT)
            print("左移")
    
    def right(self):
        """右移（D键）"""
        if self.check_cd("right"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_MOVE_RIGHT)
            print("右移")
    
    # ========== 基础攻击/跳跃技能 ==========
    def attack(self):
        """攻击（J键）"""
        if self.check_cd("attack"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_ATTACK)
            print("使用攻击（J）")
    
    def jump(self):
        """跳跃（K键）"""
        if self.check_cd("jump"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_JUMP)
            print("使用跳跃（K）")
    
    def jump_down(self):
        """往下跳（S+K）"""
        if self.check_cd("jump_down"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_S_K)
            print("使用往下跳（S+K）")
    
    # ========== 出招表-SKILL系列技能 ==========
    def skill1(self):
        """技能1（U键）"""
        if self.check_cd("skill1"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_SKILL1)
            print("使用技能1（U）")
    
    def skill2(self):
        """技能2（W+J，对应↑+J）"""
        if self.check_cd("skill2"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_W_J)
            print("使用技能2（W+J）")
    
    def skill3(self):
        """技能3（S+J，对应↓+J）"""
        if self.check_cd("skill3"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_S_J)
            print("使用技能3（S+J）")
    
    def skill4(self):
        """技能4（W+U，对应↑+U）"""
        if self.check_cd("skill4"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_W_U)
            print("使用技能4（W+U）")
    
    def skill5(self):
        """技能5（S+U，对应↓+U）"""
        if self.check_cd("skill5"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_S_U)
            print("使用技能5（S+U）")
    
    def skill7(self):
        """技能7（A+K，对应←+K）"""
        if self.check_cd("skill7"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_A_K)
            print("使用技能7（A+K）")
    
    def skill8(self):
        """技能8（D+K，对应→+K）"""
        if self.check_cd("skill8"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_D_K)
            print("使用技能8（D+K）")
    
    # ========== 出招表-SP大招系列技能 ==========
    def sp_skill1(self):
        """大招1（I键，原曝气/必杀技）"""
        if self.check_cd("sp_skill1"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_ULTIMATE)
            print("使用大招1（I）")
    
    def sp_skill2(self):
        """大招2（W+I，对应↑+I）"""
        if self.check_cd("sp_skill2"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_W_I)
            print("使用大招2（W+I）")
    
    def sp_skill3(self):
        """大招3（S+I，对应↓+I）"""
        if self.check_cd("sp_skill3"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_S_I)
            print("使用大招3（S+I）")
    
    # ========== 原有冲击波技能 ==========
    def shock_wave_left(self):
        """左侧冲击波（A+J）"""
        if self.check_cd("shock_wave_left"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_A_J)
            print("使用左侧冲击波（A+J）")
    
    def shock_wave_right(self):
        """右侧冲击波（D+J）"""
        if self.check_cd("shock_wave_right"):
            self.move_mouse_to_center()
            self.press_combo_keys(KeyMappings.COMBO_D_J)
            print("使用右侧冲击波（D+J）")
    
    def stance(self):
        """姿态切换/姿势（O键）: 双手叉腰/扶胯触发"""
        if self.check_cd("stance"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_STANCE)
            print("切换姿态（O）")
    
    def dash(self):
        """冲刺（L键）"""
        if self.check_cd("dash"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_DASH)
            print("冲刺（L）")
    
    def defend(self):
        """防御（S键）: 单独按下 S 表示防御/格挡"""
        if self.check_cd("defend"):
            self.move_mouse_to_center()
            self.press_single_key(KeyMappings.KEY_DEFEND)
            print("防御（S）")


# 创建全局技能控制器实例，方便其他模块调用
skill_controller = SkillController()

# 暴露模块级函数，方便action_long.py直接调用
def attack(): return skill_controller.attack()
def jump(): return skill_controller.jump()
def jump_down(): return skill_controller.jump_down()
def left(): return skill_controller.left()
def right(): return skill_controller.right()
def skill1(): return skill_controller.skill1()
def skill2(): return skill_controller.skill2()
def skill3(): return skill_controller.skill3()
def skill4(): return skill_controller.skill4()
def skill5(): return skill_controller.skill5()
def skill7(): return skill_controller.skill7()
def skill8(): return skill_controller.skill8()
def sp_skill1(): return skill_controller.sp_skill1()
def sp_skill2(): return skill_controller.sp_skill2()
def sp_skill3(): return skill_controller.sp_skill3()
def shock_wave_left(): return skill_controller.shock_wave_left()
def shock_wave_right(): return skill_controller.shock_wave_right()
def stance(): return skill_controller.stance()
def dash(): return skill_controller.dash()
def defend(): return skill_controller.defend()
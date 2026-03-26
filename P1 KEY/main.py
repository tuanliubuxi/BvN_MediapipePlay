# 导入所需库（替换OpenPose为mediapipe）
import cv2
import mediapipe as mp
import action_long  # 保留原有动作识别逻辑

# 1. 初始化MediaPipe Pose
mp_pose = mp.solutions.pose
# 创建Pose识别对象（设置静态图像检测/置信度阈值）
pose = mp_pose.Pose(
    static_image_mode=False,  # 视频流模式（非静态图像）
    model_complexity=0,       # 模型复杂度（0=轻量，1=平衡，2=高精度）
    min_detection_confidence=0.5,  # 最小检测置信度
    min_tracking_confidence=0.5    # 最小跟踪置信度
)
# 用于绘制姿态关键点和骨架（可选，保留视觉反馈）
mp_drawing = mp.solutions.drawing_utils

# 2. 保留原有摄像头初始化逻辑
cap = cv2.VideoCapture(0)  # 0=默认摄像头

# 3. 替换OpenPose的帧处理逻辑为MediaPipe
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("无法获取摄像头画面，退出程序")
        break

    # 关键：MediaPipe需要RGB格式图像（OpenCV捕获的是BGR，需转换）
    image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    # 禁用图像写入（提升处理速度）
    image_rgb.flags.writeable = False
    # 执行姿态识别，获取结果
    results = pose.process(image_rgb)

    # 4. 提取关节点数据（适配action_long.py的输入格式）
    pose_keypoints = None
    if results.pose_landmarks:
        # 获取图像宽高，用于将归一化坐标转为像素坐标
        h, w, _ = frame.shape
        # 构造关节点数组（格式尽量贴近原有OpenPose，方便action_long.py适配）
        pose_keypoints = []
        for landmark in results.pose_landmarks.landmark:
            # MediaPipe关键点格式：x(归一化)、y(归一化)、z(深度)、visibility(可见度)
            # 使用归一化坐标：MediaPipe返回的x,y本身就是归一化值(0~1)
            # 保留归一化坐标(x,y)和可见度作为置信度，便于action_long使用原有阈值
            x_norm = landmark.x
            y_norm = landmark.y
            confidence = landmark.visibility  # 对应OpenPose的置信度
            pose_keypoints.append([x_norm, y_norm, confidence])
        # 转换为二维数组（与原有OpenPose的datum.poseKeypoints格式对齐）
        pose_keypoints = [pose_keypoints]  # 外层包裹列表，对应单个人体

    # 5. 保留原有动作识别调用逻辑
    if pose_keypoints is not None:
        action_long.operation(pose_keypoints)  # 传入MediaPipe提取的关节点

    # 6. 绘制姿态关键点和骨架（保留视觉反馈，与原有OpenPose标注功能一致）
    image_rgb.flags.writeable = True
    image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            image_bgr,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,  # 绘制骨架连接
            # 关键点样式
            mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
            # 骨架样式
            mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2, circle_radius=1)
        )

    # 7. 保留原有图像显示和退出逻辑
    # 水平翻转画面，使左右方向与用户一致
    flipped_image = cv2.flip(image_bgr, 1)
    cv2.imshow("MediaPipe Pose Game Control", flipped_image)
    # 按q退出（与原有逻辑一致）
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 8. 释放资源（MediaPipe + 摄像头）
cap.release()
cv2.destroyAllWindows()
pose.close()  # 释放MediaPipe Pose资源

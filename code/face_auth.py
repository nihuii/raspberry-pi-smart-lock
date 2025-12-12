# face_auth.py
# -*- coding: utf-8 -*-
import face_recognition
import cv2
import os
import numpy as np
import config
import time


class FaceRecognizer:
    def __init__(self):
        self.known_encodings = []
        self.known_names = []
        # 初始化时自动加载人脸库
        self.load_known_faces()

    def load_known_faces(self):
        """从 known_faces 文件夹加载人脸数据"""
        folder = config.KNOWN_FACES_DIR
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"[警告] 目录 {folder} 不存在，已自动创建。请放入照片。")
            return

        print("[Face] 正在初始化人脸库...")
        count = 0
        for filename in os.listdir(folder):
            if filename.endswith((".jpg", ".png", ".jpeg")):
                path = os.path.join(folder, filename)
                try:
                    # 加载图片并编码
                    image = face_recognition.load_image_file(path)
                    encodings = face_recognition.face_encodings(image)

                    if len(encodings) > 0:
                        self.known_encodings.append(encodings[0])
                        # 使用文件名作为名字 (去除后缀)
                        name = os.path.splitext(filename)[0]
                        self.known_names.append(name)
                        count += 1
                        print(f"  - 已加载: {name}")
                except Exception as e:
                    print(f"  - 加载失败 {filename}: {e}")
        print(f"[Face] 初始化完成，共加载 {count} 张人脸。")

    def recognize_once(self):
        """
        启动摄像头进行一次识别
        返回: 识别到的姓名(str) 或 None
        """
        print("[Face] 正在启动摄像头...")
        # 尝试优先使用 V4L2 驱动以提高兼容性
        cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)

        # --- 修改点 1: 提高采集分辨率以获取广角视野 ---
        # 设置为 640x480，通常这会使用摄像头的全幅画面，而不是中心裁剪
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        found_name = None
        start_time = time.time()
        timeout = 30  # 30秒超时自动退出

        print("[Face] 请注视摄像头 (按 'q' 退出)")

        while (time.time() - start_time) < timeout:
            ret, frame = cap.read()
            if not ret:
                print("[Face] 摄像头读取失败")
                break

            # --- 修改点 2: 软件缩小图像 ---
            # 为了保证树莓派处理速度，将读取到的640x480图像缩小回320x240进行处理
            # 这样既保留了广角视野，又不会增加识别负担
            frame_small = cv2.resize(frame, (320, 240))

            # 显示实时画面 (使用缩小后的画面，或者原画面都可以，这里用缩小后的)
            cv2.imshow('Smart Lock - Face Scan', frame_small)

            # 转换颜色空间 BGR -> RGB (使用缩小后的图)
            rgb_frame = cv2.cvtColor(frame_small, cv2.COLOR_BGR2RGB)

            # 检测人脸位置
            face_locations = face_recognition.face_locations(rgb_frame)

            if face_locations:
                # 编码当前帧的人脸
                face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

                for face_encoding in face_encodings:
                    # 比对人脸 (tolerance越低越严格，建议0.45-0.5)
                    matches = face_recognition.compare_faces(self.known_encodings, face_encoding, tolerance=0.45)

                    if True in matches:
                        # 找到匹配最接近的索引
                        face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                        best_match_index = np.argmin(face_distances)

                        if matches[best_match_index]:
                            found_name = self.known_names[best_match_index]
                            print(f"[Face] 识别成功: {found_name}")
                            break

            if found_name:
                break

            # 按 'q' 键手动退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        # 释放资源
        cap.release()
        cv2.destroyAllWindows()
        return found_name
import os
import shutil
import json
from pathlib import Path
import cv2


def get_video_duration(video_path):
    """获取视频时长（秒）"""
    try:
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        cap.release()

        if fps > 0:
            duration = frame_count / fps
            return duration
        return 0
    except:
        return 0

def get_all_files_recursive(folder):
    files = []
    for item in folder.iterdir():
        if item.is_file():
            files.append(item)
        elif item.is_dir():
            files.extend(get_all_files_recursive(item))
    return files


class Packer:
    TARGET_DURA = 180  # 默认180秒
    EFFECT_DURA = 10  # 默认10秒
    CLASSES = ["meme", "normal", "cute", "badendings", "video_funny", "video_cute", "video_cool"]
    ROOT_PATH = Path(os.getcwd())

    """资源打包器"""
    def __init__(self):
        self.target_dura = Packer.TARGET_DURA
        self.effect_dura = Packer.EFFECT_DURA
        self.classes = Packer.CLASSES
        self.root_path = Packer.ROOT_PATH
        self.load_config()
        self.save_config()
        self.counters = {}
        self.load_counter()
        for class_name in self.classes:
            if class_name not in self.counters:
                self.counters[class_name] = 1
        self.save_counter()


    def load_config(self):
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
                self.target_dura = config.get("target_dura", Packer.TARGET_DURA)
                self.effect_dura = config.get("effect_dura", Packer.EFFECT_DURA)
                self.classes = config.get("classes", Packer.CLASSES)
                self.root_path = Path(config.get("root_path", Packer.ROOT_PATH))
        except Exception as e:
            with open("config.json", "w") as f:
                json.dump({
                    "target_dura": Packer.TARGET_DURA,
                    "effect_dura": Packer.EFFECT_DURA,
                    "classes": Packer.CLASSES,
                    "basic_path": os.getcwd(),
                }, f, indent=4)


    def save_config(self):
        """将当前配置写入config.json"""
        config = {
            "target_dura": self.target_dura,
            "effect_dura": self.effect_dura,
            "classes": self.classes,
            "root_path": str(self.root_path)
        }
        with open("config.json", "w") as f:
            json.dump(config, f, indent=4)


    def load_counter(self):
        """从JSON文件加载计数器"""
        counter_file = Path("counter.json")

        # 如果文件不存在，返回0
        if not counter_file.exists():
            return

        # 读取现有的计数器
        try:
            with open(counter_file, "r") as f:
                self.counters = json.load(f)
        except (json.JSONDecodeError, ValueError):
            return



    def save_counter(self):
        """保存计数器到JSON文件"""
        with open(Path("counter.json"), "w") as f:
            json.dump(self.counters, f, indent=4)


    def process_video_folder(self, src_folder):
        if not src_folder.exists():
            return []

        all_files = get_all_files_recursive(src_folder)

        sum_duration = 0
        selected_files = []
        for file in all_files:
            if file.suffix.lower() not in ['.mp4', '.avi', '.mov', '.mkv', '.flv']:
                all_files.remove(file)
            duration = get_video_duration(file)
            if duration < 3.0:
                continue
            sum_duration += min(duration, self.effect_dura)
            if sum_duration > self.target_dura:
                break
            selected_files.append(file)
        else:
            return []

        return selected_files

    def process_image_folder(self, src_folder):
        if not src_folder.exists():
            return []

        all_files = get_all_files_recursive(src_folder)
        # 过滤掉子目录，只保留文件
        all_files = [f for f in all_files if f.is_file()]
        if len(all_files) < 40:
            return []

        return all_files[:40]


    def process_folder(self, class_name):
        src_folder = self.root_path/ "profiles" / class_name
        while True:
            target_folder = self.root_path / "profiles" / "packs" / f"{class_name}-{self.counters[class_name]}"

            if class_name.startswith("video"):
                files_to_move = self.process_video_folder(src_folder)
            else:
                files_to_move = self.process_image_folder(src_folder)
            if not files_to_move:
                return

            # 创建目标文件夹
            target_folder.mkdir(exist_ok=True)
            for file in files_to_move:
                shutil.move(str(file), str(target_folder / file.name))
            print(f"已移动 {len(files_to_move)} 个文件到 {target_folder}")
            self.counters[class_name] += 1

    def pack(self):
        print("开始处理资源打包...")
        for class_name in self.classes:
            self.process_folder(class_name)
        self.save_counter()
        print("处理完成！")

if __name__ == "__main__":
    packer = Packer()
    packer.pack()
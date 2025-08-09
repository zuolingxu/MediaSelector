import os
import shutil
import json
from pathlib import Path
import cv2


def get_all_files_recursive(folder):
    files = []
    for item in folder.iterdir():
        if item.is_file():
            files.append(item)
        elif item.is_dir():
            files.extend(get_all_files_recursive(item))
    return files


def is_video_file(file_path):
    """检查文件是否为视频文件"""
    video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.3gp', '.webm'}
    return Path(file_path).suffix.lower() in video_extensions


def is_image_file(file_path):
    """检查文件是否为图片文件"""
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg'}
    return Path(file_path).suffix.lower() in image_extensions


def get_video_duration(file_path):
    """获取视频时长（秒）"""
    try:
        cap = cv2.VideoCapture(file_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        cap.release()

        if fps > 0:
            duration = frame_count / fps
            return duration
        return 0
    except Exception as e:
        print(f"无法获取视频时长: {file_path}, 错误: {e}")
        return 0


def should_exclude_file(filename):
    """检查文件名是否包含需要排除的关键词"""
    exclude_keywords = ['sticker', '表情', 'emoji', 'emoticon']
    filename_lower = filename.lower()
    return any(keyword in filename_lower for keyword in exclude_keywords)


def ensure_dir_exists(dir_path):
    """确保目录存在，不存在则创建"""
    Path(dir_path).mkdir(parents=True, exist_ok=True)


class Packer:
    TARGET_DURA = 180  # 默认180秒
    EFFECT_DURA = 10  # 默认10秒
    CLASSES = ["meme", "normal", "cute", "badendings", "video_funny", "video_cute", "video_cool", "video_AI"]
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
            print(f"配置文件加载失败，已创建默认配置: {e}")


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
            print("计数器文件格式错误，重置计数器")
            return



    def save_counter(self):
        """保存计数器到JSON文件"""
        with open(Path("counter.json"), "w") as f:
            json.dump(self.counters, f, indent=4)


    def process_video_folder(self, src_folder):
        if not src_folder.exists():
            print(f"源文件夹不存在: {src_folder}")
            return []

        all_files = get_all_files_recursive(src_folder)

        sum_duration = 0
        selected_files = []
        for file in all_files:
            if not is_video_file(file):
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
            print(f"源文件夹不存在: {src_folder}")
            return []

        all_files = get_all_files_recursive(src_folder)
        # 过滤掉子目录，只保留文件
        all_files = [f for f in all_files if f.is_file()]
        if len(all_files) < 40:
            return []

        return all_files[:40]


    def process_folder(self, class_name):
        src_folder = self.root_path/ "profiles"/ "classes" / class_name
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
        print("处理完成！\n\n")

    def initialize(self):
        """整理文件的主函数"""
        base_dir = self.root_path / 'profiles'
        raw_dir = base_dir / 'raw'
        video_dir = base_dir / 'rawVideo'
        picture_dir = base_dir / 'rawPicture'

        # 检查raw文件夹是否存在
        if not raw_dir.exists():
            print(f"raw文件夹不存在: {raw_dir}")
            return

        # 创建目标文件夹
        ensure_dir_exists(video_dir)
        ensure_dir_exists(picture_dir)

        processed_count = {'videos': 0, 'images': 0, 'excluded': 0, 'errors': 0}

        # 遍历raw文件夹及其子文件夹
        for root, dirs, files in os.walk(raw_dir):
            for file in files:
                file_path = Path(root) / file
                filename = file_path.name

                try:
                    # 检查是否应该排除此文件
                    if should_exclude_file(filename):
                        print(f"排除文件: {filename}")
                        processed_count['excluded'] += 1
                        continue

                    # 处理视频文件
                    if is_video_file(file_path):
                        duration = get_video_duration(str(file_path))
                        if duration < 3.0:  # 时长不足3秒
                            print(f"排除短视频 ({duration:.2f}s): {filename}")
                            processed_count['excluded'] += 1
                            continue

                        # 移动视频文件
                        dest_path = video_dir / filename
                        # 处理重名文件
                        counter = 1
                        while dest_path.exists():
                            name_stem = file_path.stem
                            extension = file_path.suffix
                            dest_path = video_dir / f"{name_stem}_{counter}{extension}"
                            counter += 1

                        shutil.move(str(file_path), str(dest_path))
                        # print(f"移动视频: {filename} -> {dest_path}")
                        processed_count['videos'] += 1

                    # 处理图片文件
                    elif is_image_file(file_path):
                        dest_path = picture_dir / filename
                        # 处理重名文件
                        counter = 1
                        while dest_path.exists():
                            name_stem = file_path.stem
                            extension = file_path.suffix
                            dest_path = picture_dir / f"{name_stem}_{counter}{extension}"
                            counter += 1

                        shutil.move(str(file_path), str(dest_path))
                        # print(f"移动图片: {filename} -> {dest_path}")
                        processed_count['images'] += 1

                    else:
                        print(f"未知文件类型: {filename}")

                except Exception as e:
                    print(f"处理文件出错 {filename}: {e}")
                    processed_count['errors'] += 1

        # 清空raw文件夹
        try:
            shutil.rmtree(raw_dir)
            raw_dir.mkdir()
            print(f"已清空raw文件夹")
        except Exception as e:
            print(f"清空raw文件夹失败: {e}")

        # 输出统计信息
        print("\n=== 整理完成 ===")
        print(f"处理视频: {processed_count['videos']} 个")
        print(f"处理图片: {processed_count['images']} 个")
        print(f"排除文件: {processed_count['excluded']} 个")
        print(f"错误文件: {processed_count['errors']} 个")
        print("\n\n")



if __name__ == "__main__":
    packer = Packer()
    packer.initialize()
    packer.pack()
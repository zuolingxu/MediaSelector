import os
import shutil
import json
from pathlib import Path
import cv2

BASIC_PATH =  os.path.join(os.getcwd(), 'profiles')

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

def calculate_effective_duration(actual_duration):
    """计算有效时长：长于10s的按10s计算，否则按实际时长"""
    return min(actual_duration, 10.0)

def load_video_counter():
    """从JSON文件加载视频计数器"""
    counter_file = Path("counter.json")
    if counter_file.exists():
        try:
            with open(counter_file, "r") as f:
                counters = json.load(f)
                return counters.get("video", 1)
        except (json.JSONDecodeError, ValueError):
            return 1
    return 1

def save_video_counter(counter):
    """保存视频计数器到JSON文件"""
    counter_file = Path("counter.json")
    counters = {}
    
    # 先读取现有的计数器
    if counter_file.exists():
        try:
            with open(counter_file, "r") as f:
                counters = json.load(f)
        except (json.JSONDecodeError, ValueError):
            counters = {}
    
    # 更新视频计数器
    counters["video"] = counter
    
    # 保存回文件
    with open(counter_file, "w") as f:
        json.dump(counters, f, indent=4)

def pack_videos():
    """打包视频文件"""
    video_folder = BASIC_PATH / "video"
    packs_folder = BASIC_PATH / "packs"
    
    # 检查视频文件夹是否存在
    if not video_folder.exists():
        print("警告: video 文件夹不存在")
        return
    
    # 创建packs文件夹
    packs_folder.mkdir(exist_ok=True)
    
    # 读取计数器
    counter = load_video_counter()
    
    # 获取所有视频文件
    video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'}
    all_videos = []
    
    for file in video_folder.glob("*"):
        if file.is_file() and file.suffix.lower() in video_extensions:
            duration = get_video_duration(file)
            if duration > 0:
                effective_duration = calculate_effective_duration(duration)
                all_videos.append((file, effective_duration))
    
    if not all_videos:
        print("video 文件夹中没有有效的视频文件")
        return
    
    print(f"找到 {len(all_videos)} 个视频文件")
    
    # 按照3分钟（180秒）进行打包
    target_duration = 180.0  # 3分钟
    current_batch = []
    current_duration = 0.0
    
    for video_file, effective_duration in all_videos:
        # 如果加入当前视频会超过目标时长，先打包当前批次
        if current_duration > 0 and current_duration + effective_duration > target_duration:
            # 创建目标文件夹并移动文件
            target_folder = packs_folder / f"video-{counter}"
            target_folder.mkdir(exist_ok=True)
            
            for batch_file, _ in current_batch:
                shutil.move(str(batch_file), str(target_folder / batch_file.name))
            
            print(f"已打包 {len(current_batch)} 个视频到 {target_folder}，总时长: {current_duration:.1f}秒")
            
            # 更新计数器
            counter += 1
            save_video_counter(counter)
            
            # 重置当前批次
            current_batch = []
            current_duration = 0.0
        
        # 添加到当前批次
        current_batch.append((video_file, effective_duration))
        current_duration += effective_duration
    
    # 处理最后一批（如果有剩余视频）
    if current_batch:
        # 检查最后一批是否达到3分钟
        if current_duration >= target_duration:
            target_folder = packs_folder / f"video-{counter}"
            target_folder.mkdir(exist_ok=True)
            
            for batch_file, _ in current_batch:
                shutil.move(str(batch_file), str(target_folder / batch_file.name))
            
            print(f"已打包 {len(current_batch)} 个视频到 {target_folder}，总时长: {current_duration:.1f}秒")
            
            # 更新计数器
            save_video_counter(counter + 1)
        else:
            print(f"剩余 {len(current_batch)} 个视频时长不足3分钟({current_duration:.1f}秒)，不打包")

if __name__ == "__main__":
    print("开始处理视频打包...")
    pack_videos()
    print("视频打包完成！")

import os
import shutil
import json
from pathlib import Path

# 定义要处理的文件夹列表
folders = ["meme", "normal", "cute", "badendings"]

BASIC_PATH =  os.path.join(os.getcwd(), 'profiles')

def load_counter(folder_name):
    """从JSON文件加载计数器"""
    counter_file = Path("counter.json")
    if counter_file.exists():
        try:
            with open(counter_file, "r") as f:
                counters = json.load(f)
                return counters.get(folder_name, 1)
        except (json.JSONDecodeError, ValueError):
            return 1
    return 1

def save_counter(folder_name, counter):
    """保存计数器到JSON文件"""
    counter_file = Path("counter.json")
    counters = {}
    
    # 先读取现有的计数器
    if counter_file.exists():
        try:
            with open(counter_file, "r") as f:
                counters = json.load(f)
        except (json.JSONDecodeError, ValueError):
            counters = {}
    
    # 更新指定文件夹的计数器
    counters[folder_name] = counter
    
    # 保存回文件
    with open(counter_file, "w") as f:
        json.dump(counters, f, indent=4)

def process_folder(folder_name):
    while True:
        # 初始化计数器
        counter = load_counter(folder_name)
        
        # 目标文件夹路径
        target_folder = BASIC_PATH / "packs" / f"{folder_name}-{counter}"
        
        # 获取源文件夹中的所有文件
        src_folder = BASIC_PATH / folder_name
        if not src_folder.exists():
            print(f"警告: 文件夹 {folder_name} 不存在，跳过")
            return
        
        all_files = list(src_folder.glob("*"))
        # 过滤掉子目录，只保留文件
        all_files = [f for f in all_files if f.is_file()]
        
        # 如果文件不足40个，跳过
        if len(all_files) < 40:
            print(f"{folder_name} 文件夹中只有 {len(all_files)} 个文件，不足40个，跳过...")
            return
        
        # 创建目标文件夹
        target_folder.mkdir(exist_ok=True)
        
        # 移动前40个文件
        files_to_move = all_files[:40]
        for file in files_to_move:
            shutil.move(str(file), str(target_folder / file.name))
        
        print(f"已移动 {len(files_to_move)} 个文件到 {target_folder}")
        
        # 更新计数器
        save_counter(folder_name, counter + 1)

def pack():
    print("开始处理图片打包...")
    for folder in folders:
        process_folder(folder)
    print("处理完成！")

if __name__ == "__main__":
    pack()
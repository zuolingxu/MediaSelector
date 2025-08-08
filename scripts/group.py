import os
import shutil
import cv2
from pathlib import Path

BASIC_PATH =  os.path.join(os.getcwd(), 'profiles')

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

def organize_files():
    """整理文件的主函数"""
    # 获取脚本所在目录的父目录作为base_dir
    base_dir = BASIC_PATH
    raw_dir = base_dir / 'raw'
    video_dir = base_dir / 'video'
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
                    print(f"移动视频: {filename} -> {dest_path}")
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
                    print(f"移动图片: {filename} -> {dest_path}")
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

if __name__ == "__main__":
    organize_files()


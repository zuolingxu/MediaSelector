# Selector
基于PyQT的一个分类界面，主要功能是方便人工筛选图片和视频数据（类似于AI的标注数据集）
## Packer
Packer读取config.json作为配置文件，并储存在对应的类变量中。
  - classes: 媒体的分类
  - root_path: 媒体的根目录，媒体储存在root_path/profiles下。
  - pack: 打包，也就是最后一步
  - initialize方法： 初始化，是第一步

媒体文件在profile中沿以下路径移动： raw --> rawPicture or rawVideo --> classses/对应的分类 --> pack/对应的文件。
其中第一个箭头和第三个箭头是initialize和pack，图形化界面要实现的就是第二个箭头以及对Pack中变量的调控。

## Qt界面的设计功能：
1. 主界面分为三个部分，菜单栏、媒体展示区、分类按钮，菜单栏使用QT默认的菜单栏即可，媒体展示区在左侧，分类按钮在右侧。
2. 媒体展示区要能够流畅播放图片、视频这两种媒体。媒体展示区无交互需求。媒体展示区的媒体来自于rawPicture/rawVideo，展示不分先后，只要这两个文件夹中还有媒体文件，就进行展示，没有就展示文字“no more files”.
3. 按钮区在串口最右侧，以一竖列的形式排布，按钮是七个，不要求扩展，按钮对应的分类是Packer.classes这一数组中的内容。点击对应按钮，就可以将媒体展示区展示的媒体从其文件夹移动至classes/对应按钮的文件夹下。同时也允许使用数字键进行分类。对应的按钮上应显示“编号（从1开始）：分类”
4. 菜单栏包含五个按钮：初始化（对应Packer.initialize）、打包（对应Packer.pack）、撤销、修改配置、退出。
   - 撤销按钮：撤销上一个分类，并恢复媒体展示区的内容，因而你需要储存二十条分类的操作记录。快捷键为Ctrl+Z
   - 修改配置按钮：弹出一个弹窗，包含以下三个调整内容
     - 视频总时长：对应Packer.target_dura
     - 视频的有效时长：对应Packer.effect_dura
     - 媒体根目录：对应Packer.root_path
   - 退出按钮：关闭应用程序
5. 在APP开启时应自动运行Packer.initialize()，结束时自动运行Packer.pack()。

使用`pyinstaller main.spec`打包应用程序。
"""生成应用图标"""
from PIL import Image, ImageDraw, ImageFont

def create_icon():
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 蓝色圆角背景
    bg_color = (74, 144, 226)  # #4a90e2
    margin = 12
    radius = 48
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=radius,
        fill=bg_color
    )

    # 画一个文件夹图标（白色）
    folder_color = (255, 255, 255, 240)

    # 文件夹主体
    fx, fy = 52, 90
    fw, fh = 152, 110
    draw.rounded_rectangle(
        [fx, fy, fx + fw, fy + fh],
        radius=12,
        fill=folder_color
    )

    # 文件夹标签页
    draw.rounded_rectangle(
        [fx, fy - 22, fx + 65, fy + 10],
        radius=8,
        fill=folder_color
    )

    # 文件夹中间的对勾（表示整理完成）
    check_color = bg_color  # 用背景色在对勾位置"挖"出形状
    # 对勾三个点
    cx, cy = 128, 150  # 中心点
    # 用粗线条画对勾
    draw.line(
        [(cx - 28, cy), (cx - 8, cy + 22), (cx + 32, cy - 18)],
        fill=check_color,
        width=12,
        joint="curve"
    )

    # 画几个小星星/闪光装饰（右上角）
    sparkle_color = (255, 220, 100)  # 金黄色小星星
    def draw_sparkle(cx, cy, r):
        """画一个四角星"""
        points = []
        import math
        for i in range(8):
            angle = i * math.pi / 4 - math.pi / 2
            if i % 2 == 0:
                px = cx + r * math.cos(angle)
                py = cy + r * math.sin(angle)
            else:
                px = cx + r * 0.38 * math.cos(angle)
                py = cy + r * 0.38 * math.sin(angle)
            points.append((px, py))
        draw.polygon(points, fill=sparkle_color)

    draw_sparkle(198, 58, 18)
    draw_sparkle(216, 82, 10)

    # 保存为ico（包含多个尺寸）
    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    images = []
    for s in ico_sizes[:-1]:
        resized = img.resize(s, Image.Resampling.LANCZOS)
        images.append(resized)

    img.save(
        "icon.ico",
        format="ICO",
        sizes=ico_sizes,
        append_images=images
    )
    print(f"图标已生成: icon.ico")

    # 同时保存一份 png 预览
    img.save("icon_preview.png")
    print("预览图已生成: icon_preview.png")


if __name__ == "__main__":
    create_icon()

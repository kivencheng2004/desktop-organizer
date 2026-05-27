import sys
import os
import shutil
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QListWidget, QListWidgetItem, QPushButton,
                             QLabel, QMessageBox, QMenu, QCheckBox)
from PyQt6.QtCore import Qt, QUrl, QMimeData, QSize, QRect, QPoint, QEvent
from PyQt6.QtGui import QIcon, QDragEnterEvent, QDropEvent, QAction, QScreen, QPainter, QColor
from PyQt6.QtWidgets import QSystemTrayIcon
import autostart

# 主题色
PRIMARY = "#4a90e2"
PRIMARY_DARK = "#357abd"
PRIMARY_LIGHT = "#e8f2fc"
SURFACE = "#ffffff"
BACKGROUND = "#f5f7fa"
TEXT = "#2c3e50"
TEXT_MUTED = "#7f8c8d"
BORDER = "#e1e8ef"
DANGER = "#e74c3c"
DANGER_HOVER = "#c0392b"


def btn_style(bg=PRIMARY, hover=PRIMARY_DARK, color="white", border="none"):
    return f"""
        QPushButton {{
            background-color: {bg};
            color: {color};
            border: {border};
            border-radius: 6px;
            padding: 6px 14px;
            font-size: 12px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            background-color: {hover};
        }}
        QPushButton:pressed {{
            background-color: {hover};
        }}
        QPushButton:disabled {{
            background-color: #d5dbe0;
            color: #95a5a6;
        }}
    """


class TitleBar(QWidget):
    """自定义标题栏，支持拖动窗口"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.dragging = False
        self.drag_position = QPoint()

    def paintEvent(self, event):
        """绘制背景"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 绘制蓝色背景和圆角
        painter.setBrush(QColor("#4a90e2"))
        painter.setPen(QColor("#4a90e2"))

        # 绘制带圆角的矩形
        rect = self.rect()
        painter.drawRoundedRect(rect, 8, 8)

        # 绘制底部矩形覆盖圆角（因为只要顶部圆角）
        painter.drawRect(0, rect.height() - 8, rect.width(), 8)

    def mousePressEvent(self, event):
        """鼠标按下"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.parent_window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        """鼠标移动"""
        if self.dragging:
            self.parent_window.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        """鼠标释放"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            event.accept()


class DropArea(QLabel):
    """自定义拖拽区域"""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.parent_window = parent
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.normal_style = f"""
            QLabel {{
                background-color: {PRIMARY_LIGHT};
                border: 2px dashed {PRIMARY};
                border-radius: 10px;
                padding: 18px 12px;
                font-size: 13px;
                font-weight: 500;
                color: {PRIMARY};
            }}
        """
        self.hover_style = f"""
            QLabel {{
                background-color: #d6ebff;
                border: 2px solid {PRIMARY};
                border-radius: 10px;
                padding: 18px 12px;
                font-size: 13px;
                font-weight: 600;
                color: {PRIMARY_DARK};
            }}
        """
        self.setStyleSheet(self.normal_style)
        self.setMinimumHeight(72)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(self.hover_style)
            self.setText("📥 松开鼠标完成整理")

    def dragLeaveEvent(self, event):
        """拖拽离开"""
        self.setStyleSheet(self.normal_style)
        self.setText("📦  将文件或文件夹拖拽到这里进行整理")

    def dropEvent(self, event: QDropEvent):
        """文件放下"""
        files = [url.toLocalFile() for url in event.mimeData().urls()]
        self.setStyleSheet(self.normal_style)
        self.setText("📦  将文件或文件夹拖拽到这里进行整理")
        # 通知父窗口处理文件
        if self.parent_window:
            self.parent_window.handle_files(files)


class DeskCleanupApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.storage_path = self.get_storage_path()
        self.dragging = False
        self.drag_position = QPoint()
        self.init_ui()
        self.init_tray()

    def get_storage_path(self):
        """获取文件存储路径"""
        documents = Path.home() / "Documents"
        storage = documents / "桌面整理"
        storage.mkdir(exist_ok=True)
        return storage

    def init_ui(self):
        """初始化主窗口UI"""
        self.setWindowTitle("桌面整理助手")

        # 设置为无边框置顶窗口
        self.setWindowFlags(
            Qt.WindowType.Tool |  # 工具窗口，不会在任务栏显示
            Qt.WindowType.FramelessWindowHint |  # 无边框
            Qt.WindowType.WindowStaysOnTopHint  # 保持在最前
        )

        # 设置窗口背景透明（解决圆角白边问题）
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # 设置固定大小
        self.setFixedSize(380, 520)

        # 设置窗口样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: transparent;
            }
        """)

        # 主widget
        central_widget = QWidget()
        central_widget.setStyleSheet(f"""
            QWidget#centralFrame {{
                background-color: {SURFACE};
                border: 1px solid {BORDER};
                border-radius: 10px;
            }}
        """)
        central_widget.setObjectName("centralFrame")
        self.setCentralWidget(central_widget)

        # 布局
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        central_widget.setLayout(layout)

        # 标题栏（用于拖动窗口和关闭）
        title_bar = TitleBar(self)
        title_bar.setFixedHeight(38)
        title_bar_layout = QHBoxLayout()
        title_bar_layout.setContentsMargins(14, 0, 6, 0)
        title_bar.setLayout(title_bar_layout)

        # 标题
        title_text = QLabel("桌面整理助手")
        title_text.setStyleSheet("""
            color: white;
            font-weight: 600;
            font-size: 13px;
            background: transparent;
            border: none;
        """)
        title_bar_layout.addWidget(title_text)

        title_bar_layout.addStretch()

        # 最小化按钮
        minimize_btn = QPushButton("−")
        minimize_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                font-size: 20px;
                padding: 0px;
                width: 30px;
                height: 25px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.2);
                border-radius: 4px;
            }
        """)
        minimize_btn.clicked.connect(self.hide)
        title_bar_layout.addWidget(minimize_btn)

        # 关闭按钮
        close_btn = QPushButton("✕")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                font-size: 16px;
                padding: 0px;
                width: 30px;
                height: 25px;
            }
            QPushButton:hover {
                background-color: #e74c3c;
                border-radius: 4px;
            }
        """)
        close_btn.clicked.connect(self.quit_app)
        title_bar_layout.addWidget(close_btn)

        layout.addWidget(title_bar)

        # 内容区域
        content_widget = QWidget()
        content_widget.setStyleSheet(f"""
            QWidget {{
                background-color: {BACKGROUND};
                border: none;
                border-bottom-left-radius: 10px;
                border-bottom-right-radius: 10px;
            }}
        """)
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(14, 14, 14, 12)
        content_layout.setSpacing(12)
        content_widget.setLayout(content_layout)
        layout.addWidget(content_widget)

        # 拖拽提示区域
        self.drop_area = DropArea("📦  将文件或文件夹拖拽到这里进行整理", self)
        content_layout.addWidget(self.drop_area)

        # 文件列表卡片
        list_card = QWidget()
        list_card.setStyleSheet(f"""
            QWidget#listCard {{
                background-color: {SURFACE};
                border: 1px solid {BORDER};
                border-radius: 10px;
            }}
        """)
        list_card.setObjectName("listCard")
        list_card_layout = QVBoxLayout()
        list_card_layout.setContentsMargins(12, 10, 12, 10)
        list_card_layout.setSpacing(8)
        list_card.setLayout(list_card_layout)

        # 文件列表标题栏
        list_title_layout = QHBoxLayout()
        list_title_layout.setSpacing(8)
        list_title_label = QLabel("已收纳的文件")
        list_title_label.setStyleSheet(f"""
            font-size: 13px;
            font-weight: 600;
            color: {TEXT};
            background: transparent;
            border: none;
        """)
        list_title_layout.addWidget(list_title_label)
        list_title_layout.addStretch()

        open_folder_btn = QPushButton("打开文件夹")
        open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_folder_btn.setStyleSheet(btn_style(
            bg="transparent", hover=PRIMARY_LIGHT, color=PRIMARY,
            border=f"1px solid {BORDER}"
        ))
        open_folder_btn.clicked.connect(self.open_storage_folder)
        list_title_layout.addWidget(open_folder_btn)
        list_card_layout.addLayout(list_title_layout)

        # 文件列表
        self.file_list = QListWidget()
        self.file_list.setIconSize(QSize(22, 22))
        self.file_list.setMinimumHeight(200)
        self.file_list.setSpacing(2)
        self.file_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {BACKGROUND};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 4px;
                font-size: 12px;
                color: {TEXT};
                outline: none;
            }}
            QListWidget::item {{
                background-color: transparent;
                border-radius: 6px;
                padding: 6px 8px;
                margin: 1px 0;
            }}
            QListWidget::item:selected {{
                background-color: {PRIMARY_LIGHT};
                color: {PRIMARY_DARK};
            }}
            QListWidget::item:hover {{
                background-color: #eef4fa;
            }}
        """)
        self.file_list.itemDoubleClicked.connect(self.open_file)
        self.file_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)
        list_card_layout.addWidget(self.file_list)

        # 操作按钮栏
        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)

        refresh_btn = QPushButton("刷新")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(btn_style(
            bg=SURFACE, hover=PRIMARY_LIGHT, color=TEXT,
            border=f"1px solid {BORDER}"
        ))
        refresh_btn.clicked.connect(self.refresh_file_list)
        button_layout.addWidget(refresh_btn, stretch=1)

        open_btn = QPushButton("打开")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.setStyleSheet(btn_style())
        open_btn.clicked.connect(self.open_selected_file)
        button_layout.addWidget(open_btn, stretch=1)

        delete_btn = QPushButton("删除")
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.setStyleSheet(btn_style(bg="#fff5f5", hover="#ffe0e0", color=DANGER, border=f"1px solid #fadbd8"))
        delete_btn.clicked.connect(self.delete_selected_file)
        button_layout.addWidget(delete_btn, stretch=1)

        list_card_layout.addLayout(button_layout)
        content_layout.addWidget(list_card, stretch=1)

        # 底部功能区
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(2, 0, 2, 0)

        # 开机自启动选项（如果已设置则不显示）
        if not autostart.is_in_startup():
            self.autostart_checkbox = QCheckBox("开机自启")
            self.autostart_checkbox.setStyleSheet(f"""
                QCheckBox {{
                    font-size: 11px;
                    color: {TEXT_MUTED};
                    spacing: 6px;
                }}
                QCheckBox::indicator {{
                    width: 14px;
                    height: 14px;
                    border-radius: 3px;
                    border: 1px solid {BORDER};
                    background: {SURFACE};
                }}
                QCheckBox::indicator:checked {{
                    background: {PRIMARY};
                    border-color: {PRIMARY};
                }}
            """)
            self.autostart_checkbox.setChecked(False)
            self.autostart_checkbox.stateChanged.connect(self.toggle_autostart)
            bottom_layout.addWidget(self.autostart_checkbox)
        else:
            self.autostart_checkbox = None

        bottom_layout.addStretch()

        # 统计信息
        self.stats_label = QLabel("共 0 个项目")
        self.stats_label.setStyleSheet(f"""
            color: {TEXT_MUTED};
            font-size: 11px;
            background-color: {SURFACE};
            border: 1px solid {BORDER};
            border-radius: 10px;
            padding: 3px 10px;
        """)
        bottom_layout.addWidget(self.stats_label)

        content_layout.addLayout(bottom_layout)

        # 加载文件列表
        self.refresh_file_list()

    def init_tray(self):
        """初始化系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)

        # 使用默认图标（实际使用时应该用自定义图标）
        icon = self.style().standardIcon(self.style().StandardPixmap.SP_DirIcon)
        self.tray_icon.setIcon(icon)

        # 托盘菜单
        tray_menu = QMenu()

        show_action = QAction("显示主窗口", self)
        show_action.triggered.connect(self.show_window)
        tray_menu.addAction(show_action)

        open_folder_action = QAction("打开文件夹", self)
        open_folder_action.triggered.connect(self.open_storage_folder)
        tray_menu.addAction(open_folder_action)

        tray_menu.addSeparator()

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.quit_app)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
        self.tray_icon.show()

        # 设置提示
        self.tray_icon.setToolTip("桌面整理助手\n点击打开主窗口")

    def tray_icon_activated(self, reason):
        """托盘图标点击事件"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_window()

    def toggle_window(self):
        """切换窗口显示/隐藏"""
        if self.isVisible():
            self.hide()
        else:
            self.show_window()

    def show_window(self):
        """显示主窗口，并定位到托盘图标附近"""
        # 获取托盘图标的几何位置
        tray_geometry = self.tray_icon.geometry()

        # 获取主屏幕信息
        screen = QApplication.primaryScreen().geometry()

        # 计算窗口位置
        window_width = self.width()
        window_height = self.height()

        # 默认位置（屏幕右下角）
        x = screen.width() - window_width - 10
        y = screen.height() - window_height - 50  # 留出任务栏空间

        # 如果能获取到托盘图标位置，则根据它定位
        if not tray_geometry.isNull():
            # 托盘图标在任务栏，通常在底部或右侧
            tray_x = tray_geometry.x()
            tray_y = tray_geometry.y()

            # 判断任务栏位置
            if tray_y > screen.height() / 2:
                # 任务栏在底部
                y = screen.height() - window_height - 50
                x = min(tray_x, screen.width() - window_width - 10)
            elif tray_x > screen.width() / 2:
                # 任务栏在右侧
                x = screen.width() - window_width - 10
                y = min(tray_y, screen.height() - window_height - 10)
            else:
                # 其他情况，默认右下角
                x = screen.width() - window_width - 10
                y = screen.height() - window_height - 50

        # 设置窗口位置
        self.move(x, y)

        # 显示并激活窗口
        self.show()
        self.activateWindow()
        self.raise_()
        self.refresh_file_list()

    def closeEvent(self, event):
        """关闭窗口时最小化到托盘"""
        event.ignore()
        self.hide()

    def eventFilter(self, obj, event):
        """事件过滤器，检测点击外部区域"""
        if event.type() == QEvent.Type.MouseButtonPress:
            # 如果点击的不是这个窗口，则隐藏
            if not self.geometry().contains(event.globalPosition().toPoint()):
                self.hide()
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        """窗口显示时安装事件过滤器"""
        super().showEvent(event)
        # 给应用安装事件过滤器，监听全局鼠标点击
        QApplication.instance().installEventFilter(self)

    def hideEvent(self, event):
        """窗口隐藏时移除事件过滤器"""
        super().hideEvent(event)
        QApplication.instance().removeEventFilter(self)

    def quit_app(self):
        """退出应用"""
        self.tray_icon.hide()
        QApplication.quit()

    def handle_files(self, file_paths):
        """处理拖拽的文件和文件夹"""
        print(f"[调试] 接收到 {len(file_paths)} 个项目")
        print(f"[调试] 项目列表: {file_paths}")
        print(f"[调试] 存储路径: {self.storage_path}")

        success_count = 0
        failed_items = []

        for file_path in file_paths:
            print(f"[调试] 处理项目: {file_path}")
            try:
                # 获取名称
                item_name = os.path.basename(file_path)
                dest_path = self.storage_path / item_name

                # 如果目标已存在，添加时间戳
                if dest_path.exists():
                    if os.path.isfile(file_path):
                        name, ext = os.path.splitext(item_name)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        item_name = f"{name}_{timestamp}{ext}"
                    else:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        item_name = f"{item_name}_{timestamp}"
                    dest_path = self.storage_path / item_name

                print(f"[调试] 移动: {file_path} -> {dest_path}")

                # 移动文件或文件夹
                if os.path.isfile(file_path):
                    shutil.move(file_path, dest_path)
                    print(f"[调试] 文件移动成功")
                elif os.path.isdir(file_path):
                    shutil.move(file_path, dest_path)
                    print(f"[调试] 文件夹移动成功")
                else:
                    print(f"[调试] 未知类型，跳过")
                    continue

                success_count += 1

            except Exception as e:
                print(f"[调试] 错误: {str(e)}")
                failed_items.append(f"{os.path.basename(file_path)}: {str(e)}")

        # 显示结果
        print(f"[调试] 成功: {success_count}, 失败: {len(failed_items)}")
        if success_count > 0:
            self.tray_icon.showMessage(
                "整理完成",
                f"成功整理 {success_count} 个项目",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )
            self.refresh_file_list()

        if failed_items:
            QMessageBox.warning(self, "部分项目处理失败", "\n".join(failed_items))

        if success_count == 0 and len(failed_items) == 0:
            QMessageBox.information(self, "提示", "没有检测到有效的文件或文件夹")

    def refresh_file_list(self):
        """刷新文件列表"""
        self.file_list.clear()

        if not self.storage_path.exists():
            self._show_empty_hint()
            return

        # 获取所有文件和文件夹并按修改时间排序
        items = sorted(
            self.storage_path.iterdir(),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        if not items:
            self._show_empty_hint()
            return

        for item_path in items:
            item = QListWidgetItem()

            # 获取信息
            mod_time = datetime.fromtimestamp(item_path.stat().st_mtime)
            time_str = mod_time.strftime("%Y-%m-%d %H:%M")

            if item_path.is_file():
                file_size = item_path.stat().st_size
                size_str = self.format_size(file_size)
                item.setText(f"{item_path.name}\n{size_str}  ·  {time_str}")
                # 设置图标
                icon = self.style().standardIcon(self.style().StandardPixmap.SP_FileIcon)
                item.setIcon(icon)
            elif item_path.is_dir():
                folder_size = self.get_folder_size(item_path)
                size_str = self.format_size(folder_size)
                item.setText(f"{item_path.name}\n{size_str}  ·  {time_str}")
                # 设置图标
                icon = self.style().standardIcon(self.style().StandardPixmap.SP_DirIcon)
                item.setIcon(icon)

            item.setData(Qt.ItemDataRole.UserRole, str(item_path))
            self.file_list.addItem(item)

        # 更新计数
        count = self.file_list.count()
        self.setWindowTitle(f"桌面整理助手 - {count} 个项目")
        self.stats_label.setText(f"共 {count} 个项目")

    def _show_empty_hint(self):
        """显示空列表提示"""
        hint = QListWidgetItem("暂无收纳文件，拖拽上方区域开始整理")
        hint.setFlags(Qt.ItemFlag.NoItemFlags)
        hint.setForeground(QColor(TEXT_MUTED))
        hint.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.file_list.addItem(hint)
        self.setWindowTitle("桌面整理助手")
        self.stats_label.setText("共 0 个项目")

    def get_folder_size(self, folder_path):
        """计算文件夹大小"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(folder_path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        total_size += os.path.getsize(filepath)
        except Exception as e:
            print(f"[调试] 计算文件夹大小出错: {e}")
        return total_size

    def format_size(self, size):
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def open_selected_file(self):
        """打开选中的文件"""
        item = self.file_list.currentItem()
        if item:
            self.open_file(item)

    def open_file(self, item):
        """打开文件"""
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if os.path.exists(file_path):
            os.startfile(file_path)

    def delete_selected_file(self):
        """删除选中的文件或文件夹"""
        item = self.file_list.currentItem()
        if not item:
            return

        item_path = item.data(Qt.ItemDataRole.UserRole)
        item_name = os.path.basename(item_path)

        # 判断是文件还是文件夹
        is_folder = os.path.isdir(item_path)
        item_type = "文件夹" if is_folder else "文件"

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除{item_type}吗？\n\n{item_name}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                if is_folder:
                    shutil.rmtree(item_path)
                else:
                    os.remove(item_path)

                self.refresh_file_list()
                self.tray_icon.showMessage(
                    "删除成功",
                    f"已删除: {item_name}",
                    QSystemTrayIcon.MessageIcon.Information,
                    2000
                )
            except Exception as e:
                QMessageBox.critical(self, "删除失败", str(e))

    def show_context_menu(self, pos):
        """显示右键菜单"""
        item = self.file_list.itemAt(pos)
        if not item:
            return

        menu = QMenu()

        open_action = menu.addAction("打开")
        open_location_action = menu.addAction("打开文件位置")
        menu.addSeparator()
        delete_action = menu.addAction("删除")

        action = menu.exec(self.file_list.mapToGlobal(pos))

        if action == open_action:
            self.open_file(item)
        elif action == open_location_action:
            self.open_storage_folder()
        elif action == delete_action:
            self.delete_selected_file()

    def open_storage_folder(self):
        """打开存储文件夹"""
        os.startfile(self.storage_path)

    def toggle_autostart(self, state):
        """切换开机自启动"""
        if state == Qt.CheckState.Checked.value:
            success, msg = autostart.add_to_startup()
            if success:
                self.tray_icon.showMessage(
                    "设置成功",
                    msg,
                    QSystemTrayIcon.MessageIcon.Information,
                    2000
                )
                # 设置成功后隐藏复选框
                if self.autostart_checkbox:
                    self.autostart_checkbox.hide()
            else:
                QMessageBox.warning(self, "设置失败", msg)
                if self.autostart_checkbox:
                    self.autostart_checkbox.setChecked(False)
        else:
            success, msg = autostart.remove_from_startup()
            if success:
                self.tray_icon.showMessage(
                    "设置成功",
                    msg,
                    QSystemTrayIcon.MessageIcon.Information,
                    2000
                )
            else:
                QMessageBox.warning(self, "设置失败", msg)
                if self.autostart_checkbox:
                    self.autostart_checkbox.setChecked(True)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 关闭窗口不退出程序

    window = DeskCleanupApp()
    # 不自动显示窗口，等待用户点击托盘图标

    # 首次启动时显示提示
    window.tray_icon.showMessage(
        "桌面整理助手",
        "程序已启动！点击托盘图标打开面板",
        QSystemTrayIcon.MessageIcon.Information,
        3000
    )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

import pyperclip
import platform
import time

# 导入操作系统适配器
from os_adapters import os_adapter

# 导入配置和功能模块
from config import DELAY, BASEIMAGE_MAPPING, FONT_FILE, BASEIMAGE_FILE, AUTO_SEND_IMAGE, AUTO_PASTE_IMAGE, BLOCK_HOTKEY, HOTKEY, \
    SEND_HOTKEY, PASTE_HOTKEY, CUT_HOTKEY, SELECT_ALL_HOTKEY, TEXT_BOX_TOPLEFT, IMAGE_BOX_BOTTOMRIGHT, \
    BASE_OVERLAY_FILE, USE_BASE_OVERLAY
from text_fit_draw import draw_text_auto
from image_fit_paste import paste_image_auto

current_image_file = BASEIMAGE_FILE

# 检测当前操作系统
current_os = platform.system()

# macOS特定的热键适配
if current_os == 'Darwin':
    HOTKEY = os_adapter.adapt_hotkey_for_macos(HOTKEY)
    SELECT_ALL_HOTKEY = os_adapter.adapt_hotkey_for_macos(SELECT_ALL_HOTKEY)
    CUT_HOTKEY = os_adapter.adapt_hotkey_for_macos(CUT_HOTKEY)
    PASTE_HOTKEY = os_adapter.adapt_hotkey_for_macos(PASTE_HOTKEY)
    SEND_HOTKEY = os_adapter.adapt_hotkey_for_macos(SEND_HOTKEY)
elif current_os == 'Linux':
    HOTKEY = os_adapter.adapt_hotkey_for_linux(HOTKEY)
    SELECT_ALL_HOTKEY = os_adapter.adapt_hotkey_for_linux(SELECT_ALL_HOTKEY)
    CUT_HOTKEY = os_adapter.adapt_hotkey_for_linux(CUT_HOTKEY)
    PASTE_HOTKEY = os_adapter.adapt_hotkey_for_linux(PASTE_HOTKEY)
    SEND_HOTKEY = os_adapter.adapt_hotkey_for_linux(SEND_HOTKEY)


# 使用操作系统适配器进行剪贴板操作
def copy_png_bytes_to_clipboard(png_bytes: bytes):
    os_adapter.copy_png_bytes_to_clipboard(png_bytes)


# 使用操作系统适配器进行键盘事件模拟
def send_keystroke(key_combo):
    os_adapter.send_keystroke(key_combo)


# 使用操作系统适配器尝试获取图像
def try_get_image():
    return os_adapter.try_get_image()


# 剪切全部文本并获取内容
def cut_all_and_get_text() -> str:
    try:
        old_clip = pyperclip.paste()
    except Exception:
        old_clip = None

    try:
        pyperclip.copy("")
    except Exception:
        pass

    try:
        send_keystroke(SELECT_ALL_HOTKEY)
        send_keystroke(CUT_HOTKEY)
        time.sleep(DELAY)
        try:
            new_clip = pyperclip.paste()
        except Exception:
            new_clip = ""
        return new_clip
    finally:
        if old_clip is not None:
            try:
                pyperclip.copy(old_clip)
            except Exception:
                pass


# 主要处理逻辑
def Start(user_input=None, is_image=False):
    global current_image_file  # 保存上次使用差分

    print("Start generate...")

    # 如果传入了文本，就用它；否则尝试剪切
    if user_input and not is_image:
        text = user_input
    else:
        try:
            text = cut_all_and_get_text()
        except Exception as e:
            print(f"获取文本时出错: {e}")
            text = ""

    # 如果是图片模式，则不使用文本
    image = None
    if is_image:
        image = try_get_image()
    elif user_input and not is_image:
        image = None
    else:
        image = try_get_image()

    if text == "" and image is None:
        print("no text or image")
        return

    png_bytes = None

    if image is not None:
        print("Get image")
        try:
            png_bytes = paste_image_auto(
                image_source=current_image_file,
                image_overlay=BASE_OVERLAY_FILE if USE_BASE_OVERLAY else None,
                top_left=TEXT_BOX_TOPLEFT,
                bottom_right=IMAGE_BOX_BOTTOMRIGHT,
                content_image=image,
                align="center",
                valign="middle",
                padding=12,
                allow_upscale=True,
                keep_alpha=True,
            )
        except Exception as e:
            print("Generate image failed:", e)
            return

    elif text != "":
        print("Get text: " + text)

        for keyword, img_file in BASEIMAGE_MAPPING.items():
            if keyword in text:
                current_image_file = img_file
                text = text.replace(keyword, "").strip()
                print(f"检测到关键词 '{keyword}'，使用底图: {current_image_file}")
                break
        try:
            png_bytes = draw_text_auto(
                image_source=current_image_file,
                image_overlay=BASE_OVERLAY_FILE if USE_BASE_OVERLAY else None,
                top_left=TEXT_BOX_TOPLEFT,
                bottom_right=IMAGE_BOX_BOTTOMRIGHT,
                text=text,
                color=(0, 0, 0),
                max_font_height=64,
                font_path=FONT_FILE,
            )
        except Exception as e:
            print("Generate image failed:", e)
            return

    if png_bytes is None:
        print("Generate image failed!")
        return

    copy_png_bytes_to_clipboard(png_bytes)

    if AUTO_PASTE_IMAGE:
        send_keystroke(PASTE_HOTKEY)
        time.sleep(DELAY)
        if AUTO_SEND_IMAGE:
            send_keystroke(SEND_HOTKEY)

    print("Generate image successed!")


# 主程序入口
if __name__ == "__main__":
    while True:
        try:
            userInput = input("\n请输入文本: \n").strip()
            if userInput.lower() == "image":
                is_image = True
            else:
                is_image = False

            Start(userInput, is_image)

        except Exception as e:
            print(f"发生错误: {e}")
        except KeyboardInterrupt:
            print("\n程序已被用户中断。")
            break

import platform

def start_encryption():
    if platform.system() == "Windows":
        from pynput import keyboard
    else:
        import pyxhook as keyboard

    def on_press(key):
        print(f"[Encrypted] {str(key)}")  # Replace with actual encryption logic

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()

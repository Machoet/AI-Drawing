import requests
from PIL import Image, ImageTk
import io
import os
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

class AIGeneratorCore:
    @staticmethod
    def translate_to_english(text):
        try:
            if not any('\u4e00' <= char <= '\u9fff' for char in text):
                return text
            url = f"https://api.mymemory.translated.net/get?q={text}&langpair=zh-CN|en"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()['responseData']['translatedText']
        except: pass
        return text

    @staticmethod
    def generate_image(prompt):
        try:
            english_prompt = AIGeneratorCore.translate_to_english(prompt)
            safe_prompt = requests.utils.quote(english_prompt)
            seed = int(time.time() * 1000) % 1000000
            # 使用 flux 模型，它是目前效果最好的模型之一
            url = f"https://image.pollinations.ai/prompt/{safe_prompt}?model=flux&seed={seed}&nologo=true"
            response = requests.get(url, timeout=60)
            if response.status_code == 200:
                return Image.open(io.BytesIO(response.content))
        except Exception as e:
            print(f"生成错误: {e}")
        return None

class SimpleAIGui:
    def __init__(self, root):
        self.root = root
        self.root.title("AI 艺术画师")
        
        # --- 窗口尺寸控制 ---
        self.window_w = 600
        self.window_h = 850
        self.root.geometry(f"{self.window_w}x{self.window_h}")
        self.root.resizable(False, False) # 禁止手动拉伸窗口
        self.root.configure(bg="#f0f2f5")
        
        self.current_img = None
        self.is_running = False
        self.setup_ui()

    def setup_ui(self):
        # 1. 顶部区域：输入框和按钮
        top_frame = tk.Frame(self.root, bg="#f0f2f5", padx=20, pady=10)
        top_frame.pack(fill=tk.X)

        tk.Label(top_frame, text="🎨 输入你的创意:", font=("微软雅黑", 12, "bold"), bg="#f0f2f5").pack(anchor=tk.W)
        self.input_text = tk.Text(top_frame, height=3, font=("微软雅黑", 10), relief="flat", padx=10, pady=10)
        self.input_text.pack(fill=tk.X, pady=10)
        self.input_text.insert("1.0", "一只戴着墨镜在海滩度假的可爱柴犬")

        self.btn_gen = tk.Button(
            top_frame, text="✨ 开始绘制图片", bg="#007bff", fg="white", 
            font=("微软雅黑", 11, "bold"), relief="flat", cursor="hand2",
            command=self.on_click_generate
        )
        self.btn_gen.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="准备就绪")
        tk.Label(top_frame, textvariable=self.status_var, fg="gray", bg="#f0f2f5").pack(pady=5)

        # 2. 中间区域：固定大小的图片预览区
        # 我们在这里固定高度为 500，确保它不会撑开窗口
        self.img_container = tk.Frame(self.root, bg="#e9ecef", width=560, height=500, relief="groove", bd=2)
        self.img_container.pack_propagate(False) # 关键：防止框架被内部图片撑大
        self.img_container.pack(padx=20, pady=5)

        self.canvas = tk.Label(self.img_container, text="图片预览区", bg="#e9ecef")
        self.canvas.pack(expand=True, fill=tk.BOTH)

        # 3. 底部区域：保存按钮（永远固定在窗口底部附近）
        bottom_frame = tk.Frame(self.root, bg="#f0f2f5", padx=20, pady=10)
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.btn_save = tk.Button(
            bottom_frame, text="💾 保存这张图片到电脑...", state=tk.DISABLED,
            bg="#28a745", fg="white", font=("微软雅黑", 10, "bold"), 
            relief="flat", pady=10, command=self.on_click_save
        )
        self.btn_save.pack(fill=tk.X)

    def on_click_generate(self):
        prompt = self.input_text.get("1.0", tk.END).strip()
        if not prompt or self.is_running: return
        
        self.is_running = True
        self.btn_gen.config(state=tk.DISABLED, text="正在绘制中...", bg="#6c757d")
        self.btn_save.config(state=tk.DISABLED)
        self.status_var.set("AI 正在工作中，请耐心等待...")
        
        threading.Thread(target=self.thread_worker, args=(prompt,), daemon=True).start()

    def thread_worker(self, prompt):
        img = AIGeneratorCore.generate_image(prompt)
        self.root.after(0, self.update_ui, img)

    def update_ui(self, img):
        self.is_running = False
        self.btn_gen.config(state=tk.NORMAL, text="✨ 开始生成图片", bg="#007bff")
        
        if img:
            self.current_img = img
            # 智能缩放：自适应 560x500 的容器
            preview = img.copy()
            preview.thumbnail((550, 490), Image.Resampling.LANCZOS)
            tk_img = ImageTk.PhotoImage(preview)
            
            self.canvas.config(image=tk_img, text="")
            self.canvas.image = tk_img 
            
            self.status_var.set("✅ 生成成功！按钮在下方。")
            self.btn_save.config(state=tk.NORMAL)
        else:
            self.status_var.set("❌ 请求超时，请重试。")
            messagebox.showerror("失败", "未能从服务器获取图片。")

    def on_click_save(self):
        if not self.current_img: return
        fpath = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png"), ("所有文件", "*.*")],
            initialfile=f"AI画作_{int(time.time())}.png",
            title="选择保存位置"
        )
        if fpath:
            self.current_img.save(fpath)
            messagebox.showinfo("成功", f"图片已保存在：\n{fpath}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleAIGui(root)
    root.mainloop()
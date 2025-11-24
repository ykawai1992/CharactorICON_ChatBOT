import tkinter as tk
from PIL import Image, ImageTk # 💡 修正: Pillowをインポート
import os
import time
from google import genai
from google.genai.errors import APIError
from dotenv import load_dotenv # .env ファイルから環境変数を読み込む

# -----------------------------------------------------------------
# 💡 環境変数の読み込み: プログラムの最初で一度だけ実行
# -----------------------------------------------------------------
load_dotenv() 

# =================================================================
# 🛠️【設定項目】ここを変更してください
# =================================================================

# キャラクターに定期的に呟かせたいテーマ
KEYWORD = "猫"

# 独り言の表示間隔と表示時間 (ミリ秒)
# 例: 300000ms = 5分
INTERVAL_MS = 300000
DISPLAY_TIME_MS = 10000 

# キャラクター画像のファイルパス (背景透過PNG推奨)
CHARACTER_IMAGE_PATH = './character.png'

# =================================================================
# ⚙️ クライアントの初期化
# =================================================================

# 💡 .envからAPIキーを読み込み、クライアントを初期化
API_KEY_FROM_ENV = os.getenv("GEMINI_API_KEY")

try:
    if API_KEY_FROM_ENV:
        client = genai.Client(api_key=API_KEY_FROM_ENV)
        print("Gemini Client: 初期化に成功しました。")
    else:
        client = None
        print("Gemini Client: APIキーが .env ファイルに見つかりません。")
        
except Exception as e:
    client = None
    print(f"Gemini Client 初期化エラー: {e}")

# =================================================================
# ⚙️ グローバル変数（Tkinterの画像保持用）
# 💡 修正: Tkinterで画像が消えないように、グローバル変数で保持します。
# =================================================================
char_image = None 

# =================================================================
# ⚙️ 関数定義
# =================================================================

# Tkinterのドラッグ移動関連の関数
def start_move(event):
    root.x = event.x
    root.y = event.y

def do_move(event):
    dx = event.x - root.x
    dy = event.y - root.y
    x = root.winfo_x() + dx
    y = root.winfo_y() + dy
    root.geometry(f'+{x}+{y}')

def clear_monologue():
    """独り言をクリアする"""
    text_label.config(text="")
    root.timer_id = None

def show_monologue(text):
    """キャラクターの独り言を表示し、指定時間後に消去する"""
    text_label.config(text=text)
    
    if hasattr(root, 'clear_timer_id') and root.clear_timer_id:
        root.after_cancel(root.clear_timer_id)
    
    root.clear_timer_id = root.after(DISPLAY_TIME_MS, clear_monologue)


# 🤖 AI連携関数（SDK使用）
def get_trivia(keyword):
    """Gemini SDKを呼び出して、キーワードに関する豆知識を取得する"""
    
    if not client:
        return "🚨 .envファイルにAPIキーを設定してください！"
        
    system_instruction = (
        "あなたはデスクトップマスコットです。ユーザーが指定したテーマに関する短く面白い「豆知識」を、"
        "親しみやすいカジュアルな日本語（独り言）で、一つだけ返答してください。"
        "質問形式ではなく、断定的な文で。句読点は使用しないでください。文字数は30字以内。"
        "【重要】応答は、その豆知識のテキストのみにしてください。他の挨拶や説明は一切含めないでください。"
    )
    
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"テーマ: {keyword}",
            config={"system_instruction": system_instruction, "temperature": 0.8}
        )
        
        # 応答がない場合のチェック（安全性フィルター等）
        if not response.text:
            reason = response.candidates[0].finish_reason.name if response.candidates else "N/A"
            print(f"API: テキスト応答なし。Reason: {reason}")
            return f"🚨 AIが応答しませんでした。Reason: {reason}"
            
        return response.text.strip()
        
    except APIError as e:
        # 認証失敗、権限不足など、サーバー側でのエラー
        print(f"Gemini APIエラー: {e}")
        return f"🚨 API認証/通信エラーが発生しました。コードを確認してください。"
    except Exception as e:
        # その他のネットワーク、タイムアウトなどのエラー
        print(f"予期せぬエラー: {e}")
        return f"🚨 予期せぬエラーが発生しました。コンソールを確認してください。"


# ⏰ 定期実行関数
def generate_and_speak():
    """AIを呼び出し、結果を表示し、次の実行を予約する"""
    
    monologue = get_trivia(KEYWORD)
    show_monologue(monologue)
    
    root.after(INTERVAL_MS, generate_and_speak)


# =================================================================
# 🖼️ Tkinter初期設定
# =================================================================

root = tk.Tk()
# ウィンドウ枠と最前面表示の設定
root.overrideredirect(True) 
root.attributes('-topmost', True) 
root.wm_attributes('-transparentcolor', 'magenta')

# 初期位置と背景色
root.geometry('200x250+50+50') 
root.configure(bg='magenta')

# --- 1. 画像の表示 ---
try:
    # 💡 修正: Pillow (PIL) を使用して画像を読み込み、ImageTkに変換
    pil_image = Image.open(CHARACTER_IMAGE_PATH)
    
    # 画像サイズを調整（例：幅180pxにリサイズ）
    width, height = pil_image.size
    aspect_ratio = height / width
    new_width = 180
    new_height = int(new_width * aspect_ratio)
    
    pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    #global char_image # グローバル変数にアクセス
    char_image = ImageTk.PhotoImage(pil_image)
    
    char_label = tk.Label(root, image=char_image, bd=0, bg='magenta')
    print(f"画像 '{CHARACTER_IMAGE_PATH}' を正常に読み込みました。")
except FileNotFoundError:
    char_label = tk.Label(root, text="🚨ファイルが見つかりません", font=('Arial', 10), bg='magenta', fg='red')
    print(f"エラー: 画像ファイル '{CHARACTER_IMAGE_PATH}' が見つかりません。パスを確認してください。")
except Exception as e:
    # Tkinterのエラー (tk.TclError) だけでなく、Pillowの一般的なエラーもここで捕捉
    char_label = tk.Label(root, text="🚨画像読み込みエラー", font=('Arial', 10), bg='magenta', fg='red')
    print(f"画像読み込みエラーが発生しました: {e}")


char_label.pack(pady=(10, 0))
# ドラッグイベントのバインド
char_label.bind('<Button-1>', start_move)
char_label.bind('<B1-Motion>', do_move)

# --- 2. テキスト表示用のラベル ---
text_label = tk.Label(
    root, 
    text="起動中...",
    font=('Meiryo UI', 12), 
    bg='magenta',
    fg='black', 
    wraplength=180,
    justify=tk.LEFT 
)
text_label.pack(padx=10, pady=(5, 10))


# --- 3. 実行開始 ---
# ⚠️ 読み込みエラーが発生した場合でも、GUIを起動するためにafterを呼ぶ
root.after(100, generate_and_speak) 

root.mainloop()
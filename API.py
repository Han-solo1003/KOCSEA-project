import os
import requests
from PIL import Image, ImageTk
from io import BytesIO

IMAGE_FOLDER = "images"

def search_openlibrary_covers(title):
    """OpenLibrary API를 통해 표지 ID 리스트를 가져옵니다."""
    try:
        url = f"https://openlibrary.org/search.json?title={title}"
        response = requests.get(url, timeout=5)
        data = response.json()
        # cover_i(표지 ID)가 있는 결과만 최대 5개 추출
        return [doc['cover_i'] for doc in data.get('docs', []) if 'cover_i' in doc][:5]
    except Exception as e:
        print(f"API Search Error: {e}")
        return []

def download_image(cover_id, save_title):
    """선택한 이미지를 다운로드하여 로컬 images 폴더에 저장합니다."""
    try:
        img_url = f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
        response = requests.get(img_url)
        if response.status_code == 200:
            # 파일명으로 사용할 수 있게 제목 정제 (특수문자 제거)
            safe_title = "".join([c for c in save_title if c.isalnum() or c in (' ', '_')]).strip()
            if not os.path.exists(IMAGE_FOLDER):
                os.makedirs(IMAGE_FOLDER)
            file_path = os.path.join(IMAGE_FOLDER, f"{safe_title}.jpg")
            with open(file_path, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"Download Error: {e}")
    return False

def get_tk_image(path_or_id, is_url=False, size=(300, 300)):
    """로컬 경로 또는 API ID로부터 Tkinter용 이미지 객체를 생성합니다."""
    try:
        if is_url:
            url = f"https://covers.openlibrary.org/b/id/{path_or_id}-M.jpg"
            res = requests.get(url, timeout=5)
            img = Image.open(BytesIO(res.content))
        else:
            img = Image.open(path_or_id)
        
        img.thumbnail(size)
        return ImageTk.PhotoImage(img)
    except Exception as e:
        return None
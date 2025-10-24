from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from docx import Document
import io
import os
import time

app = Flask(__name__)
CORS(app)  # 允许跨域请求

def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    
    # Railway 环境配置
    if os.environ.get("RAILWAY_ENVIRONMENT"):
        chrome_options.binary_location = "/usr/bin/chromium-browser"
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )
    return driver

@app.route('/')
def home():
    return jsonify({"message": "微信文章导出API服务运行中"})

@app.route('/export', methods=['POST'])
def export_article():
    data = request.get_json()
    
    if not data or 'url' not in data:
        return jsonify({"error": "请提供微信文章链接"}), 400
    
    url = data['url']
    driver = None
    
    try:
        # 验证URL格式
        if not url.startswith('https://mp.weixin.qq.com/'):
            return jsonify({"error": "请提供有效的微信文章链接"}), 400
        
        driver = setup_driver()
        driver.get(url)
        time.sleep(5)  # 等待页面加载
        
        # 获取文章标题
        try:
            title_element = driver.find_element(By.CSS_SELECTOR, '#activity-name')
            title = title_element.text.strip()
        except:
            title = "未命名文章"
        
        # 获取文章内容
        try:
            content_element = driver.find_element(By.ID, 'js_content')
            content = content_element.text
        except:
            content = "无法获取文章内容"
        
        # 创建Word文档
        doc = Document()
        doc.add_heading(title, level=1)
        
        # 处理内容格式
        paragraphs = content.split('\n')
        for paragraph in paragraphs:
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())
        
        # 保存到内存流
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)
        
        filename = f"{title[:20]}.docx" if title else "微信文章.docx"
        
        return send_file(
            file_stream,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        
    except Exception as e:
        return jsonify({"error": f"处理失败: {str(e)}"}), 500
    finally:
        if driver:
            driver.quit()

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)